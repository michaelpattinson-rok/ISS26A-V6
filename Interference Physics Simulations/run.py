"""Couple GCR transport, pickup, native circuit responses and MicroLab file recovery."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from transport import ROOT, simulate
from pickup import coupling, sinusoid
from field import solve

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'Verification/Electrical/End to end'))
import noisy_chain as chain
import analog

RATE=32000


def run(config, out, work, engine="geant4"):
    c=json.loads(config.read_text())
    if c.get('guide_material','Al') not in ('Al','polymer'): raise ValueError('Unknown guide material')
    if not (1<=c['seconds']<=120 and c['bits'] in (16,24) and c['temperature_C'] in (25,55)):
        raise ValueError('Use 1 through 120 seconds, 16 or 24 bits and a supported temperature')
    if not 0<c['field_Hz']<analog.MOD/2 or not 0<c['write_Hz']<=RATE or c['intensity_per_cm2_sr_s']<0:
        raise ValueError('Invalid excitation frequency or intensity')
    weights=np.asarray([row[3] for row in c['species']])
    low,high=c['energy_MeV_per_nucleon']
    if (low<=0 or high<=low or c['spectral_index']==1 or not np.isclose(sum(weights),1)
        or min(weights)<0 or min(c['active_um_upper_lower'])<=0
        or any(q<0 or q>1 for q in c['collection_fraction'])
        or c['surrounding_al_g_cm2']<0 or min(c['field_grid_mm'])<=0):
        raise ValueError('Invalid spectrum, materials or mesh')
    if out.exists(): raise FileExistsError(out)
    particle_seed,noise_seed=np.random.SeedSequence(c['seed']).spawn(2)
    rng=np.random.default_rng(noise_seed)
    transport_meta={'engine':engine}
    if engine=='geant4':
        payload=work/'transport.json'
        with (work/'geant.log').open('w') as log:
            status=subprocess.run([sys.executable,'-B',HERE/'geant_transport.py',config,payload],stdout=log,stderr=subprocess.STDOUT)
        if status.returncode:
            raise RuntimeError((work/'geant.log').read_text()[-4000:])
        result=json.loads(payload.read_text())
        n,truth=result.pop('primaries'),result.pop('truth')
        incident=result.pop('incident')
        secondary=result.pop('secondary')
        transport_meta.update(result)
    else:
        n,truth=simulate(c,np.random.default_rng(particle_seed))
    drivers=c.get('additional_net_tones',[])
    keys=[(d['board'],d['net']) for d in drivers]
    if any(not 0<d['Hz']<analog.MOD/2 for d in drivers): raise ValueError('Tone exceeds model bandwidth')
    caps,tracks=coupling([('Motherboard','/SW'),*keys],work/'trace_coupling.csv')
    temp=c['temperature_C']
    bank=np.load(work/f'model-{temp}.npz')
    frames=int(c['seconds']*RATE)
    times=np.arange(frames)/RATE
    v=chain.make_noise(bank[f'f{RATE}'],bank[f'cs{RATE}'],RATE,frames,rng)+bank['adc_dc_V']
    for _,time,_,_,ch,_,_,charge in truth:
        ticks=int(time*analog.MOD)
        start,phase=divmod(ticks,analog.MOD//RATE)
        pulse=chain.template(bank[f'ch{ch}_{RATE}'],phase,analog.MOD//RATE)
        size=min(len(pulse),frames-start)
        v[start:start+size]+=pulse[:size]*charge/.5
    fields=[solve(c,p) for p in c['field_grid_mm']]
    penetrated=np.array(fields[-1]['relative_projected_field'])
    external=np.tile(c['lead_effective_mm'],4)*c['external_field_V_m']*(abs(penetrated)+c['shield_voltage_fraction'])*c['lead_stray_pF']
    v+=sinusoid(bank,RATE,analog.MOD,c['field_Hz'],external,times)
    # Faraday voltage around the lead and return loop drives detector capacitance.
    b_charge=np.tile(c['detector_pF'],4)*1e3*2*np.pi*c['field_Hz']*c['magnetic_uT']*1e-6*np.tile(c['loop_mm2'],4)*1e-6
    v+=sinusoid(bank,RATE,analog.MOD,c['field_Hz'],b_charge,times+.25/c['field_Hz'])
    v+=sinusoid(bank,RATE,analog.MOD,1.1e6,np.array(caps['Motherboard','/SW'])*c['buck_fundamental_V'],times)
    for d,key in zip(drivers,keys):
        v+=sinusoid(bank,RATE,analog.MOD,d['Hz'],np.array(caps[key])*d['peak_V'],times)
    for i,start in enumerate(range(RATE//4,frames,round(RATE/c['write_Hz']))):
        w=bank[f'write_{RATE}'][:,i%4::4].T
        size=min(len(w),frames-start)
        v[start:start+size]+=w[:size]*c['write_scale']
    codes=np.clip(np.rint(v*chain.COUNTS_PER_V),-2**23,2**23-1).astype(np.int32)
    if c['bits']==16: codes &= ~255
    marker=np.zeros(frames,dtype=np.uint8)
    marker[RATE//2::RATE]=1
    out.mkdir(parents=True,exist_ok=False)
    (out/'trace_coupling.csv').write_bytes((work/'trace_coupling.csv').read_bytes())
    np.savez_compressed(out/'adc.npz',codes=codes,markers=marker,rate_Hz=RATE)
    if engine=='geant4':
        with gzip.open(out/'primaries.csv.gz','wt') as stream:
            w=csv.writer(stream)
            w.writerow(['primary','time_s','species','MeV_u','dx','dy','dz','start_x_mm','start_y_mm','start_z_mm'])
            w.writerows(incident)
        with (out/'secondary.csv').open('w') as stream:
            w=csv.writer(stream)
            w.writerow(['primary','channel','secondary_ionizing_MeV'])
            w.writerows(secondary)
    (out/'scenario.json').write_text(json.dumps(c,indent=2)+'\n')
    with (out/'truth.csv').open('w') as stream:
        w=csv.writer(stream);w.writerow(['primary','time_s','species','incident_MeV_u','channel','silicon_mm','deposit_MeV','charge_fC']);w.writerows(truth)
    wire=work/'adc.bin'
    chain.pack(wire,codes,marker,c['bits'],'')
    exe=chain.compile_fixture(work)
    p=subprocess.run([exe,wire,out,str(RATE),str(c['bits']),'13601','131072',str(temp)],check=True,text=True,capture_output=True)
    capture=json.loads(p.stdout)
    events,index=chain.index(out,'both')
    live=capture['stop']
    assert live==index['accepted_frames'] and 0<live<=frames
    if live<frames:
        assert capture['stop_reason']==1 and index['gaps'], (capture,index)
    else:
        assert capture['stop_reason']==0
    windows=0
    for path in (out/'card').rglob('*.BIN'):
        for kind,_,_,frame,payload in chain.replay.scan_card(path):
            if kind in (1,2):
                np.testing.assert_array_equal(chain.wavecodes(chain.replay.decode_wave(kind,payload)),codes[frame-32:frame+32])
                windows+=1
    assert windows==capture['windows']
    metrics=[]
    for ch in range(8):
        targets=sorted(int(t*RATE) for _,t,_,_,cc,_,_,q in truth if cc==ch and q>0)
        eligible_targets=[f for f in targets if f+6<live]
        crosses={f for f,m,_,_,s in events if s=='crossing' and m&(1<<ch)}
        matches=0
        for f in eligible_targets:
            eligible=sorted(x for x in crosses if f<=x<=f+6)
            if eligible:
                crosses.remove(eligible[0]); matches+=1
        metrics.append(dict(channel=ch,deposits=len(targets),live_deposits=len(eligible_targets),matched=matches,unmatched_crossings=len(crosses)))
    summary=dict(transport=transport_meta,electrostatic=fields,primaries=n,tracks_and_vias=tracks,buck_coupling_fF=caps['Motherboard','/SW'],adc_clipped_samples=int((abs(v)>=analog.VREF).sum()),channels=metrics,capture=capture,recovered=index,verified_windows=windows)
    (out/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(n,'primaries;',len(truth),'deposits;',windows,'verified waveform windows')
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extended',type=Path,help='Completed ee simulate --extended directory')
    parser.add_argument('output',type=Path,help='New directory for both exports and truth')
    parser.add_argument('--scenario',type=Path,default=HERE/'scenario.json')
    parser.add_argument('--transport',choices=('geant4','straight'),default='geant4')
    args=parser.parse_args()
    extended=args.extended.resolve()
    status=json.loads((extended/'report.json').read_text())
    if status['exit_status'] or status['results']['extended summary']['status']!='passed':
        parser.error('Supply a successful extended simulation')
    with tempfile.TemporaryDirectory(dir=ROOT/'.tools/electrical/tmp') as tmp:
        work=Path(tmp)
        provenance=analog.model(extended,work,rates=(RATE,))
        run(args.scenario,args.output.resolve(),work,args.transport)
        (args.output/'input_hashes.json').write_text(json.dumps(provenance['input_sha256'],indent=2)+'\n')
