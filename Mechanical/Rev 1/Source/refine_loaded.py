"""Find alternate loaded iron approaches using the assembled native solids."""
from itertools import product
import json
import math
from pathlib import Path
import sys

import adsk.core as core
import adsk.fusion as fusion

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fit_sweeps import ASSEMBLY, WORK, BREP, Entry, LEGACY, motion, solid_overlap
from geometry import cylinder

SAMPLES=(0,1.,2.,4.,8.,16.)
PROFILE=LEGACY['TOOL_PROFILE']

def gauge(pin,angles):
    x=LEGACY['SEAM_X'][pin-1]
    theta,psi=map(math.radians,angles)
    direction=(math.cos(theta)*math.sin(psi),-math.cos(theta)*math.cos(psi),math.sin(theta))
    def p(u):
        y,z=LEGACY['TOOL_TIP']
        return (x+u*direction[0],y+u*direction[1],z+u*direction[2])
    parts=[Entry(f'Iron {pin} segment {i}',cylinder(p(u),p(v),r+.25,t+.25))
           for i,((u,r),(v,t)) in enumerate(zip(PROFILE,PROFILE[1:]),1)]
    return parts,direction

def run(_):
    app=core.Application.get()
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(ASSEMBLY)))
    access=json.loads((WORK/'access_mesh.json').read_text())
    sweep=json.loads((WORK/'sweeps.json').read_text())
    try:
        root=fusion.Design.cast(app.activeProduct).rootComponent
        fixed=[]
        for occ in root.allOccurrences:
            name=occ.component.name
            if ('Stock leads' in occ.fullPathName or 'Independent roof' in occ.fullPathName
                or name.startswith(('PCB6019','Guide','Processor','Distal','Solder access',
                                    'Removable upper','Eighteen solder','Roof specimen'))):
                continue
            for b in occ.bRepBodies:
                if any(text in b.name for text in ('Routed FR4',' land ','provider plug')):
                    continue
                bb=b.boundingBox
                if bb.minPoint.z>=1.9 or bb.minPoint.y>.32 or bb.maxPoint.x<3 or bb.minPoint.x>14:
                    continue
                fixed.append(Entry(b.name,BREP.copy(b),name))
        refined={}
        for test in sweep['fits']:
            if not test['operation'].startswith('J2 loaded rework') or not test['collision_count']:
                continue
            pin=int(test['operation'].split()[-1])
            old=tuple(access['loaded_iron_angles_degrees'][str(pin)])
            alternative=tuple(access['iron_angles_degrees'][str(pin)])
            local=set(product((old[0]-.5,old[0]-.25,old[0]+.25,old[0]+.5,old[0]-1),
                              (old[1],old[1]-1,old[1]+1,old[1]-2,old[1]+2,old[1]-3,old[1]+3)))
            local.update(product((9,10,11,12,13,14,15,16,16.5,17,18.5),range(-44,45,4)))
            candidate_angles=[alternative]+sorted(local,key=lambda a:(a[0]-old[0])**2+((a[1]-old[1])*.24)**2)
            # Rank previously reported obstacles first for quick rejection, then screen all.
            blockers={row[2] for row in test['collisions']}
            ordered=sorted(fixed,key=lambda body:body.name not in blockers)
            for n,route in enumerate(candidate_angles,1):
                moving,direction=gauge(pin,route)
                try:
                    if any(solid_overlap(a,b)>.0005 for a in moving for b in ordered):
                        continue
                except (ValueError,RuntimeError):
                    continue
                next_test=motion(test['operation'],app,moving,fixed,direction,SAMPLES,False)
                if next_test['collision_count']==0:
                    refined[str(pin)]={'old_angles':old,'new_angles':route,'attempts':n,'fit':next_test}
                    print(f'Contact {pin} clears in Fusion at {route}.')
                    break
            else:
                print(f'Contact {pin} retains a loaded path clash across {len(candidate_angles)} approaches.')
        (WORK/'loaded_refinement.json').write_text(json.dumps(refined,indent=2))
    finally:
        doc.close(False)
