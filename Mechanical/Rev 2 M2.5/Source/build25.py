"""Generate the M2.5 mechanical cassette and bench fixtures from the registered archive."""
import importlib
import json
from pathlib import Path
import sys
import traceback

import adsk.core as core
import adsk.fusion as fusion

REV=Path(__file__).resolve().parents[1]
PREV=REV.parent/'Rev 2 M1.4'
WORK=REV/'.work'
NAME='V6 Rev 2 Mechanical M2.5'
sys.path[:0]=[str(REV/'Source'),str(PREV/'Source'),str(REV.parent/'Rev 1'/'Source')]
import build as base
import hardware25
import fixtures25
import stations25
for module in (hardware25,fixtures25,stations25):
    importlib.reload(module)
from geometry import BREP, STATIONS, bounds, sidebox, subtract, vertical
from hardware25 import (ARM_NUT,ARM_SEAT,KEEPER_NUT,KEEPER_SEAT,PROBE_HEAD,PROBE_NUT,
                        TOWER_NUT,TOWER_SEAT,TOWER_X,nut25,screw25)
from mounts import read_mounts
from build_m14 import group
import verify

def components(a):
    return {o.component.name:o for o in a.root.occurrences}

def materials(a):
    for color in base.COLORS:
        m=a.design.appearances.itemByName('Rev 1 '+color)
        if m:
            a.appearances[color]=m

def pair(a,occ,name,s,x,y,z,which,seat,length,direction,nut):
    a.body(occ,f'{name} M2.5 x {length}',screw25(s,x,y,z,which,seat,direction,length),
           'fastener','fastener')
    a.body(occ,f'{name} M2.5 nut',nut25(s,x,y,z,which,nut),'fastener','fastener')

def populate(a,boards,routes):
    for name,occ in components(a).items():
        if name in base.MGMT_NAMES or name.startswith('Independent roof'):
            continue
        if name in ('Shared lower holder','Solder access shutter') or name.startswith(('Inverted tower','M2 sleeves')) or (
            name[0].isdigit() and name.endswith(('optical frame','sliding keeper','yoke','hardware'))):
            assert occ.deleteMe(),name
            continue
        for b in occ.bRepBodies:
            a.parts[(occ.fullPathName,b.name)]=(BREP.copy(b),group(name,b.name),'reference')
    a.component('Shared lower holder',fixtures25.holder(boards['Motherboard'],boards['Daughterboard']),
                'printed','bracket',print_axis='-Z')
    from geometry import shutter
    sh=shutter()
    for _,x,s,_ in STATIONS:
        if s<0:
            xx,_=stations25.lock_axis(x)
            subtract(sh,sidebox(s,xx-2.35,xx+2.35,18.32,18.79,4.61,7.71))
    a.component('Solder access shutter',sh,'closure','shutter',print_axis='-Y')
    fasteners=a.create('M2.5 tower fasteners')
    for s in (-1,1):
        tower=stations25.tower(s)
        if s<0:
            subtract(tower,sidebox(-1,51.04,51.46,3.39,19.78,25.52,28.48))
        a.component(f'Inverted tower {1 if s<0 else 2}',tower,'printed','shell',print_axis='-Z')
        for i,x in enumerate(TOWER_X,1):
            pair(a,fasteners,f'Tower {s:+} end {i}',s,x,13.8,0,'Z',TOWER_SEAT,6,-1,TOWER_NUT)
    for st,x,s,t in STATIONS:
        jacket=[d['route'] for d in routes if d['station']==st and d['device']=='FDS1010']
        lower=[(str(i),r[:-2],r[-2:]) for i,r in enumerate(jacket,1)]
        a.component(f'{st} Bottom loaded optical frame',stations25.frame(x,s,lower),
                    'closure','frame',print_axis='+Z')
        a.component(f'{st} FDS1010 sliding keeper',stations25.lock(x,s),
                    'lid','keeper',print_axis='+Z')
        a.component(f'{st} Coupon yoke' if t else '4 Open control yoke',stations25.yoke(x,s,t),
                    'closure','yoke',print_axis='-Y' if s>0 else '+Y')
        occ=a.create(f'{st} Captive keeper and coupon hardware')
        xx,y=stations25.lock_axis(x)
        a.body(occ,f'{st} FDS1010 keeper M2.5 x 6',screw25(s,xx,y,0,'Z',KEEPER_SEAT,-1,6),
               'fastener','fastener')
        insert=subtract(vertical(xx,s*y,KEEPER_NUT,KEEPER_NUT+4,2.0),
                        vertical(xx,s*y,KEEPER_NUT-.05,KEEPER_NUT+4.05,1.265))
        a.body(occ,f'{st} FDS1010 M2.5 heat insert',insert,'fastener','fastener')
        for xx,z in stations25.ears(x):
            pair(a,occ,f'{st} Upper coupon arm',s,xx,0,z,'Y',ARM_SEAT,6,-1,ARM_NUT)

def export_meshes(a):
    folder=REV/'Print'
    folder.mkdir(exist_ok=True)
    counts={}
    for name,(solid,axis) in a.prints.items():
        vertices,faces=base.mesh(solid)
        base.write_3mf(folder/(name+'.3mf'),name,vertices,faces,axis)
        counts[name]=[axis,len(faces)//3]
    return counts

def archive(a,directory,name):
    directory.mkdir(exist_ok=True)
    temporary=WORK/(name+'.f3d')
    temporary.unlink(missing_ok=True)
    m=a.design.exportManager
    assert m.execute(m.createFusionArchiveExportOptions(str(temporary),a.root))
    n=base.compare_reopen(a,temporary)
    temporary.replace(directory/temporary.name)
    return n

def fixture(app,boards,data):
    manager=app.importManager
    source=PREV/'Fixtures'/'V6 M1.4 practice and bench.f3d'
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(source)))
    try:
        a=base.Assembly(app,doc)
        materials(a)
        for name,oc in components(a).items():
            if name in ('Upright bench nest M1.4','Precision contact plate FR4'):
                assert oc.deleteMe(),name
        seam=sorted(v[0] for v in data['Daughterboard']['joint']['J1'].values())
        nest,plate=fixtures25.bench(boards['Daughterboard'],seam)
        a.component('Upright bench nest M2.5',nest,'printed','fixture',print_axis='+Z')
        a.component('Precision contact plate FR4',plate,'reference','fixture')
        bolts=a.create('M2.5 probe plate fasteners')
        for i,x in enumerate((55.2,94.8),1):
            pair(a,bolts,f'Probe plate {i}',1,x,0,-.75,'Y',PROBE_HEAD,10,1,PROBE_NUT)
        prints=export_meshes(a)
        folder=REV/'Fixtures'
        folder.mkdir(exist_ok=True)
        n=archive(a,folder,'V6 practice and probe fixture M2.5')
        step=a.create('Probe fixture export')
        a.body(step,'PETG nest',nest,'printed','fixture')
        a.body(step,'FR4 probe plate',plate,'reference','fixture')
        path=WORK/'Upright bench fixture M2.5.step'
        path.unlink(missing_ok=True)
        exp=a.design.exportManager
        assert exp.execute(exp.createSTEPExportOptions(str(path),step.component))
        check=manager.importToNewDocument(manager.createSTEPImportOptions(str(path)))
        try:
            root=fusion.Design.cast(app.activeProduct).rootComponent
            found=[b for b in root.bRepBodies if b.isSolid]+[
                b for o in root.allOccurrences for b in o.bRepBodies if b.isSolid]
            assert len(found)==2
            assert all(abs(x-y)<.00005 for x,y in zip(sorted(b.volume for b in found),
                                                       sorted(b.volume for b in (nest,plate))))
        finally:
            check.close(False)
            doc.activate()
        path.replace(folder/path.name)
        return {'reopened_solids':n,'step_solids':2,'prints':prints}
    finally:
        doc.close(False)

def run(_):
    app=core.Application.get()
    data=json.loads((PREV/'Evidence'/'Results.json').read_text())['native_kiCad']
    boards=read_mounts(data)
    routes=json.loads((REV.parent/'Rev 1'/'Evidence'/'Results.json').read_text())['fusion']['leads']
    m=app.importManager
    doc=m.importToNewDocument(m.createFusionArchiveImportOptions(str(PREV/'V6 Rev 2 Mechanical M1.4.f3d')))
    try:
        a=base.Assembly(app,doc)
        doc.name=NAME
        materials(a)
        populate(a,boards,routes)
        hits=verify.installed(a)
        details=[]
        for left,right,v,*_ in hits:
            if isinstance(v,str):
                continue
            for (_,one),(b,_,_) in a.parts.items():
                if one!=left:
                    continue
                for (_,two),(other,_,_) in a.parts.items():
                    if two!=right or not b.boundingBox.intersects(other.boundingBox):
                        continue
                    trial=BREP.copy(b)
                    if (BREP.booleanOperation(trial,other,fusion.BooleanTypes.IntersectionBooleanType)
                        and trial.lumps.count and abs(trial.volume*1000-v)<.00002):
                        details.append([left,right,v,bounds(trial)])
        report={'fusion':app.version,'installed_overlaps':hits,'interference_witnesses':details}
        (WORK/'build.json').write_text(json.dumps(report,indent=2))
        if hits:
            print('Interferences:', hits[:30])
        report['prints']=export_meshes(a)
        for st,x,s,_ in STATIONS:
            paths=[d['route'] for d in routes if d['station']==st and d['device']=='FDS1010']
            lower=[(str(i),r[:-2],r[-2:]) for i,r in enumerate(paths,1)]
            name=f'{st} Bottom loaded optical frame'
            aux=a.create(name+' printed insertion pilot')
            try:
                body=a.body(aux,name,stations25.frame(x,s,lower,pilot=True),'closure','print')
                assert body.lumps.count==1
                points,faces=base.mesh(body)
                base.write_3mf(REV/'Print'/(name+'.3mf'),name,points,faces,'+Z')
                report['prints'][name]=['+Z',len(faces)//3]
            finally:
                aux.deleteMe()
        (WORK/'build.json').write_text(json.dumps(report,indent=2))
        report['reopened_solids']=archive(a,REV,NAME)
        report['fixture']=fixture(app,boards,data)
        (WORK/'build.json').write_text(json.dumps(report,indent=2))
        print('Reopened',report['reopened_solids'],'solids and',report['fixture']['reopened_solids'],'fixture solids')
    except Exception:
        (WORK/'traceback.txt').write_text(traceback.format_exc())
        raise
    finally:
        doc.close(False)
