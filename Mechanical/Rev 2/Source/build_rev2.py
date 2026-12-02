"""Rebuild and verify the Rev 2 hardware in a separate native Fusion archive."""
import gzip
import importlib
import json
from pathlib import Path
import sys
import traceback

import adsk.core as c
import adsk.fusion as f

HERE = Path(__file__).resolve().parent
REV = HERE.parent
PREVIOUS = REV.parent / 'Rev 1'
WORK = REV / '.work'
NAME = 'V6 Rev 2 Mechanical'
sys.path[:0] = [str(HERE), str(PREVIOUS/'Source')]
import build as tools
import stations
import verify
importlib.reload(stations)
from geometry import BREP, STATIONS, bounds, hexagon, nut, point, screw, subtract, union, vertical, VEC

def add_new(a, routes):
    for s in (-1,1):
        a.component(f'Inverted tower {1 if s<0 else 2}',stations.tower(s),
                    'printed','shell',print_axis='-Z')
    for st,x,s,t in STATIONS:
        jacket = [d['route'] for d in routes if d['station']==st and d['device']=='FDS1010']
        paths = [(str(i), path[:-2], path[-2:]) for i,path in enumerate(jacket,1)]
        a.component(f'{st} Bottom loaded optical frame',stations.frame(x,s,paths),
                    'closure','frame',print_axis='+Z')
        a.component(f'{st} FDS1010 sliding keeper',stations.lock(x,s),
                    'lid','keeper',print_axis='+Z')
        a.component(f'{st} Coupon yoke' if t else '4 Open control yoke',stations.yoke(x,s,t),
                    'closure','yoke',print_axis='-Y' if s>0 else '+Y')
        if t:
            a.component(f'{st} Rounded coupon {t:.4f} mm',stations.coupon_blank(x,s,t),
                        'sample','sample')
        xx,yy=stations.lock_axis(x)
        hardware=a.create(f'{st} Captive keeper and coupon hardware')
        a.body(hardware,'M2 keeper heat insert',stations.insert(x,s),'fastener','fastener')
        keeper_bolt=union(vertical(xx,s*yy,6.47,10.47,.98),
                          vertical(xx,s*yy,10.47,11.97,1.90,1.76))
        subtract(keeper_bolt,hexagon(xx,s*yy,0,11.07,12.01,1.5,'Z'))
        a.body(hardware,'M2 x 4 keeper screw',keeper_bolt,'fastener','fastener')
        for i,(xx,z) in enumerate(stations.ears(x),1):
            a.body(hardware,f'Arm {i} nut',nut(xx,0,z,min(s*16.29,s*17.89),'Y'),'fastener','fastener')
            seat,length=(19.04,3) if i==1 else (18.62,4)
            a.body(hardware,f'Arm {i} M2 x {length} screw',screw(xx,0,z,'Y',s*seat,-s,length),'fastener','fastener')

def retain(a):
    hosts=[]
    for occ in tuple(a.root.occurrences):
        n=occ.component.name
        if n in tools.MGMT_NAMES:
            hosts.append(occ)
            continue
        if (n.startswith('Paired tower') or n[2:].startswith(
                ('Lower ceramic retainer','Upper flange seat','Aperture lid','Coupon carrier',
                 'Blank control carrier','Reference coupon'))):
            if not occ.deleteMe():
                raise RuntimeError(f'Unable to replace {n}')
            continue
        if n.startswith('Independent roof thickness'):
            continue
        print_axis=None
        if n.endswith(' populated'):
            def group(b, _):
                return ('pcb' if b=='Routed FR4 core' else 'land' if ' land ' in b
                        else 'plug' if b.startswith('J1 keyed') else 'package')
        elif n == 'Eighteen solder fillet allowances':
            def group(*_): return 'solder'
        elif n.startswith('M2 '):
            def group(*_): return 'fastener'
        elif n[2:].startswith('FDS'):
            def group(b, part):
                return ('detector solder' if b.endswith('solder envelope') else
                        'detector' if b.startswith(('TO-5','3.6 mm','Ceramic','10 mm')) else
                        'upper wire' if 'FDS100 ' in part else 'lower wire')
        elif 'tape seal' in n:
            def group(*_): return 'tape'
        elif 'comb' in n:
            def group(*_): return 'seal'
            print_axis='+Z'
        elif n in ('Inverted lower bracket','Removable upper restraint','Solder access shutter'):
            mapped={'Inverted lower bracket':('bracket','-Z','Shared lower holder'),
                    'Removable upper restraint':('restraint','-Z',n),
                    'Solder access shutter':('shutter','-Y',n)}
            category,print_axis,n=mapped[n]
            occ.component.name=n
            def group(*_): return category
        else:
            raise RuntimeError(f'Unrecognized component in Rev 1 source {n}')
        for b in occ.bRepBodies:
            name=n if n=='Shared lower holder' else b.name
            if name!=b.name:
                b.nativeObject.name=name
            a.parts[(occ.fullPathName,name)]=(BREP.copy(b),group(name,n),'reference')
            if print_axis:
                a.prints[n]=(b,print_axis)
    return sorted(hosts,key=lambda o:tools.MGMT_NAMES.index(o.component.name))

def export_meshes(a):
    source=REV.parents[1]/'Blender'/'Source'
    sys.path.insert(0,str(source))
    from export_fusion import triangulate
    hardware_mesh={}
    items=[]
    for occ in a.root.occurrences:
        component=occ.component.name
        if component in tools.MGMT_NAMES or component.endswith(' populated') or component.startswith(
                ('Independent roof','Eighteen solder')):
            continue
        for b in occ.bRepBodies:
            item=triangulate(b)
            item.update(path=[component],name=b.name,material=b.appearance.name,
                        volume_mm3=b.volume*1000)
            items.append(item)
            if 'Captive keeper' in component:
                hardware_mesh[component+' '+b.name]=[item['vertices'],item['indices']]
    with gzip.open(WORK/'mesh.json.gz','wt',compresslevel=4) as stream:
        json.dump(items,stream,separators=(',',':'))
    path=WORK/'optical_mesh.json'
    optical=json.loads(path.read_text())
    optical.update(hardware_mesh)
    path.write_text(json.dumps(optical,separators=(',',':')))

def finish(a,host):
    folder=REV/'Coupons'
    folder.mkdir(exist_ok=True)
    exporter=a.design.exportManager
    for occ in a.root.occurrences:
        name=occ.component.name
        if 'Rounded coupon' in name:
            candidate=WORK/(name+'.step')
            if candidate.exists():
                candidate.unlink()
            if not exporter.execute(exporter.createSTEPExportOptions(str(candidate),occ.component)):
                raise RuntimeError('STEP export failed for '+name)
            candidate.replace(folder/(name+'.step'))
    for occ in host:
        occ.isLightBulbOn=True
    view=a.app.activeViewport
    cam=view.camera
    cam.eye=point(125,-168,115)
    cam.target=point(56,0,14)
    cam.upVector=VEC(0,0,1)
    cam.cameraType=c.CameraTypes.OrthographicCameraType
    cam.viewExtents=14.2
    cam.isSmoothTransition=False
    view.camera=cam
    view.refresh()

def run(_):
    app=c.Application.get()
    manager=app.importManager
    WORK.mkdir(exist_ok=True)
    input_archive=PREVIOUS/'V6 Rev 1 Mechanical.f3d'
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(input_archive)))
    try:
        a=tools.Assembly(app,doc)
        for color in tools.COLORS:
            material=a.design.appearances.itemByName('Rev 1 '+color)
            if material:
                a.appearances[color]=material
        doc.name=NAME
        host=retain(a)
        routes=json.loads((PREVIOUS/'Evidence'/'Results.json').read_text())['fusion']['leads']
        add_new(a,routes)
        findings=verify.installed(a)
        details=[]
        by_name={}
        for (_,name),(body,_,_) in a.parts.items():
            by_name.setdefault(name,[]).append(body)
        for left,right,v,*_ in findings:
            for b in by_name[left]:
                for other in by_name[right]:
                    trial=BREP.copy(b)
                    if (b.boundingBox.intersects(other.boundingBox) and
                        BREP.booleanOperation(trial,other,f.BooleanTypes.IntersectionBooleanType) and
                        trial.lumps.count and abs(trial.volume*1000-v)<.00002):
                        details.append([left,right,v,bounds(trial)])
        report={'version':app.version,'interferences':findings,'interference_witnesses':details}
        (WORK/'fusion.json').write_text(json.dumps(report,indent=2))
        if (WORK/'geometry_only').exists():
            doc.close(False)
            print('Installed fit checked. See Rev 2 .work/fusion.json.')
            return
        tools.REV,tools.WORK = REV,WORK
        report['prints']=tools.export_prints(a)
        export_meshes(a)
        finish(a,host)
        candidate=WORK/(NAME+'.f3d')
        if candidate.exists():
            candidate.unlink()
        exporter=a.design.exportManager
        if not exporter.execute(exporter.createFusionArchiveExportOptions(str(candidate),a.root)):
            raise RuntimeError('Fusion archive export failed')
        report['reopened_solids']=tools.compare_reopen(a,candidate)
        candidate.replace(REV/(NAME+'.f3d'))
        (WORK/'fusion.json').write_text(json.dumps(report,indent=2))
        print(f'Exported {len(a.prints)} prints and reopened {report["reopened_solids"]} solids.')
    except Exception:
        (WORK/'traceback.txt').write_text(traceback.format_exc())
        doc.close(False)
        raise
