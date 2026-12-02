"""Screen installation, driver access, and registered host pose in Fusion."""
import json
import math
from pathlib import Path
import runpy
import sys

import adsk.core as core
import adsk.fusion as fusion

HERE=Path(__file__).resolve().parent
REV=HERE.parent
WORK=REV/'.work'
sys.path.insert(0,str(HERE))
from geometry import (BREP, bounds, box, cylinder, located,
                      translation, vertical, lateral)

LEGACY=runpy.run_path(str(REV.parent/'Fit'/'Source'/'dimensions.py'))
ASSEMBLY=REV/'V6 Rev 1 Mechanical.f3d'

class Entry:
    def __init__(self, name, b, parent=''):
        self.name=name
        self.parent=parent
        self.b=b
        self.bb=bounds(b)

def bb_distance(a,b):
    return math.sqrt(sum(max(a[0][k]-b[1][k],b[0][k]-a[1][k],0)**2 for k in range(3)))

def solid_overlap(a,b):
    if any(a.bb[1][i]<=b.bb[0][i]+1e-5 or b.bb[1][i]<=a.bb[0][i]+1e-5 for i in range(3)):
        return 0
    trial=BREP.copy(a.b)
    if not BREP.booleanOperation(trial,b.b,fusion.BooleanTypes.IntersectionBooleanType):
        raise ValueError('Fusion solid intersection failed')
    return trial.volume*1000 if trial.isValid and trial.lumps.count else 0

def position(body,offset):
    return Entry(body.name, located(body.b,translation(*offset)), body.parent)

def exact_distance(app,a,b):
    try:
        m=app.measureManager.measureMinimumDistance(a.b,b.b)
        if m:
            get=lambda p:[round(getattr(p,k)*10,4) for k in 'xyz']
            return round(m.distance*10,5),[get(m.positionOne),get(m.positionTwo)]
    except (RuntimeError,AttributeError):
        pass
    return None, None

def motion(label,app,moving,fixed,direction,points,exact=True):
    result={'operation':label,'n_samples':len(points),'collisions':[],
            'minimum_aabb_mm':None,'minimum_body_distance_mm':None}
    mind=None
    candidates=[]
    for travel in points:
        offset=tuple(travel*v for v in direction)
        matrix=translation(*offset)
        for a in moving:
            shifted=[[v+k for v,k in zip(row,offset)] for row in a.bb]
            shifted_entry=None
            for b in fixed:
                dist=bb_distance(shifted,b.bb)
                if dist>6:
                    continue
                if mind is None or dist<mind[0]:
                    mind=(round(dist,5),a.name,b.name,travel)
                if dist<1 or (len(points)==1 and dist<=6):
                    if exact:
                        candidates.append((dist, travel,a,b))
                if dist>1e-6:
                    continue
                if any(shifted[1][i]<=b.bb[0][i]+1e-4 or b.bb[1][i]<=shifted[0][i]+1e-4 for i in range(3)):
                    continue
                if shifted_entry is None:
                    shifted_entry=Entry.__new__(Entry)
                    shifted_entry.name=a.name
                    shifted_entry.b=located(a.b,matrix)
                    shifted_entry.bb=shifted
                try:
                    vol=solid_overlap(shifted_entry,b)
                except (ValueError,RuntimeError):
                    result['collisions'].append([travel,a.name,b.name,'kernel'])
                    continue
                if vol>.0005:
                    result['collisions'].append([travel,a.name,b.name,round(vol,5)])
    result['minimum_aabb_mm']=mind
    # If Fusion handles the transient BReps, screen the lower-bound ordered pairs.
    minimum=None
    for d,travel,a,b in sorted(candidates,key=lambda row:row[0]):
        if minimum and d>=minimum[0]:
            break
        test=a if travel==0 else position(a,tuple(travel*v for v in direction))
        value,coords=exact_distance(app,test,b)
        if value is None:
            break
        if not minimum or value<minimum[0]:
            minimum=[value,a.name,b.name,travel,coords]
        if value==0:
            break
    result['minimum_body_distance_mm']=minimum
    result['collision_count']=len(result['collisions'])
    result['collisions']=sorted(result['collisions'],
                               key=lambda row:row[3] if isinstance(row[3],float) else -1,reverse=True)[:30]
    return result

def run(_):
    app=core.Application.get()
    manager=app.importManager
    def checkpoint(fits):
        (WORK/'sweeps.json').write_text(json.dumps({'fusion':app.version,'fits':fits},indent=2))
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(ASSEMBLY)))
    try:
        root=fusion.Design.cast(app.activeProduct).rootComponent
        components={}
        reference={}
        for occ in root.allOccurrences:
            path=occ.fullPathName
            category=path.split(':',1)[0]
            if 'Stock leads' in path or 'Independent roof' in path:
                continue
            bodies=[Entry(b.name,BREP.copy(b),category) for b in occ.bRepBodies if b.isSolid]
            if category in ('Guide tube','Processor end cover','Processor back cover','Distal end cap','PCB6019 host module'):
                reference.setdefault(category,[]).extend(bodies)
            else:
                components.setdefault(category,[]).extend(bodies)
        main=components['Motherboard populated']
        upright=components['Daughterboard populated']
        bracket=components['Inverted lower bracket']
        tower=[b for name,v in components.items() if name.startswith('Paired tower') for b in v]
        restraint=components['Removable upper restraint']
        hardware=components['M2 sleeves screws and captive nuts']
        solder=components['Eighteen solder fillet allowances']
        detectors=[b for name,v in components.items() if 'formed' in name for b in v]
        rest=[b for name,v in components.items() if name[0].isdigit() and 'formed' not in name for b in v]
        parts=bracket+tower+restraint+detectors+rest
        shutter=components['Solder access shutter']
        fits=[]
        def check(label,moving,fixed,direction,points,exact=True):
            if not moving or not fixed:
                raise RuntimeError(f'Missing body group for {label}')
            fits.append(motion(label,app,moving,fixed,direction,points,exact))
            checkpoint(fits)
        # Exclude the target lands/fillets and intended mechanical contacts from reserve measurements.
        for station in range(1,5):
            rows=[b for b in rest if b.name.startswith(str(station)+' ')]
            drawers=[b for b in rows if 'carrier' in b.name.lower() or 'Reference coupon' in b.name]
            coupled=[b for b in rows if b not in drawers]
            side=-1 if station%2 else 1
            check(f'Station {station} coupon travel',drawers,tower+coupled+detectors,
                  (0,side,0),[0,.15,.25,.5]+list(range(1,25)))
            lid=[b for b in rows if 'Aperture lid' in b.name]
            check(f'Station {station} lid lift',lid,tower+detectors+[b for b in coupled if b not in lid],
                  (0,0,1),[0,.1,.25,.5]+list(range(1,12)))
        zones=parts+shutter
        offsets=[-.20,0,.20]
        for x in offsets:
            check(f'Upright with slot at {x:+.2f} mm',
                  upright,bracket+tower+restraint+rest,(1,0,0),[x])
            check(f'Upright package reserve at {x:+.2f} mm',
                  [b for b in upright if 'core' not in b.name and ' land ' not in b.name],
                  bracket+tower+restraint+rest,(1,0,0),[x])
        mother_placement=[b for b in main if ' land ' not in b.name]
        check('Upright lowering without detectors and lids',upright,mother_placement+bracket+tower,
              (0,0,1),[0,.2,.5]+list(range(1,37)))
        check('Paired tower lowering before detector installation',tower,main+upright+bracket+solder,
              (0,0,1),[0,.15,.5]+list(range(1,32)))
        final_obstacles=upright+tower+rest+detectors
        offset_y=.65
        check('Upper restraint offset drop',[position(part,(0,offset_y,0)) for part in restraint],
              final_obstacles,(0,0,1),[0,.15,.25]+[i*.5 for i in range(1,39)])
        check('Upper restraint slide to upright',restraint,final_obstacles,
              (0,1,0),[i*offset_y/10 for i in range(11)])
        gauge=Entry('microSD hinge service reservation',box(28,45,-20.6,-5.8,.001,17.5))
        check('microSD lid reservation', [gauge],zones+upright+hardware,(0,0,0),[0])
        check('Solder shutter service',shutter,main+bracket+tower+rest,
              (0,-1,0),[0,.15,.5]+list(range(1,20)))
        tool_profile=LEGACY['TOOL_PROFILE']
        routes=json.loads((WORK/'access_mesh.json').read_text())
        electronics=[b for b in main+upright if 'core' not in b.name and ' land ' not in b.name
                     and 'provider plug' not in b.name]
        board_and_frame=bracket+tower+hardware+electronics
        early=bracket+electronics+[b for b in hardware if not b.name.startswith(('Removable tower','Upper upright'))]
        for pin,x in enumerate(LEGACY['SEAM_X'],1):
            checks=(
                (f'J2 bench soldering {pin}',routes['staged_iron_angles_degrees'],early),
                (f'J2 solder contact {pin}',routes['iron_angles_degrees'],board_and_frame),
                (f'J2 loaded rework {pin}',routes['loaded_iron_angles_degrees'],board_and_frame+detectors+rest),
            )
            for label,angles,obstacles in checks:
                theta,psi=map(math.radians,angles[str(pin)])
                direction=(math.cos(theta)*math.sin(psi),-math.cos(theta)*math.cos(psi),math.sin(theta))
                def p(u):
                    y,z=LEGACY['TOOL_TIP']
                    return (x+u*direction[0],y+u*direction[1],z+u*direction[2])
                tool=[Entry(f'Iron {pin} segment {i}',cylinder(p(u),p(v),r+.25,t+.25))
                      for i,((u,r),(v,t)) in enumerate(zip(tool_profile,tool_profile[1:]),1)]
                check(label,tool,obstacles,direction,[0,1.,2.,4.,8.,16.],False)
        for x in (53.7,96.3):
            for sign in (-1,1):
                y=13.8*sign
                driver=Entry(f'M2 tower tool at {x:g}, {y:g}',vertical(x,y,10.25,45,1))
                check(driver.name,[driver],tower+bracket+upright+main,(0,0,1),[0,.25,1,4,9],False)
        for x,z,tag in ((60,4.55,'lower'),(90,4.55,'lower'),(50,27,'upper'),(101,27,'upper')):
            driver=Entry(f'M2 {tag} upright tool at X{x}',lateral(x,-25,-2.8,z,1))
            check(driver.name,[driver],tower+bracket+upright+main+rest,(0,-1,0),[0,.25,1,4,9],False)
        feet=((54,-10.5),(54,10.5),(55,-4.1),(55,4.1),(95,-4.1),(95,4.1),(96,-10.5),(96,10.5))
        for x,y in feet:
            driver=Entry(f'M2 underside tool at {x:g}, {y:g}',vertical(x,y,-26,-3.6,1))
            check(driver.name,[driver],main+bracket+hardware,(0,0,-1),[0,.25,1,4,9],False)
        # Test moving engineering envelope against registered housing from outside the distal end.
        selected=main+upright+zones+hardware
        cover=reference['Processor end cover']
        end=reference['Distal end cap']
        host=reference['PCB6019 host module']
        # The complete guide stroke is screened with the original tube mesh in guide_mesh.py.
        check('End cap closed at installed pose',selected,end,(0,0,0),[0],False)
        check('Processor end cover interface',main,cover,(1,0,0),[0,.25,.5,.75,1,2,3,4,6,8,10,12],False)
        plug=[b for b in main if b.name=='J1 keyed provider plug']
        check('Keyed plug relative to PCB6019',plug,host,(1,0,0),[0,.25,.5,1,2,4,8,12],False)
        report={'fusion':app.version,'fits':fits}
        (WORK/'sweeps.json').write_text(json.dumps(report,indent=2))
        for fit in fits:
            if fit['collision_count']:
                print(fit['operation'],fit['collision_count'],fit['collisions'][:2])
        print(f'{len(fits)} fit operations screened.')
    finally:
        doc.close(False)
