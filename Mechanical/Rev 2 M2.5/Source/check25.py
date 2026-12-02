"""Check hardware movement and frame loading on the native archive."""
import importlib
import json
from pathlib import Path
import sys

import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 2 M1.4'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import hardware25
import stations25
importlib.reload(hardware25)
importlib.reload(stations25)
from build import mesh
from check_m14 import check_nut as pcb_nut, check_screw as pcb_screw
from mounts import read_mounts
from fit_sweeps import Entry,motion,position
from geometry import BREP, STATIONS, cylinder, intersection, lateral, sidebox, vertical
from hardware25 import ARM_NUT,ARM_SEAT,KEEPER_SEAT,TOWER_SEAT,TOWER_X

QUARTERS=[i*.25 for i in range(89)]

def load(app,path):
    m=app.importManager
    return m.importToNewDocument(m.createFusionArchiveImportOptions(str(path)))

def pcb_mounts():
    p=REV.parent/'Rev 2 M1.4'/'Evidence'/'Results.json'
    return read_mounts(json.loads(p.read_text())['native_kiCad'])

def groups():
    return {o.component.name:[Entry(b.name,BREP.copy(b)) for b in o.bRepBodies]
            for o in f.Design.cast(c.Application.get().activeProduct).rootComponent.allOccurrences}

def selected(parts,suffix):
    result=[b for b in parts if b.name.endswith(suffix)]
    assert len(result)==1,(suffix,[b.name for b in parts])
    return result

def inspect_instrument(g,check):
    mother=g['Motherboard populated']
    daughter=g['Daughterboard populated']
    shared=g['Shared lower holder']
    restraint=g['Removable upper restraint']
    shell={-1:g['Inverted tower 1'],1:g['Inverted tower 2']}
    tower_bolts=g['M2.5 tower fasteners']
    sides={-1:[],1:[]}
    fastener_schedule=[]
    lower_hook_stops=[]
    mounts=pcb_mounts()
    for m in mounts['Motherboard'].values():
        pcb_screw(check,m,mother+shared)
        pcb_nut(check,m,shared,side_load=m.role=='Shared lower holder feet')
    for m in mounts['Daughterboard'].values():
        structure=mother+daughter+shared
        upper=m.role=='Upper restraint'
        pcb_screw(check,m,structure+(restraint+shell[-1]+shell[1] if upper else []))
        pcb_nut(check,m,restraint if upper else shared)
    def record(tag,under,nut_face,length):
        face=abs(under-nut_face)
        engagement=4 if tag.endswith('keeper') else 2.0
        fastener_schedule.append([tag,length,round(face,3),engagement,round(length-face-engagement,3)])

    for st,x,s,t in STATIONS:
        tags=f'{st} '
        frame=g[tags+'Bottom loaded optical frame']
        keeper=g[tags+'FDS1010 sliding keeper']
        yoke=g[tags+'Coupon yoke' if t else '4 Open control yoke']
        lo=g[tags+'FDS1010 formed']
        hi=g[tags+'FDS100 formed']
        metal=g[tags+'Captive keeper and coupon hardware']
        lower_case=[b for b in lo if b.name.startswith(('Ceramic','10 mm'))]
        upper_case=[b for b in hi if b.name.startswith(('TO-5','3.6 mm'))]
        screw=selected(metal,'keeper M2.5 x 6')
        insert=selected(metal,'heat insert')
        arm=selected(metal,'arm M2.5 x 6')
        nut=selected(metal,'arm M2.5 nut')
        sample=g[f'{st} Rounded coupon {t:.4f} mm'] if t else []
        leads=[b for n,rows in g.items() if n.startswith(tags) and ('comb' in n or 'tape seal' in n) for b in rows]
        d=stations25.lead_end(x)
        stocks=[Entry('Straight stock FDS1010 lead',cylinder(
            (x+d*7.4,s*y,9.25),(x+d*76.7,s*y,9.25),.35)) for y in (8.05,13.05)]
        check(tags+'FDS1010 insertion',lower_case+stocks,frame,(0,s,0),QUARTERS)
        check(tags+'Lower keeper slide',keeper,frame+lower_case,(0,s,0),QUARTERS[:48])
        check(tags+'FDS100 seating with shell removed',upper_case,frame,(0,0,1),QUARTERS[:60])
        # The installed outline represents the knurl after heating in the undersize printed pilot.
        check(tags+'Keeper insert seat and approach',insert,frame,(0,0,-1),QUARTERS[:30])
        check(tags+'Keeper screw into loaded frame',screw,keeper+frame+lower_case,(0,0,1),QUARTERS[:38])
        lx,ly=stations25.lock_axis(x)
        driver=Entry('3 mm keeper driver',vertical(lx,s*ly,KEEPER_SEAT+2.5,50,1.50))
        check(tags+'Keeper driver',[driver],frame+lower_case+keeper,(0,0,1),[0,.5,2,6])
        if sample:
            check(tags+'Coupon into yoke',sample,yoke+nut,(0,s,0),QUARTERS)
        xx,z=stations25.ears(x)[0]
        check(tags+'Coupon nut into yoke',nut,yoke,(d,0,0),QUARTERS[:35])
        check(tags+'Loaded yoke and lower hook',yoke+nut+sample,
              frame+keeper+screw+lower_case+upper_case,(0,s,0),QUARTERS)
        limits=sorted((x+d*7.44,x+d*8.55))
        gauge=sidebox(s,*limits,15.0,17.45,10.64,11.78)
        lifted=position(yoke[0],(0,0,.24))
        test=BREP.copy(lifted.b)
        if not BREP.booleanOperation(test,gauge,f.BooleanTypes.IntersectionBooleanType):
            raise RuntimeError('Cannot isolate lower hook')
        contact=intersection(test,frame[0].b)
        lower_hook_stops.append([st,.24,round(contact,6)])
        if contact<=.008:
            raise RuntimeError(f'Station {st} lower hook does not engage the frame ledge')
        check(tags+'Coupon arm screw',arm,shell[s]+frame+yoke+lo+hi,(0,s,0),QUARTERS[:38])
        tool=Entry('3 mm side driver',lateral(xx,*sorted((s*(ARM_SEAT+2.5),s*47)),z,1.50))
        check(tags+'Coupon arm driver',[tool],shell[s]+frame+yoke,(0,s,0),[0,.5,2,6])
        sides[s]+=frame+keeper+yoke+sample+lo+hi+leads+screw+insert+nut
        record(tags+'FDS1010 keeper',KEEPER_SEAT,8.84,6)
        record(tags+'Coupon arm',ARM_SEAT,ARM_NUT+2,6)
    offsets=[0,.15,.25]+[i*.5 for i in range(1,62)]
    for s in (-1,1):
        check(f'Tower {s:+} lowering over loaded frames',shell[s],sides[s]+mother+daughter+shared,
              (0,0,1),offsets)
        for i,x in enumerate(TOWER_X,1):
            screw=selected(tower_bolts,f'{s:+} end {i} M2.5 x 6')
            nut=selected(tower_bolts,f'{s:+} end {i} M2.5 nut')
            check(f'Tower {s:+} end {i} screw',screw,shell[s]+shared+sides[s]+mother+daughter,
                  (0,0,1),offsets)
            tool=Entry('3 mm vertical driver',vertical(x,s*13.8,TOWER_SEAT+2.5,48,1.50))
            check(f'Tower {s:+} end {i} driver',[tool],shell[s]+shared+sides[s]+restraint,
                  (0,0,1),[0,.5,2,6])
            check(f'Tower {s:+} end {i} nut',nut,shared,(0,s,0),QUARTERS[:35])
            record(f'Tower {s:+} end {i}',TOWER_SEAT,5.60,6)
    shutter=g['Solder access shutter']
    check('Shutter horizontal closure',shutter,shell[-1]+shared+sides[-1]+mother,(0,-1,0),QUARTERS)
    fixed=mother+daughter+shared+shell[-1]+shell[1]+sides[-1]+sides[1]
    check('Offset upper restraint drop',[position(b,(0,.65,0)) for b in restraint],fixed,(0,0,1),offsets)
    check('Upper restraint slide',restraint,fixed,(0,1,0),[i*.05 for i in range(14)])
    for key in ('Distal end cap','Processor end cover'):
        check(key+' installed',fixed+restraint+shutter+tower_bolts,g[key],(0,0,0),[0])
    return fastener_schedule,lower_hook_stops

def inspect_fixture(g,check):
    nest=g['Upright bench nest M2.5']
    plate=g['Precision contact plate FR4']
    bolts=g['M2.5 probe plate fasteners']
    board=g['Daughterboard']
    for ref in ('M1','M2'):
        m=pcb_mounts()['Daughterboard'][ref]
        pcb_screw(check,m,board+nest)
        pcb_nut(check,m,nest)
    for i,x in enumerate((55.2,94.8),1):
        screw=selected(bolts,f'plate {i} M2.5 x 10')
        nut=selected(bolts,f'plate {i} M2.5 nut')
        check(f'Probe plate screw {i}',screw,nest+plate,(0,-1,0),QUARTERS[:52])
        check(f'Probe nut {i}',nut,nest,(0,0,-1),QUARTERS[:37])
        driver=Entry('3 mm probe driver',lateral(x,-31,-14.5,-.75,1.50))
        check(f'Probe driver {i}',[driver],plate+nest,(0,-1,0),[0,.5,2,6])
    return [[f'Probe plate {i}',10,7.54,2.0,.46] for i in (1,2)]

def run(_):
    app=c.Application.get()
    output={}
    for key,path,op in (
        ('instrument',REV/'V6 Rev 2 Mechanical M2.5.f3d',inspect_instrument),
        ('fixture',REV/'Fixtures'/'V6 practice and probe fixture M2.5.f3d',inspect_fixture)):
        doc=load(app,path)
        try:
            rows=[]
            def check(label,moving,fixed,direction,samples):
                a=motion(label,app,moving,fixed,direction,samples,False)
                rows.append(a)
                if a['collision_count']:
                    print(label,a['collision_count'],a['collisions'][:2])
            schedule=op(groups(),check)
            output[key]={'motion':rows,'schedule':schedule}
            if key=='instrument':
                output[key]['schedule'],output[key]['hook_capture_checks']=schedule
            (WORK/'motion.json').write_text(json.dumps(output,indent=2))
            if key=='instrument':
                root=f.Design.cast(app.activeProduct).rootComponent
                solids={}
                excluded=('Independent roof','Eighteen solder','Motherboard populated','Daughterboard populated',
                      'Guide tube','Processor end cover','Processor back cover','Distal end cap','PCB6019 host module')
                for occ in root.occurrences:
                    name=occ.component.name
                    if name in excluded or any(t in name for t in ('formed','Rounded coupon','Independent roof')):
                        continue
                    for b in occ.bRepBodies:
                        label=name if len(occ.bRepBodies)==1 else name+' '+b.name
                        solids[label]=mesh(b)
                (WORK/'optical_mesh.json').write_text(json.dumps(solids,separators=(',',':')))
        finally:
            doc.close(False)
    print('Checked',sum(len(v['motion']) for v in output.values()),'operations.')
