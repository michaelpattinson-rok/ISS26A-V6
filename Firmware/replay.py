"""Local two-card acquisition replay. Run with python3 Firmware/replay.py.

The two regular files model retrieved provider rows and a waveform card segment.
All times use the sample counter; execution advances virtual time without sleeping.
"""
import base64
import binascii
from collections import Counter, deque
from dataclasses import dataclass
import math
from pathlib import Path
import random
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
        assert self.emit(b'S',self.start) and card.put(block(3,run,0,0,self.start))

    def emit(self,tag,body,frame=0,footer=False):
        self.seq += 1
        return self.host.put(row(tag,self.run,self.seq,body,frame,self.utc),footer)

    def event(self,eid,frame,raw,flags=0):
        ch = eid%CHANNELS
        offset = (PRE*CHANNELS+ch)*3
        peak = int.from_bytes(raw[offset:offset+3],'little',signed=True)
        self.pending.append(EVENT.pack(eid,frame,peak,1<<ch,flags))
        return len(self.pending)<3 or self.flush()

    def flush(self):
        if not self.pending:
            return True
        frame = EVENT.unpack(self.pending[-1])[1]
        body = b''.join(self.pending)
        self.pending.clear()
        return self.emit(b'E',body,frame)

    def end(self,count,stop):
        accepted = self.flush()
        assert self.emit(b'Z',END.pack(count,stop),stop,True)
        assert self.card.put(block(4,self.run,count,stop),True)
        return accepted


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
            assert (eid,frame)==state.ends.setdefault(run,(eid,frame))
        else:
            assert (run,eid) not in state.wave_ids
            recovered = decode_wave(kind,body)
            expected_frame,original = oracle(run,eid)
            assert frame==expected_frame and recovered==original
            if (run,eid) in state.events:
                host_frame,peak,mask,flags = state.events[run,eid]
                assert frame==host_frame and mask.bit_count()==1 and not flags
                offset = (PRE*CHANNELS+mask.bit_length()-1)*3
                assert peak==int.from_bytes(recovered[offset:offset+3],'little',signed=True)
            state.wave_ids.add((run,eid))
    return state



def read_host(source,state):
    for line in source:
        line = line.rstrip(b'\r\n')
        try:
            _,_,tag,coded = line.split(b',',3)
            packet = base64.b64decode(coded+b'='*(-len(coded)%4),altchars=b'-_',validate=True)
            assert len(packet)>=META.size+4
            data,crc = packet[:-4],U32.unpack(packet[-4:])[0]
            assert zlib.crc32(tag+data)==crc
            run,seq = META.unpack_from(data)
            body = data[META.size:]
            if tag==b'E':
                rows=list(EVENT.iter_unpack(body))
                assert 1<=len(rows)<=3
                for eid,frame,peak,mask,flags in rows:
                    assert (run,eid) not in state.events
                    state.events[run,eid] = frame,peak,mask,flags
            elif tag==b'T':
                frame,*temps = TEMP.unpack(body)
                state.temps[run,frame] = tuple(temps)
            elif tag==b'G':
                eid,first,why = GAP.unpack(body)
                state.gaps[run,eid] = first,why
            elif tag==b'Z':
                state.ends[run] = END.unpack(body)
            elif tag==b'S':
                state.starts[run] = START.unpack(body)
            else:
                raise ValueError('Unknown packet')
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


def capture(raw, trigger, inject=0):
    """Model DRDY indices separately from the ten 24 bit words seen on MISO."""
    frames=[]
    for i in range(FRAMES):
        counter=trigger-PRE+i
        payload=raw[i*24:(i+1)*24]
        # Default CCITT output CRC is left aligned in the last 24 bit word.
        frame=b'\x00\xff\x00'+b''.join(payload[k:k+3][::-1] for k in range(0,24,3))
        crc=binascii.crc_hqx(frame,0xffff)
        wire=bytearray(frame+crc.to_bytes(2,'big')+b'\x00')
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
        if binascii.crc_hqx(wire[:-3],0xffff)!=int.from_bytes(wire[-3:-1],'big'):
            return BAD_ADC,counter,None
        for k in range(3,27,3):
            output.extend(wire[k:k+3][::-1])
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
    assert writer.event(1,RATE,samples(21,1)) and writer.flush()
    host.file.close()
    card.file.close()
    state=recover(host,card,lambda *_:None)
    assert set(state.starts)-set(state.ends)=={21}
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


def stalls(root):
    # A 32 KiB queue, 10 windows/s, no writer service in the specified intervals.
    # Convert captured DMA blocks concurrently. Each write service retires one whole
    # queued window every 5 ms (an assumption, not a measured card throughput).
    host=Medium(root/'stall-events',2_000_000_000)
    card=Medium(root/'stall-waves',256_000_000_000)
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
            if used+len(record)>32768:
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
    assert not q and used==0 and dropped and w.end(130,13000*32)
    host.file.close()
    card.file.close()
    s=recover(host,card,lambda r,e:((e-1)*3200+PRE,samples(r,e)))
    assert len(s.events)==130 and set(s.events)-s.wave_ids==dropped==set(s.gaps)
    assert all(v[1]==QUEUE for v in s.gaps.values())
    return peak,len(dropped),list(maxima.values())


def main():
    if not __debug__:
        raise SystemExit('Run without -O so the replay assertions are enabled.')
    assert binascii.crc_hqx(b'123456789',0xffff)==0x29b1
    with tempfile.TemporaryDirectory(prefix='.replay-',dir=Path(__file__).resolve().parent) as temp:
        root=Path(temp)
        fault_run(root)
        missing=full_media(root)
        peak,lost,levels=stalls(root)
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
    print('Partial provider row, silent row loss, torn waveform, corrupt waveform, gaps, ADC error status, '
          'two run epochs, lost final window and unclosed tail all detected.')


if __name__=='__main__':
    main()
