"""Screen enclosure travel and direct nominal light paths on the Fusion tessellation."""
from itertools import product
import json
from pathlib import Path
import sys

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
import guide_mesh
from light import obstructed, scene

STATIONS=((1,65,-1),(2,65,1),(3,85,-1),(4,85,1))

def source_sets(x,s):
    return {
        'roofs and roof lift':[(x+dx,s*y,38.0) for dx,y in product(range(-12,13,2),
                              (3.25,4.35,6,8,10.55,13,16.5,18.6,20.2))],
        'outside and screw apertures':[(x+dx,s*22.4,z) for dx,z in product(
            (-9.0,-6.8,-6.16,-4,0,4,6.16,6.8,9),
            (7.9,8.10,9.02,10.52,11.45,13.1,18.6,22.75,23.89,25.03,26.1,29.5,34))],
        'board side slot':[(x+4.5*s+dx,s*3.0,z) for dx,z in product(
            (-3.05,-2.80,-2.54,-1.50,0,1.50,2.54,2.80,3.05),
            (8.55,9.03,10.4,12.8,16,20,24.9,26.3,30.9,31.37,31.55,32,32.3,32.55,33.74,33.79))],
        'underside and lower lead exits':[(x+dx,s*y,6.18) for dx,y in product(
            (-9.55,-9.1,-8.89,-8.64,-7.4,-4,0,4,7.4,8.64,8.89,9.1,9.55),
            (4.38,4.42,5,8.05,9.28,10.55,11.82,13.05,16,17.78,18.15,18.54,19.25))],
        'neighbor':[(85 if x==65 else 65,s*y,z) for y,z in product(
            (4.4,6.05,8,10.55,13.10,15,17.5,18.4),(8.2,9.5,11,14,20,24,26.3,29,33.25))],
        'opposite tower':[(x+dx,-s*y,z) for dx,y,z in product(
            (-8,-4,0,4,8),(4.5,10.55,18),(8.3,10.3,12.8,21.5,25,29,32))]
    }

def check_light():
    mesh=json.loads((WORK/'optical_mesh.json').read_text())
    populations={'closed':mesh,'tape removed':{n:m for n,m in mesh.items() if 'tape seal' not in n},
                 'open shell control':{n:m for n,m in mesh.items() if not n.startswith('Inverted tower')}}
    report={}
    for state,parts in populations.items():
        tree,_=scene(parts)
        records=[]
        clear_axial=[]
        for st,x,s in STATIONS:
            y=s*10.55
            axial=[((x+dx,y+dy,10.11),(x+dx,y+dy,26.745))
                   for dx,dy in product((-1.70,0,1.70),repeat=2)]
            clear_axial.append([st,sum(obstructed(tree,a,b) is None for a,b in axial),len(axial)])
            for detector,w,z in (('FDS1010',4.85,10.104),('FDS100',1.72,26.748)):
                targets=[(x+dx,y+dy,z) for dx,dy in product((-w,0,w),repeat=2)]
                for label,sources in source_sets(x,s).items():
                    paths=[(a,b) for a,b in product(sources,targets) if (a[2]>z)==(detector=='FDS1010')]
                    open_paths=[(a,b) for a,b in paths if obstructed(tree,a,b) is None]
                    records.append([st,detector,label,len(paths),len(open_paths),open_paths[:12]])
        report[state]={'external_screen':[sum(r[3] for r in records),sum(r[4] for r in records)],
                       'internal_axial_without_sample_material':clear_axial,'external_results':records}
        print(state,report[state]['external_screen'],clear_axial)
    (WORK/'light.json').write_text(json.dumps(report,indent=2))

def run():
    guide_mesh.WORK=WORK
    guide_mesh.run()
    check_light()

if __name__=='__main__':
    run()
