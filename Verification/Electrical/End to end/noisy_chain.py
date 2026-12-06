"""Blind detector-to-export regression. Use the project electrical Python and a fresh extended run."""
import argparse
import binascii
import csv
import json
import math
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

import analog
from analog import MOD, ROOT, VREF

HERE = Path(__file__).resolve().parent
FW = ROOT/'Firmware'
CAP = FW/'Capture'
sys.path.insert(0,str(FW))
import bench_efficiency
import replay

SEED = 2601202
CHARGES = (0., .5, 2., 4., 8.)
COUNTS_PER_V = 2**23/VREF
DARK_SECONDS = 8
NTRIALS = 64
# arrival within the next output period; measured from the physical edge to an upcrossing
LATENCY_CENTER, RADIUS = 2, 3


def dump(p, obj):
    p.write_text(json.dumps(obj, sort_keys=True, indent=2, allow_nan=False)+'\n')


def archive_member(archive,name,data):
    # Fixed archive metadata. Only recorder bytes and the independent fixture inputs vary by case.
    info=zipfile.ZipInfo(str(name),(1980,1,1,0,0,0))
    info.compress_type=zipfile.ZIP_DEFLATED
    archive.writestr(info,data)


def compile_fixture(d, *, burst=False):
    flags=['-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',str(CAP)]
    objects=[]
    for module in ('frame','window_queue','records'):
        o=d/(module+'.o')
        subprocess.run(['cc','-std=c11',*flags,'-c',CAP/(module+'.c'),'-o',o],check=True)
        objects.append(o)
    exe=d/'capture_fixture'
    extras=[]
    if burst:
        provider=ROOT/'.tools/microlab/library/MicroLab/src'
        (d/'Arduino.h').write_text('#include <cstdio>\n')
        extras=['-DBURST_REPLAY','-I',str(d),'-I',str(provider),provider/'outbound_data_cache.cpp']
    subprocess.run(['c++','-std=c++17',*flags,*extras,'-I',str(CAP/'tests'),'-I',str(FW/'MicroLab/V6Acquisition'),
                    HERE/'capture_fixture.cpp',CAP/'acquisition.cpp',CAP/'context.cpp',CAP/'storage.cpp',
                    *objects,'-o',exe],check=True)
    return exe


def make_noise(grid,cs,rate,n,rng):
    # One continuous multichannel realization. Interpolating the Cholesky factor
    # preserves a positive semidefinite spectrum at every sampled frequency.
    factor=np.linalg.cholesky(cs)
    bins=np.fft.rfftfreq(n,1/rate)
    buf=np.zeros((len(bins),8),complex)
    for start in range(1,len(bins)-1,4096):
        sl=slice(start,min(start+4096,len(bins)-1))
        x=bins[sl]/grid[-1]*(len(grid)-1)
        i=x.astype(int)
        w=(x-i)[:,None,None]
        L=factor[i]*(1-w)+factor[i+1]*w
        z=rng.normal(size=(len(i),8))+1j*rng.normal(size=(len(i),8))
        buf[sl]=np.einsum('fij,fj->fi',L,z)*np.sqrt(n*rate/4)
    return np.fft.irfft(buf,n=n,axis=0)


def template(kernel,phase,osr):
    # Frame f is sampled immediately before the injection at f + phase/MOD.
    indices=np.arange(0,kernel.shape[1],osr)-phase
    return np.where(indices[:,None]>=0,kernel[:,np.maximum(indices,0)].T,0.)


def sample_stream(z,rate,temp,load,rail_fraction,noise_seed):
    osr=MOD//rate
    rng=np.random.default_rng(SEED+rate)
    stage=rate//4
    spacing=max(128,int(.0085*rate))
    route=[(stage+ch*spacing,ch) for ch in range(8)]
    idle=route[-1][0]+2*spacing
    writing=idle+DARK_SECONDS*rate
    end_writes=writing+DARK_SECONDS*rate
    inject=end_writes+rate//4
    rows=[]
    for pop,qs in [('rear',list(CHARGES)*NTRIALS),('tagged',[-.5,0.,.5]*NTRIALS)]:
        rng.shuffle(qs)
        for q in qs:
            frame=inject+spacing*(len(rows)+1)
            rows.append(dict(population=pop,frame=frame,charge_fc=float(q),phase_tick=int(rng.integers(0,osr))))
    n=rows[-1]['frame']+2*spacing
    freq,cs=z[f'f{rate}'],z[f'cs{rate}']
    v=make_noise(freq,cs,rate,n,np.random.default_rng(noise_seed+temp*1000+rate))
    measured=np.cov(v.T)
    target=np.trapezoid(cs.real,freq,axis=0)
    rms_err=float(max(abs(np.sqrt(measured.diagonal()/target.diagonal())-1)))
    def corr(c):
        return c/np.sqrt(np.outer(c.diagonal(),c.diagonal()))
    corr_err=float(np.max(abs(corr(measured)-corr(target))))
    assert rms_err<.045 and corr_err<.05,(temp,rate,rms_err,corr_err)
    v+=z['adc_dc_V']
    markers=np.zeros(n,np.uint8)
    def add(frame,phase,ch,q):
        wave=template(z[f'ch{ch}_{rate}'],phase,osr)
        length=min(len(wave),len(v)-frame)
        v[frame:frame+length]+=wave[:length]*(q/.5)
    for f,ch in route:
        markers[f]=1
        add(f,0,ch,40.)
    markers[idle-64]=1  # independently scheduled zero-charge control
    if load!='quiet':
        kernel=z[f'write_{rate}']
        if load=='rails':
            kernel=rail_fraction*z[f'rails_{rate}']
        elif load=='pickup':
            kernel=kernel-z[f'rails_{rate}']
        elif load!='combined':
            raise ValueError(load)
        for burst,f in enumerate(range(writing,end_writes,rate//20)):
            a=kernel[:,burst%4::4].T
            v[f:f+len(a)]+=a
    for row in rows:
        f,p,q=row['frame'],row['phase_tick'],row['charge_fc']
        add(f,p,1,q)
        if row['population']=='tagged':
            add(f,p,0,40.)
    clipped=int(np.count_nonzero((v>=VREF)|(v< -VREF)))
    codes=np.clip(np.rint(v*COUNTS_PER_V),-2**23,2**23-1).astype(np.int32)
    return codes,markers,dict(route=route, idle=idle, writing=writing, end_writes=end_writes, inject=inject, stop=n, rows=rows,
                              rms_relative_error=rms_err,correlation_absolute_error=corr_err,
                              clipped_channel_samples=clipped)


def pack(path,values,markers,bits,fault):
    w=bits//8
    source=values.copy() if fault=='swap' else values
    if fault=='swap':
        source[:,[0,3]]=source[:,[3,0]]
    if fault=='crc':
        count=len(source)//2
    else:
        count=None
    lut=np.array([binascii.crc_hqx(bytes([i]),0) for i in range(256)],dtype=np.uint16)
    with path.open('wb') as stream:
        for start in range(0,len(source),32768):
            samples=source[start:start+32768]
            frames=np.zeros((len(samples),10,w),np.uint8)
            frames[:,0,0]=w-2
            frames[:,0,1]=255
            for j in range(w):
                frames[:,1:9,j]=(samples>>(16-j*8))&255
            crc=np.full(len(samples),65535,dtype=np.uint16)
            flat=frames[:,:9,:].reshape(len(samples),9*w)
            for col in flat.T:
                crc=(crc<<8)^lut[(crc>>8)^col]
            frames[:,9,0]=crc>>8
            frames[:,9,1]=crc&255
            if count is not None and start<=count<start+len(samples):
                frames[count-start,3,0]^=2
            np.column_stack([markers[start:start+len(samples)],frames.reshape(len(samples),-1)]).tofile(stream)
    return count


def wilson(k,n):
    if not n:
        return None
    z=1.95996398454
    mean=(k+z*z/2)/(n+z*z)
    delta=z*math.sqrt(k*(1-k/n)+z*z/4)/(n+z*z)
    return [max(0.,mean-delta),min(1.,mean+delta)]


def score_singles(spec,events,stop,rate):
    triggers=[dict(run=1,frame=f) for f,mask,_,_,status in events if mask==2 and status=='crossing']
    def interval(a,b,kind):
        return [dict(run=1,start=a,stop=min(stop,b),kind=kind)] if min(stop,b)>a else []
    dark={}
    for name,a,b in [('idle',spec['idle'],spec['writing']),('assumed_writes',spec['writing'],spec['end_writes'])]:
        _,_,_,k,h,_=bench_efficiency.score(interval(a,b,'dark'),[],triggers,RADIUS,rate)
        dark[name]=dict(crossings=k,live_seconds=h*3600,per_hour=k/h if h else None,
                        poisson_one_sided_95_upper_per_hour=-math.log(.05)/h if h and not k else None)
    trials=[dict(run=1,frame=r['frame']+LATENCY_CENTER,charge_fc=r['charge_fc'])
            for r in spec['rows'] if r['population']=='rear']
    offered,eligible,found,*_=bench_efficiency.score(interval(spec['inject'],spec['stop'],'injection'),
                                                    trials,triggers,RADIUS,rate)
    return dark,[dict(q_fc=q,offered=offered[q],eligible=eligible[q],matched=found[q],
                      efficiency_95=wilson(found[q],eligible[q])) for q in CHARGES]


def index(folder, media):
    target=folder/('recovered-'+media)
    cmd=[sys.executable,'-B',str(FW/'recover.py'),'index','--out',str(target)]
    for name,path in [('host','host.csv'),('card','card')]:
        if media=='both' or name==media:
            cmd+=['--'+name,str(folder/path)]
    subprocess.run(cmd,check=True,capture_output=True,text=True)
    summary=json.loads((target/'summary.json').read_text())
    assert summary['issues']==summary['conflicting_fact_keys']==0 and len(summary['runs'])==1
    run=summary['runs'][0]
    with sqlite3.connect(target/'evidence.sqlite') as db:
        rows=db.execute('SELECT frame,channel_mask,flags,sample,status FROM events ORDER BY id').fetchall()
        gaps=db.execute('SELECT event,first_frame,reason FROM gaps').fetchall()
        temperatures=db.execute('SELECT near_centi_c,far_centi_c,up_centi_c FROM temperatures').fetchall()
    return rows, dict(scope=run['scope'],crossings=run['crossings'],accepted_frames=run['accepted_frames'],
                      final_interval=run['final_interval'],temperatures=temperatures, gaps=gaps,
                      controls=run['control_only'],problems=run['problems'])


def wavecodes(raw):
    a=np.frombuffer(raw,np.uint8).reshape(64,8,3).astype(np.int32)
    v=a[:,:,0]|(a[:,:,1]<<8)|(a[:,:,2]<<16)
    return (v^0x800000)-0x800000


def retrieved(folder,values,events,spec,rate,z,stop):
    db=folder/'recovered-both/evidence.sqlite'
    markers={f for f,_ in spec['route']}
    upper_ids={f for f,mask,_,_,status in events if mask==1 and status=='crossing'}
    wave_by_frame,route_peaks={},{}
    mismatches=windows=0
    for path in sorted((folder/'card').rglob('*.BIN')):
        for kind,_,_,f,payload in replay.scan_card(path):
            if kind not in (1,2):
                continue
            w=wavecodes(replay.decode_wave(kind,payload))
            mismatches+=int(np.count_nonzero(w!=values[f-32:f+32]))
            windows+=1
            if f in markers:
                centered=w-w[:30].mean(axis=0)
                route_peaks[f]=int(np.max(centered[32:44],axis=0).argmax())
            if f in upper_ids:
                wave_by_frame.setdefault(f,w)
    landed=[[ch,route_peaks.get(f)] for f,ch in spec['route'] if f+31<stop]
    # Exercise the normal user extraction path as well as independently decoded every-block comparison.
    if windows:
        with sqlite3.connect(db) as con:
            scope,eid,frame=con.execute('SELECT scope,id,frame FROM events WHERE wave=1 ORDER BY id LIMIT 1').fetchone()
        p=subprocess.run([sys.executable,'-B',FW/'recover.py','extract',db,'--run',scope,'--event',str(eid)],capture_output=True,text=True,check=True)
        rows=list(csv.reader(p.stdout.splitlines()))
        first=np.array([[int(x) for x in row] for row in rows[1:]])
        np.testing.assert_array_equal(first[:,0],np.arange(frame-32,frame+32))
        example_diff=int(np.count_nonzero(first[:,1:]!=values[frame-32:frame+32]))
    else:
        example_diff=None
    # Known physical phase and known injected upper charge. Full 64-sample GLS with a free constant.
    # The upper crossing selects a window. The rear crossing and rear waveform shape never select a trial.
    p=z[f'cs{rate}'][:,1,1].real
    ac=np.fft.irfft(p)*rate/2
    C=ac[np.abs(np.arange(64)[:,None]-np.arange(64)[None,:])]
    inv=np.linalg.inv(C)
    est={q:[] for q in (-.5,0.,.5)}
    for r in spec['rows']:
        if r['population']!='tagged':
            continue
        f=r['frame']
        selected=next((i for i in range(f,f+6) if i in wave_by_frame),None)
        if selected is None:
            continue
        # Truth time and transfer functions are independent of recorder and target sample values.
        offset=np.arange(64)+selected-32-f
        ticks=offset*(MOD//rate)-r['phase_tick']
        def kernel(ch):
            k=z[f'ch{ch}_{rate}'][1]
            return np.where((ticks>=0)&(ticks<len(k)),k[ticks.clip(0,len(k)-1)],0.)/.5
        design=np.column_stack([kernel(1),np.ones(64)])
        y=wave_by_frame[selected][:,1]/COUNTS_PER_V-40.*kernel(0)
        beta=np.linalg.solve(design.T@inv@design,design.T@inv@y)
        est[r['charge_fc']].append(float(beta[0]))
    estimates=[dict(q_fc=q,n=len(v),mean_fc=float(np.mean(v)) if v else None,
                    sd_fc=float(np.std(v,ddof=1)) if len(v)>1 else None) for q,v in est.items()]
    return dict(windows=windows,signed_samples=windows*512,sample_mismatches=mismatches,
                cli_extract_mismatches=example_diff,landing_to_measured_channel=landed,tagged_estimation=estimates)


def trial(work,out,exe,bank,rate,temp,bits,rear,name,alias,fault='',load='combined',separate=False,save=False,rail_fraction=1.,noise_seed=SEED):
    if rail_fraction!=1. and load!='rails':
        raise ValueError('Only the rail disturbance can be scaled in the matched amplitude sweep.')
    codes,markers,spec=sample_stream(bank,rate,temp,load,rail_fraction,noise_seed)
    if bits==16:
        codes &= ~255
    folder=work/name
    folder.mkdir()
    wire=folder/'wire.bin'
    fault_at=pack(wire,codes,markers,bits,fault)
    p=subprocess.run([exe,wire,folder,str(rate),str(bits),str(alias),str(rear),str(temp)],
                     capture_output=True,text=True)
    if p.returncode:
        raise RuntimeError(f'{name} native fixture {p.returncode}: {p.stderr}')
    producer=json.loads(p.stdout)
    stop=producer['stop']
    assert producer['context_lost']==0
    events,report=index(folder,'both')
    assert report['accepted_frames']==stop and report['temperatures']==[(temp*100,temp*100+25,temp*100-25)]
    assert all(st!='unknown cause' for *_,st in events)
    assert sum(mask==2 and st=='crossing' for _,mask,_,_,st in events)==producer['CH1_observer']['crossings']
    other={}
    if separate:
        for medium in ('host','card'):
            e,s=index(folder,medium)
            assert s['accepted_frames']==stop and s['scope']==report['scope']
            # With a complete wave for each crossing, E and W independently carry its identity.
            a={(f,m,k) for f,m,k,_,st in events if st=='crossing'}
            assert a=={(f,m,k) for f,m,k,_,st in e if st=='crossing'}
            other[medium]=s
    recovered=retrieved(folder,codes,events,spec,rate,bank,stop)
    assert recovered['windows']==producer['windows']
    if fault=='swap':
        assert recovered['sample_mismatches']>0 and recovered['cli_extract_mismatches']>0
        wrong={ch for ch,observed in recovered['landing_to_measured_channel'] if ch!=observed}
        assert wrong=={0,3} and producer['stop_reason']==0
    else:
        assert recovered['sample_mismatches']==0 and recovered['cli_extract_mismatches'] in (0,None)
        if stop==len(codes):
            assert recovered['landing_to_measured_channel']==[[ch,ch] for ch in range(8)]
    if fault=='crc':
        assert stop==fault_at and producer['stop_reason']==2 and [0,stop,2] in [list(g) for g in report['gaps']]
    elif name!='warm-pressure':
        assert stop==len(codes) and producer['stop_reason']==0
    if stop<len(codes):
        assert any(e==0 and f==stop for e,f,_ in report['gaps'])
    lower_rates,eff=score_singles(spec,events,stop,rate)
    if save:
        # Original bytes and independent pulse schedule, uncensored by capture.
        with zipfile.ZipFile(out/'reference-exports.zip','x',zipfile.ZIP_DEFLATED) as archive:
            for path in [folder/'host.csv',*sorted((folder/'card').rglob('*'))]:
                if path.is_file(): archive_member(archive,path.relative_to(folder),path.read_bytes())
            archive_member(archive,'truth.json',json.dumps({k:v for k,v in spec.items() if k!='rows'}|{'trials':spec['rows']}))
            archive_member(archive,'capture.json',json.dumps(producer,sort_keys=True))
    result=dict(load=load,rail_fraction=rail_fraction,noise_seed=noise_seed,rate=rate,temp_C=temp,wire_bits=bits,rear_threshold_codes=rear,
                input_frames=len(codes),wire_sha256=analog.sha(wire),producer=producer,recovered=report,
                separate=other,oracle=recovered,dark_CH1=lower_rates,rear_singles=eff,
                generated_noise_rms_max_relative_error=spec['rms_relative_error'],
                generated_corr_max_absolute_error=spec['correlation_absolute_error'],
                adc_clipped_channel_samples=spec['clipped_channel_samples'])
    dump(out/(name+'.json'),result)
    print(name,stop,recovered['windows'],eff[1],flush=True)
    shutil.rmtree(folder)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extended-run',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path,help='New evidence directory')
    args=parser.parse_args()
    out=args.out.resolve()
    run=args.extended_run.resolve()
    checks=json.loads((run/'report.json').read_text())
    required=('checkpoint','production hash guard','receiver','power','recovery','interference','midpoint_noise')
    if checks['exit_status'] or any(checks['results'][key]['status']!='passed' for key in required):
        raise ValueError('Supply a completed extended electrical run with its required checks passing.')
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(dir=ROOT/'.tools/electrical/tmp',prefix='noisy-e2e-') as name:
        work=Path(name)
        model=analog.model(run,work)
        dump(out/'model.json',model)
        return run_cases(run,out,work,work)


def run_cases(run,out,work,bank_dir):
    fixture=compile_fixture(work)
    cases=[('nominal-16',25,32000,16,131072,''),('nominal-24',25,32000,24,131072,''),
           ('lower-10mV',25,32000,16,69905,''),('nominal-4k',25,4000,16,131072,''),
           ('warm-4k',55,4000,16,131072,''),('warm-pressure',55,32000,16,131072,''),
           ('fault-wiring',25,32000,16,131072,'swap'),('fault-crc',25,32000,24,131072,'crc'),
           ('quiet-16',25,32000,16,131072,''),('quiet-24',25,32000,24,131072,''),
           ('quiet-10mV',25,32000,16,69905,''),('rails-only',25,32000,16,131072,''),
           ('pickup-only',25,32000,16,131072,'')]
    results={}
    for i,(label,temp,rate,bits,level,fault) in enumerate(cases):
        with np.load(bank_dir/f'model-{temp}.npz') as archive:
            bank=dict(archive)
        results[label]=trial(work,out,fixture,bank,rate,temp,bits,level,label,300+i,fault,
                             load='quiet' if label.startswith('quiet-') else {'rails-only':'rails','pickup-only':'pickup'}.get(label,'combined'),
                             separate=label in ('nominal-16','quiet-24'),save=label=='nominal-16')
    # Bound the response to an uncertain waveform without scaling card current, changing
    # the power circuit or moving detector geometry. Repeat the two endpoints with new noise.
    with np.load(bank_dir/'model-25.npz') as archive:
        bank=dict(archive)
    for i,(label,load,fraction,seed) in enumerate([
        ('rails-10pct','rails',.1,SEED),('rails-25pct','rails',.25,SEED),
        ('rails-50pct','rails',.5,SEED),('rails-75pct','rails',.75,SEED),
        ('quiet-repeat','quiet',1.,SEED+1),('combined-repeat','combined',1.,SEED+1)]):
        results[label]=trial(work,out,fixture,bank,32000,25,16,131072,label,400+i,
                             load=load,rail_fraction=fraction,noise_seed=seed)
    for label in ('quiet-16','quiet-24','quiet-repeat'):
        r=results[label]
        # These are broad wiring/physics controls, not acceptance limits on a real sensor.
        assert r['rear_singles'][0]['matched']<8 and r['rear_singles'][-1]['matched']>56
        assert all(e['n']>=60 for e in r['oracle']['tagged_estimation'])
    for label in ('nominal-16','nominal-24','lower-10mV','nominal-4k','warm-4k'):
        assert results[label]['producer']['stop_reason']==0
    assert results['warm-pressure']['producer']['stop_reason']!=0
    from challenges import run_challenges
    with np.load(bank_dir/'model-25.npz') as bank:
        rearm=run_challenges(work,out,fixture,run,{k:bank[k] for k in ('f32000','cs32000')})
    files=[HERE/'challenges.py',HERE/'analog.py',HERE/'noisy_chain.py',HERE/'capture_fixture.cpp',FW/'recover.py',FW/'bench_efficiency.py',
           FW/'replay.py',*sorted((FW/'recovery').glob('*.py')),*sorted(CAP.glob('*.cpp')),*sorted(CAP.glob('*.c')),
           *sorted(CAP.glob('*.h')),CAP/'tests/card_fixture.h',FW/'MicroLab/V6Acquisition/V6Acquisition.ino',
           *sorted((FW/'MicroLab/V6Acquisition').glob('*.[ch]*'))]
    counts_rearmed=rearm['excursion']['detected']==rearm['flat']['detected']
    gates=dict(signed_export_equivalence='passed',landing_identity='passed',
               deliberate_swapped_channels='detected',deliberate_bad_crc='detected',
               paired_nonlinear_witnesses='passed',rearm_after_excursion='passed' if counts_rearmed else 'failed')
    dump(out/'run.json',dict(check='completed' if counts_rearmed else 'completed with a failed trigger gate',
        gates=gates,seed=SEED,nominal_threshold_codes=131072,rate_divider=MOD,
        timing_center_frames=LATENCY_CENTER,match_radius_frames=RADIUS,source_run=str(run.relative_to(ROOT)),
        versions={'python':sys.version,'numpy':np.__version__,'compiler':subprocess.check_output(['cc','--version'],text=True).splitlines()[0]},
        sources={str(p.relative_to(ROOT)):analog.sha(p) for p in files if p.is_file()},
        cases=list(results),results_sha256={p.name:analog.sha(p) for p in sorted(out.iterdir()) if p.is_file()}))
    print('Pulse counting after a negative baseline excursion:',gates['rearm_after_excursion'],flush=True)
    return 0 if counts_rearmed else 1


if __name__=='__main__':
    sys.exit(main())
