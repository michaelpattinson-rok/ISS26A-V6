"""Local two-card acquisition replay. Run with python3 Firmware/replay.py.

The two regular files model retrieved provider rows and a waveform card segment.
All times use the sample counter; execution advances virtual time without sleeping.
"""
import base64
import binascii
from collections import Counter, deque
from dataclasses import dataclass, field
import math
from io import BytesIO
from pathlib import Path
import random
import re
import struct
import tempfile
import zlib

RATE = 32_000
CHANNELS = 8
FRAMES = 64
PRE = 32
DAYS = 30
SECONDS = DAYS * 86_400
UTC_US = 1_800_000_000_000_000
EVENT = struct.Struct('<IQiBB')  # event, trigger frame, signed peak, channel mask, flags
META = struct.Struct('<II')       # run, monotonically numbered provider packet
TEMP = struct.Struct('<Qhhh')    # frame, board temperatures in hundredths of a degree
END = struct.Struct('<IQ')       # events produced, exclusive frame watermark
GAP = struct.Struct('<IQB')      # event, first missing conversion, reason
START = struct.Struct('<QIHBB')  # UTC microseconds, rate, window length, pretrigger, mask
HEADER = struct.Struct('<4sBIIQHI')  # magic, kind, run, event, trigger frame, payload bytes, CRC
RAW_SIZE = FRAMES * CHANNELS * 3
MAGIC = b'ISW6'
U32 = struct.Struct('<I')
QUIET, ENTROPY = 1, 2
MISSING, BAD_ADC, QUEUE, CAPACITY = range(1,5)
UPPER_TRIGGER, LOWER_TRIGGER, TIMED, EXTERNAL = 0x10, 0x20, 0x40, 0x80


def samples(run, eid):
    """Known signed 24 bit vectors, including a pulse, dark noise and rail codes."""
    rng = random.Random((run << 32) + eid)
    if eid % 17 == 0:
        return rng.randbytes(RAW_SIZE)
    noise = rng.randbytes(FRAMES * CHANNELS)
    raw = bytearray()
    for index, n in enumerate(noise):
        channel = index % CHANNELS
        value = (channel-4)*7500 + n%31 - 15
        if channel == eid%CHANNELS:
            value += max(0, 2000-170*abs(index//CHANNELS-PRE))
        raw.extend(value.to_bytes(3,'little',signed=True))
    raw[:6] = b'\x00\x00\x80\xff\xff\x7f'
    return bytes(raw)


def waveform(run, eid, frame, raw):
    # Byte shuffle separates the three significance planes of the signed ADC words.
    packed = zlib.compress(raw[::3]+raw[1::3]+raw[2::3],1)
    kind,payload = (QUIET,packed) if len(packed)<len(raw) else (ENTROPY,raw)
    return block(kind,run,eid,frame,payload)


def block(kind, run, eid, frame, payload=b''):
    prefix = HEADER.pack(MAGIC,kind,run,eid,frame,len(payload),0)[:-4]
    return prefix + U32.pack(zlib.crc32(prefix+payload)) + payload


def decode_wave(kind, payload):
    if kind==ENTROPY:
        if len(payload)!=RAW_SIZE:
            raise ValueError('Invalid raw window length')
        return payload
    stream = zlib.decompressobj()
    data = stream.decompress(payload,RAW_SIZE+1)
    if len(data)!=RAW_SIZE or not stream.eof or stream.unused_data:
        raise ValueError('Invalid compressed window')
    raw = bytearray(RAW_SIZE)
    for k in range(3):
        raw[k::3] = data[k*FRAMES*CHANNELS:(k+1)*FRAMES*CHANNELS]
    return bytes(raw)


def scan_card(path):
    rejected = 0
    with path.open('rb') as stream:
        while True:
            pos = stream.tell()
            header = stream.read(HEADER.size)
            if not header:
                break
            if len(header)<HEADER.size:
                rejected += 1
                break
            magic,kind,run,eid,frame,size,crc = HEADER.unpack(header)
            if magic==MAGIC and kind in (QUIET,ENTROPY,3,4) and size<=RAW_SIZE:
                body=stream.read(size)
                if len(body)==size and zlib.crc32(header[:-4]+body)==crc:
                    yield kind,run,eid,frame,body
                    continue
            rejected+=1
            # Scan past the failed candidate in chunks. Keep three bytes of overlap.
            stream.seek(pos+1)
            while True:
                offset=stream.tell()
                chunk=stream.read(65536)
                found=chunk.find(MAGIC)
                if found>=0:
                    stream.seek(offset+found)
                    break
                if len(chunk)<65536:
                    return rejected
                stream.seek(-3,1)
    return rejected


class Medium:
    def __init__(self,path,capacity,occupied=0,reserve=512):
        self.path,self.capacity,self.occupied,self.reserve = path,capacity,occupied,reserve
        self.file = path.open('ab')

    def put(self,data,footer=False):
        limit = self.capacity-self.occupied-(0 if footer else self.reserve)
        if self.file.tell()+len(data)>limit:
            return False
        self.file.write(data)
        return True

    def restart(self):
        self.file.close()
        self.file = self.path.open('ab')


def row(tag,run,seq,body,frame=0,utc=UTC_US):
    data = META.pack(run,seq)+body
    coded = base64.urlsafe_b64encode(data+U32.pack(zlib.crc32(tag+data))).rstrip(b'=')
    assert len(tag)+1+len(coded)<128
    ms = frame*1000//RATE
    return b'%d,%d,' % (utc//1000+ms,ms) + tag + b',' + coded + b'\n'


class Writer:
    def __init__(self,host,card,run,utc=UTC_US):
        self.host,self.card,self.run = host,card,run
        self.utc = utc
        self.seq = 0
        self.pending = []
        self.start = START.pack(utc,RATE,FRAMES,PRE,255)
        self.host_started = self.emit(b'S',self.start)
        self.card_started = card.put(block(3,run,0,0,self.start))

    def emit(self,tag,body,frame=0,footer=False):
        self.seq += 1
        return self.host.put(row(tag,self.run,self.seq,body,frame,self.utc),footer)

    def event(self,eid,frame,raw,flags=0,causes=0):
        if flags & ~0x0f or causes & ~0xf0:
            raise ValueError('Invalid status or trigger cause')
        ch = eid%CHANNELS
        offset = (PRE*CHANNELS+ch)*3
        peak = int.from_bytes(raw[offset:offset+3],'little',signed=True)
        if len(self.pending) == 3 and not self.flush():
            return False
        self.pending.append(EVENT.pack(eid,frame,peak,1<<ch,flags | causes))
        return len(self.pending)<3 or self.flush()

    def flush(self):
        if not self.pending:
            return True
        frame = EVENT.unpack(self.pending[-1])[1]
        body = b''.join(self.pending)
        if not self.emit(b'E',body,frame):
            return False
        self.pending.clear()
        return True

    def end(self,count,stop):
        accepted = self.flush()
        host_closed = self.emit(b'Z',END.pack(count,stop),stop,True)
        card_closed = self.card.put(block(4,self.run,count,stop),True)
        return accepted and host_closed and card_closed


@dataclass
class History:
    events: dict
    temps: dict
    ends: dict
    starts: dict
    gaps: dict
    wave_ids: set
    host_packets: dict
    bad_rows: int = 0
    bad_blocks: int = 0
    host_ends: dict = field(default_factory=dict)
    card_ends: dict = field(default_factory=dict)
    provider_notes: list = field(default_factory=list)
    metadata_conflicts: dict = field(default_factory=dict)

    def metadata(self, tag, key, value, target):
        variants = self.metadata_conflicts.get((tag,key))
        if variants is not None:
            variants.add(value)
        elif key in target and target[key] != value:
            self.metadata_conflicts[tag,key] = {target.pop(key),value}
        else:
            target[key] = value
            return
        self.bad_rows += 1


def recover(host,card,oracle):
    state = History({}, {}, {}, {}, {}, set(), {})
    with host.path.open('rb') as source:
        read_host(source,state)
    scanner = scan_card(card.path)
    while True:
        try:
            kind,run,eid,frame,body = next(scanner)
        except StopIteration as end:
            state.bad_blocks = end.value
            break
        if kind==3:
            start = START.unpack(body)
            assert start==state.starts.setdefault(run,start)
        elif kind==4:
            state.card_ends[run] = eid,frame
            assert (eid,frame)==state.ends.setdefault(run,(eid,frame))
        else:
            assert (run,eid) not in state.wave_ids
            recovered = decode_wave(kind,body)
            expected_frame,original = oracle(run,eid)
            assert frame==expected_frame and recovered==original
            if (run,eid) in state.events:
                host_frame,peak,mask,flags = state.events[run,eid]
                assert frame==host_frame and mask.bit_count()==1 and (flags & 0x0f)==0
                offset = (PRE*CHANNELS+mask.bit_length()-1)*3
                assert peak==int.from_bytes(recovered[offset:offset+3],'little',signed=True)
            state.wave_ids.add((run,eid))
    return state



def provider_rows(source):
    # A reset can remove just the newline. Keep complete checksummed records
    # on both sides of that boundary, including old files without a delimiter.
    sizes = {b'E': [n * EVENT.size for n in (1, 2, 3)], b'T': [TEMP.size],
             b'G': [GAP.size], b'Z': [END.size], b'S': [START.size]}
    for line in source:
        if line.count(b',') <= 3:
            yield line
            continue
        start = 0
        for header in re.finditer(rb',([ETGZS]),', line):
            tag = header[1]
            for size in sizes[tag]:
                count = ((META.size + size + 4) * 4 + 2) // 3
                end = header.end() + count
                coded = line[header.end():end]
                try:
                    packet = base64.b64decode(coded + b'='*(-count % 4), altchars=b'-_', validate=True)
                except ValueError:
                    continue
                if len(packet) == META.size + size + 4 and U32.unpack(packet[-4:])[0] == zlib.crc32(tag + packet[:-4]):
                    yield line[start:end]
                    start = end
                    break
        if line[start:].rstrip(b'\r\n'):
            yield line[start:]


def read_host(source,state):
    for line in provider_rows(source):
        line = line.rstrip(b'\r\n')
        # Provider timestamps are transport metadata. After a torn append,
        # decode the final tag and payload using their own checksum.
        fields = line.rsplit(b',', 3)
        try:
            if len(fields) != 4:
                raise ValueError('Missing provider fields')
            prefix, elapsed, tag, coded = fields
            if not elapsed.isdigit() or len(coded) >= 128:
                raise ValueError('Invalid provider fields')
            if tag in (b'V6ctx', b'V6status', b'V6config', b'V6fault', b'V6startup'):
                # The application also writes plain text diagnostics. Keep their
                # transport timestamps apart from the checksummed science stream.
                if (not prefix.isdigit() or not coded or len(tag)+len(coded)+1 >= 128 or
                        any(c < 32 or c > 126 for c in coded)):
                    raise ValueError('Malformed provider diagnostic')
                state.provider_notes.append((int(prefix), int(elapsed), tag, coded))
                continue
            packet = base64.b64decode(coded+b'='*(-len(coded)%4),altchars=b'-_',validate=True)
            if base64.urlsafe_b64encode(packet).rstrip(b'=') != coded:
                raise ValueError('Noncanonical packet encoding')
            if len(packet) < META.size + 4:
                raise ValueError('Short packet')
            data,crc = packet[:-4],U32.unpack(packet[-4:])[0]
            if zlib.crc32(tag+data) != crc:
                raise ValueError('Invalid packet checksum')
            run,seq = META.unpack_from(data)
            body = data[META.size:]
            if seq in state.host_packets.get(run, ()):
                raise ValueError('Repeated packet sequence')
            if tag==b'E':
                rows=list(EVENT.iter_unpack(body))
                keys = {(run, row[0]) for row in rows}
                if not 1 <= len(rows) <= 3 or len(keys) != len(rows) or any(key in state.events for key in keys):
                    raise ValueError('Invalid or duplicate event batch')
                if any(mask.bit_count() != 1 or not -(1 << 23) <= peak < (1 << 23)
                       for _,_,peak,mask,_ in rows):
                    raise ValueError('Invalid event channel or peak')
                for eid,frame,peak,mask,flags in rows:
                    state.events[run,eid] = frame,peak,mask,flags
            elif tag==b'T':
                frame,*temps = TEMP.unpack(body)
                state.metadata('T',(run,frame),tuple(temps),state.temps)
            elif tag==b'G':
                eid,first,why = GAP.unpack(body)
                state.metadata('G',(run,eid),(first,why),state.gaps)
            elif tag==b'Z':
                state.metadata('Z',run,END.unpack(body),state.host_ends)
                if run in state.host_ends:
                    state.ends[run] = state.host_ends[run]
                else:
                    state.ends.pop(run,None)
            elif tag==b'S':
                state.metadata('S',run,START.unpack(body),state.starts)
            else:
                raise ValueError('Unknown packet')
            if not prefix.isdigit():
                state.bad_rows += 1  # Recovered a valid suffix after damaged metadata.
            state.host_packets.setdefault(run,set()).add(seq)
        except (ValueError,struct.error,AssertionError):
            state.bad_rows += 1


def temperature(minute):
    return (2000+minute%200,2100+minute%143,1900+minute%92)


def month(root):
    host = Medium(root/'events',2_000_000_000)
    card = Medium(root/'waves',256_000_000_000)
    run = 1
    writer = Writer(host,card,run)
    count = SECONDS//60
    sizes = Counter()
    def oracle(r,e):
        return ((e-1)*60*RATE+PRE,samples(r,e))
    for index in range(count):
        eid = index+1
        frame,raw = oracle(run,eid)
        encoded = waveform(run,eid,frame,raw)
        assert card.put(encoded)
        sizes[len(encoded)] += 1
        assert writer.event(eid,frame,raw) and writer.flush()
        assert writer.emit(b'T',TEMP.pack(index*60*RATE,*temperature(index)),index*60*RATE)
    assert writer.end(count,SECONDS*RATE)
    host.file.close()
    card.file.close()
    result = recover(host,card,oracle)
    expected = {(run,i) for i in range(1,count+1)}
    assert expected==set(result.events)==result.wave_ids
    assert result.bad_rows==result.bad_blocks==0 and result.ends[run]==(count,SECONDS*RATE)
    assert result.starts[run]==(UTC_US,RATE,FRAMES,PRE,255)
    for i in range(count):
        frame=i*60*RATE
        assert result.temps[run,frame]==temperature(i)
        assert result.events[run,i+1][0]==frame+PRE
    assert len(result.temps)==count and result.host_packets[run]==set(range(1,2*count+3))
    return count,host.path.stat().st_size,card.path.stat().st_size,sizes


def capture(raw, trigger, inject=0, word_bytes=3):
    """Model indexed SPI frames. Store signed samples in the existing 24 bit format."""
    if word_bytes not in (2, 3):
        raise ValueError('Expected a 16 or 24 bit wire word')
    if len(raw) != RAW_SIZE:
        raise ValueError('Incomplete ADC sample window')
    if len(raw) != RAW_SIZE:
        raise ValueError('Wrong waveform length')
    frames=[]
    for i in range(FRAMES):
        counter=trigger-PRE+i
        payload=raw[i*24:(i+1)*24]
        # Default CCITT output CRC is left aligned in the last 24 bit word.
        status = ((word_bytes - 2) << 8) | 0xff
        frame=(status.to_bytes(2,'big') + bytes(word_bytes-2))+b''.join(payload[k:k+3][::-1][:word_bytes] for k in range(0,24,3))
        crc=binascii.crc_hqx(frame,0xffff)
        wire=bytearray(frame+crc.to_bytes(2,'big')+bytes(word_bytes-2))
        if i==PRE-7:
            if inject==MISSING:
                continue
            if inject==BAD_ADC:
                wire[8]^=1
        frames.append((counter,wire))
    output=bytearray()
    expected=trigger-PRE
    for counter,wire in frames:
        if counter!=expected:
            return MISSING,expected,None
        if binascii.crc_hqx(wire[:-word_bytes],0xffff)!=int.from_bytes(wire[len(wire)-word_bytes:][:2],'big'):
            return BAD_ADC,counter,None
        for k in range(word_bytes,9*word_bytes,word_bytes):
            output.extend(bytes(3-word_bytes) + wire[k:k+word_bytes][::-1])
        expected+=1
    if expected!=trigger-PRE+FRAMES:
        return MISSING,expected,None
    return 0,None,bytes(output)


def fault_run(root):
    host = Medium(root/'fault-events',2_000_000_000)
    card = Medium(root/'fault-waves',256_000_000_000)
    oracle = {}
    expected_events,expected_wave,expected_gaps = set(),set(),{}
    temp_records = {}
    for run in (11,12):
        writer = Writer(host,card,run,UTC_US+(run-11)*20_000_000)
        for eid in range(1,13):
            frame = eid*RATE
            raw = samples(run,eid)
            key = run,eid
            oracle[key] = frame,raw
            lost = run==11
            injected = MISSING if lost and eid==3 else BAD_ADC if lost and eid==4 else 0
            flags,first,decoded = capture(raw,frame,injected)
            assert flags==injected and (decoded==raw if not flags else first==frame-7)
            assert writer.event(eid,frame,raw,flags)
            # One event per second. Flush a single row at this cadence.
            if lost and eid in (5,6):
                body = writer.pending.pop()
                writer.seq += 1
                message = row(b'E',run,writer.seq,body,frame)
                if eid==5:  # Cut in mid-row; line separator at the next file segment.
                    assert host.put(message[:len(message)//2]+b'\n')
                    host.restart()
                # E6 models silent loss after provider admission.
            else:
                assert writer.flush()
                expected_events.add(key)
            record = waveform(run,eid,frame,raw)
            if flags:
                assert writer.emit(b'G',GAP.pack(eid,first,flags),frame)
                expected_gaps[key] = frame-7,flags
            elif lost and eid==7:
                assert card.put(record[:len(record)//2])
                card.restart()
            elif lost and eid==8:
                bad = bytearray(record)
                bad[-1] ^= 0x01
                assert card.put(bad)
            elif lost and eid==12:
                pass  # Lost last window; a count watermark on both media closes the run.
            else:
                assert card.put(record)
                expected_wave.add(key)
            if eid==10:
                value=temperature(run)
                assert writer.emit(b'T',TEMP.pack(frame,*value),frame)
                temp_records[run,frame]=value
        assert writer.end(12,13*RATE)
        host.restart()
        card.restart()
    host.file.close()
    card.file.close()
    observed = recover(host,card,lambda r,e:oracle[r,e])
    assert observed.wave_ids==expected_wave and set(observed.events)==expected_events
    assert observed.gaps==expected_gaps and observed.temps==temp_records
    assert observed.bad_rows==1 and observed.bad_blocks>=2
    assert observed.ends=={11:(12,13*RATE),12:(12,13*RATE)}
    assert observed.starts[12][0]-observed.starts[11][0]==20_000_000
    assert observed.host_packets[12]==set(range(1,16))
    assert set(range(1,max(observed.host_packets[11])+1))-observed.host_packets[11]=={8,9}
    assert {(11,5),(11,6)}==observed.wave_ids-set(observed.events)
    assert (11,12) in set(observed.events)-observed.wave_ids

    # Power failure before either footer. Ground may report an open tail only.
    host = Medium(root/'unclean-events',2_000_000_000)
    card = Medium(root/'unclean-waves',256_000_000_000)
    writer=Writer(host,card,21)
    assert writer.event(1,RATE,samples(21,1),causes=UPPER_TRIGGER | EXTERNAL) and writer.flush()
    host.file.close()
    card.file.close()
    state=recover(host,card,lambda *_:None)
    assert state.events[21,1][-1] == UPPER_TRIGGER | EXTERNAL
    assert set(state.starts)-set(state.ends)=={21}
    with host.path.open('ab') as provider:
        provider.write(row(b'Z',21,3,END.pack(1,RATE+1),RATE+1))
    single_footer = recover(host,card,lambda *_:None)
    assert 21 in single_footer.host_ends and 21 not in single_footer.card_ends
    assert set(state.events)-state.wave_ids=={(21,1)}


def full_media(root):
    # Existing unrelated files occupy nearly all logical space on both cards.
    host=Medium(root/'full-events',2_000_000_000,2_000_000_000-2100)
    card=Medium(root/'full-waves',256_000_000_000,256_000_000_000-3800)
    w=Writer(host,card,3)
    missing_events=set()
    missing_waves=set()
    for eid in range(1,101):
        frame=eid*RATE
        raw=samples(3,eid)
        if not card.put(waveform(3,eid,frame,raw)):
            missing_waves.add((3,eid))
        assert w.event(eid,frame,raw)
        if not w.flush():
            missing_events.add((3,eid))
            # Deliberate permanent-full policy; transient refusals can be retried.
            w.pending.clear()
    assert w.end(100,101*RATE)
    host.file.close()
    card.file.close()
    s=recover(host,card,lambda r,e:(e*RATE,samples(r,e)))
    expected={(3,e) for e in range(1,s.ends[3][0]+1)}
    assert expected-set(s.events)==missing_events and expected-s.wave_ids==missing_waves
    assert 0<len(missing_events)<len(missing_waves)<100
    for medium in (card,host):
        assert medium.occupied+medium.path.stat().st_size<=medium.capacity
    return len(missing_events),len(missing_waves)


def stalls(root, capacity=32768, raw_only=False):
    # A 32 KiB queue, 10 windows/s, no writer service in the specified intervals.
    # Convert captured DMA blocks concurrently. Each write service retires one whole
    # queued window every 5 ms (an assumption, not a measured card throughput).
    host=Medium(root/f'stall-events-{capacity}',2_000_000_000)
    card=Medium(root/f'stall-waves-{capacity}',256_000_000_000)
    w=Writer(host,card,5)
    q=deque()
    used=peak=0
    dropped=set()
    starts={0:100,2000:3000,6000:11000}
    maxima={start:0 for start in starts}
    for ms in range(13000):
        if ms%100==0:
            eid=ms//100+1
            frame=ms*32+PRE
            raw=samples(5,eid)
            assert w.event(eid,frame,raw)
            record=waveform(5,eid,frame,raw)
            if raw_only:
                record=block(ENTROPY,5,eid,frame,raw)
            if used+len(record)>capacity:
                dropped.add((5,eid))
                assert w.emit(b'G',GAP.pack(eid,frame,QUEUE),frame)
            else:
                q.append(record)
                used+=len(record)
                peak=max(peak,used)
        start=next((t for t,end in starts.items() if t<=ms<end),None)
        if start is not None:
            maxima[start]=max(maxima[start],used)
        elif ms%5==0 and q:
            record=q.popleft()
            assert card.put(record)
            used-=len(record)
    assert not q and used==0 and w.end(130,13000*32)
    host.file.close()
    card.file.close()
    s=recover(host,card,lambda r,e:((e-1)*3200+PRE,samples(r,e)))
    assert len(s.events)==130 and set(s.events)-s.wave_ids==dropped==set(s.gaps)
    assert all(v[1]==QUEUE for v in s.gaps.values())
    return peak,len(dropped),list(maxima.values())


def recovery_regressions():
    class RetryMedium:
        def __init__(self):
            self.records = []
            self.refuse = False

        def put(self, data, footer=False):
            if self.refuse:
                return False
            self.records.append(data)
            return True

    def read(data):
        state = History({}, {}, {}, {}, {}, set(), {})
        read_host(BytesIO(data),state)
        return state

    medium = RetryMedium()
    writer = Writer(medium, RetryMedium(), 1)
    medium.refuse = True
    for eid in range(1,4):
        assert writer.event(eid,32*eid,samples(1,eid)) == (eid < 3)
    assert len(writer.pending) == 3
    medium.refuse = False
    assert writer.flush() and len(read(b''.join(medium.records)).events) == 3

    offline, online = RetryMedium(), RetryMedium()
    offline.refuse = True
    split = Writer(offline, online, 2)
    assert not split.host_started and split.card_started
    assert not split.end(0,0) and len(online.records) == 2

    one = EVENT.pack(1,32,-3,1,0)
    two = EVENT.pack(2,64,5,2,0)
    first = row(b'E',1,1,one,frame=RATE)
    second = row(b'E',1,2,two,frame=2*RATE)
    note = b'1800000000010,10,V6status,1 ring=9 fifo=2\n'
    combined = read(first + note + second)
    assert not combined.bad_rows and len(combined.events) == 2
    assert combined.provider_notes == [(1800000000010, 10, b'V6status', b'1 ring=9 fifo=2')]
    assert combined.host_packets == {1:{1,2}}
    assert (1,2) in read(note.rstrip() + second).events
    assert read(b'bad,10,V6fault,bad\n' + first).bad_rows == 1
    for cut in range(len(first)+1):
        assert (1,2) in read(first[:cut]+second).events
    assert len(read(first.rstrip() + second).events) == 2
    third = row(b'E',1,3,EVENT.pack(3,96,1,1,0))
    assert set(read(first[:25] + second.rstrip() + third).events) == {(1,2),(1,3)}
    for batch in (two+one, two+two, two+EVENT.pack(3,96,1,0,0)):
        rejected = read(first + row(b'E',1,2,batch))
        assert set(rejected.events) == {(1,1)} and rejected.bad_rows == 1

    raw = samples(9,17)
    truncated = bytearray(raw)
    truncated[::3] = bytes(len(raw)//3)
    for width,expected in ((2,truncated),(3,raw)):
        assert capture(raw,100,word_bytes=width) == (0,None,expected)
        for fault in (BAD_ADC,MISSING):
            assert capture(raw,100,fault,width) == (fault,93,None)


def main():
    if not __debug__:
        raise SystemExit('Run without -O so the replay assertions are enabled.')
    assert binascii.crc_hqx(b'123456789',0xffff)==0x29b1
    with tempfile.TemporaryDirectory(prefix='.replay-',dir=Path(__file__).resolve().parent) as temp:
        root=Path(temp)
        recovery_regressions()
        fault_run(root)
        missing=full_media(root)
        peak,lost,levels=stalls(root)
        assert lost == 10
        raw_peak, raw_lost, _ = stalls(root, 51*(HEADER.size+RAW_SIZE), raw_only=True)
        assert raw_lost == 0 and raw_peak == 51*(HEADER.size+RAW_SIZE)
        count,host,card,sizes=month(root)
    mean=sum(k*v for k,v in sizes.items())/count
    # A conservative 160 charged bytes for each provider row (including metadata).
    event_row=math.ceil((META.size+3*EVENT.size+4)*4/3)+32
    assert event_row<=160
    rows=math.ceil(10*SECONDS/3)+count+2
    worst=HEADER.size+RAW_SIZE
    print(f'30 days at one event/min: {count} events and {count} temperatures verified; '
          f'{host:,} host and {card:,} waveform bytes.')
    print(f'Window bytes on disk: mean {mean:.2f}, max {max(sizes)}, raw fallback {sizes[worst]}/{count}.')
    print(f'10 events/s projection: host {rows*160:,} bytes; waves {round(mean*10*SECONDS):,} estimated, '
          f'{worst*10*SECONDS+2*HEADER.size+START.size:,} bounded.')
    print(f'Stalls 0.1 / 1 / 5 s: queue peaks {levels} bytes; {lost} omitted, all identified, global peak {peak}.')
    print(f'Nearly full: {missing[0]} missing host events, {missing[1]} missing waveforms, both footers recovered.')
    print(f'Raw queue with 51 slots reached {raw_peak} bytes with zero lost windows.')
    print('Partial provider row, silent row loss, torn waveform, corrupt waveform, gaps, ADC error status, '
          'two run epochs, lost final window and unclosed tail all detected.')


if __name__=='__main__':
    main()
