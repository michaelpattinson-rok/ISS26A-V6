"""Build and verify V6 Rev 1 Mechanical in the open Fusion session."""
import json
from pathlib import Path
import sys
import traceback
import zipfile

import adsk.core as c
import adsk.fusion as f

HERE=Path(__file__).resolve().parent
REV=HERE.parent
MECH=REV.parent
WORK=REV/'.work'
NAME='V6 Rev 1 Mechanical'
sys.path.insert(0,str(HERE))
import geometry
import importlib
importlib.reload(geometry)
from geometry import (BREP, VEC, STATIONS, BOARD_FIXINGS, TOWER_FEET, TOWER_JOINTS,
                      UPPER_FIXINGS, LOWER_FIXINGS, point, box, sidebox, cylinder, vertical,
                      rounded, bounds, located, translation, intersection, union, subtract,
                      lower_bracket, tower, upper_seat, lower_retainer, upper_lid, restraint,
                      coupon, shutter, lower_routes, upper_routes, emit_path, detector_upper,
                      detector_lower, upper_exit, lower_exit, screw, nut)

COLORS={
    'printed': (47,49,54), 'lid': (65,67,74), 'closure': (81,86,90),
    'plate': (35,99,78), 'electronics': (41,43,48), 'land': (190,143,63),
    'solder': (190,194,197), 'sensor': (172,126,58), 'glass': (65,106,152),
    'ceramic': (119,82,66), 'wire': (181,154,95), 'red': (181,59,61),
    'black': (32,34,38), 'tape': (23,25,30), 'sample': (171,144,117),
    'fastener': (166,177,185), 'reference': (138,112,102), 'gauge': (241,130,61),
}
MISSING={'F1':3.05,'J4':2.15,'U1':1.05,'U2':1.05,'U3':1.05,'U4':1.05,
         'U5':1.05,'U6':1.60,'U43':1.05,'U44':1.05,'RT1':1.10,'RT2':1.10}
MGMT_NAMES=('Guide tube','Processor end cover','Processor back cover','Distal end cap',
            'PCB6019 host module')

def coordinate_system(origin, x, y, z):
    m=c.Matrix3D.create()
    m.setWithCoordinateSystem(point(*origin), VEC(*x),VEC(*y),VEC(*z))
    return m

def read_step(app,path,predicate=lambda n:True):
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createSTEPImportOptions(str(path)))
    if not doc:
        raise RuntimeError(f'Cannot open {path.name}')
    try:
        root=f.Design.cast(app.activeProduct).rootComponent
        parts=[]
        for occ in root.allOccurrences:
            if predicate(occ.component.name):
                parts.extend((occ.component.name,BREP.copy(b),b.appearance.name)
                             for b in occ.bRepBodies if b.isSolid)
        return parts
    finally:
        doc.close(False)

def named_bodies(root):
    return [(occ.fullPathName + '/' + b.name,b) for occ in root.allOccurrences
            for b in occ.bRepBodies if b.isSolid]

class Assembly:
    def __init__(self,app,doc):
        self.app=app
        self.doc=doc
        self.design=f.Design.cast(app.activeProduct)
        self.design.designType=f.DesignTypes.DirectDesignType
        self.root=self.design.rootComponent
        self.appearances={}
        self.parts={}
        self.prints={}
        self.motion=[]
        self.library=app.materialLibraries.itemByName('Fusion Appearance Library')
        self.template=self.library.appearances.itemByName('Paint - Enamel Glossy (White)') if self.library else None

    def create(self,name,parent=None,hide=False):
        occ=(self.root if parent is None else parent.component).occurrences.addNewComponent(c.Matrix3D.create())
        if occ is None:
            raise RuntimeError('Cannot add component '+name)
        occ.component.name=name
        occ.isLightBulbOn=not hide
        return occ

    def paint(self,b,color):
        if color not in self.appearances and self.template:
            appearance=self.design.appearances.addByCopy(self.template,'Rev 1 '+color)
            prop=next((c.ColorProperty.cast(p) for p in appearance.appearanceProperties
                       if c.ColorProperty.cast(p)),None)
            if prop:
                prop.value=c.Color.create(*COLORS[color],255)
            self.appearances[color]=appearance
        if color in self.appearances:
            b.appearance=self.appearances[color]

    def body(self,occ,name,solid,color,group):
        if not solid or not solid.isSolid or solid.lumps.count<1:
            raise ValueError(f'Invalid {group} solid {name}')
        b=occ.component.bRepBodies.add(solid)
        b.name=name
        self.paint(b,color)
        self.parts[(occ.fullPathName,name)]=(solid,group,color)
        return b

    def component(self,name,solid,color,group,*,print_axis=None,move=None,parent=None):
        occ=self.create(name,parent)
        b=self.body(occ,name,solid,color,group)
        if print_axis:
            if solid.lumps.count!=1:
                meshes=[bounds(lump) for lump in solid.lumps]
                raise ValueError(f'{name}: disconnected print {meshes}')
            self.prints[name]=(b,print_axis)
        if move:
            self.motion.append((occ,move))
        return occ

def add_boards(a, inputs, board_data, plug):
    maps={
        'Motherboard':coordinate_system((-100,100,-1.6),(1,0,0),(0,1,0),(0,0,1)),
        'Daughterboard':coordinate_system((0,.8,70),(1,0,0),(0,0,1),(0,-1,0)),
    }
    manifest={}
    for name,parts in inputs.items():
        pose=maps[name]
        board=a.create(name+' populated')
        manifest[name]={'step_bodies':len(parts),'core':None}
        for i,(tag,body,appearance) in enumerate(parts,1):
            is_core=tag.endswith('_PCB')
            fit=located(body,pose)
            a.body(board,'Routed FR4 core' if is_core else f'{tag} {i:03d}',fit,
                   'plate' if is_core else 'electronics','pcb' if is_core else 'package')
            if is_core:
                manifest[name]['core']=bounds(fit)
        if name=='Motherboard':
            bounds_expected=[[0,-21.9,-1.6],[112,21.9,-.09]]
            assert manifest[name]['core']==bounds_expected, manifest[name]
            for ref,h in MISSING.items():
                x0,x1,y0,y1=board_data[name][ref]['courtyard']
                a.body(board,ref+' maximum courtyard envelope',rounded((x0+x1)/2,(y0+y1)/2,
                       x1-x0,y1-y0,0,h,.16),'reference','package')
            manifest[name]['envelopes_mm']=MISSING
            a.body(board,'J1 keyed provider plug',plug,'electronics','plug')
        else:
            assert manifest[name]['core']==[[47,-.71,0],[104,.8,36.4]], manifest[name]
        joint='J2' if name=='Motherboard' else 'J1'
        for pin,pad in board_data[name][joint]['pads'].items():
            x1,x2,v1,v2=pad['area']
            if name=='Motherboard':
                metal=box(x1,x2,v1,v2,0,.035)
            else:
                metal=box(x1,x2,-.835,-.8,v1,v2)
            a.body(board,f'{joint}.{pin} land {pad["net"]}',metal,'land','land')
    solder=a.create('Eighteen solder fillet allowances')
    for index, pad in board_data['Motherboard']['J2']['pads'].items():
        x,_=pad['at']
        # Exact lands set the datum. The maximum hand fillet is an assembly gauge.
        solid=box(x-.46,x+.46,-2.24,-.77,.035,1.37)
        a.body(solder,f'Joint {int(index):02d}',solid,'solder','solder')
    return manifest

def add_prints_and_detectors(a,boards):
    upper={st:boards['Daughterboard'][f'D{st}1'] for st,*_ in STATIONS}
    lower={st:boards['Motherboard'][f'D1{st}'] for st,*_ in STATIONS}
    a.component('Inverted lower bracket',lower_bracket(),'printed','bracket',
                print_axis='-Z',move=(0,0,-12))
    for s in (-1,1):
        a.component(f'Paired tower {1 if s<0 else 2}',tower(s,upper),
                    'printed','tower',print_axis='-Z',move=(0,s*15,0))
    a.component('Removable upper restraint',restraint(),'lid','restraint',print_axis='-Z',move=(0,0,24))
    a.component('Solder access shutter',shutter(),'closure','shutter',print_axis='-Y',move=(0,-18,-6))
    formed=[]
    for st,x,s,t in STATIONS:
        low=tuple(lower_routes(x,s,lower[st]))
        up=tuple(upper_routes(x,s,upper[st]))
        a.component(f'{st} Lower ceramic retainer',lower_retainer(x,s),'closure','retainer',
                    print_axis='+Z',move=(0,s*15,5))
        a.component(f'{st} Upper flange seat',upper_seat(x,s),'closure','retainer',
                    print_axis='+Z',move=(0,s*15,7))
        a.component(f'{st} Aperture lid 0.40 mm',upper_lid(x,s),'lid','lid',
                    print_axis='-Z',move=(0,s*14,12))
        a.component(f'{st} '+('Coupon carrier' if t else 'Blank control carrier'),
                    coupon(x,s,t),'closure','drawer',print_axis='+Z',move=(0,s*26,0))
        if t:
            a.component(f'{st} Reference coupon {t:.2f} mm',
                        sidebox(s,x-7.75,x+7.75,4.65,17.84,13.03,13.03+t),
                        'sample','sample',move=(0,s*27,2))
        for i,(body,name) in enumerate(zip(upper_exit(x,s,up),
                                           ('Upper comb base','Upper offset comb','Upper tape seal'))):
            a.component(f'{st} {name}',body,'closure' if i<2 else 'tape','seal' if i<2 else 'tape',
                        print_axis='+Z' if i<2 else None,move=(0,s*14,5+i))
        for i,(body,name) in enumerate(zip(lower_exit(x,s,low),
                                           ('Lower comb A','Lower comb B','Lower tape seal'))):
            a.component(f'{st} {name}',body,'closure' if i<2 else 'tape','seal' if i<2 else 'tape',
                        print_axis='+Z' if i<2 else None,move=(0,s*16,-3-i))
        top=a.create(f'{st} FDS100 formed')
        a.motion.append((top,(0,s*15,10)))
        can,face=detector_upper(x,s)
        a.body(top,'TO-5 case and keyed tab',can,'sensor','detector')
        a.body(top,'3.6 mm square optical face',face,'glass','detector')
        stock=a.create('Stock leads 38.1 mm',top,hide=True)
        for pin,path in up:
            name={'1':'A anode','2':'G case','3':'K cathode'}[pin]
            a.body(top,name,emit_path(path,.2),'wire','upper wire')
            ux,uy,uz=path[0]
            a.body(stock,name,vertical(ux,uy,uz,uz+38.1,.2),'wire','stock')
            formed.append(dict(station=st,device='FDS100',terminal=name,ref=f'D{st}1',route=path))
            px,pz=upper[st]['pads'][pin]['at']
            a.body(top,name+' solder envelope',
                          cylinder((px,-s*.795,pz),(px,-s*1.19,pz),.44,.31),'solder','detector solder')
        bot=a.create(f'{st} FDS1010 formed')
        a.motion.append((bot,(0,s*15,1)))
        can,face=detector_lower(x,s)
        a.body(bot,'Ceramic and package',can,'ceramic','detector')
        a.body(bot,'10 mm square optical face',face,'glass','detector')
        stock=a.create('Stock leads 69.3 mm',bot,hide=True)
        for pin,jacket,bare in low:
            red=pin=='1'
            name='A red anode' if red else 'K black cathode'
            color='red' if red else 'black'
            a.body(bot,name+' insulation',emit_path(jacket,.35),color,'lower wire')
            a.body(bot,name+' stripped tail',emit_path(bare,.128),'wire','lower wire')
            px,py=lower[st]['pads'][pin]['at']
            a.body(bot,name+' solder envelope',vertical(px,py,-1.99,-1.51,.41,.49),
                   'solder','detector solder')
            ux,uy,uz=jacket[0]
            d=1 if x==65 else -1
            a.body(stock,name,cylinder((ux,uy,uz),(ux+69.3*d,uy,uz),.35),color,'stock')
            formed.append(dict(station=st,device='FDS1010',terminal=name,ref=f'D1{st}',route=jacket+bare))
    trials=a.create('Independent roof thickness specimens',hide=True)
    for thickness in (.20,.40,.60):
        a.component(f'Roof specimen {thickness:.2f} mm',upper_lid(65,-1,thickness,True),
                    'printed','trial',print_axis='-Z',parent=trials)
    return formed

def add_fasteners(a):
    fasteners=a.create('M2 sleeves screws and captive nuts')
    def add(name,x,y,z,axis,seat,direction,length,lo):
        a.body(fasteners,name+f' screw M2 x {length}',screw(x,y,z,axis,seat,direction,length),
               'fastener','fastener')
        a.body(fasteners,name+' M2 nut',nut(x,y,z,lo,axis),'fastener','fastener')
    for i,x in enumerate(BOARD_FIXINGS,1):
        for s in (-1,1):
            add(f'Bracket foot {i} {s:+}',x,s*4.1,0,'Z',-1.6,1,8,4.53)
    for i,x in enumerate(TOWER_FEET,1):
        for s in (-1,1):
            add(f'Tower standoff {i} {s:+}',x,s*10.5,0,'Z',-1.6,1,8,4.53)
    for i,x in enumerate(TOWER_JOINTS,1):
        for s in (-1,1):
            add(f'Removable tower joint {i} {s:+}',x,s*13.8,0,'Z',8.25,-1,4,4.40)
    for i,x in enumerate(LOWER_FIXINGS,1):
        add(f'Lower upright fixing {i}',x,0,4.55,'Y',-.8,1,8,3.43)
    for i,x in enumerate(UPPER_FIXINGS,1):
        add(f'Upper upright fixing {i}',x,0,27,'Y',-.8,1,8,3.10)

def mesh(b):
    calc=b.meshManager.createMeshCalculator()
    calc.surfaceTolerance=.004
    calc.maxSideLength=.4
    tri=calc.calculate()
    return [round(v*10,5) for v in tri.nodeCoordinatesAsDouble],list(tri.nodeIndices)

def write_3mf(path, name, vertices, indices, axis):
    import xml.etree.ElementTree as xml
    ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
    xml.register_namespace('',ns)
    def child(el,tag, **kw):
        return xml.SubElement(el,f'{{{ns}}}{tag}',kw)
    doc=xml.Element(f'{{{ns}}}model',unit='millimeter')
    res=child(doc,'resources')
    obj=child(res,'object',id='1',type='model',name=name)
    body=child(obj,'mesh')
    nodes=child(body,'vertices')
    faces=child(body,'triangles')
    transforms={
        '+Z':lambda x,y,z:(x,y,z), '-Z':lambda x,y,z:(x,-y,-z),
        '+Y':lambda x,y,z:(x,-z,y), '-Y':lambda x,y,z:(x,z,-y),
    }
    nodes_raw=[transforms[axis](*p) for p in zip(*(iter(vertices),)*3)]
    lower=[min(row) for row in zip(*nodes_raw)]
    for xx,yy,zz in nodes_raw:
        child(nodes,'vertex',x=f'{xx-lower[0]:.5f}',y=f'{yy-lower[1]:.5f}',z=f'{zz-lower[2]:.5f}')
    for v1,v2,v3 in zip(*(iter(indices),)*3):
        child(faces,'triangle',v1=str(v1),v2=str(v2),v3=str(v3))
    build=child(doc,'build')
    child(build,'item',objectid='1')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml','''<?xml version="1.0"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>''')
        archive.writestr('_rels/.rels','''<?xml version="1.0"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>''')
        archive.writestr('3D/3dmodel.model',xml.tostring(doc,encoding='UTF-8',xml_declaration=True))

def export_prints(a):
    folder=REV/'Print'
    folder.mkdir(exist_ok=True)
    report={}
    cache={}
    for name,(body,axis) in a.prints.items():
        vertices,triangles=mesh(body)
        cache[name]=[vertices,triangles]
        path=folder/(name+'.3mf')
        write_3mf(path,name,vertices,triangles,axis)
        report[name]={'build_axis':axis,'triangles':len(triangles)//3,
                      'volume_mm3':round(body.volume*1000,3)}
    for name, (solid, group, _) in [(path[1],data) for path,data in a.parts.items()]:
        if group=='tape':
            matches=[b for o in a.root.occurrences for b in o.bRepBodies if b.name==name]
            if len(matches)==1:
                cache[name]=mesh(matches[0])
    (WORK/'optical_mesh.json').write_text(json.dumps(cache,separators=(',',':')))
    return report

def export_views(a,host):
    views=REV/'Views'
    views.mkdir(exist_ok=True)
    view=a.app.activeViewport
    def take(label, eye, target, extents):
        cam=view.camera
        cam.eye=point(*eye)
        cam.target=point(*target)
        cam.upVector=VEC(0,0,1)
        cam.cameraType=c.CameraTypes.OrthographicCameraType
        cam.viewExtents=extents
        cam.isSmoothTransition=False
        view.camera=cam
        view.refresh()
        if not view.saveAsImageFile(str(views/(label+'.png')),1800,1200):
            raise RuntimeError('Fusion view failed '+label)
    tube, end=host[0],host[3]
    tube.isLightBulbOn=False
    end.isLightBulbOn=False
    take('Installed assembly', (103,-175,119),(52,0,14),13.6)
    for occ in host:
        occ.isLightBulbOn=False
    poses=[(occ,occ.transform2) for occ,_ in a.motion]
    try:
        for occ,move in a.motion:
            occ.transform2=translation(*move)
        take('Exploded assembly',(108,-168,169),(73,0,24),14.1)
    finally:
        for occ,pose in poses:
            occ.transform2=pose
        for occ in host[1:]:
            occ.isLightBulbOn=True
    take('Cassette in MicroLab', (143,-188,131),(57,0,14),15.3)
    hidden=[o for o in a.root.occurrences if o.component.name.startswith(('Paired tower 1','1 Aperture','3 Aperture','Solder access','Removable upper'))]
    try:
        for occ in hidden:
            occ.isLightBulbOn=False
        take('Detector seats and joint', (134,-153,109),(75,-1,15),8.3)
    finally:
        for occ in hidden:
            occ.isLightBulbOn=True
    tube.isLightBulbOn=True
    take('Closed MicroLab', (143,-188,131),(57,0,14),16.0)
    tube.isLightBulbOn=False
    end.isLightBulbOn=False

def compare_reopen(a, archive):
    before={n:(b.faces.count,round(b.volume*1000,5),bounds(b)) for n,b in named_bodies(a.root)}
    manager=a.app.importManager
    reopened=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(archive)))
    if not reopened:
        raise RuntimeError('Could not reopen the new Fusion archive')
    try:
        root=f.Design.cast(a.app.activeProduct).rootComponent
        after={n:(b.faces.count,round(b.volume*1000,5),bounds(b)) for n,b in named_bodies(root)}
        if before.keys()!=after.keys():
            raise RuntimeError('Fusion occurrence or body names changed on archive round trip')
        for name,(faces,volume,bb) in before.items():
            other_faces,other_volume,other_bb=after[name]
            if faces!=other_faces or abs(volume-other_volume)>.001 or any(
                    abs(x-y)>.001 for ar,br in zip(bb,other_bb) for x,y in zip(ar,br)):
                raise RuntimeError('Fusion reopened with different geometry at '+name)
        return len(after)
    finally:
        reopened.close(False)
        a.doc.activate()

def build(app):
    inputs={name:read_step(app,WORK/(name+'.step')) for name in ('Motherboard','Daughterboard')}
    plug_parts=read_step(app,MECH/'MicroLab'/'ISS300_Exp_Template.step',
                         lambda n:'877583416' in n)
    if len(plug_parts)!=1:
        raise RuntimeError('Provider J1 model was missing or ambiguous')
    plug=located(plug_parts[0][1],coordinate_system((0,22,0),(0,-1,0),(1,0,0),(0,0,1)))
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(MECH/'MicroLab'/'MicroLab Host.f3d')))
    try:
        a=Assembly(app,doc)
        doc.name=NAME
        host=[next(o for o in a.root.occurrences if o.component.name==name) for name in MGMT_NAMES]
        datums=json.loads((WORK/'board_data.json').read_text())
        package_manifest=add_boards(a,inputs,datums,plug)
        formed=add_prints_and_detectors(a,datums)
        add_fasteners(a)
        import verify
        importlib.reload(verify)
        collisions=verify.installed(a)
        report={'fusion':app.version,'boards':package_manifest,'leads':formed,'overlaps':collisions}
        (WORK/'fusion.json').write_text(json.dumps(report,indent=2))
        if (WORK/'geometry_only').exists():
            doc.close(False)
            print('Checked CAD geometry. See fusion.json.')
            return
        report['prints']=export_prints(a)
        export_views(a,host)
        archive=REV/(NAME+'.f3d')
        exporter=a.design.exportManager
        candidate=WORK/(NAME+'.f3d')
        if candidate.exists(): candidate.unlink()
        if not exporter.execute(exporter.createFusionArchiveExportOptions(str(candidate),a.root)):
            raise RuntimeError('Fusion native archive export failed')
        report['reopened_solids']=compare_reopen(a,candidate)
        candidate.replace(archive)
        (WORK/'fusion.json').write_text(json.dumps(report,indent=2))
        print(f'Fusion reopened {report["reopened_solids"]} solids, exported {len(report["prints"])} print models.')
        print(f'Interference records: {len(collisions)}')
    except Exception:
        (WORK/'traceback.txt').write_text(traceback.format_exc())
        doc.close(False)
        raise

def run(_):
    build(c.Application.get())
