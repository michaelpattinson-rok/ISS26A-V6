"""Full joined network .noise integration with independent white noise ports."""
import math
import re
from pathlib import Path
import numpy as np
from bench import BASE as source, ADC as adc, DIODES as diodes, CAL as cal, Spice, RUN, save, provenance

K=1.380649e-23
E=1.602176634e-19
OSR=128
RATE=32000
FM=RATE*OSR
rail=next(v.split()[1] for v in source if v.startswith("Vrail "))
gains=re.compile(r'G(a[01]U\d+|sU\d+[01]) 0 pole\S+ \S+ \S+ 1')
spice=Spice()
whiteR=1000

def deck(temp,upper_c,lower_c,upper_n,lower_n,mode):
    lines=['independent .noise from current V6 XML','.options reltol=1e-5 abstol=1e-13 vntol=1e-9',f'.temp {temp}']
    passives=[]
    additions=[]
    removed=set()
    white=math.sqrt(4*K*(temp+273.15)*whiteR)
    if mode!='thermal':
        for line in source:
            match=gains.fullmatch(line)
            if not match:
                continue
            tag=match[1]
            g,zero,pole,vplus,vminus,gm=line.split()
            first=tag.startswith('a')
            enc,inc=(4.5e-9,4e-15) if first else (7e-9,.6e-15)
            removed.add(g)
            additions.extend((f'Renv{tag} env{tag} 0 {whiteR}',f'Rini{tag} ini{tag} 0 {whiteR}',
                              f'Evol{tag} plu{tag} {vplus} env{tag} 0 {enc/white:.9g}',
                              f'Gcur{tag} 0 {vminus} ini{tag} 0 {inc/white:.9g}',
                              f'{g} {zero} {pole} plu{tag} {vminus} {gm}'))
    for line in source:
        if line.split()[0] not in removed:
            passives.append(line)
    lines+=passives+additions
    lines.append(f'Vcommand {cal} 0 DC 0 AC 1')
    for i,(a,k) in enumerate(diodes):
        cj=lower_c if i%2 else upper_c
        dark=lower_n if i%2 else upper_n
        lines.extend((f'Cd{i} {k} {a} {cj}p',f'Id{i} {k} {a} {dark}n'))
        if mode!='thermal' and dark:
            shot=math.sqrt(2*E*dark*1e-9)
            lines.extend((f'Rshot{i} sh{i} 0 {whiteR}',f'Gshot{i} {k} {a} sh{i} 0 {shot/white:.9g}'))
    return lines

def one(prefix,i,points,tag):
    p,n=adc[i]
    netlist=prefix+[f'.noise V({p},{n}) Vcommand dec {points} 1 20meg','.end']
    Path(tag+'.cir').write_text('\n'.join(netlist)+'\n')
    spice.run(netlist)
    # A fresh run produces noise1 (spectral densities) and noise2 (totals).
    assert spice.lib.ngSpice_Command(b'setplot noise1')==0
    f=spice.vector('frequency')
    v=spice.vector('onoise_spectrum')
    d=(f+FM/2)%FM-FM/2
    sinc=(np.sinc(d/RATE)/np.sinc(d/FM))**3
    q=v*v*abs(sinc)**2
    rms=math.sqrt(np.trapezoid(q,f))
    low=math.sqrt(np.trapezoid(q[f<=100],f[f<=100]))
    np.savez_compressed(tag,frequency_Hz=f,analog_V_per_sqrtHz=v,filtered_V2_per_Hz=q)
    return rms*1000


def main():
    log=(RUN/'noise.log').read_text()
    analytic=[float(re.search(rf"  {dark} nA: ([\d.]+) mV RMS",section)[1])
              for dark,section in zip((1,10),log.split("FDS100,",1)[1].split("FDS1010,",1))]
    results=[]
    for T,cu,cl,iu,il in [(25,24,375,1,10),(55,48,750,20,600)]:
        full=deck(T,cu,cl,iu,il,'full')
        muted=[line.rsplit(' ',1)[0]+' 0' if line.startswith('EvolsU50 ') else line for line in full]
        assert sum(a!=b for a,b in zip(full,muted))==1
        for ch in (0,1):
            tag=f'{T}C-ch{ch}'
            total=one(full,ch,180,tag)
            coarse=one(full,ch,90,tag+'-coarse')
            quiet=one(muted,ch,180,tag+'-muted')
            assert total>quiet>0 and abs(coarse/total-1)<.002
            row={'channel':ch,'temperature_C':T,'detector_pF':[cu,cl][ch],'leakage_nA':[iu,il][ch],
                 'joined_mV_RMS':total,'U5A_muted_mV_RMS':quiet,'U5A_mV_RMS':math.sqrt(total**2-quiet**2)}
            if T==25:
                row.update(analytical_mV_RMS=analytic[ch],joined_to_analytical_ratio=total/analytic[ch])
                # Published independent full vs stiff-reference nominal estimates differ by <10%.
                assert abs(total/analytic[ch]-1)<.10
            results.append(row)
    save('results.json',dict(provenance(),cases=results,band_Hz=[1,20e6],
         model='Earlier joined V6 white-noise deck, including U5A and native resistors. Analytical white-noise reference integrates to 2.048 MHz with stiff references.'))
main()
