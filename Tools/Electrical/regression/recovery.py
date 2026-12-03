"""Paired overload, overload-only and nominal witness measurements at station 1."""
import concurrent.futures
import subprocess
import shutil
import zipfile
import numpy as np
import os
import sys
import json
from pathlib import Path
from bench import (ADC, BASE, HERE, NAMES, RUN, Spice, detectors, differential, phases, provenance, pulse, sample, save, sha, transient)

models=json.loads((HERE/'models.json').read_text())
engine=Spice()
plugins=Path(os.environ['NGSPICE_LIBRARY']).parents[1]/'PlugIns/sim/ngspice'
model_checks={}
for plugin in ('analog.cm','xtradev.cm'):
    if len(sys.argv)==2:
        shutil.copyfile(plugins/plugin,plugin)
    engine.lib.ngSpice_Command(f'codemodel ./{plugin}'.encode())
    assert not engine.messages,engine.messages
engine.lib.ngSpice_Command(b'set ngbehavior=ps')
def check_models():
    for model,(url,archive,archive_sha,member,model_sha) in models.items():
        package=Path(os.environ['EE_RUNTIME'])/'models'/archive
        assert sha(package)==archive_sha, f'Unexpected TI archive {archive}'
        path=Path(model+'.lib')
        with zipfile.ZipFile(package) as z:path.write_bytes(z.read(member))
        assert sha(path)==model_sha
        # Unity follower crosses both rails and returns to the midpoint.
        lines=[f'.include {path}','Vdd rail 0 3.16','Rout out 0 10k',
               'Vin in 0 PWL(0 1.58 1u 1.58 1.02u 1.70 2u 1.70 2.02u 3.35 4u 3.35 4.02u -0.18 6u -0.18 6.02u 1.58)',
               f'Xamp in out rail 0 out {model}']
        t=transient(engine,'follower-'+model,lines,10,.005)
        v=engine.vector('out')
        assert abs(np.interp(1.9e-6,t,v)-1.7)<.002 and 3.05<np.interp(3.9e-6,t,v)<3.17
        assert -.01<np.interp(5.9e-6,t,v)<.1 and abs(v[-1]-1.58)<.002
        np.savez_compressed('follower-'+model,time_s=t,input_V=engine.vector('in'),output_V=v)
        model_checks[model]={'library_sha256':sha(path),'output_min_max_V':[v.min(),v.max()]}
    save('model-checks.json',model_checks)

def channel(ch, shaper_model):
    csa='a1U11' if ch==0 else 'a0U11'
    shaper=f'sU1{ch}'
    lines=['.options method=gear maxord=2 reltol=1e-4',*BASE]
    outputs=[]
    for tag,model in ((csa,'OPA365'),(shaper,'OPAx320')):
        def fields(name):
            return next(s.split() for s in lines if s.split()[0]==name)
        plus,minus=fields('G'+tag)[3:5]
        out=fields('R'+tag+'out')[2]
        outputs.append(out)
        remove={'G'+tag,'R'+tag+'pole','C'+tag+'pole','E'+tag,'R'+tag+'out','Cinput'+tag[1:]}
        lines=[s for s in lines if s.split()[0] not in remove]
        rail=NAMES[0,"AVDD"]
        if model=='OPAx320' and shaper_model=='bounded':
            # 20 MHz single pole, 100 dB gain and 10 V/us slew. Rail clamps
            # drain the dominant pole when driven outside the output swing.
            lines += [f'Bgm 0 state I=.01*tanh(12.56637*v({plus},{minus}))',
                      'Cdom state 0 1n','Rdom state 0 795.775k',
                      f'Bclamp state 0 I=.5*(max(v(state)-v({rail})+.02,0)+min(v(state)-.02,0))',
                      f'Bdriver driver 0 V=min(v({rail})-.02,max(.02,v(state)))',f'Rout driver {out} 5']
        else:
            lines += [f'.include {model}.lib',f'X{tag} {plus} {minus} {rail} 0 {out} {model}']
    return lines,outputs

def measure(ch,dark,q,gaps,witness,model):
    lines,outputs=channel(ch,model)
    lines+=detectors(**({'upper_na':dark} if ch==0 else {'lower_na':dark}))
    if q:lines.append(pulse('over',ch,q,30))
    if witness:
        lines.extend(pulse(f'w{i}',ch,.5,30+gap) for i,gap in enumerate(gaps))
    name=f'{model}-{max(gaps)}us-ch{ch}-leak{dark}-q{q}-w{int(witness)}'
    if max(gaps)>2000:
        # Isolated clock provides integration breakpoints at 1 us near the
        # injected pulses and permits larger steps along the millisecond tails.
        markers=sorted({30+delay+j for delay in [0,*gaps] for j in range(-18,201)})
        lines+=['Vtiming unused 0 PWL(0 0',*['+ '+ ' '.join(f'{u}u {k%2}' for k,u in enumerate(markers[i:i+18],i)) for i in range(0,len(markers),18)],'+ )']
    lines.append('.save time '+' '.join('v('+n+')' for n in [*outputs,*ADC[ch]]))
    t=transient(engine,name,lines,30+max(gaps)+210,35 if max(gaps)>2000 else .8)
    first=engine.vector(outputs[0]);shaped=engine.vector(outputs[1])
    differential_v=differential(engine,ch)
    grid,adc=sample(t,differential_v)
    keep=np.arange(len(grid))%128==0
    for gap in gaps:
        keep|=abs(grid-(30+gap+90)*1e-6)<120e-6
    np.savez_compressed(name,time_s=t,first_stage_V=first,shaper_V=shaped,adc_input_V=differential_v,
                        modulator_time_s=grid[keep],filtered_V=adc[keep])
    return grid,adc,first,shaped

gaps=[80,420,1450,25000,160000]
conditions=[(0,1,[250,-250]),(0,75,[500,-500]),(1,10,[250,-250]),(1,600,[500,-500])]

def compare(ch,dark,q,spacings,model,references):
    key=(model,tuple(spacings))
    if key not in references:
        grid,ref_with,*_=measure(ch,dark,0,spacings,True,model)
        quiet=measure(ch,dark,0,spacings,False,model)[1]
        references[key]=grid,ref_with-quiet,quiet
    grid,reference,quiet=references[key]
    _,alone,first,shaper=measure(ch,dark,q,spacings,False,model)
    _,both,*_=measure(ch,dark,q,spacings,True,model)
    samples=[]
    for gap in spacings:
        start=(30+gap)*1e-6
        pre=(grid>=start-15e-6)&(grid<start)
        clean=reference-reference[pre].mean()
        increment=both-alone
        nominal=phases(grid,clean,start,start+180e-6)
        peak=phases(grid,increment-increment[pre].mean(),start,start+180e-6)
        gain=peak/nominal
        residual=float(abs(alone[pre]-quiet[pre]).max())
        assert nominal.min()>0 and np.isfinite(gain).all()
        samples.append({'gap_us':gap,'amplitude_fraction_range':[gain.min(),gain.max()],
                        'nominal_signed_witness_peak_V':[nominal.min(),nominal.max()],
                        'max_prewitness_baseline_shift_V':residual,
                        'in_comparison_band':bool(gain.min()>=.95 and gain.max()<=1.05 and residual<.05*nominal.min())})
    return samples,first,shaper

def corner(index):
    ch,dark,charges=conditions[index]
    records=[]
    references={}
    for q in charges:
        failure=None
        try:
            model='TI'
            early,first,shaper=compare(ch,dark,q,gaps[:3],model,references)
        except RuntimeError as exc:
            if 'timestep too small' not in str(exc).lower():raise
            model='bounded'
            failure=str(exc)
            print(f'CH{ch} {q} fC, TI shaper: {failure}',flush=True)
            early,first,shaper=compare(ch,dark,q,gaps[:3],model,references)
        late,_,_=compare(ch,dark,q,gaps,'bounded',references)
        samples=early+late[3:]
        records.append({'shaper_model':model,'vendor_solver_failure':failure,'channel':ch,'leak_nA':dark,'overload_fC':q,
                        'late_shaper_model':'bounded','short_horizon_bounded_crosscheck':late[:3],
                        'first_stage_DC_V':first[0],'first_stage_extrema_V':[first.min(),first.max()],
                        'shaper_extrema_V':[shaper.min(),shaper.max()],'witness':samples,
                        'first_tested_gap_staying_in_band_us':next((s['gap_us'] for i,s in enumerate(samples) if all(x['in_comparison_band'] for x in samples[i:])),None)})
    save(f'corner{index}.json',records)

if len(sys.argv)==3:
    corner(int(sys.argv[2]))
else:
    check_models()
    def worker(index):
        with Path(f'corner{index}.log').open('w') as log:
            subprocess.run([sys.executable,__file__,str(RUN),str(index)],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=900)
        return json.loads(Path(f'corner{index}.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        records=[record for group in pool.map(worker,range(len(conditions))) for record in group]
    assert len(records)==8 and any(record['shaper_extrema_V'][1]>3.1 for record in records)
    save('results.json',dict(provenance(),cases=records,models=model_checks,plugins={n:sha(n) for n in ('analog.cm','xtradev.cm')},
         comparison='5% amplitude across 128 phases and 5% of minimum nominal witness peak baseline; characterization only'))
