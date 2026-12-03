"""Replay matched zero charge controls and independent station 1 witnesses. Run with V6 electrical Python."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import analog
import noisy_chain as chain

ROOT = analog.ROOT
sys.path.insert(0, str(ROOT/'Tools/Electrical/regression'))
import bias_filter
from check_receiver_spice import Spice, receiver

RATE = 32000
N = 4*RATE


def pwl(tag, node, time, volts):
    rows = [f'{tag} {node} 0 PWL(']
    for i in range(0,len(time),12):
        rows.append('+ '+' '.join(f'{t:.10g} {v:.12g}' for t,v in zip(time[i:i+12], volts[i:i+12])))
    return rows+['+ )']


def evaluate(exe, path, voltage, impulse, temp):
    # The recorder sees a dark input. Charge fits use the same ADC, tag phases
    # and live prefix with an independent low occupancy signed injection overlay.
    def digitize(v):
        return np.clip(np.rint(v*chain.COUNTS_PER_V),-2**23,2**23-1).astype(np.int32) & ~255
    codes = digitize(voltage)
    path.mkdir()
    wire=path.parent/'wire.bin'
    chain.pack(wire,codes,np.zeros(N,dtype=np.uint8),16,'')
    output=subprocess.check_output([exe,wire,path,str(RATE),'16','13601','131072',str(temp)],text=True)
    capture=json.loads(output)
    events,index=chain.index(path,'both')
    live=capture['stop']
    assert live==index['accepted_frames'] and ((live==N and not capture['stop_reason']) or
                                             (live<N and capture['stop_reason']==1 and index['gaps']))
    windows=0
    for segment in (path/'card').rglob('*.BIN'):
        for kind,_,_,frame,payload in chain.replay.scan_card(segment):
            if kind in (1,2):
                raw=chain.replay.decode_wave(kind,payload)
                np.testing.assert_array_equal(chain.wavecodes(raw),codes[frame-32:frame+32])
                windows+=1
    assert windows==capture['windows']
    observer=capture['CH1_observer']
    crosses=sum(status=='crossing' and bool(mask & 2) for _,mask,_,_,status in events)
    errors=[]
    for i,tag in enumerate(range(40,live-32,97)):
        phase=(37*i)%128
        h=np.r_[np.zeros(32),chain.template(impulse,phase,128)[:32,1]]/.5
        q=(-.5,0,.5)[i%3]
        raw=voltage[tag-32:tag+32,1]
        sample=digitize(raw+q*h)/chain.COUNTS_PER_V
        centered=h-h.mean()
        errors.append((sample@centered)/(centered@centered)-q)
    return dict(live_frames=live,uncaptured_frames=N-live,stop_reason=capture['stop_reason'],
                verified_windows=windows,longest_asserted_frames=observer['longest_asserted_frames'],
                asserted_at_end_frames=observer['asserted_tail_frames'],rear_crossings=crosses,rear_false_per_live_s=crosses*RATE/live,
                signed_fit_trials=len(errors),mean_signed_error_fC=float(np.mean(errors)),
                rms_error_fC=float(np.sqrt(np.mean(np.square(errors)))),
                min_ADC_headroom_V=float(analog.VREF-np.max(abs(voltage[:live,1]))))


def main(run,out):
    status=json.loads((run/"report.json").read_text())
    if status["exit_status"] or status["results"]["extended summary"]["status"]!="passed":
        raise ValueError("Supply a passing extended simulation checkpoint")
    out.mkdir(exist_ok=False,parents=True)
    cfg,_,_,_=bias_filter.network(lambda name:(run/name).read_bytes())
    paths=[run/b/'nets.xml' for b in ('Motherboard','Daughterboard')]
    names={}
    _,adc,diodes,drives,_=receiver(*paths,node_map=names)
    for b in ('Motherboard','Daughterboard'):
        for ext in ('kicad_pcb','kicad_sch'):
            rel=Path(b)/(b+'.'+ext)
            assert analog.sha(ROOT/rel)==analog.sha(run/'checkpoint'/rel)
    os.environ['NGSPICE_LIBRARY']=str(ROOT/'.tools/electrical/mount/KiCad/KiCad.app/Contents/Frameworks/libngspice.0.dylib')
    os.environ['SPICE_SCRIPTS']=str(ROOT/'.tools/electrical/spice/share/ngspice/scripts')
    os.environ['SPICE_USERINIT_DIR']=str(ROOT/'.tools/electrical/config/ngspice')
    spice=Spice()
    exe=chain.compile_fixture(out)
    z=np.load(run/'power/short_write-0.npz')
    times=np.r_[0,np.arange(.0009,.014,.000004)]
    wave={n:np.interp(.045+times,z['time_s'],z[k]) for n,k in [('rail','av_V'),('bias','buck_V')]}
    a,b=diodes[1]
    rail,mid,bias=[names[0,n] for n in ('AVDD','VMID','BIAS')]
    watch={n for pair in adc for n in pair}|{a,b,rail,mid,drives[1]}
    cases=[]
    for temp in (25,55):
        raw=(run/'midpoint_noise'/f'{temp}C-ch1.cir').read_text().splitlines()
        deck=raw[:next(i for i,v in enumerate(raw) if v.startswith('.noise'))]
        freq=np.load(run/'midpoint_noise'/f'{temp}C-ch1.npz')['frequency_Hz']
        for variant,r,c in [('fitted',cfg['R409'],1e-6),('R409_1k',cfg['R415'],1e-6),('C53_4u7',cfg['R409'],4.7e-6)]:
            fixed=[v for v in deck if not v.startswith(('Vrail ','Vbias ','C0_C53 '))]
            assert f'C0_C53 {mid} 0 1e-06' in deck
            fixed += [f'C0_C53 {mid} 0 {c}',f'Rcommon feed {bias} {r}',f'Ccommon {bias} 0 {cfg["C407"]}']
            sources=[f'Vrail {rail} 0 {wave["rail"][0]}',f'Vfeed feed 0 {wave["bias"][0]}']
            base=fixed+sources
            grid,psd,_=analog.folded(freq,analog.noise_matrix(base,adc,freq,temp),RATE)
            rng=np.random.default_rng(np.random.SeedSequence(2603).spawn(2)[1])
            noise=chain.make_noise(grid,psd,RATE,N,rng)
            def transient(lines,end,tick):
                spice.run([*lines,'.save '+' '.join(f'v({n})' for n in sorted(watch)),
                           f'.tran .4u {end} 0 {".4u" if tick else "2u"}','.end'])
                t=spice.vector('time')
                assert t[-1]>=end*(1-1e-6)
                data={n:spice.vector(n) for n in watch}
                diff=[data[p]-data[m] for p,m in adc]
                return t,data,analog.filtered_analog(t,diff,tick,RATE),np.array([x[0] for x in diff])
            _,initial,impulse,dc=transient(base+[f'Itrial {b} {a} PULSE(0 5n 31.25u 10n 10n 90n 1)'],.0082,128)
            for case in ('quiet','rail','rail_mid_held','bias','return','input','all','VMID_witness','startup_step'):
                lines=fixed.copy()
                for typ,tag,node,source in zip(('rail','bias'),('Vrail','Vfeed'),(rail,'feed'),sources):
                    if case=='startup_step':
                        # Linearized final 1% of a rail ramp, around the powered operating point.
                        level=wave[typ][0]
                        lines.append(f'{tag} {node} 0 PWL(0 {level*.99} 1m {level*.99} 1.001m {level})')
                    elif case in (typ,'all') or (case=='rail_mid_held' and typ=='rail'):
                        lines.extend(pwl(tag,node,times,wave[typ]))
                    else: lines.append(source)
                if case in ('return','all'):
                    ref=next(i for i,v in enumerate(lines) if v.startswith('C1_C101 '))
                    assert lines[ref].split()[2]=='0'
                    lines[ref]=lines[ref].replace(' 0 ',' localreturn ')
                    lines+=['Rshared localreturn 0 .020','Iedge 0 localreturn PULSE(0 .040 1m 10n 10n 2u 1)']
                if case in ('input','all'):
                    lines+=['Vselect edge 0 PULSE(0 3.3 1m 8n 8n 300u 1)',
                            f'Cupper edge {diodes[0][0]} .30f',f'Clower edge {a} .30f']
                if case=='rail_mid_held':
                    lines.append(f'Vclamp {mid} 0 {initial[mid][0]:.14g}')
                if case=='VMID_witness':
                    lines.append(f'Ivmid 0 {mid} PULSE(0 .0001 1m 10n 10n 2u 1)')
                t,data,pulse,_=transient(lines,.200,0)
                row=dict(temp_C=temp,variant=variant,source=case,
                         reverse_bias_V=float(data[b][0]-data[a][0]),
                         VMID_peak_shift_mV=float(np.max(abs(data[mid]-data[mid][0]))*1000),
                         cathode_peak_shift_mV=float(np.max(abs(data[b]-data[b][0]))*1000),
                         rear_CSA_rail_margin_V=float(min(data[drives[1]].min(),(data[rail]-data[drives[1]]).min())))
                if case=='startup_step':
                    for label,node in [('VMID',mid),('cathode',b)]:
                        excursion=data[node]-data[node][-1]
                        outside=np.where(abs(excursion)>.01*abs(excursion[0]))[0]
                        row[label+'_settle_ms']=float(1000*(t[outside[-1]+1]-.001)) if len(outside) else 0.
                else:
                    volts=noise+dc
                    for i,start in enumerate(range(32,N,RATE//20)):
                        # Four subframe phases at one quarter of the OSR.
                        w=pulse[:,(i%4)*32::128].T
                        size=min(len(w),N-start)
                        volts[start:start+size]+=w[:size]
                    row.update(evaluate(exe,out/f'{temp}-{variant}-{case}',volts,impulse,temp))
                    row['writes_in_live_time']=0 if case=='quiet' else sum(
                        s+32<row['live_frames'] for s in range(32,N,RATE//20))
                cases.append(row)
                print(temp,variant,case,flush=True)
    with (out/'metrics.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in cases for k in row)))
        w.writeheader();w.writerows(cases)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extended',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    main(args.extended.resolve(),args.output.resolve())
