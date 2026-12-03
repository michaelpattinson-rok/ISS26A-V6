"""Blind retrieval from actual file formats. Only the assertions and generating fixture know the samples."""
import base64
import contextlib
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import random
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zlib

FW = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FW))
import replay as r
from recovery.reader import CTX, CONFIG, CLOCK, WINDOW
from replay import U32


def record(kind, body, cfg, boot=bytes(range(16)), epoch=1, alias=19):
    prefix = CTX.pack(b'V6IX',1,ord(kind),len(body),boot,epoch,alias,cfg) + body
    return prefix + U32.pack(zlib.crc32(prefix))


def host_context(rec):
    return b'1800000000000,0,V6ctx,' + base64.urlsafe_b64encode(rec).rstrip(b'=') + b'\n'


def fixture(root):
    card = root/'card'
    card.mkdir()
    alias = 19
    cfg = CONFIG.pack(24,1,4000,8000000,9,*([57000]*8))
    cf = zlib.crc32(cfg)
    config = record('C', cfg, cf)
    a = record('A',CLOCK.pack(0,1,1000,1800000000000000,1000,0),cf)
    b = record('A',CLOCK.pack(175,176,44750,1799999990000000,1000,6),cf)
    start = r.START.pack(1800000000000000,4000,64,32,255)
    # Signed reference includes a negative marker sample and extremes. IDs 2,3 cross different stations.
    pattern = [(1,40,1,0,128),(2,76,1,9,48),(3,76,8,9,48),(4,110,1,1,16),(5,112,2,2,32),
               (6,144,1,0,64)]
    waves, meta, rows = [],[config,a,b], [host_context(config),host_context(a),host_context(b),r.row(b'S',alias,1,start)]
    for eid,frame,ch,mask,cause in pattern:
        raw = bytearray(r.samples(alias,eid))
        signed = [-(1<<23),-81,77,-76543,56,0,2,(1<<23)-1]
        raw[32*24:33*24] = b''.join(v.to_bytes(3,'little',signed=True) for v in signed)
        wave = r.waveform(alias,eid,frame,raw)
        raw_crc = U32.unpack_from(r.block(2,alias,eid,frame,raw),23)[0]
        waves.append(wave)
        meta.append(record('W',WINDOW.pack(eid,frame,ch,mask,cause,raw_crc),cf))
        rows.append(r.row(b'E',alias,eid+1,r.EVENT.pack(eid,frame,signed[ch.bit_length()-1],ch,cause)))
    rows += [r.row(b'T',alias,8,r.TEMP.pack(40,-125,2125,-32768)),r.row(b'Z',alias,9,r.END.pack(6,176))]
    (root/'host.csv').write_bytes(b''.join(rows))
    (card/'000000.BIN').write_bytes(r.block(3,alias,0,0,start)+b''.join(waves[:3]))
    (card/'000001.BIN').write_bytes(b''.join(waves[3:])+r.block(4,alias,6,176))
    (card/'CONTEXT.IDX').write_bytes(b''.join(meta))
    return rows, waves, meta, start


def invoke(root, name, *options, radius=0):
    out = root/name
    args = [sys.executable,'-B',str(FW/'recover.py'),'index','--out',str(out),*map(str,options)]
    if radius:
        args += ['--pair-frames',str(radius),'--calibration','fixture signed delay']
    result = subprocess.run(args,check=True,capture_output=True,text=True)
    d = json.loads((out/'summary.json').read_text())
    return d, sqlite3.connect((out/'evidence.sqlite').as_uri()+'?mode=ro',uri=True)


def check(root):
    rows, waves, meta, start = fixture(root)
    host,card = root/'host.csv', root/'card'
    originals = {p:sha256(p.read_bytes()).digest() for p in [host,*card.iterdir()]}
    scope = bytes(range(16)).hex()+'.1'
    for i, opts in enumerate([('--host',host,'--card',card),('--host',host),('--card',card)]):
        d, db = invoke(root,'result'+str(i),*opts,radius=2)
        with contextlib.closing(db):
            report, = d['runs']
            assert report['scope']==scope and not d['issues'] and not report['problems'], report
            assert report['accepted_frames']==176 and report['accepted_seconds']==.044
            assert report['crossings']==4 and report['control_only']==2 and report['time_discontinuities']==1
            assert report['stations']=={'observed single':2,'pair':1}, report
            assert list(db.execute('SELECT station,upper_id,lower_id FROM stations ORDER BY frame,station'))==[
                (1,2,None),(2,None,3),(1,4,5)]
            assert db.execute('SELECT sample FROM events WHERE id=3').fetchone()[0]==-76543
            assert report['host_ids_without_retrieved_waveform']==(6 if i==1 else 0)
            assert report['waveform_ids']==(0 if i==1 else 6)
        if i==0:
            data = subprocess.check_output([sys.executable,'-B',FW/'recover.py','extract',root/'result0/evidence.sqlite',
                                            '--run',scope,'--event','3'],text=True)
            samples = list(csv.DictReader(io.StringIO(data)))
            assert len(samples)==64 and int(samples[32]['CH3'])==-76543 and int(samples[32]['CH7'])==(1<<23)-1
    old=root/'old'
    old.mkdir()
    (old/'legacy.BIN').write_bytes(b''.join(waves))
    d, db = invoke(root,'legacy','--card',old)
    db.close()
    basic, = d['runs']
    assert basic['unknown_cause']==6 and basic['crossings']==0 and basic['final_interval']=='unknown'
    assert basic['accepted_seconds'] is None and basic['observed_minimum_exclusive_frame']==176
    # Valid conflicting science records, distinct packet numbers, duplicate inputs, lost newline, clock rollback.
    extras = [r.row(b'S',19,10,r.START.pack(1800000000000000,32000,64,32,255)),
              r.row(b'T',19,11,r.TEMP.pack(40,-124,2125,-32768)),r.row(b'Z',19,12,r.END.pack(8,190)),
              r.row(b'G',19,13,r.GAP.pack(4,78,3)),r.row(b'G',19,14,r.GAP.pack(4,79,4)),
              r.row(b'E',19,15,r.EVENT.pack(3,76,-76542,8,48)),rows[4],
              r.row(b'T',19,8,r.TEMP.pack(41,2,3,4))]
    final = None
    for n in range(2):
        shuffled = rows+extras
        random.Random(n+8).shuffle(shuffled)
        h = root/f'conflict{n}.csv'
        h.write_bytes(b''.join(shuffled))
        d, db = invoke(root,f'shuffled{n}','--host',h,'--card',card)
        with contextlib.closing(db):
            found = list(db.execute('SELECT kind,k,variants,disputed_packet FROM conflicts ORDER BY kind,k'))
            assert {v[0] for v in found} >= {'S','T','Z','E','G'} and d['conflicting_packet_sequences']==1
            assert d['runs'][0]['accepted_seconds'] is None and d['runs'][0]['sample_rate_hz'] is None
            assert db.execute('SELECT sample FROM events WHERE id=3').fetchone()==(None,)
            observed = (found,d['runs'],list(db.execute('SELECT * FROM events ORDER BY scope,id')))
            assert final is None or observed==final
            final = observed
    # Truncated footer on each medium; damaged companion between two good records; dropped host event, surviving waveform.
    damaged = root/'damaged'
    damaged.mkdir()
    (damaged/'w.BIN').write_bytes(r.block(3,19,0,0,start)+b''.join(waves)+r.block(4,19,6,176)[:-2])
    (damaged/'meta.IDX').write_bytes(b''.join(meta[:4])+meta[4][:-9]+b''.join(meta[5:]))
    broken = root/'damaged.csv'
    broken.write_bytes(rows[3].rstrip()+rows[4]+b''.join(rows[6:-1])+rows[-1][:-4])
    d,db=invoke(root,'damage','--host',broken,'--card',damaged)
    with contextlib.closing(db):
        rr,=d['runs']
        assert d['issues']>=3 and rr['final_interval']=='unknown' and rr['waveform_ids']==6
        assert rr['unknown_cause']==1 and rr['accepted_frames'] is None and rr['clock_anchors']==2
        assert db.execute("SELECT count(*) FROM facts WHERE kind='S'").fetchone()[0]==2
    # A CRC-valid sidecar pointing to the wrong bytes and an independently valid changed host signed sample.
    wrong = root/'unrelated.IDX'
    wrong.write_bytes(meta[0]+record('W',WINDOW.pack(3,76,8,9,48,5678),zlib.crc32(meta[0][35:-4])))
    d,db=invoke(root,'disagree','--host',host,'--card',old,'--card',wrong)
    with contextlib.closing(db):
        assert 'CRC disagree' in db.execute('SELECT status FROM events WHERE id=3').fetchone()[0]
    # Two boots happen at the same UTC with the same short alias. Unbound legacy rows cannot identify a boot.
    reset = root/'reset.csv'
    cfg = meta[0][CTX.size:-4]
    second = record('C',cfg,zlib.crc32(cfg),b'x'*16)
    third = record('C',cfg,zlib.crc32(cfg),b'x'*16,epoch=2,alias=20)
    reset.write_bytes(b''.join(rows)+host_context(second)+host_context(third))
    d,db=invoke(root,'reset','--host',reset)
    with contextlib.closing(db):
        assert len(d['runs'])==4 and {x['scope'] for x in d['runs']} >= {scope,'ambiguous.00000013'}
        assert all(x['accepted_seconds'] is None for x in d['runs'])
        assert next(v for v in d['runs'] if not v['identity_qualified'])['crossings'] is None
    # The same six IDs appear in the qualified companion and in the unassigned host/card evidence.
    combined, db = invoke(root, 'overlapping-alias', '--host', reset, '--card', card)
    with contextlib.closing(db):
        runs = {run['scope']: run for run in combined['runs']}
        unassigned = runs['ambiguous.00000013']
        expected = {'crossings': 4, 'control_only': 2, 'marked_ids': 1, 'timed_ids': 1}
        totals = {key: sum(run[key] for run in runs.values() if run[key] is not None) for key in expected}
        assert totals == expected, totals
        assert {key: runs[scope][key] for key in expected} == expected
        assert not unassigned['identity_qualified'] and all(unassigned[key] is None for key in expected)
        assert unassigned['host_event_ids'] == unassigned['waveform_ids'] == 6
        assert len(combined['files']) == 4
        flags = db.execute("SELECT flags FROM events WHERE scope=? AND status='control' ORDER BY id",
                           (unassigned['scope'],)).fetchall()
        assert flags == [(128,), (64,)]
    # A read-order independent event identity does not by itself establish a physical coincidence.
    sparse=root/'sparse.csv'
    def er(eid,t,mask):
        flags=16 if mask & 0x55 else 32
        return r.row(b'E',19,eid+1,r.EVENT.pack(eid,t,-4,mask,flags))
    sparse.write_bytes(rows[3]+er(1,60,1)+er(2,61,2)+er(3,120,1)+er(4,120,2))
    for name,radius in [('uncalibrated',0),('open',10)]:
        d,db=invoke(root,name,'--host',sparse,radius=radius)
        with contextlib.closing(db):
            groups=dict(db.execute('SELECT kind,count(*) FROM stations GROUP BY kind'))
            if radius:
                assert groups=={'pair':1,'incomplete interval':2},groups
                assert db.execute("SELECT upper_id,lower_id FROM stations WHERE kind='pair'").fetchone()==(1,2)
            else:
                assert groups=={'observed single':2,'uncalibrated candidate':2},groups
    # Explicitly calibrated exact-frame interval can confirm a coincident pair after a later verified frame.
    later=er(5,180,4)
    sparse.write_bytes(sparse.read_bytes()+later)
    out=root/'zero-cal'
    subprocess.run([sys.executable,'-B',FW/'recover.py','index','--host',sparse,'--out',out,
                    '--calibration','same-frame instrument calibration'],check=True,stdout=subprocess.DEVNULL)
    with contextlib.closing(sqlite3.connect(out/'evidence.sqlite')) as db:
        assert db.execute("SELECT upper_id,lower_id FROM stations WHERE kind='pair'").fetchall()==[(3,4)]
    for table,key,expected in [('temperatures','up_centi_c','-32768'),('events','sample','-76543'),
                               ('gaps','quality','conflict'),('boundaries','quality','conflict')]:
        path=root/('shuffled1' if table in ('gaps','boundaries') else 'result0')/'evidence.sqlite'
        command=[sys.executable,'-B',FW/'recover.py','show',path,table,'--run',scope]
        if table=='events':
            command += ['--event','3']
        decoded=list(csv.DictReader(io.StringIO(subprocess.check_output(command,text=True))))
        assert expected in {v[key] for v in decoded},(table,decoded)
    # Input media stay read only, including aliases. A failed build can retry the exact output name.
    alias=root/'card-link'
    alias.symlink_to(card,target_is_directory=True)
    cli=[sys.executable,'-B',FW/'recover.py','index','--host',host,'--card',alias]
    for unsafe in (card/'results',alias/'another'):
        p=subprocess.run([*cli,'--out',unsafe],capture_output=True,text=True)
        assert p.returncode==2 and 'outside input directory' in p.stderr and not unsafe.exists()
    (root/'keep').mkdir()
    (root/'keep'/'unique').write_text('preserve')
    assert subprocess.run([*cli,'--out',root/'keep'],capture_output=True).returncode==2
    assert (root/'keep'/'unique').read_text()=='preserve'
    import recover
    from unittest.mock import patch
    from types import SimpleNamespace
    retry=root/'retry'
    args=SimpleNamespace(out=retry,host=[host],card=[],pair_frames=0,calibration='',pair_rate=None)
    with patch.object(recover.reconcile,'reduce',side_effect=RuntimeError('injected index failure')):
        try:
            recover.index(args)
        except RuntimeError as exc:
            assert 'injected' in str(exc)
        else:
            raise AssertionError('faulted index unexpectedly succeeded')
    assert not retry.exists() and not list(root.glob('.v6-recover-*'))
    real_replace = recover.os.replace
    def fail_summary(src,dst):
        if dst.name=='summary.json':
            raise OSError('injected publication failure')
        real_replace(src,dst)
    with patch.object(recover.os,'replace',side_effect=fail_summary):
        try:
            recover.index(args)
        except OSError as exc:
            assert 'injected publication' in str(exc)
        else:
            raise AssertionError('partial publication unexpectedly succeeded')
    assert not retry.exists() and not list(root.glob('.v6-recover-*'))
    subprocess.run([*cli,'--out',retry],check=True,stdout=subprocess.DEVNULL)
    detail=subprocess.check_output([sys.executable,'-B',FW/'recover.py','show',root/'shuffled0/evidence.sqlite',
                                    'event-evidence','--run',scope,'--event','3'],text=True)
    assert {r['signed_sample'] for r in csv.DictReader(io.StringIO(detail)) if r['source_kind']=='E'}=={'-76542','-76543'}
    # Pileup is unresolved. A localized missing event cannot invalidate an earlier complete interval.
    sparse.write_bytes(rows[3]+er(1,50,1)+er(2,51,2)+er(3,100,1)+er(4,102,1)+er(5,103,2)
                       +er(7,135,4)+r.row(b'Z',19,20,r.END.pack(7,185)))
    d,db=invoke(root,'pileup','--host',sparse,radius=5)
    with contextlib.closing(db):
        assert db.execute("SELECT upper_id,lower_id FROM stations WHERE kind='pair'").fetchall()==[(1,2)]
        assert db.execute("SELECT lo,hi FROM uncertain").fetchall()==[(103,136)]
        assert db.execute("SELECT COUNT(*) FROM stations WHERE kind IN ('incomplete interval','ambiguous coincidence')").fetchone()[0]==4
    joined=root/'joined.csv'
    joined.write_bytes(b''.join(r.row(b'T',19,i+1,r.TEMP.pack(i,1,2,3)).rstrip() for i in range(1800)))
    _,db=invoke(root,'joined','--host',joined)
    with contextlib.closing(db):
        assert db.execute('SELECT count(*) FROM temperatures').fetchone()==(1800,)
        assert db.execute('SELECT count(*) FROM issues').fetchone()==(0,)
    duplicate=root/'copy.BIN'
    duplicate.write_bytes((card/'000000.BIN').read_bytes())
    d,db=invoke(root,'duplicate','--host',host,'--card',card,'--card',duplicate,radius=2)
    with contextlib.closing(db):
        assert d['conflicting_fact_keys']==0 and d['runs'][0]['waveform_ids']==6
        assert db.execute("SELECT copies FROM versions WHERE kind='L' AND k=2").fetchone()==(2,)
    other=bytearray(r.decode_wave(waves[2][4],waves[2][27:]))
    other[0] ^= 1
    duplicate.write_bytes(r.waveform(19,3,76,other))
    d,db=invoke(root,'two-waves','--host',host,'--card',card,'--card',duplicate)
    with contextlib.closing(db):
        assert db.execute("SELECT variants FROM conflicts WHERE kind='L' AND k=3").fetchone()==(2,)
    selection=[sys.executable,'-B',FW/'recover.py','extract',root/'two-waves/evidence.sqlite','--run',scope,'--event','3']
    assert subprocess.run(selection,capture_output=True).returncode==2
    out=subprocess.check_output([*selection,'--sha256',sha256(other).hexdigest(),'--frame','76'],text=True)
    assert len(list(csv.DictReader(io.StringIO(out))))==64
    wrong_sample=root/'sample.csv'
    wrong_sample.write_bytes(b''.join(rows[:6]+[r.row(b'E',19,4,r.EVENT.pack(3,76,-3,8,48))]+rows[7:]))
    d,db=invoke(root,'signed-conflict','--host',wrong_sample,'--card',card)
    with contextlib.closing(db):
        assert 'signed sample disagree' in db.execute('SELECT quality FROM events WHERE id=3').fetchone()[0]
    for path, fingerprint in originals.items():
        assert sha256(path.read_bytes()).digest()==fingerprint
    print('Both exports and either alone, six signed windows, cross station singles, true pair, controls, '
          'all science conflicts, shuffled inputs, boot alias collision, clock rollback and torn tails passed.')


def month(root):
    count,_,_,_ = r.month(root)
    host,card = root/'host.csv', root/'segment.BIN'
    (root/'events').rename(host)
    (root/'waves').rename(card)
    result,db = invoke(root,'month-index','--host',host,'--card',card)
    with contextlib.closing(db):
        report, = result['runs']
        assert report['accepted_seconds']==30*86400 and report['both_media_ids']==count==43200
        assert not result['issues'] and not result['conflicting_fact_keys']
        assert db.execute('SELECT count(*) FROM temperatures').fetchone()[0]==count
        assert db.execute('SELECT count(*) FROM missing').fetchone()[0]==0
    print(f"30 virtual days, {count:,} records per stream; ground index {result['elapsed_seconds']:g} s, "
          f"{(root/'month-index/evidence.sqlite').stat().st_size:,} bytes; "
          f"{sum(p['bytes'] for p in result['files']):,} input bytes.")


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=FW) as temp:
        if sys.argv[1:]==['--month']:
            month(Path(temp))
        else:
            assert not sys.argv[1:]
            check(Path(temp))
