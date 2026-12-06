"""Replay the matched noisy blank with the linked provider cache and recover the two exports."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import numpy as np
from noisy_chain import HERE, FW, compile_fixture, pack
import replay

RATE = 32000
SOURCE = HERE / 'Evidence/Burst/blank.npz'


def ledger(samples, markers):
    """Independent integer threshold reference on signed ADC codes, before serialization."""
    rises = {}
    for channel, column in enumerate(samples.T):
        baseline = int(column[0])*16
        high = False
        hold = 0
        for frame, value in enumerate(column.tolist()):
            delta = value - int(baseline / 16)
            active = delta > 65536 if high else delta >= 131072
            error = 16*value - baseline
            if active and not high:
                rises.setdefault(frame, []).append(channel)
                hold = 32
            if not active:
                baseline += int(error / 256)
            elif hold:
                hold -= 1
            else:
                baseline += int(error / 128) or (error > 0) - (error < 0)
            high = active
    # First timed control for run 13601. Its next timed interval exceeds this 20 s fixture.
    timed = 32 + 13601
    rows = []
    for frame in sorted(set(rises) | set(np.flatnonzero(markers)) | {timed}):
        for channel in rises.get(frame, [None]):
            cause = ('marked' if markers[frame] else 'timed' if frame == timed
                     else 'lower' if channel % 2 else 'upper')
            rows.append((int(frame), channel, cause))
    return rows


def score(out, samples, events, partial=False):
    subprocess.run([sys.executable,'-B',FW/'recover.py','index','--host',out/'host.csv',
                    '--card',out/'card','--out',out/'read'],check=True,stdout=subprocess.DEVNULL)
    report=json.loads((out/'read/summary.json').read_text())
    run,=report['runs']
    assert not run['problems'],run['problems']
    snaps=run['cumulative_snapshots']
    for snap in snaps.values():
        cut=snap['exclusive_frame']
        prefix=[e for e in events if e[0]<cut]
        counts=Counter(ch for _,ch,_ in prefix if ch is not None)
        assert snap['channel_crossings']==[counts[i] for i in range(8)]
        assert snap['requested_windows']==len(prefix)
        assert snap['requested_by_cause']=={k:sum(e[2]==k for e in prefix) for k in snap['requested_by_cause']}
    # Compare recovered card samples against the independently scheduled ledger, including sign.
    saved=set()
    for path in sorted((out/'card').rglob('*.BIN')):
        for kind,_,eid,frame,body in replay.scan_card(path):
            if kind not in (1,2): continue
            assert eid not in saved and events[eid-1][0]==frame
            expected=samples[frame-32:frame+32].astype('<i4').view(np.uint8).reshape(64,8,4)[:,:,:3]
            assert replay.decode_wave(kind,body)==expected.tobytes()
            saved.add(eid)
    assert len(saved)==run['waveform_ids']
    if partial:
        assert run['accepted_frames'] is None and run['crossings'] is None and report['issues']>0
        return dict(last_saved_snapshots={m:s['exclusive_frame'] for m,s in snaps.items()},
                    recovered_windows=len(saved),unknown_tail=True)
    h=snaps['host']
    assert report['issues']==0 and run['accepted_frames']==len(samples)==640000
    assert snaps['card']['exclusive_frame']==h['exclusive_frame']==len(samples)
    assert run['crossings']==sum(h['channel_crossings'])
    assert run['host_event_ids']+h['suppressed_event_rows']==len(events)
    missing=set(range(1,len(events)+1))-saved
    assert len(missing)==sum(h['losses'].values())==h['losses']['queue']
    loss_causes=Counter(events[e-1][2] for e in missing)
    assert all(h['refused_by_cause'][k]==loss_causes[k] for k in h['refused_by_cause'])
    with sqlite3.connect(out/'read/evidence.sqlite') as db:
        gaps={i for i, in db.execute('SELECT event FROM gaps WHERE event>0')}
        assert gaps <= missing and len(missing-gaps)==h['suppressed_gap_rows']
        from recovery.reconcile import last_snapshot
        for medium in ('host', 'card'):
            assert last_snapshot(db, run['scope'], medium) == snaps[medium]
        for eid,frame,mask in db.execute('SELECT id,frame,channel_mask FROM events WHERE host=1'):
            f,ch,_=events[eid-1]
            assert f==frame and (1 << (ch or 0))==mask
    return dict(frames=run['accepted_frames'],counts=h['channel_crossings'],requested=len(events),
                saved=len(saved),queue_losses=len(missing),losses_by_cause=dict(loss_causes),
                detailed_events_omitted=h['suppressed_event_rows'],
                detailed_gap_ids_omitted=h['suppressed_gap_rows'])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    out=ap.parse_args().out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    exe=compile_fixture(out,burst=True)
    with np.load(SOURCE) as src:
        assert int(src['rate_Hz'])==RATE and src['codes'].shape==(128000,8)
        samples=np.tile(src['codes'],(5,1))
        markers=np.tile(src['markers'],5)
    results={}
    for tagged in (False,True):
        if tagged:
            samples=samples.copy()
            for i in range(1600,640000,3200):
                samples[i,2*((i//3200)%4)] += 1048576
        events=ledger(samples,markers)
        wire=out/('tagged.bin' if tagged else 'blank.bin')
        pack(wire,samples,markers,16,'')
        cases=([('tagged',1,7000,0)] if tagged else
               [('free',0,0,0),('congested',1,0,0),('stall5',0,5000,0),('stall7',0,7000,0),
                ('both5',1,5000,0),('both7',1,7000,0),('outage',1,7000,1),('interrupted',1,0,2)])
        for name,limit,stall,outage in cases:
            case=out/name
            case.mkdir()
            subprocess.run([exe,wire,case,'32000','16','13601','131072','25',
                            str(limit),str(stall),str(outage)],check=True,stdout=subprocess.DEVNULL)
            results[name]=score(case,samples,events,partial=name=='interrupted')
    results['input_sha256']=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    main()
