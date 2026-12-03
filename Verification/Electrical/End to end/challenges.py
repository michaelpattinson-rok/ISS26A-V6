"""Isolated trigger rearm and recovered signed witnesses after simulated amplifier overload."""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
import zipfile

import numpy as np
import analog
import noisy_chain as chain
from noisy_chain import COUNTS_PER_V, MOD, SEED, replay

RATE=32000
LEVEL=131072


def retrieve(root,name,exe,values,markers,archive=None,*,rate=RATE,bits=24,check_media=False,level=LEVEL):
    folder=root/name
    folder.mkdir()
    wire=folder/'wire.bin'
    if bits==16:
        values=(values >> 8) << 8
    chain.pack(wire,values,markers,bits,'')
    p=subprocess.run([exe,wire,folder,str(rate),str(bits),'623',str(level),'25'],
                     text=True,capture_output=True,check=True)
    producer=json.loads(p.stdout)
    events,report=chain.index(folder,'both')
    assert producer['stop']==len(values)==report['accepted_frames'] and producer['stop_reason']==0
    if check_media:
        def identity(rows):
            return [(frame,mask,flags,status) for frame,mask,flags,_,status in rows]
        for medium in ('host','card'):
            separate,details=chain.index(folder,medium)
            assert identity(separate)==identity(events)
            assert details['accepted_frames']==len(values) and not details['gaps']
        assert not producer['refused'] and not report['gaps']
        for frame,mask,_,code,status in events:
            if status=='crossing':
                assert code==int(values[frame,mask.bit_length()-1])
    marked={f for f,_,flags,_,_ in events if flags and flags & 128}
    assert marked==set(np.flatnonzero(markers))
    stored={}
    for path in (folder/'card').rglob('*.BIN'):
        for kind,_,_,frame,payload in replay.scan_card(path):
            if kind in (1,2):
                wave=chain.wavecodes(replay.decode_wave(kind,payload))
                np.testing.assert_array_equal(wave,values[frame-32:frame+32])
                if frame in marked:
                    stored[frame]=wave
    assert set(stored)==marked
    if archive is not None:
        for f in [wire,folder/'host.csv',*sorted((folder/'card').rglob('*'))]:
            if f.is_file(): chain.archive_member(archive,name+'/'+str(f.relative_to(folder)),f.read_bytes())
        chain.archive_member(archive,name+'/producer.json',json.dumps(producer,sort_keys=True))
    shutil.rmtree(folder)
    return producer,events,stored,report


def rearm(root,exe,archive):
    # A negative plateau moves the running baseline. All later conversion bytes are identical.
    results={}
    for name,dip in [('flat',0),('excursion',-.060)]:
        n=8192
        v=np.zeros((n,8),np.int32)
        v[2200:3400,1]=round(dip*COUNTS_PER_V)
        pulses=[1000,4000,5000,6000,7000]
        markers=np.zeros(n,np.uint8)
        for f in pulses:
            v[f,1]=round(.045*COUNTS_PER_V)
            markers[f]=1
        producer,events,_,report=retrieve(root,'step-'+name,exe,v,markers,archive,check_media=True)
        crossed={f for f,m,_,_,st in events if m==2 and st=='crossing'}
        detected=[f for f in pulses if f in crossed]
        results[name]=dict(plateau_mV=dip*1000,frames=len(v),injected=pulses,detected=detected,
                           extra_crossing_frames=sorted(crossed-set(pulses)),observer=producer['CH1_observer'],
                           accepted_frames=report['accepted_frames'],reported_gaps=report['gaps'],
                           missed=sorted(set(pulses)-crossed),windows=producer['windows'],
                           asserted_ms=1000*producer['CH1_observer']['longest_asserted_frames']/RATE)
    assert results['flat']['detected']==pulses
    assert results['excursion']['detected']==pulses
    # A positive return from a depressed baseline is indistinguishable here from a pulse.
    assert results['excursion']['extra_crossing_frames']==[3400]
    assert results['excursion']['observer']['asserted_tail_frames']==0
    assert results['excursion']['asserted_ms']<18.75
    return results


def edge_cases(root,exe):
    results=[]
    for rate in (4000,16000,32000):
        for bits in (16,24):
            def frame(ms):
                return round(ms*rate/1000)

            def capture(name,values,expected,marks,*,level=LEVEL):
                marker=np.zeros(len(values),np.uint8)
                marker[marks]=1
                producer,events,_,report=retrieve(root,name,exe,values,marker,rate=rate,bits=bits,
                                                  level=level,check_media=True)
                crossed={(f,m.bit_length()-1) for f,m,_,_,st in events if st=='crossing'}
                missed=sorted(set(expected)-crossed)
                extra=sorted(crossed-set(expected))
                assert not missed and not extra,(name,rate,bits,missed,extra)
                observer=producer['CH1_observer']
                assert observer['asserted_tail_frames']==0
                results.append(dict(case=name,rate=rate,bits=bits,accepted_frames=report['accepted_frames'],
                                    lost_conversions=len(values)-report['accepted_frames'],lost_windows=producer['refused'],
                                    crossings=sorted(crossed),missed=missed,extra=extra,windows=producer['windows'],
                                    longest_asserted_frames=observer['longest_asserted_frames'],
                                    longest_asserted_ms=1000*observer['longest_asserted_frames']/rate))
                return results[-1]

            def codes(mv):
                return round(mv*COUNTS_PER_V/1000)

            values=np.zeros((frame(500),8),np.int32)
            pulses=[]
            returns=[]
            early=[]
            for start in (50,200,350):
                end=frame(start+37.5)
                values[frame(start):end,1]=codes(-60)
                returns.append(end)
                # A real positive witness inside the asserted interval still cannot count.
                early.append(end+frame(0.5))
                late=end+frame(18.75)
                for idx in (early[-1],late):
                    values[idx,1]=codes(45)
                pulses.append((late,1))
                for channel in (0,2,3,4,5,6,7):
                    values[early[-1],channel]=codes(45)
                    pulses.append((early[-1],channel))
            result=capture('repeated-negative-step',values,[*pulses,*[(f,1) for f in returns]],
                           early+[f for f,ch in pulses if ch==1])
            assert 1<result['longest_asserted_ms']<18.75
            result.update(missed_early_CH1=early,extra_CH1_step_returns=returns)

            values=np.zeros((frame(260),8),np.int32)
            # Initialize on a biased first sample. Both excursions are relative to 60 mV.
            values[:,1]=codes(60)
            values[frame(40):frame(140),1]+=codes(60)
            extra=frame(100)
            values[extra,1]+=codes(45)
            negative=frame(170)
            values[negative,1]-=codes(60)
            witness=frame(210)
            values[witness,1]+=codes(45)
            result=capture('sustained-positive',values,[(frame(40),1),(extra,1),(witness,1)],
                           [frame(40),extra,negative,witness])
            result.update(pulse_on_elevated_plateau=extra,negative_only_marker=negative)

            # After a positive plateau has been absorbed, the saved baseline is high.
            # Probe each delay in its own plateau cycle so a previous witness cannot affect it.
            values=np.zeros((frame(500*6),8),np.int32)
            starts=[]
            witness_frames=[]
            delays=[0.5,4,8,16,32,64]
            first_pass={4000:64,16000:16,32000:8}[rate]
            for i,delay in enumerate(delays):
                start=frame(i*500+50)
                end=frame(i*500+150)
                values[start:end,1]=codes(60)
                witness=end+frame(delay)
                values[witness,1]=codes(45)
                starts.append((start,1))
                witness_frames.append(witness)
            expected=[*starts,*[(f,1) for f,d in zip(witness_frames,delays) if d>=first_pass]]
            result=capture('after-positive-plateau',values,expected,witness_frames)
            result['witnesses_after_fall']=[
                dict(delay_ms=d,frame=f,counted=d>=first_pass)
                for f,d in zip(witness_frames,delays)
            ]

            values=np.zeros((frame(220),8),np.int32)
            start=frame(40)
            values[start:,1]=np.rint(codes(45)*np.exp(-np.arange(len(values)-start)/(0.02*rate)))
            witnesses=[frame(100),frame(160)]
            values[witnesses,1]+=codes(45)
            capture('long-positive-tail',values,[(f,1) for f in [start,*witnesses]],[start,*witnesses])

            values=np.zeros((frame(200),8),np.int32)
            start=frame(40)
            length=frame(0.75)
            values[start:start+length,1]=np.resize([codes(20.5),codes(16.5)],length)
            witness=frame(100)
            values[witness,1]=codes(45)
            capture('noisy-crossing',values,[(start,1),(witness,1)],[start,witness])

            # Verify bounded recovery even when the positive fixed-point error is tiny.
            values=np.zeros((frame(160),8),np.int32)
            values[frame(40):frame(100),1]=256
            values[frame(120),1]=256
            capture('minimum-threshold',values,[(frame(40),1),(frame(120),1)],
                    [frame(40),frame(120)],level=1)
    return results


def witnesses(root,exe,run,bank):
    res=[]
    fingerprints={}
    osr=MOD//RATE
    for model,horizon,gaps in [('TI',1450,[80,420,1450]),('bounded',160000,[80,420,1450,25000,160000])]:
        for ch,leak in [(0,1),(1,10)]:
            for q in (0,250,-250):
                for phase in (0,64):
                    pair={}
                    for witness in (0,1):
                        p=run/'recovery'/f'{model}-{horizon}us-ch{ch}-leak{leak}-q{q}-w{witness}.npz'
                        fingerprints[str(p.relative_to(run))]=analog.sha(p)
                        with np.load(p) as z:
                            v=analog.filtered_analog(z['time_s'],[z['adc_input_V']],0,RATE)[0]
                            v=v[phase::osr]+float(z['adc_input_V'][0])
                            extrema=[float(z['first_stage_V'].min()),float(z['first_stage_V'].max())]
                        volts=chain.make_noise(bank['f32000'],bank['cs32000'],RATE,len(v)+128,
                                               np.random.default_rng(SEED+ch+phase))
                        volts[:,ch]+=np.pad(v,(64,64),mode='edge')
                        clipped=int(np.sum(abs(volts[:,ch])>=analog.VREF))
                        codes=np.clip(np.rint(volts*COUNTS_PER_V),-2**23,2**23-1).astype(np.int32)
                        marks=np.zeros(len(codes),np.uint8)
                        frames=[64+int(np.ceil(((30+g)*1e-6*MOD-phase)/osr)) for g in gaps]
                        marks[frames]=1
                        prod,_,stored,_=retrieve(root,'marked-witness',exe,codes,marks)
                        pair[witness]=[stored[f][:,ch].copy() for f in frames]
                    obs=[]
                    for a,b in zip(pair[1],pair[0]):
                        delta=(a-b)/COUNTS_PER_V
                        base=float(np.mean(delta[29:32]))
                        obs.append(1000*(float(np.max(delta[32:38]))-base))
                    res.append(dict(shaper=model,horizon_us=horizon,channel=ch,leak_nA=leak,overload_fc=q,
                                    sample_phase_ticks=phase,gaps_us=gaps,paired_signed_witness_peak_mV=obs,
                                    first_stage_range_V=extrema,with_witness_clipped_samples=clipped,
                                    last_capture_windows=prod['windows']))
    for r in res:
        nominal=next(row for row in res if row['shaper']==r['shaper'] and row['channel']==r['channel']
                     and row['sample_phase_ticks']==r['sample_phase_ticks'] and row['overload_fc']==0)
        assert min(nominal['paired_signed_witness_peak_mV'])>1.7
        r['ratio_to_same_phase_nominal']=list(np.array(r['paired_signed_witness_peak_mV'])/
                                              nominal['paired_signed_witness_peak_mV'])
    return dict(results=res,input_sha256=fingerprints,paired_captures=2*len(res),
                note='Each input schedule has matched additive noise. A physical single event has no paired noise cancellation.')


def run_challenges(work,out,exe,run,bank):
    with zipfile.ZipFile(out/'rearm-exports.zip','x') as archive:
        decision=rearm(work,exe,archive)
    chain.dump(out/'rearm.json',decision)
    chain.dump(out/'rearm-edge-cases.json',edge_cases(work,exe))
    chain.dump(out/'overload-capture.json',witnesses(work,exe,run,bank))
    return decision


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path,help='New local evidence directory')
    args=parser.parse_args()
    args.out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=args.out,prefix='rearm-') as name:
        work=Path(name).resolve()
        exe=chain.compile_fixture(work)
        with zipfile.ZipFile(args.out/'rearm-exports.zip','x') as archive:
            chain.dump(args.out/'rearm.json',rearm(work,exe,archive))
        chain.dump(args.out/'rearm-edge-cases.json',edge_cases(work,exe))
