"""Screen the last soldered upper station, the lower tails and the open interboard seam."""
from pathlib import Path
import itertools
import json
import math
import sys
from mathutils import Vector

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
from light import scene
from access_mesh import xyzmesh,LEGACY

def run():
    optical=json.loads((WORK/'optical_mesh.json').read_text())
    beam=json.loads((WORK/'beam_mesh.json').read_text())
    pads=json.loads((WORK/'footprints.json').read_text())
    board={}
    for name in ('Motherboard','Daughterboard'):
        for i,(path,n,solid,bb) in enumerate(json.loads((WORK/(name+' bodies.json')).read_text())):
            if not solid or any(v in path.lower() for v in ('silkscreen','soldermask','_pads','_copper')):continue
            # Use actual package boxes; laminate is included except for the target board beneath its own pad.
            bounds=tuple(v for pair in zip(*bb) for v in pair)
            board[f'{name} {path} {i}']=xyzmesh(bounds)
    board.update(json.loads((WORK/'board_additions.json').read_text()))
    stripped={n:m for n,m in optical.items() if n not in ('Removable upper restraint','Solder access shutter') and
              'Tower ' not in n and 'tower fasteners' not in n and 'tape' not in n.lower() and not n.endswith(('Upper lead cap','Lower wire cap'))}
    profile=LEGACY['TOOL_PROFILE']
    margin=LEGACY['TOOL_MARGIN']
    sizes={}
    for i in range(101):
        l=i*.5
        for (z,a),(w,b) in zip(profile,profile[1:]):
            if z<=l<=w:
                sizes[l]=a+(b-a)*(l-z)/(w-z)+margin
                break
    def candidate(tree,labels,tip,direction):
        best=99;which=''
        for l,rad in sizes.items():
            p=Vector(tip)+l*direction
            hit,normal,idx,dist=tree.find_nearest(p,12)
            if hit is None:continue
            reserve=dist-rad
            if reserve<best:best=reserve;which=labels[idx]
            if reserve<-.02:break
        return (best,which)
    results=[]
    for st,x,side in ((1,65,-1),(2,65,1),(3,85,-1),(4,85,1)):
        opposite=-side
        for terminal in ('1','2','3'):
            label={'1':'A','2':'G','3':'K'}[terminal]
            bx,bz=pads['Daughterboard'][f'D{st}1']['pads'][terminal]['at']
            excluded={f'{st} Detector packages and conductors / FDS100 {label} '+v for v in ('solder fillet','formed leg')}
            occupants={**board,**stripped,**{n:m for n,m in beam.items() if n not in excluded and 'tape' not in n.lower()}}
            # Capacitor bodies from STEP are exact plated solids' conservative boxes. Exclude decorative pad skins.
            tree,labels=scene(occupants)
            best=(-99,None,'')
            # The taper may contact any point on the modeled solder tail, including its edge.
            for dx,dz in ((0,0),(-.24,0),(.24,0),(0,-.24),(0,.24),(-.18,-.18),(.18,-.18),(-.18,.18),(.18,.18)):
                tip=(bx+dx,opposite*1.47,bz+dz)
                for tx,ty in itertools.product(range(-55,56,4),range(0,32,2)):
                    dv=Vector((math.tan(math.radians(tx)),opposite*math.tan(math.radians(ty)),1)).normalized()
                    res,name=candidate(tree,labels,tip,dv)
                    if res>best[0]:best=res,[tx,ty],name,tip
            results.append(dict(station=st,joint=f'FDS100 {label}',tip=best[3],slope_degrees_from_vertical=best[1],reserve_mm=round(best[0],4),nearest=best[2]))
        for pin in ('1','2'):
            bx,by=pads['Motherboard'][f'D1{st}']['pads'][pin]['at']
            key='red anode' if pin=='1' else 'black cathode'
            n0=f'{st} Detector packages and conductors / FDS1010 '+key
            occupants={**board,**stripped,**{n:m for n,m in beam.items() if not n.startswith(n0)}}
            tree,labels=scene(occupants)
            res,name=candidate(tree,labels,(bx,by,-2.39),Vector((0,0,-1)))
            results.append(dict(station=st,joint=f'FDS1010 {pin}',tip=[bx,by,-2.39],direction=[0,0,-1],reserve_mm=round(res,4),nearest=name))
    # Before interboard soldering the common holder is the only printed instrument component at the seam.
    early={**board,**{n:m for n,m in optical.items() if n=='Shared lower holder' or 'M1.4 PCB screws' in n}}
    tree,labels=scene(early)
    for pin,pad in pads['Motherboard']['J2']['pads'].items():
        bx=pad['at'][0]
        best=(-99,None,'')
        for yy,zz in ((-1.15,.65),(-1.55,.75),(-1.85,.85),(-2.05,.85),(-1.65,1.05),(-2.05,1.05)):
            tip=(bx,yy,zz)
            for elev,yaw in itertools.product((12,16,20,24,26,28,32,36,40),range(-45,46,5)):
                a,b=map(math.radians,(elev,yaw))
                dv=Vector((math.cos(a)*math.sin(b),-math.cos(a)*math.cos(b),math.sin(a)))
                res,name=candidate(tree,labels,tip,dv)
                if res>best[0]:best=res,[elev,yaw],name,tip
        results.append(dict(joint='J2 '+pin,tip=best[3],elevation_and_yaw_deg=best[1],reserve_mm=round(best[0],4),nearest=best[2]))
    (WORK/'soldering.json').write_text(json.dumps(dict(profile_mm=profile,radial_reserve_mm=margin,
                                              axial_sampling_mm=.5,checks=results),indent=1))
if __name__=='__main__':run()
