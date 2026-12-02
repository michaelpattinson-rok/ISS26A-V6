"""Check the separate loading operations and driver approaches in Fusion."""
import json
from pathlib import Path
import sys

import adsk.core as core
import adsk.fusion as fusion

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 1'/'Source')]
from fit_sweeps import Entry, motion, position
from geometry import BREP, STATIONS, cylinder, lateral, vertical
import stations

def run(_):
    app=core.Application.get()
    manager=app.importManager
    doc=manager.importToNewDocument(
        manager.createFusionArchiveImportOptions(str(REV/'V6 Rev 2 Mechanical.f3d')))
    try:
        root=fusion.Design.cast(app.activeProduct).rootComponent
        components={occ.component.name:[
            Entry(b.name,BREP.copy(b),occ.component.name) for b in occ.bRepBodies if b.isSolid
        ] for occ in root.occurrences}
        fits=[]
        def check(label,moving,fixed,direction,distances,exact=True):
            if not moving or not fixed:
                raise ValueError(f'Empty fit check {label}')
            result=motion(label,app,moving,fixed,direction,distances,exact)
            fits.append(result)
            (WORK/'motions.json').write_text(json.dumps(fits,indent=2))
            print(label,result['collision_count'],result['collisions'][:1])

        base=components['Shared lower holder']
        mother=components['Motherboard populated']
        upright=components['Daughterboard populated']
        shutter=components['Solder access shutter']
        heads=components['M2 sleeves screws and captive nuts']
        restraint=components['Removable upper restraint']
        shells=[components[f'Inverted tower {i}'] for i in (1,2)]
        contents={-1:[],1:[]}
        lateral_offsets=[i/4 for i in range(89)]
        for st,x,s,t in STATIONS:
            frame=components[f'{st} Bottom loaded optical frame']
            yoke=components[f'{st} Coupon yoke' if t else '4 Open control yoke']
            keeper=components[f'{st} FDS1010 sliding keeper']
            lower=components[f'{st} FDS1010 formed']
            upper=components[f'{st} FDS100 formed']
            metal=components[f'{st} Captive keeper and coupon hardware']
            ceramic=[b for b in lower if b.name.startswith(('Ceramic','10 mm'))]
            upper_case=[b for b in upper if b.name.startswith(('TO-5','3.6 mm'))]
            d=stations.lead_end(x)
            stock_leads=[Entry('Unformed FDS1010 lead',cylinder(
                (x+7.4*d,s*yy,9.25),(x+(7.4+69.3)*d,s*yy,9.25),.35)) for yy in (8.05,13.05)]
            check(f'{st} FDS1010 slide with straight leads',ceramic+stock_leads,frame,
                  (0,s,0),lateral_offsets)
            check(f'{st} Keeper slide',keeper,ceramic+frame,(0,s,0),lateral_offsets[:38])
            check(f'{st} FDS100 vertical seating',upper_case,frame,(0,0,1),lateral_offsets[:60])
            fixed=frame+keeper+ceramic+upper_case+[b for b in metal if b.name.startswith('M2 x 4 keeper')]
            nuts=[b for b in metal if b.name.endswith(' nut')]
            sample=components[f'{st} Rounded coupon {t:.4f} mm'] if t else []
            if sample:
                check(f'{st} Rounded coupon into yoke',sample,yoke+nuts,(0,s,0),lateral_offsets)
            for i,(xx,z) in enumerate(stations.ears(x),1):
                check(f'{st} Arm {i} side loading nut',nuts[i-1:i],yoke,(1 if xx>x else -1,0,0),
                      lateral_offsets[:29])
            check(f'{st} Loaded yoke into station frame',yoke+nuts+sample,fixed,(0,s,0),lateral_offsets)
            side_shell=shells[0 if s<0 else 1]
            for i,(xx,z) in enumerate(stations.ears(x),1):
                button=19.04 if i==1 else 18.62
                tool=Entry('Hex key clearance',lateral(xx,*sorted((s*(button+1.1),s*29)),z,.90))
                check(f'{st} Arm {i} screwdriver', [tool],side_shell+frame+yoke,(0,s,0),[0,.5,1,3],False)
            other_parts=[b for n,parts in components.items() if n.startswith(f'{st} ')
                         and ('comb' in n or 'tape seal' in n) for b in parts]
            station=frame+keeper+yoke+sample+lower+upper+other_parts
            station+=[b for b in metal if not b.name.startswith(('Arm 1 M2','Arm 2 M2'))]
            contents[s].extend(station)
        vertical_offsets=[0,.15,.25]+[i*.5 for i in range(1,62)]
        for side,part in zip((-1,1),shells):
            check(f'Tower {1 if side<0 else 2} vertical loading over frames and boards',
                  part,contents[side]+mother+upright+base,(0,0,1),vertical_offsets,False)
        check('Shutter side loading',shutter,mother+base+shells[0]+contents[-1],(0,-1,0),lateral_offsets)
        obstacle=mother+upright+base+shells[0]+shells[1]+contents[-1]+contents[1]
        check('Offset upper restraint drop',[position(b,(0,.65,0)) for b in restraint],
              obstacle,(0,0,1),vertical_offsets,False)
        check('Upper restraint slides against upright',restraint,obstacle,(0,1,0),
              [i*.05 for i in range(14)],False)
        all_moving=obstacle+heads+shutter+restraint
        for label in ('Distal end cap','Processor end cover'):
            check(label+' at installed pose',all_moving,components[label],(0,0,0),[0],False)
        print(f'{len(fits)} operations screened with {sum(f["collision_count"] for f in fits)} hits')
    finally:
        doc.close(False)
