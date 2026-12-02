"""Build the fifteen editable gallery scenes from the saved render inputs."""
from pathlib import Path
import csv
import gzip
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT/'Blender/Source'))
import build_microlab as model
import scene_tools as studio

studio.WORK = HERE/'Inputs'
bpy.ops.wm.read_factory_settings(use_empty=True)
working = bpy.context.scene
boards = {}
for name, count in [('Motherboard',220),('Daughterboard',29)]:
    boards[name] = studio.collection(name, working.collection)
    model.import_kicad(name, boards[name], expected_packages=count)
palette = model.materials()
placements = json.loads((studio.WORK/'placements.json').read_text())
extras = studio.collection('Dimensioned packages', boards['Motherboard'])
model.proxy_parts(extras, palette, {r:placements[r] for r in ['F1','J4']})


def add_package(ref, dims, material):
    data = placements[ref]
    x,y = data['center']
    group = studio.collection(ref+' body and terminals', extras)
    model.cube(ref+' | package', group, material, (x,y,.09+dims[2]/2), dims, chamfer=.10)
    for pad in data['pads']:
        if not pad['name'].isdigit():
            continue
        px,py = pad['center']
        if ref == 'U41':
            center, size = ((x+px*3)/4,py,.15), (1.65,.4,.25)
        else:
            center, size = (px,py,.10), (1.0,.82,.18)
        model.cube(ref+' | pin '+pad['name'], group, palette['Tinned termination'], center, size, chamfer=.04)


add_package('U41',(4.4,4.3,2.0),palette['Package moulding'])
add_package('Y1',(3.2,2.5,.80),palette['Tinned termination'])
bpy.context.view_layer.update()


def package_objects(board, ref):
    return [o for o in boards[board].all_objects if o.type=='MESH' and
            (o.name.startswith(ref+' |') or any(c.name.startswith(ref+' |') for c in o.users_collection)
             or o.parent and o.parent.name.split('.')[0]==ref)]


ink = studio.solid_material('Package marking', (.51,.51,.46), .79)
for board in boards:
    refs = [r['Designator'] for r in csv.DictReader((ROOT/board/'Factory CPL.csv').open())]
    assert all(package_objects(board, ref) for ref in refs), board
    marks = {r:'OAVQ' for r in (['U11','U12','U13','U14'] if board=='Motherboard' else ['U11','U21','U31','U41'])}
    if board=='Motherboard':
        marks.update({f'U{i}':'OCMQ' for i in range(1,6)})
        marks.update(U6='131M08', U40='TPS\n26601', U42='10YF', U43='SAU', U44='SAU',
                     U45='TXU0304', U46='TXU0304', U47='TXU0304', U48='AVP')
    for ref,mark in marks.items():
        points = [o.matrix_world@Vector(v) for o in package_objects(board,ref) for v in o.bound_box]
        a,b = [Vector(tuple(map(f,zip(*points)))) for f in (min,max)]
        pos = (a+b)*.5
        if board=='Motherboard':
            direction,up = Vector((0,0,1)),Vector((0,1,0))
            pos.z = b.z+.016
            height = b.y-a.y
        else:
            sign = 1 if pos.y>0 else -1
            direction,up = Vector((0,sign,0)),Vector((0,0,1))
            pos.y = (b.y if sign>0 else a.y)+sign*.016
            height = b.z-a.z
        rot = math.pi/2 if mark in ('OAVQ','AVP','10YF') and b.x-a.x>height else 0
        curve = bpy.data.curves.new(ref+' device code','FONT')
        curve.body,curve.size = mark, (.64 if ref=='U6' else .55)
        curve.align_x = curve.align_y = 'CENTER'
        ob = bpy.data.objects.new(ref+' device marking',curve)
        boards[board].objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Matrix((up.cross(direction),up,direction)).transposed()@Matrix.Rotation(rot,3,'Z')).to_euler()
        curve.materials.append(ink)

hand = studio.collection('Motherboard hand fitted packages', working.collection)
for ref in ('U41','L1'):
    for ob in package_objects('Motherboard',ref):
        model.move_into(ob,hand)
detectors = {n:studio.collection(n+' detectors',working.collection) for n in boards}
evidence = json.loads((ROOT/'Mechanical/Rev 3/Evidence/Results.json').read_text())['opened']['instrument']
bodies = []
with gzip.open(studio.WORK/'Rev 3 geometry.json.gz','rt') as source:
    for group,name,coords,indices in json.load(source):
        vertices = list(zip(*(iter(coords),)*3))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices,[],list(zip(*(iter(indices),)*3)))
        mesh.update()
        ob = bpy.data.objects.new(name,mesh)
        ob['Fusion component'] = group
        ob['Fusion body'] = name
        bodies.append((group,name,ob))
        if name.startswith(('FDS100 ','FDS1010 ')):
            detectors['Daughterboard' if name.startswith('FDS100 ') else 'Motherboard'].objects.link(ob)
        elif group=='Hand fitted keyed J1':
            hand.objects.link(ob)
        k = 'PETG tower' if group.startswith('Tower ') else 'PETG carrier and seat'
        if 'screw' in name.lower() or 'nut' in name.lower() or 'fasteners' in group: k='Screw and nut steel'
        if 'fillet' in name or group.startswith('Eighteen'): k='Solder'
        if any(x in name for x in ('metal package','formed leg','stripped tail')): k='Gold plate and leads'
        if 'active face' in name or 'glass window' in name: k='Optical window'
        if 'ceramic package' in name: k='Detector ceramic'
        if 'jacket' in name: k='Anode insulation' if 'red' in name else 'Cathode insulation'
        if 'specimen' in group: k='Reference coupon'
        if 'tape' in name: k='Black tape'
        if group=='Hand fitted keyed J1': k='Black connector'
        mesh.materials.append(palette[k])
        if k=='Black connector':
            mesh.materials.append(palette['Gold plate and leads'])
            for face in mesh.polygons:
                if face.center.x < -3.30 or face.center.x > 1.48:face.material_index=1
        record = evidence.get(group+' / '+name,evidence.get(group,{}))
        if 'bounds_mm' in record:
            bounds=[list(map(min,zip(*vertices))),list(map(max,zip(*vertices)))]
            assert max(abs(x-y) for a,b in zip(bounds,record['bounds_mm']) for x,y in zip(a,b))<.07,(group,name)

assert sum(g.startswith('Eighteen') for g,_,_ in bodies)==18
assert sum(n.startswith(('FDS1010 ','FDS100 ')) for _,n,_ in bodies)==64
assert any(g=='Hand fitted keyed J1' for g,_,_ in bodies)


def view(name, pos, direction, span, size, up=None):
    scene = bpy.data.scenes.new(name)
    group = studio.collection(name+' studio',scene.collection)
    camera = studio.camera(name+' camera',group,pos,Vector(direction).normalized()*160,span)
    scene.camera = camera
    if up is not None:
        u,d=Vector(up),Vector(direction).normalized()
        camera.rotation_euler=Matrix((u.cross(d),u,d)).transposed().to_euler()
    for offset,power,radius in [((-48,-32,95),98000,62),((45,36,64),57000,65),((15,-30,-70),60000,70)]:
        studio.area('Softbox',group,Vector(pos)+Vector(offset),pos,radius,power,(1,1,1))
    scene.world = bpy.data.worlds.new(name+' lighting')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value=(.80,.85,.91,1)
    bg.inputs['Strength'].default_value=.65
    scene.render.engine='CYCLES'
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=10
    scene.render.film_transparent=True
    scene.render.image_settings.color_mode='RGBA'
    scene.render.resolution_x,scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.filepath='//Renders/'+name+'.png'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001
    scene.unit_settings.length_unit='MILLIMETERS'
    return scene


for board, parts in boards.items():
    mother=board=='Motherboard'
    for face,sign in [('front',1),('back',-1)]:
        for state in ('Factory','Hand soldered'):
            scene=view(f'{board} {face} - {state}', (53.5,0,0) if mother else (75,0,18.2),
                       (0,0,sign) if mother else (0,-sign,0),125 if mother else 60,
                       (4000,1610) if mother else (3200,2250),(0,1,0) if mother else (0,0,1))
            scene.collection.children.link(parts)
            if state=='Hand soldered':
                scene.collection.children.link(detectors[board])
                if mother: scene.collection.children.link(hand)

shells={'Tower 1 and 3','Tower 2 and 4','M2.5 tower fasteners','Solder access shutter','Removable upper restraint'}
parts_offset={'1 Flange fork':(-13,0,6),'1 Ceramic keeper':(0,-11,0),'1 Coupon rail':(0,-24,1),
              '1 Upper lead cap':(0,-9,0),'1 Lower wire cap':(5,0,0),'1 PP specimen':(0,-12,1)}


def offset(stage,group,name):
    if stage==4:
        if group=='1 Station fasteners':
            offsets=({'Frame':(0,0,5),'Fork':(-13,0,11),'Rail':(0,-24,6),'Keeper':(0,-11,5)}
                     if 'x 6' in name else {'Frame':(-4,0,-2),'Fork':(0,-4,0),'Rail':(0,-5,0),'Keeper':(0,0,-3)})
            return offsets[name.split()[0]]
        return parts_offset.get(group)
    if stage==7:
        if group.startswith('Tower '):return (0,-13 if group.endswith('3') else 13,28)
        if group=='Removable upper restraint':return (0,0,42)
        if group=='Solder access shutter':return (0,-29,5)
        if group=='M2.5 tower fasteners' and 'nut' not in name:return (0,-13 if '-' in name else 13,35)


def visible(stage,group,name):
    upper_screw=group.startswith('M1.4') and name.startswith(('M3 ','M4 '))
    if stage in (1,2,3):
        return (group=='Shared lower holder' or group.startswith('M1.4') and not upper_screw
                or stage==3 and group.startswith('Eighteen'))
    if stage==4:return group.startswith('1 ')
    if stage==5:return group not in shells and not upper_screw
    return stage==6 or not upper_screw


views=[
    ('01 Boards in the lower holder',(54.5,0,11),(-.35,-1,.70),134,(3500,1900)),
    ('02 The eighteen mating lands',(75,-1.7,3.4),(-.12,-1,.48),42,(3100,1600)),
    ('03 Soldered joint',(75,-1.7,3.4),(-.12,-1,.48),42,(3100,1600)),
    ('04 Station one exploded',None,(.75,-1,.70),None,(3200,2200)),
    ('05 Four wired stations',(72,0,16),(-.52,-1,.9),86,(3200,2080)),
    ('06 Cassette closed',(55,0,13),(-.48,-1,.74),141,(3500,2080)),
    ('07 Tower closures exploded',(65,0,32),(-.60,-1,.56),162,(3400,2440))]
for stage,(title,pos,direction,span,size) in enumerate(views,1):
    groups={}
    points=[]
    for group,name,ob in bodies:
        if group=='Hand fitted keyed J1' or not visible(stage,group,name):continue
        delta=offset(stage,group,name)
        if delta:
            ob=ob.copy()
            ob.location=Vector(delta)
        if group not in groups:groups[group]=bpy.data.collections.new(group)
        groups[group].objects.link(ob)
        if stage==4:points.extend(v.co+ob.location for v in ob.data.vertices)
    if stage==4:
        d=Vector(direction).normalized()
        basis=d.to_track_quat('Z','Y')
        axes=(basis@Vector((1,0,0)),basis@Vector((0,1,0)),d)
        intervals=[(min(p.dot(a) for p in points),max(p.dot(a) for p in points)) for a in axes]
        pos=sum((axis*((lo+hi)/2) for axis,(lo,hi) in zip(axes,intervals)),Vector())
        width,height=[hi-lo for lo,hi in intervals[:2]]
        span=1.14*max(width,height*size[0]/size[1])
    scene=view(title,pos,direction,span,size)
    mech=studio.collection('Cassette parts',scene.collection)
    for c in groups.values():mech.children.link(c)
    if stage!=4:
        for c in [*boards.values(),hand]:scene.collection.children.link(c)

opening=bpy.data.scenes[views[0][0]]
bpy.context.window.scene=opening
bpy.data.scenes.remove(working)
assert len(bpy.data.scenes)==15
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.clip_end=2500
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'V6 Gallery.blend'),compress=True)
