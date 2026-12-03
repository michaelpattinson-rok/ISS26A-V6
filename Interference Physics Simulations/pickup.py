"""Bound mutual capacitance from PCB trace geometry and apply sinusoidal interference."""
import csv
from io import StringIO
import subprocess
import sys

import numpy as np

from transport import ROOT

LAYERS={'F.Cu':0.,'In1.Cu':.2,'In2.Cu':1.4,'B.Cu':1.6}


def endpoints(row):
    board=row['Board']
    layer=row['Layer or span'].split('/')
    def point(end,face):
        x,y=float(row[end+' X mm']),float(row[end+' Y mm'])
        depth=LAYERS[face]
        return [x-100,100-y,-depth] if board=='Motherboard' else [x,-.8+depth,70-y]
    return np.array([point('Start',layer[0]),point('End',layer[-1])])


def routed_rows():
    python=ROOT/'.tools/electrical/mount/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3'
    run=subprocess.run([python,'-B',ROOT/'Tools/Electrical/trace_inventory.py'],capture_output=True,text=True,check=True)
    rows=list(csv.DictReader(StringIO(run.stdout)))
    if len({r['UUID'] for r in rows})!=len(rows):
        raise ValueError('Duplicated routing ID')
    return rows


def coupling(sources=None, inventory=None):
    rows=routed_rows()
    # Lump each <=1 mm section at its midpoint. Plane image suppression approximates
    # a driver over a return plane. A fitted multiplier absorbs omitted pad/lead fields.
    def cloud(selected):
        pts=[]; weights=[]
        for r in selected:
            a,b=endpoints(r)
            length=np.linalg.norm(b-a)
            n=max(1,int(np.ceil(length)))
            pts.extend(a+(b-a)*((np.arange(n)+.5)/n)[:,None])
            weights.extend([length/n]*n)
        if not pts: raise ValueError('No copper found for selected net')
        return np.array(pts),np.array(weights)
    sources=sources or [('Motherboard','/SW')]
    targets=[]
    for ch in range(8):
        board='Motherboard' if ch%2 else 'Daughterboard'
        ref=11+ch//2 if ch%2 else 11+10*(ch//2)
        names={f'Net-(D{ref}-A)',f'Net-(U{ref}-IN-)'}
        targets.append((board,names,*cloud(r for r in rows if r['Board']==board and r['Net'] in names)))
    totals={key:np.zeros(8) for key in sources}
    found=set()
    report=[]
    for r in rows:
        key=r['Board'],r['Net']
        if inventory is None and key not in totals: continue
        source,ds=cloud([r])
        caps=[]
        for board,names,victim,dv in targets:
            if key[0]==board and key[1] in names:
                caps.append(0.)
                continue
            distance=np.linalg.norm(source[:,None]-victim[None,:],axis=2)
            caps.append(float(np.sum(8.854*3*.2**2*ds[:,None]*dv[None,:]/
                                     (distance**2+.2**2)**1.5)))
        if key in totals:
            found.add(key)
            totals[key]+=caps
        if inventory is not None:
            report.append([r['Board'],r['Net'],r['UUID'],*caps])
    if found!=set(sources): raise ValueError(f'Missing native sources: {set(sources)-found}')
    if inventory is not None:
        with inventory.open('w') as stream:
            w=csv.writer(stream)
            w.writerow(['board','net','UUID',*[f'CH{i}_fF' for i in range(8)]])
            w.writerows(report)
    return {k:v.tolist() for k,v in totals.items()},len(rows)


def sinusoid(bank,rate,mod,freq,charge_fc,times):
    # Complex convolution of dQ/dt with the sampled response to a 0.5 fC impulse.
    gain=np.zeros(8,complex)
    for ch,q in enumerate(charge_fc):
        h=bank[f'ch{ch}_{rate}']
        angles=2j*np.pi*freq*np.arange(h.shape[1])/mod
        gain+=q*2j*np.pi*freq/mod*(h@np.exp(-angles))/.5
    return (np.exp(2j*np.pi*freq*times)[:,None]*gain).real
