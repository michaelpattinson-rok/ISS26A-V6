"""Build the capture and storage code natively, inject faults, then use the independent V6 decoder."""
from pathlib import Path
import subprocess
import sys
import tempfile
import random
import ctypes
import io

sys.dont_write_bytecode = True
CAPTURE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CAPTURE.parent))
import replay


def expected(frame, channel, bits):
    v = (channel-4)*10009 + (frame*17+channel*13)%103 - 51
    if frame == 8000 and channel in (0, 3):
        v += 500000
    return v & ~255 if bits == 16 else v


def check(tmp, binary, bits, stall, scenario):
    host, card = tmp / "host.csv", tmp / "wave.bin"
    subprocess.run([binary, str(bits), str(stall), str(scenario), host, card], check=True)
    state = replay.History({}, {}, {}, {}, {}, set(), {})
    with host.open("rb") as f:
        replay.read_host(f, state)
    assert state.bad_rows == 0
    run, = state.starts
    count, stop = state.host_ends[run]
    assert state.starts[run] == (1700000000123456, 32000, 64, 32, 255)
    assert set(event for _,event in state.events) == set(range(1,count+1))
    assert set(state.temps.values()) == {(2150, -125, 3075)}
    assert len(state.temps) >= stall+2
    two = [v for v in state.events.values() if v[0] == 8000]
    assert len(two) == 2 and {v[2] for v in two} == {1,8} and all(v[3]&0x30 == 0x30 for v in two)
    waves = {}
    for kind,r,eid,frame,body in replay.scan_card(card):
        assert r == run
        if kind in (1,2):
            assert eid not in waves
            raw = replay.decode_wave(kind, body)
            assert state.events[r,eid][0] == frame
            correct = b"".join(expected(i,c,bits).to_bytes(3,"little",signed=True)
                               for i in range(frame-32,frame+32) for c in range(8))
            assert raw == correct
            waves[eid] = kind
        if kind == 4:
            assert (eid,frame) == (count,stop)
    missing = set(range(1,count+1)) - waves.keys()
    assert missing == {eid for _,eid in state.gaps if eid}
    for (_,eid),(first,why) in state.gaps.items():
        if why in (3,4,5):
            assert first == state.events[run,eid][0]-32
    if scenario in (0,1):
        assert any(k==1 for k in waves.values())
        assert any(k==4 for k,*_ in replay.scan_card(card))
        assert bool(any(v[1]==3 for v in state.gaps.values())) == (stall>5)
        if scenario == 1:
            assert state.gaps[run,0] == (stop,2)
        else:
            assert missing == {count}
        # Corrupt the first complete waveform payload then recover the next complete record.
        data=bytearray(card.read_bytes())
        offset=replay.HEADER.size+replay.START.size+replay.HEADER.size
        data[offset+7] ^= 0x40
        card.write_bytes(data)
        surviving={eid for k,_,eid,_,_ in replay.scan_card(card) if k in (1,2)}
        assert surviving == waves.keys()-{min(waves)}
    else:
        assert not waves and all(eid in missing for _,eid in state.events)
        if scenario==3: assert any(why==5 for _,why in state.gaps.values())


def codecs(tmp):
    so=tmp/"records.so"
    subprocess.run(["cc","-std=c11","-shared","-fPIC",CAPTURE/"records.c","-o",so],check=True)
    lib=ctypes.CDLL(str(so))
    lib.v6_compress.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint)]
    lib.v6_compress.restype=ctypes.c_void_p
    rng=random.Random(914)
    outcomes=set()
    for raw in [bytes(1536),bytes([255])*1536,bytes(range(256))*6]+[rng.randbytes(1536) for _ in range(16)]:
        original=replay.block(2,1,9,200,raw)
        n=ctypes.c_uint(len(original))
        p=lib.v6_compress(original,ctypes.byref(n))
        got=ctypes.string_at(p,n.value)
        _,kind,run,eid,frame,size,crc=replay.HEADER.unpack_from(got)
        assert (run,eid,frame,size)==(1,9,200,len(got)-27)
        assert got==replay.block(kind,run,eid,frame,got[27:]) and replay.decode_wave(kind,got[27:])==raw
        outcomes.add(kind)
    assert outcomes=={1,2}


def main():
    with tempfile.TemporaryDirectory(dir=CAPTURE) as name:
        tmp=Path(name)
        codecs(tmp)
        flags=["-O2","-Wall","-Wextra","-Werror","-fsanitize=undefined","-I",str(CAPTURE)]
        objects=[]
        for module in ("window_queue","frame","records"):
            obj=tmp/(module+".o")
            subprocess.run(["cc","-std=c11",*flags,"-c",CAPTURE/(module+".c"),"-o",obj],check=True)
            objects.append(obj)
        burst = tmp/"burst"
        subprocess.run(["c++","-std=c++17",*flags,CAPTURE/"tests/check_burst.cpp",
                        CAPTURE/"acquisition.cpp",CAPTURE/"context.cpp",*objects,"-o",burst],check=True)
        parts = tmp/"counts.idx"
        subprocess.run([burst,parts],check=True)
        from recovery.reader import context as decode_context
        data = parts.read_bytes()
        chunks = []
        while data:
            size = 39 + data[6]
            rec = decode_context(data[:size])
            assert rec[2] == str(len(chunks))
            chunks.append(rec[-1][14:])
            data = data[size:]
        payload = io.BytesIO(b"".join(chunks))
        for channel in range(8):
            n = shift = 0
            while True:
                digit, = payload.read(1)
                n |= (digit & 127) << shift
                if digit < 128: break
                shift += 7
            assert n == (1 << (7*channel)) + channel
        startup=tmp/"startup"
        subprocess.run(["c++","-std=c++17",*flags,"-I",str(CAPTURE/"tests"),CAPTURE/"acquisition.cpp",
                        CAPTURE/"tests/check_startup.cpp",CAPTURE/"context.cpp",*objects,"-o",startup],check=True)
        export=tmp/"provider.csv"
        subprocess.run([startup,export],check=True)
        science=subprocess.check_output([sys.executable,"-B",CAPTURE/"provider_export.py",export])
        diagnostics=subprocess.check_output([sys.executable,"-B",CAPTURE/"provider_export.py",export,"--diagnostics"])
        assert len(science)+len(diagnostics)==export.stat().st_size
        assert b"mark=GP29" in diagnostics and b",V6fault," in diagnostics
        state=replay.History({}, {}, {}, {}, {}, set(), {})
        replay.read_host(io.BytesIO(science),state)
        assert state.bad_rows==0 and len(state.starts)==len(state.host_ends)==7 and len(state.temps)>=8
        assert b"sd=pending" in diagnostics and b"card identity conflict" in diagnostics
        assert all(2498<=t[0]<=2501 and t[1:]==(-32768,-32768) for t in state.temps.values())
        assert any(frame==42 and flags==0x80 for frame,_,_,flags in state.events.values())
        from recovery.reader import context, unbase, CONFIG, CLOCK
        contexts = [context(unbase(line.strip().split(b',')[3])) for line in export.read_bytes().splitlines()
                    if b',V6ctx,' in line]
        boots = {record[1].split('.')[0] for record in contexts}
        assert len(boots)==1 and len({r[1] for r in contexts})==7
        periodic = [r for r in contexts if r[1]==contexts[-1][1]]
        assert any(r[2]=='0' and r[3]%3==2 for r in periodic)
        periodic = [r for r in periodic if r[2] in ('A','C')]
        assert [r[2] for r in periodic]==['C','A','C','A']
        assert CONFIG.unpack(periodic[0][-1][4:])[2]==4000
        early=CLOCK.unpack(periodic[1][-1][4:])
        late=CLOCK.unpack(periodic[-1][-1][4:])
        assert late[1]==late[0]+1 and late[1]>239800 and abs(late[2]-early[2]-60000000)<=1000,(early,late)
        assert CLOCK.unpack(next(r[-1] for r in contexts if r[2]=='A')[4:])[3]==0
        # A second process cold boots against identical provider time and card conditions.
        second_export=tmp/"second-boot.csv"
        subprocess.run([startup,second_export,"second-nonce"],check=True)
        second_boots={context(unbase(row.split(b',')[3]))[1].split('.')[0]
                      for row in second_export.read_bytes().splitlines() if b',V6ctx,' in row}
        assert len(second_boots)==1 and not boots & second_boots
        dma=tmp/"dma"
        subprocess.run(["c++","-std=c++17",*flags,"-I",str(CAPTURE/"tests"),CAPTURE/"tests/check_dma.cpp",
                        "-o",dma],check=True)
        subprocess.run([dma],check=True)
        card=tmp/"card"
        subprocess.run(["c++","-std=c++17",*flags,"-I",str(CAPTURE/"tests"),CAPTURE/"tests/check_card.cpp",
                        CAPTURE/"context.cpp",CAPTURE/"acquisition.cpp",CAPTURE/"storage.cpp",*objects,"-o",card],check=True)
        subprocess.run([card,tmp],check=True)
        result=tmp/'retrieved'
        subprocess.run([sys.executable,"-B",CAPTURE.parent/"recover.py","index","--card",tmp/'C00000.BIN',
                        "--card",tmp/'CONTEXT.IDX',"--host",tmp/'native.csv',"--out",result],check=True)
        import json
        rec=json.loads((result/'summary.json').read_text())
        run,=rec['runs']
        assert rec['issues']==0 and not run['problems'] and run['accepted_frames']==150
        assert run['crossings']==2 and run['control_only']==2 and run['stations']=={'observed single':2}
        assert run['windows_without_companion']==0 and run['clock_anchors']==1
        assert run['timed_ids']==run['marked_ids']==run['host_ids_without_retrieved_waveform']==1
        queue=tmp/"queue"
        subprocess.run(["cc","-std=c11",*flags,CAPTURE/"tests/check_queue.c",objects[0],"-o",queue],check=True)
        subprocess.run([queue],check=True)
        binary=tmp/"pipeline"
        subprocess.run(["c++","-std=c++17",*flags,CAPTURE/"acquisition.cpp",CAPTURE/"storage.cpp",
                        CAPTURE/"tests/check_pipeline.cpp",*objects,"-o",binary],check=True)
        conditions=tmp/"conditions.csv"
        subprocess.run([binary,conditions],check=True)
        result=replay.History({}, {}, {}, {}, {}, set(), {})
        with conditions.open("rb") as f:
            replay.read_host(f,result)
        quiet=[(f,k) for (run,_),(f,_,_,k) in result.events.items() if run==32]
        assert not result.bad_rows and quiet[0]==(64,0x40) and len(quiet)>=4
        assert all(120000<=b[0]-a[0]<360000 and b[1]==0x40 for a,b in zip(quiet,quiet[1:]))
        n,cut=result.host_ends[33]
        assert cut == 2000 and n == 8000
        detailed = sorted(eid for run,eid in result.events if run==33)
        assert detailed == list(range(1, len(detailed)+1)) and 100 < len(detailed) < n
        assert result.gaps[33,0]==(cut,1)
        for bits in (16,24):
            for stall,scenario in [(5,0),(7,1),(5,2),(5,3)]:
                check(tmp,binary,bits,stall,scenario)
    print("All signed samples, loss IDs, provider rows and resynchronized card records matched.")


if __name__=="__main__": main()
