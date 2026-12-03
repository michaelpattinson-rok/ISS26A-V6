"""Load four paired operating points into their assigned receiver channels."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

import compare as rear
sys.path.insert(0,str(rear.HERE.parent/'End to end'))
import analog


def read_points(path):
    groups={}
    station_ids={}
    with path.open(newline='') as stream:
        rows=list(csv.DictReader(stream))
    for row in rows:
        if not row['device_id'].strip(): raise ValueError('Enter the physical diode ID for every row')
        case,station=int(row['model_C']),int(row['station'])
        if case not in (25,55) or station not in range(1,5): raise ValueError((case,station))
        device=row['device_id'].strip()
        if not row['instrument_and_run'].strip(): raise ValueError('Enter the instrument and raw run reference')
        if station_ids.setdefault(station,device)!=device: raise ValueError('Station ID changed between temperatures')
        fields=['measured_C','feed_V','diode_V','bias_uncertainty_V','dark_nA','empty_nA',
                'current_uncertainty_nA','cap_pF','cap_uncertainty_pF','lcr_Hz','lcr_mV']
        v={k:float(row[k]) for k in fields}
        if not all(map(math.isfinite,v.values())) or abs(v['measured_C']-case)>1:
            raise ValueError('Use stabilized points within 1 C of the named model corner')
        current=v['dark_nA']-v['empty_nA']
        if current<0 or min(v[k] for k in ('cap_pF','lcr_Hz','lcr_mV','diode_V','feed_V'))<=0 or min(v[k] for k in fields if 'uncertainty' in k)<0:
            raise ValueError('Invalid measurement or unresolved dark current at '+device)
        predicted=v['feed_V']-.00301*current
        tolerance=v['bias_uncertainty_V']+.00301*v['current_uncertainty_nA']
        if abs(predicted-v['diode_V'])>max(tolerance,1e-6):
            raise ValueError('Repeat the capacitance/current pair at the installed bias for '+device)
        group=groups.setdefault(case,{})
        if station in group: raise ValueError('Duplicate station and temperature')
        group[station]=(device,v,current,row['instrument_and_run'].strip())
    if len(set(station_ids.values()))!=4 or not groups or any(set(g)!=set(range(1,5)) for g in groups.values()):
        raise ValueError('Supply four unique diodes per temperature')
    return groups


def solve(run,points):
    names={}
    _,adc,diodes,_,_=rear.receiver(*[run/b/'nets.xml' for b in rear.BOARDS],node_map=names)
    for b in rear.BOARDS:
        for ext in ('kicad_sch','kicad_pcb'):
            rel=Path(b)/(b+'.'+ext)
            assert analog.sha(rear.ROOT/rel)==analog.sha(run/'checkpoint'/rel)
    os.environ['NGSPICE_LIBRARY']=str(rear.KICAD/'Frameworks/libngspice.0.dylib')
    os.environ['SPICE_SCRIPTS']=str(rear.RUNTIME/'spice/share/ngspice/scripts')
    os.environ['SPICE_USERINIT_DIR']=str(rear.RUNTIME/'config/ngspice')
    engine=rear.Spice()
    results=[]
    for temp,group in points.items():
        lines=(run/'midpoint_noise'/f'{temp}C-ch1.cir').read_text().splitlines()
        deck=lines[:next(i for i,v in enumerate(lines) if v.startswith('.noise'))]
        changes={}
        for s,(_,v,current,_) in group.items():
            ch=2*s-1
            changes.update({f'Cd{ch}':v['cap_pF']*1e-12,f'Id{ch}':current*1e-9,
                            f'Gshot{ch}':math.sqrt(2*1.602176634e-19*current*1e-9/(4*analog.K_B*(273.15+temp)*1000))})
        deck=rear.alter(deck,changes)
        freq=np.load(run/'midpoint_noise'/f'{temp}C-ch1.npz')['frequency_Hz']
        grid,cs,_=analog.folded(freq,analog.noise_matrix(deck,adc,freq,temp),32000)
        for s,(dev,v,current,record) in sorted(group.items()):
            ch=2*s-1
            a,b=diodes[ch]
            # Use an ideal DC offset for each branch to reproduce its measured feed at the same reference bias.
            offset=v['feed_V']-5
            branch=f'R0_R{591+10*s} '
            r=next(line for line in deck if line.startswith(branch)).split()
            local=deck.copy()
            pos=next(i for i,line in enumerate(local) if line.startswith(branch))
            local[pos]=' '.join([r[0],'localfeed',*r[2:]])
            local+=[f'Voffset localfeed {r[1]} {offset}']
            p,m=adc[ch]
            engine.run([*local,f'Ihit {b} {a} PULSE(0 5n 31.25u 10n 10n 90n 1)',
                        f'.save v({p}) v({m}) v({a}) v({b})','.tran .2u 3m 0 .2u','.end'])
            t=engine.vector('time')
            assert t[-1]>=.003 and abs(engine.vector(b)[0]-engine.vector(a)[0]-v['diode_V'])<=v['bias_uncertainty_V']+.00301*v['current_uncertainty_nA']+1e-5
            h=analog.filtered_analog(t,[engine.vector(p)-engine.vector(m)],128,32000)[0][:4096].reshape(32,128)
            w=np.vstack([np.zeros_like(h),h])
            density=cs[:,ch,ch].real
            ac=np.trapezoid(density*np.cos(2*np.pi*grid*np.arange(64)[:,None]/32000),grid,axis=1)
            cov=ac[abs(np.arange(64)[:,None]-np.arange(64))]
            sigma=.5/rear.matched_snr(cov,w)
            results.append(dict(device=dev,station=s,channel=ch,model_C=temp,measurement=v,instrument_and_run=record,net_dark_nA=current,
                                rms_mV=1000*np.sqrt(ac[0]),sigma_fC=[min(sigma),max(sigma)]))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extended',type=Path)
    parser.add_argument('measurements',type=Path)
    args=parser.parse_args()
    print(json.dumps(solve(args.extended,read_points(args.measurements)),indent=2))
