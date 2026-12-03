"""Preserve compact native evidence from completed, hash-matched Electrical runs."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
BOARDS=('Motherboard','Daughterboard')


def keep(out,review,sim):
    dest=out/'Native'
    dest.mkdir(exist_ok=False)
    hashes={}
    def copy(p,name):
        path=dest/name
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,path)
        hashes[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    for run,folder in [(review,'review'),(sim,'simulation')]:
        for name in ('report.json','sources.json'):
            copy(run/name,f'{folder}/{name}')
    for name in ['electrical.log','CAM.log','joint.log','capacity.log','lower fit.log','upright-fit.log']:
        copy(review/name,'review/'+name)
    for name in ('extended.md','regression-inputs.json','receiver.log','noise.log','sweeps.log'):
        copy(sim/name,'simulation/'+name)
    for group in ('power','bias_filter','recovery','interference','midpoint_noise'):
        copy(sim/group/'results.json',f'simulation/{group}/results.json')
    for rel in ('power/short_write-0.npz','power/overload-0.npz','midpoint_noise/25C-ch1.npz',
                'recovery/TI-1450us-ch1-leak10-q250-w1.npz','midpoint_noise/25C-ch1.cir',
                'midpoint_noise/55C-ch1.cir'):
        copy(sim/rel,'simulation/'+rel)
    route=[]
    maps={}
    for board in BOARDS:
        for name in ['erc.json','drc.json','regions.json','nets.xml']:
            copy(review/board/name,board+'/'+name)
        tree=ET.parse(review/board/'nets.xml')
        maps[board]={(p.get('ref'),p.get('pin')):q.get('name').lstrip('/')
                     for q in tree.findall('./nets/net') for p in q.findall('node')}
    mb,up=(maps[b] for b in BOARDS)
    for station in range(1,5):
        for side in (0,1):
            ch=2*(station-1)+side
            ref=str(10+station) if side else str(10*station+1)
            pins=mb if side else up
            detector='D'+ref
            assert pins[detector,'1']==f'Net-({detector}-A)'
            if not side:
                assert pins['U'+ref,'4']==pins[detector,'1']
                assert up['J1',str(ch+1)]==mb['J2',str(ch+1)]==f'OUT{station}A'
            ap,an=[next(pin for (r,pin),net in mb.items() if r=='U6' and net==f'AIN{ch}{sign}') for sign in 'PN']
            route.append(dict(station=station, board=BOARDS[0 if side else 1], landing=detector,
                physical_pins=[1,2 if side else 3], diode_nets=[pins[detector,'1'],pins[detector,'2' if side else '3']],
                first_amp='U'+ref,first_output=pins['U'+ref,'1'], seam=None if side else ch+1,
                motherboard_shaper=f'U{station}'+('B' if side else 'A'),adc=ch,
                ADC_U6_pins_P_N=[ap,an],rate_family_us=22 if side else 10))
    assert 'unconnected' in mb['J1','17'] and mb['J2','17']==up['J1','17']=='CAL'
    (dest/'routes.json').write_text(json.dumps(route,indent=2)+'\n')
    # Layout images use the native front or physical underside convention.
    previews=[('Motherboard','front','Motherboard, front'),('Motherboard','underside','Motherboard, underside'),
              ('Daughterboard','front','Upright, front'),('Daughterboard','underside','Upright, underside'),
              ('Motherboard','S1-input-feedback-front','Station 1 lower input'),
              ('Daughterboard','S1-input-feedback-underside','Station 1 upper input, underside'),
              ('Motherboard','joint-front','Motherboard solder joint'),('Daughterboard','joint-front','Upright solder joint')]
    font=ImageFont.load_default(size=21)
    image=Image.new('RGB',(1500,4*337),(249,249,247))
    painter=ImageDraw.Draw(image)
    for i,(board,name,label) in enumerate(previews):
        x,y=i%2*750,i//2*337
        pic=Image.open(review/board/(name+'.png')).convert('RGB')
        pic.thumbnail((735,292),Image.Resampling.LANCZOS)
        image.paste(pic,(x+(750-pic.width)//2,y+36+(292-pic.height)//2))
        painter.text((x+12,y+5),label,font=font,fill='#172b38')
    image.save(dest/'Boards.jpg',quality=91)
    (dest/'files.json').write_text(json.dumps({'source_runs':[str(p.relative_to(ROOT)) for p in (review,sim)],
                                              'sha256':hashes},indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    keep(*(Path(p).resolve() for p in sys.argv[1:]))
