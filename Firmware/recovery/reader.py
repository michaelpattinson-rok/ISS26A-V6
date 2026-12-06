"""Streaming, read-only import of the MicroLab CSV, waveform segments and V6IX companions."""
import base64
import hashlib
import os
import re
import struct
import zlib

import replay as fmt

CTX = struct.Struct('<4sBBB16sIII')
CONFIG = struct.Struct('<BBIIQ8i')
CLOCK = struct.Struct('<QQQQII')
WINDOW = struct.Struct('<IQBBBI')
WAVE = struct.Struct('<32sI8i')
U32 = fmt.U32
TYPES = {b'E': fmt.EVENT, b'S': fmt.START, b'T': fmt.TEMP, b'G': fmt.GAP, b'Z': fmt.END}
AUX = {b'V6startup', b'V6config', b'V6status', b'V6fault'}
MAX_INTEGER = (1 << 63) - 1


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unbase(data):
    value = base64.b64decode(data + b'=' * (-len(data) % 4), altchars=b'-_', validate=True)
    require(base64.urlsafe_b64encode(value).rstrip(b'=') == data, 'noncanonical base64')
    return value


def validate_start(body):
    utc, rate, frames, pre, mask = fmt.START.unpack(body)
    require(rate in (4000, 16000, 32000) and (frames, pre, mask) == (64, 32, 255), 'unsupported capture format')


def context(raw):
    require(len(raw) >= CTX.size + 4, 'short companion')
    magic, version, kind, size, boot, epoch, alias, config = CTX.unpack_from(raw)
    require(magic == b'V6IX' and version == 1, 'unknown companion version')
    require(len(raw) == CTX.size + size + 4 and U32.unpack(raw[-4:])[0] == zlib.crc32(raw[:-4]),
            'companion length or CRC')
    require(alias and epoch, 'zero run identity')
    kind = chr(kind)
    body = raw[CTX.size:-4]
    key = frame = 0
    if kind == 'C':
        bits, mode, rate, spi, first, *levels = CONFIG.unpack(body)
        require(bits in (16, 24) and mode < 4 and rate in (4000, 16000, 32000) and spi > 0
                and first > 0 and all(0 <= x <= 8388607 for x in levels) and config == zlib.crc32(body),
                'invalid configuration')
    elif kind == 'A':
        frame, processed, mono, utc, bound, events = CLOCK.unpack(body)
        require(processed <= frame + 1 and mono <= MAX_INTEGER and utc <= MAX_INTEGER and bound >= 1000,
                'invalid clock anchor')
        # A paused consumer can observe another clock read at the same frame.
        key = mono
    elif kind in '01234':
        frame, stage, total = struct.unpack_from('<QBB', body)
        require(kind.isdigit() and stage <= 2 and int(kind) < total <= 5
                and 10 < len(body) <= 50 and (int(kind)+1 == total or len(body)==50)
                and frame <= (MAX_INTEGER-2)//3, 'invalid burst snapshot fragment')
        key = 3*frame + stage
    elif kind == 'W':
        key, frame, channel, mask, flags, crc = WINDOW.unpack(body)
        require(key and channel.bit_count() == 1 and (mask & channel if mask else channel == 1)
                and bool(flags & 16) == bool(mask & 0x55) and bool(flags & 32) == bool(mask & 0xaa)
                and (mask or flags & 0xc0), 'invalid companion trigger')
    else:
        raise ValueError('unknown companion kind')
    require(frame <= MAX_INTEGER - 64, 'frame exceeds supported range')
    return alias, f'{boot.hex()}.{epoch}', kind, key, frame, U32.pack(config) + body


def event_facts(tag, body):
    schema = TYPES[tag]
    require(len(body) == schema.size or (tag == b'E' and len(body) in (2*schema.size, 3*schema.size)),
            'invalid science packet size')
    rows = []
    for i, values in enumerate(schema.iter_unpack(body)):
        k = frame = 0
        if tag == b'E':
            k, frame, sample, mask, flags = values
            require(k and mask.bit_count() == 1 and -(1<<23) <= sample < (1<<23), 'invalid event')
        elif tag == b'S':
            validate_start(body)
        elif tag == b'T':
            frame = k = values[0]
        elif tag == b'G':
            k, frame, why = values
            require(why in range(1, 6) and (k or why <= 2), 'unknown gap reason or scope')
        elif tag == b'Z':
            frame = values[1]
        require(frame <= MAX_INTEGER - 64, 'frame exceeds supported range')
        rows.append((tag.decode(), k, frame, body[i*schema.size:(i+1)*schema.size]))
    return rows


SCHEMA = """
CREATE TABLE files(id INTEGER PRIMARY KEY, medium TEXT, path TEXT UNIQUE, bytes INTEGER, sha256 TEXT);
CREATE TABLE issues(file INTEGER, off INTEGER, length INTEGER, issue TEXT);
CREATE TABLE notes(file INTEGER, off INTEGER, absolute_ms TEXT, mission_ms TEXT, topic TEXT, content TEXT);
CREATE TABLE packets(file INTEGER, off INTEGER, alias INTEGER, seq INTEGER, digest BLOB,
                     absolute_ms TEXT, mission_ms TEXT);
CREATE TABLE facts(file INTEGER, off INTEGER, slot INTEGER, seq INTEGER, alias INTEGER, identity TEXT,
                   kind TEXT, k INTEGER, frame INTEGER, data BLOB, scope TEXT, suspect INTEGER DEFAULT 0);
"""


class Importer:
    def __init__(self, db, file_id):
        self.db, self.file_id = db, file_id

    def issue(self, offset, size, message):
        self.db.execute('INSERT INTO issues VALUES(?,?,?,?)', (self.file_id, offset, size, message))

    def fact(self, offset, slot, seq, alias, identity, kind, key, frame, data):
        self.db.execute('INSERT INTO facts VALUES(?,?,?,?,?,?,?,?,?,?,NULL,0)',
                        (self.file_id, offset, slot, seq, alias, identity, kind, key, frame, data))

    def host_packet(self, offset, line):
        prefix, elapsed, tag, coded = line.rsplit(b',', 3)
        require(elapsed.isdigit() and len(coded) < 128, 'invalid provider fields')
        if tag in AUX:
            require(prefix.isdigit() and coded and all(32 <= c < 127 for c in coded), 'invalid provider note')
            self.db.execute('INSERT INTO notes VALUES(?,?,?,?,?,?)',
                            (self.file_id, offset, prefix.decode(), elapsed.decode(), tag.decode(), coded.decode()))
            return
        if tag == b'V6ctx':
            self.fact(offset, 0, None, *context(unbase(coded)))
        else:
            require(tag in TYPES, 'unknown provider topic')
            packet = unbase(coded)
            require(len(packet) >= 12 and U32.unpack(packet[-4:])[0] == zlib.crc32(tag + packet[:-4]),
                    'science packet CRC')
            alias, seq = fmt.META.unpack_from(packet)
            require(alias and seq, 'zero alias or packet sequence')
            rows = event_facts(tag, packet[8:-4])
            self.db.execute('INSERT INTO packets VALUES(?,?,?,?,?,?,?)',
                            (self.file_id, offset, alias, seq, hashlib.sha256(tag+packet).digest(),
                             prefix.decode() if prefix.isdigit() else None, elapsed.decode()))
            for i, row in enumerate(rows):
                self.fact(offset, i, seq, alias, '', *row)
        if not prefix.isdigit():
            self.issue(offset, len(line), 'valid science suffix with damaged timestamp')

    def host(self, stream, digest):
        def consume(offset, record):
            clean = record.rstrip(b'\r\n')
            if clean:
                try:
                    self.host_packet(offset, clean)
                except (ValueError, struct.error) as exc:
                    self.issue(offset, len(record), str(exc))

        offset, carry = 0, b''
        while chunk := stream.readline(65536):
            digest.update(chunk)
            line = carry + chunk
            if len(chunk) != 65536 or chunk.endswith(b'\n'):
                for record in split_rows(line):
                    consume(offset, record)
                    offset += len(record)
                carry = b''
                continue
            # Keep the last fragment across read boundaries. A damaged file can contain many
            # valid packets without a newline. Limit only the unverified trailing span.
            carry = b''
            for record in split_rows(line):
                if carry:
                    consume(offset, carry)
                    offset += len(carry)
                carry = record
            if len(carry) > 1024:
                skipped = len(carry) - 1024
                self.issue(offset, skipped, 'oversize unverified CSV span')
                offset += skipped
                carry = carry[skipped:]
        if carry:
            consume(offset, carry)

    def card_record(self, off, raw, index):
        if index:
            self.fact(off, 0, None, *context(raw))
            return
        magic, kind, alias, eid, frame, size, crc = fmt.HEADER.unpack_from(raw)
        body = raw[fmt.HEADER.size:]
        require(alias and frame <= MAX_INTEGER - 64 and zlib.crc32(raw[:23] + body) == crc,
                'waveform record CRC or header')
        if kind == 3:
            require(eid == frame == 0, 'invalid card start')
            validate_start(body)
            code, key, value = 'S', 0, body
        elif kind == 4:
            require(not body, 'invalid card footer')
            code, key, value = 'Z', 0, fmt.END.pack(eid, frame)
        else:
            require(kind in (1, 2) and eid > 0 and frame >= fmt.PRE, 'invalid waveform header')
            data = fmt.decode_wave(kind, body)
            at = fmt.PRE * 24
            signed = [int.from_bytes(data[i:i+3], 'little', signed=True) for i in range(at, at+24, 3)]
            crc = zlib.crc32(fmt.HEADER.pack(fmt.MAGIC, 2, alias, eid, frame, fmt.RAW_SIZE, 0)[:23] + data)
            code, key = 'L', eid
            value = WAVE.pack(hashlib.sha256(data).digest(), crc, *signed)
        self.fact(off, 0, None, alias, '', code, key, frame, value)

    def card(self, stream, digest, index):
        magic = b'V6IX' if index else fmt.MAGIC
        header = CTX.size if index else fmt.HEADER.size
        buf, base, pos, bad = b'', 0, 0, None
        eof = False
        while True:
            if not eof and len(buf) - pos < 4096:
                chunk = stream.read(256 * 1024)
                digest.update(chunk)
                base += pos
                buf, pos = buf[pos:] + chunk, 0
                eof = not chunk
            if pos >= len(buf):
                break
            found = buf.find(magic, pos)
            if found != pos:
                if bad is None:
                    bad = base + pos
                pos = found if found >= 0 else len(buf) if eof else len(buf)-min(3,len(buf)-pos)
                continue
            at = base + pos
            err = 'truncated record'
            if len(buf) - pos >= header:
                n = header + (buf[pos+6] + 4 if index else int.from_bytes(buf[pos+21:pos+23], 'little'))
                if n <= 4096 and pos + n <= len(buf):
                    try:
                        self.card_record(at, buf[pos:pos+n], index)
                    except (ValueError, struct.error, zlib.error) as exc:
                        err = str(exc)
                    else:
                        if bad is not None:
                            self.issue(bad, at - bad, 'unreadable byte span')
                            bad = None
                        pos += n
                        continue
            self.issue(at, min(header, len(buf)-pos), err)
            if bad is None:
                bad = at
            pos += 1
        if bad is not None:
            self.issue(bad, base + pos - bad, 'unreadable trailing byte span')


def split_rows(line):
    # Provider writes one checksummed row at a time. A torn delimiter may join
    # two rows. Find the verified end of each typed packet before advancing.
    if line.count(b',') <= 3:
        yield line
        return
    start = 0
    for m in re.finditer(rb',(E|T|G|Z|S|V6ctx),', line):
        tag = m[1]
        sizes = ([CTX.size + size + 4 for size in range(11, 51)] if tag == b'V6ctx'
                 else [12 + TYPES[tag].size * n for n in (range(1,4) if tag == b'E' else (1,))])
        for size in sizes:
            end = m.end() + (size*4+2)//3
            try:
                packet = unbase(line[m.end():end])
                if tag == b'V6ctx':
                    context(packet)
                else:
                    require(len(packet) == size and zlib.crc32(tag + packet[:-4]) == U32.unpack(packet[-4:])[0],
                            'CRC')
            except (ValueError, struct.error):
                continue
            yield line[start:end]
            start = end
            break
    if start < len(line):
        yield line[start:]


def read_source(db, path, medium):
    digest = hashlib.sha256()
    file_id = db.execute('INSERT INTO files(medium,path) VALUES(?,?)', (medium, str(path))).lastrowid
    reader = Importer(db, file_id)
    with path.open('rb') as f:
        stat = os.fstat(f.fileno())
        if medium == 'host':
            reader.host(f, digest)
        else:
            reader.card(f, digest, medium == 'index')
        after = path.stat()
        require((stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns), f'input changed during read: {path}')
    db.execute('UPDATE files SET bytes=?,sha256=? WHERE id=?', (stat.st_size, digest.hexdigest(), file_id))
