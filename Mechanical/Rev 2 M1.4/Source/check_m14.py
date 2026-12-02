"""Check screw, driver and nut paths against the mounted and practice geometry."""
import importlib
import json
from math import pi
from pathlib import Path
import sys

import adsk.core as core
import adsk.fusion as fusion

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 1'/'Source')]
from fit_sweeps import Entry, motion, position, solid_overlap
from geometry import BREP
import mounts
importlib.reload(mounts)
from mounts import HEAD_HEIGHT, HEAD_RADIUS, SHANK_RADIUS, read_mounts

def entries(root):
    return {occ.component.name:[
        Entry(b.name,BREP.copy(b),occ.component.name) for b in occ.bRepBodies if b.isSolid]
        for occ in root.allOccurrences}

def find(items,name):
    return next(item for item in items if item.name==name)

def check_screw(check,m,fixed):
    axis=(0,0,-1) if m.axis=='Z' else (0,-1,0)
    travel=[0,.10,.20,.35]+[i*.25 for i in range(2,35)]
    check(m.ref+' screw insertion',[Entry(m.ref+' screw',m.screw())],fixed,axis,travel)
    head_outer=m.under_head-HEAD_HEIGHT
    driver=Entry(m.ref+' 2.0 mm driver',m.cylinder(head_outer-36,head_outer,.99))
    check(m.ref+' driver',[driver],fixed,axis,[0,.5,1.5,3])
    head=Entry(m.ref+' generous head gauge',m.cylinder(m.under_head-1.2,m.under_head,1.375))
    check(m.ref+' seated head envelope',[head],fixed,axis,[0])
    return m.schedule()

def check_nut(check,m,printed,*,side_load=False):
    direction=(0,0,1) if m.axis=='Z' else (0,1,0)
    if side_load:
        direction=(-1 if m.x<75 else 1,0,0)
    check(m.ref+' nut loading',[Entry(m.ref+' nut',m.nut())],printed,direction,
          [i*.25 for i in range(29)])

def roof(app,components,translated,check):
    holder=components['Shared lower holder']
    restraint=components['Removable upper restraint']
    mother=components['Motherboard populated']
    daughter=components['Daughterboard populated']
    shells=components['Inverted tower 1']+components['Inverted tower 2']
    for m in translated['Motherboard'].values():
        check_screw(check,m,mother+holder)
        check_nut(check,m,holder,side_load=m.role=='Shared lower holder feet')
    for m in translated['Daughterboard'].values():
        support=restraint if m.role=='Upper restraint' else holder
        phase=mother+daughter+holder
        if support==restraint:
            phase+=restraint+shells
        check_screw(check,m,phase)
        check_nut(check,m,support)
    # The far slot absorbs mismatch relative to the near circular datum. Only the
    # fit of the fixed screw to the far slot is offset here.
    slot=translated['Daughterboard']['M4']
    core=find(daughter,'Routed FR4 core')
    shank=Entry('M4 nominal shank',slot.cylinder(-.81,.81,SHANK_RADIUS))
    seat_area=[]
    for dx in (-.30,0,.30):
        board=position(core,(dx,0,0))
        check(f'M4 slot at {dx:+.2f} mm',[shank],[board],(0,0,0),[0])
        # The routed board core stops at Y=-.71. Probe a .02 mm seat slice
        # just inside that plane to measure how much FR4 a 2.50 mm head bears on.
        bearing=Entry('M4 contact disk in FR4 core',slot.cylinder(-.70,-.68,HEAD_RADIUS))
        area=solid_overlap(bearing,board)/.02
        seat_area.append({'offset_mm':dx,'bearing_area_mm2':round(area,4)})
        # The complete drawing slot lies within the disk at nominal. Off-center
        # positions can only reduce the slot area inside the head's footprint.
        minimum=pi*(HEAD_RADIUS**2-.80**2)-.60*1.60
        if area<minimum-.003:
            raise RuntimeError(f'M4 does not seat on the expected FR4 surface at {dx}: {area}')
    return seat_area

def fixture(app,components,translated,check):
    practice=components['Central bracket M1.4']
    upright=components['Upright coupon']
    nest=components['Upright bench nest M1.4']
    probe=components['Precision contact plate FR4']
    production=components['Daughterboard']
    check('Bench nest with production upright',nest,production,(0,0,0),[0])
    def labeled(prefix):
        def label(name,*args):
            return check(prefix+' · '+name,*args)
        return label
    for base in ('Base coupon','Base coupon 2.30 mm'):
        support=labeled(base)
        parts=components[base]
        check(base+' bracket overlap',practice,parts+upright,(0,0,0),[0])
        for m in translated[base].values():
            check_screw(support,m,parts+practice)
            check_nut(support,m,practice)
    parts=components['Base coupon']
    for m in translated['Upright coupon'].values():
        check_screw(labeled('Practice upright'),m,upright+practice+parts)
        check_nut(labeled('Practice upright'),m,practice)
        check_screw(labeled('Bench with practice upright'),m,upright+nest)
        check_nut(labeled('Bench with practice upright'),m,nest)
        attached=m.screw()
        check(m.ref+' probe plate approach',[Entry(m.ref+' fitted clamp screw',attached)],
              probe,(0,1,0),[0,.5,2,4,8,16])
    for ref in ('M1','M2'):
        check_screw(labeled('Bench with production upright'),translated['Daughterboard'][ref],production+nest)
    return {p:[b.bb for b in components[p]] for p in ('Base coupon','Base coupon 2.30 mm','Upright coupon')}

def run(_):
    app=core.Application.get()
    manager=app.importManager
    data=json.loads((WORK/'boards.json').read_text())
    translated=read_mounts(data)
    output={}
    def capture(name,archive,operation):
        doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(archive)))
        try:
            extract=entries(fusion.Design.cast(app.activeProduct).rootComponent)
            fits=[]
            def check(label,moving,fixed,direction,samples):
                result=motion(label,app,moving,fixed,direction,samples,False)
                fits.append(result)
                output[name]={'operations':fits,'result':None}
                (WORK/'motion.json').write_text(json.dumps(output,indent=2))
                if result['collision_count']:
                    print(label,result['collision_count'],result['collisions'][:2])
            found=operation(app,extract,translated,check)
            output[name]={'operations':fits,'result':found}
            (WORK/'motion.json').write_text(json.dumps(output,indent=2))
        finally:
            doc.close(False)
    capture('instrument',REV/'V6 Rev 2 Mechanical M1.4.f3d',roof)
    capture('fixtures',REV/'Fixtures'/'V6 M1.4 practice and bench.f3d',fixture)
    print(sum(len(g['operations']) for g in output.values()),'operations logged.')
