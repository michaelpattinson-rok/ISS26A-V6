"""Build detector impulses and correlated sampled noise from the two staged V6 netlists."""
from pathlib import Path
import hashlib
import json
import os
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MOD = 4096000
ADC_RMS = {4000: 5.35e-6, 16000: 10.68e-6, 32000: 21.31e-6}
VREF = 1.2
K_B = 1.380649e-23


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number(word):
    suffix = {'p':1e-12, 'n':1e-9, 'u':1e-6, 'm':1e-3, 'k':1e3, 'meg':1e6}
    m = re.fullmatch(r'([-+\d.eE]+)([a-z]*)', word)
    if not m or (m[2] and m[2] not in suffix):
        raise ValueError(f'unsupported SPICE value {word}')
    return float(m[1])*suffix.get(m[2],1)


def noise_matrix(lines, adc, freq, temperature):
    """Adjoint AC solve for all resistor noise ports, including the deck's amplifier and shot noise ports."""
    names = {}
    def node(name):
        if name == '0':
            return -1
        if name not in names:
            names[name] = len(names)
        return names[name]
    dc, cap, noise = [], [], []
    def stamp(target, i, j, v):
        if i >= 0 and j >= 0:
            target.append((i,j,v))
    for line in lines[1:]:
        if line.startswith('.'):
            continue
        tag, a, b, *params = line.split()
        kind = tag[0].upper()
        a, b = node(a), node(b)
        if kind in ('R', 'C'):
            v = number(params[0])
            target = cap if kind=='C' else dc
            g = v if kind=='C' else 1/v
            for i,sign in ((a,1),(b,-1)):
                stamp(target,i,a,sign*g)
                stamp(target,i,b,-sign*g)
            if kind=='R':
                noise.append((a,b,np.sqrt(4*K_B*(273.15+temperature)*g)))
        elif kind in ('V','E'):
            branch=node('@'+tag)
            for i,sign in ((a,1),(b,-1)):
                stamp(dc,i,branch,sign)
                stamp(dc,branch,i,sign)
            if kind=='E':
                gain=number(params[2])
                stamp(dc,branch,node(params[0]),-gain)
                stamp(dc,branch,node(params[1]),gain)
        elif kind=='G':
            p,m=node(params[0]),node(params[1])
            gm=number(params[2])
            for i,sign in ((a,1),(b,-1)):
                stamp(dc,i,p,sign*gm)
                stamp(dc,i,m,-sign*gm)
        elif kind!='I':
            raise ValueError(f'unsupported element {tag}')
    size=len(names)
    def matrix(entries):
        row,col,val = zip(*entries)
        result = np.zeros((size,size))
        np.add.at(result,(row,col),val)
        return result
    a, c = matrix(dc), matrix(cap)
    observe=np.zeros((size,8),dtype=complex)
    for ch,(p,m) in enumerate(adc):
        observe[node(p),ch]=1
        observe[node(m),ch]=-1
    positive,negative,amplitude = zip(*noise)
    spectra=np.empty((len(freq),8,8),complex)
    for i,f in enumerate(freq):
        adj=np.linalg.solve((a+(2j*np.pi*f)*c).T,observe)
        # Ground is the extra zero row indexed by -1.
        v=np.vstack((adj,np.zeros((1,8))))
        transfer=((v[list(positive)]-v[list(negative)])*np.array(amplitude)[:,None]).T
        spectra[i]=transfer@transfer.conj().T
    return spectra


def folded(freq, spectra, rate):
    grid=np.linspace(0,rate/2,1025)
    cs=np.zeros((len(grid),8,8),complex)
    skipped=0.
    # The modulator images around integer multiples of 4.096 MHz also pass.
    kmax=int(np.ceil(freq[-1]/rate))
    for k in range(-kmax,kmax+1):
        signed=grid+k*rate
        f=abs(signed)
        alias=(f+MOD/2)%MOD-MOD/2
        weight=(np.sinc(alias/rate)/np.sinc(alias/MOD))**6
        weight[f>freq[-1]]=0
        if weight.max()<1e-12:
            skipped+=float(weight.max())
            continue
        hi=np.clip(freq.searchsorted(f),1,len(freq)-1)
        lo=hi-1
        frac=np.clip((f-freq[lo])/(freq[hi]-freq[lo]),0,1)[:,None,None]
        values=spectra[lo]*(1-frac)+spectra[hi]*frac
        if k<0:
            values=values.conj()
        cs+=weight[:,None,None]*values
    diag=np.arange(8)
    cs[:,diag,diag]+=ADC_RMS[rate]**2/(rate/2)
    covariance=np.trapezoid(cs.real,grid,axis=0)
    omitted_bound=skipped*np.max(spectra.diagonal(axis1=1,axis2=2).real,axis=0)*(rate/2)
    assert np.max(omitted_bound/covariance.diagonal())<1e-5
    return grid,cs,float(np.max(omitted_bound/covariance.diagonal()))


def filtered_analog(t, differential, start_tick, rate):
    fine=np.arange(0,t[-1]*MOD,dtype='int64')/MOD
    osr=MOD//rate
    out=[]
    for v in differential:
        sampled=np.interp(fine,t,v)-v[0]
        for _ in range(3):
            acc=np.r_[0.,np.cumsum(sampled)]
            sampled=acc[1:].copy()
            sampled[osr:]-=acc[1:-osr]
            sampled/=osr
        out.append(sampled[start_tick:])
    return np.asarray(out)


def model(run, cache, rates=(4000,32000)):
    native = run/'checkpoint/Tools'
    sys.path.insert(0,str(native))
    from check_receiver_spice import Spice,receiver
    xml=[run/b/'nets.xml' for b in ('Motherboard','Daughterboard')]
    names={}
    base,adc,diodes,drives,cal=receiver(*xml,node_map=names)
    app=ROOT/'.tools/electrical/mount/KiCad/KiCad.app/Contents'
    os.environ['NGSPICE_LIBRARY']=str(app/'Frameworks/libngspice.0.dylib')
    os.environ['SPICE_SCRIPTS']=str(ROOT/'.tools/electrical/spice/share/ngspice/scripts')
    spice=Spice()
    signatures={str(p.relative_to(run)):sha(p) for p in xml}
    for board in ('Motherboard','Daughterboard'):
        for suffix in ('kicad_sch','kicad_pcb'):
            rel=Path(board)/(board+'.'+suffix)
            assert sha(ROOT/rel)==sha(run/'checkpoint'/rel), f'stale {rel}'
            signatures[str(rel)]=sha(ROOT/rel)
    manifest = {'input_sha256':signatures,'conditions':{}}
    for temp in (25,55):
        diagfiles=[run/'midpoint_noise'/f'{temp}C-ch{ch}.npz' for ch in (0,1)]
        deck_path=run/'midpoint_noise'/f'{temp}C-ch1.cir'
        for p in [deck_path,*diagfiles]:
            signatures[str(p.relative_to(run))]=sha(p)
        lines=deck_path.read_text().splitlines()
        cut=next(i for i,s in enumerate(lines) if s.startswith('.noise'))
        assert lines[cut].startswith(f'.noise V({adc[1][0]},{adc[1][1]}) ')
        deck=lines[:cut]
        # These networks must come from the staged sheets, including shared bias and VMID.
        required=[s for s in base if s.startswith(('C0_','C1_','R0_','R1_','Vrail ','Vbias '))]
        assert all(s in deck for s in required)
        freq=np.load(diagfiles[0])['frequency_Hz']
        cs=noise_matrix(deck,adc,freq,temp)
        errors=[]
        for ch,p in enumerate(diagfiles):
            with np.load(p) as z:
                np.testing.assert_array_equal(freq,z['frequency_Hz'])
                ref=z['analog_V_per_sqrtHz']
            errors.append(float(np.max(abs(np.sqrt(cs[:,ch,ch].real)/ref-1))))
        # Independent ngspice check with a complex, frequency-dependent sum of two output channels.
        p0,n0=adc[0];p1,n1=adc[1]
        tau=1/(2*np.pi*7000)
        spice.run([*deck,f'Etap0 tap0 0 {p0} {n0} 1',f'Etap1 tap1 0 {p1} {n1} 1',
                   'Gtapin 0 taplp tap1 0 1','Gtapout taplp 0 taplp 0 1',f'Ctap taplp 0 {tau}',
                   'Esum sum tap0 taplp 0 1','.noise V(sum) Vcommand dec 180 1 20meg','.end'])
        assert spice.lib.ngSpice_Command(b'setplot noise1')==0
        h=1/(1+2j*np.pi*freq*tau)
        predicted=cs[:,0,0].real+abs(h)**2*cs[:,1,1].real+2*np.real(cs[:,0,1]*h.conj())
        errors.append(float(np.max(abs(np.sqrt(predicted)/spice.vector('onoise_spectrum')-1))))
        assert max(errors)<.003,errors
        out={}; meta={'noise_density_max_relative_error_CH0_CH1_complex_sum':errors,'rates':{}}
        for rate in rates:
            grid,fold,omitted=folded(freq,cs,rate)
            out[f'f{rate}'],out[f'cs{rate}']=grid,fold
            cov=np.trapezoid(fold.real,grid,axis=0)
            meta['rates'][str(rate)]={'rms_mV':(1000*np.sqrt(cov.diagonal())).tolist(),
                                      'max_omitted_noise_power_fraction':omitted,
                                      'zero_lag_correlation':(cov/np.sqrt(np.outer(cov.diagonal(),cov.diagonal()))).tolist()}
        def simulate(tag, circuit, tick, end, write=False):
            probes={s for pair in adc for s in pair}|set(drives)
            spice.run([*circuit,'.save '+' '.join(f'v({v})' for v in sorted(probes)),
                       f'.tran .4u {end} 0 {"2u" if write else ".4u"}','.end'])
            t=spice.vector('time')
            assert t[-1]>=end*(1-1e-6)
            diff=[spice.vector(p)-spice.vector(n) for p,n in adc]
            if tag=='ch0':
                out['adc_dc_V']=np.asarray([v[0] for v in diff])
                meta['first_stage_dc_V']=[float(spice.vector(n)[0]) for n in drives]
            for rate in rates:
                wave=filtered_analog(t,diff,tick,rate)
                # Four uniform write phases suffice for this imposed periodic load.
                out[f'{tag}_{rate}']=wave[:,::(MOD//rate//4)].copy() if write else wave
        for ch,(anode,cathode) in enumerate(diodes):
            simulate(f'ch{ch}',[*deck,f'Iphysical {cathode} {anode} PULSE(0 5n 31.25u 10n 10n 90n 1)'],128,.0082)
        power=run/'power/short_write-0.npz'
        signatures[str(power.relative_to(run))]=sha(power)
        with np.load(power) as z:
            # Retain a settled pre-write millisecond. The write starts at 46 ms in this named case.
            t=np.r_[0,np.arange(0.0009,.013501,.000004)]
            rail_deck=[l for l in deck if not l.startswith(('Vrail ','Vbias '))]
            for tag,net,key in [('Vrail','AVDD','av_V'),('Vbias','BIAS','bias_V')]:
                volts=np.interp(.045+t,z['time_s'],z[key])
                lines=[f'{tag} {names[0,net]} 0 PWL(']
                for j in range(0,len(t),12):
                    lines.append('+ '+' '.join(f'{x:.11g} {y:.12g}' for x,y in zip(t[j:j+12],volts[j:j+12])))
                rail_deck+=lines+['+ )']
        simulate('rails',rail_deck,0,.200,write=True)
        stressed=[]
        for line in rail_deck:
            if line.startswith('C1_C101 '):
                fields=line.split()
                assert '0' in fields[1:3] and diodes[0][1] in fields[1:3]
                fields[fields.index('0')]='localreturn'
                line=' '.join(fields)
            stressed.append(line)
        stressed+=['Rshared localreturn 0 .020','Iedge 0 localreturn PULSE(0 .040 1m 10n 10n 2u 1)',
                   'Vselect edge 0 PULSE(0 3.3 1m 8n 8n 300u 1)',
                   f'Cupper edge {diodes[0][0]} .30f',f'Clower edge {diodes[1][0]} .30f']
        simulate('write',stressed,0,.200,write=True)
        for rate in rates:
            amp=np.array([out[f'ch{ch}_{rate}'][ch].max() for ch in range(8)])
            assert min(amp)>0
            assert all(np.max(abs(out[f'ch{ch}_{rate}']),axis=1).argmax()==ch for ch in range(8))
            tail=float(np.max(np.abs(out[f'write_{rate}'][:,-4:]))*1000)
            assert tail<.05, (rate,tail)
            meta['rates'][str(rate)].update(
                write_tail_max_mV=tail, half_fC_peak_mV=(amp*1000).tolist(),
                rail_only_peak_equiv_fC=(.5*np.max(abs(out[f'rails_{rate}']),axis=1)/amp).tolist(),
                assumed_write_peak_equiv_fC=(.5*np.max(abs(out[f'write_{rate}']),axis=1)/amp).tolist(),
                pulse_tail_max_fraction=max(float(np.max(abs(out[f'ch{ch}_{rate}'][:,-1]))/amp[ch]) for ch in range(8)))
        np.savez(cache/f'model-{temp}.npz',**out)
        manifest['conditions'][str(temp)] = meta
    return manifest
