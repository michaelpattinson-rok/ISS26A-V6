"""Build the editable gallery cameras from the registered PCB and Fusion meshes."""
from pathlib import Path
import csv
import gzip
import json
import math
import os
from hashlib import sha256
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE/'Source'))
sys.path.insert(0, str(ROOT/'Blender/Source'))
import build_microlab as model
import scene_tools as studio
import solder
import fasteners
from cycles_camera import quality
from gallery_layout import CONNECTOR_CANVAS, CONNECTOR_PANELS, scaled_size

studio.WORK = HERE/'Inputs'
camera_source=os.environ.get('V6_GALLERY_CAMERA_SOURCE')
studio_poses={}
if camera_source:
    # Geometry-only revisions keep the finished compositions, even when a
    # package outline changes the bounds used by the automatic camera fit.
    bpy.ops.wm.open_mainfile(filepath=str(Path(camera_source).resolve()),load_ui=False)
    for scene in bpy.data.scenes:
        poses={ob.name:(ob.location.copy(),ob.rotation_euler.copy()) for ob in scene.objects
               if ob.type in ('CAMERA','LIGHT')}
        studio_poses[scene.name]=(scene.camera.data.ortho_scale,poses)
bpy.ops.wm.read_factory_settings(use_empty=True)
working = bpy.context.scene
boards = {}
for name, count in [('Motherboard',220),('Daughterboard',29)]:
    digest = sha256((ROOT/name/(name+'.kicad_pcb')).read_bytes()).hexdigest()
    assert digest == (studio.WORK/(name+'.sha256')).read_text().strip(), name+' export is stale'
    boards[name] = studio.collection(name, working.collection)
    model.import_kicad(name, boards[name], expected_packages=count)
palette = model.materials()
placements = json.loads((studio.WORK/'placements.json').read_text())
with gzip.open(studio.WORK/'Contact geometry.json.gz','rt') as stream:
    contacts = json.load(stream)
for board, data in contacts.items():
    assert data['board_hash']==(studio.WORK/(board+'.sha256')).read_text().strip()
faces={board:solder.board_faces(board,parts) for board,parts in boards.items()}
lands={board:data['footprints'] for board,data in contacts.items()}
extras = studio.collection('Dimensioned packages', boards['Motherboard'])
model.proxy_parts(extras, palette, {'F1':placements['F1']})
for ref,data in contacts['Motherboard']['dimensioned'].items():
    mesh=bpy.data.meshes.new(ref+' drawn package')
    mesh.from_pydata(data['vertices'],[],data['faces'])
    mesh.update()
    ob=bpy.data.objects.new(ref+' | body and contacts',mesh)
    extras.objects.link(ob)
    ob['Geometry basis']=data['source']
    for key in ('Package moulding','Tinned termination','Gold plate and leads'):
        mesh.materials.append(palette[key])
    cx=placements[ref]['center'][0]
    for poly,finish in zip(mesh.polygons,data['finish']):
        if finish is not None:
            spring=ref=='J4' and finish==4 and abs(poly.center.x-cx)<5.5 and poly.center.z>.40
            poly.material_index=2 if spring else 1
    edge=ob.modifiers.new('Stamped and molded edge breaks','BEVEL')
    edge.width,edge.segments,edge.harden_normals=.015,3,True
    ob.modifiers.new('Flat package faces','WEIGHTED_NORMAL').keep_sharp=True
bpy.context.view_layer.update()


def package_objects(board, ref):
    return [o for o in boards[board].all_objects if o.type=='MESH' and
            (o.name.startswith(ref+' |') or any(c.name.startswith(ref+' |') for c in o.users_collection)
             or o.parent and o.parent.name.split('.')[0]==ref)]


hand = {n:studio.collection(n+' hand fitted packages', working.collection) for n in boards}
joint_metal = {
    'JLCPCB': studio.solid_material('Reflow solder | satin tin alloy',(.70,.71,.70),.275,.96),
    'Team': studio.solid_material('Hand solder | clean wetted tin alloy',(.71,.72,.71),.24,.96)}
for mat in joint_metal.values():
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    bsdf=nodes['Principled BSDF']
    base=bsdf.inputs['Roughness'].default_value
    grain=nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=8
    grain.inputs['Detail'].default_value=1
    finish=nodes.new('ShaderNodeMapRange')
    finish.inputs['To Min'].default_value=base-.025
    finish.inputs['To Max'].default_value=base+.025
    links.new(nodes.new('ShaderNodeNewGeometry').outputs['Position'],grain.inputs['Vector'])
    links.new(grain.outputs['Fac'],finish.inputs['Value'])
    links.new(finish.outputs['Result'],bsdf.inputs['Roughness'])
chip_ceramic=studio.solid_material('Chip resistor ceramic',(.58,.56,.50),.54)
register=list(csv.DictReader((ROOT/'Verification/Results/Assembly register.csv').open()))
for board in boards:
    groups={k:studio.collection(board+' '+k+' solder',parent) for k,parent in
            [('JLCPCB',boards[board]),('Team',hand[board])]}
    for row in register:
        ref=row['Reference']
        if row['Board']!=board or ref=='J1' or row['Manufacturer part'] in ('FDS100','FDS1010'):
            continue
        fp=lands[board][ref]
        if fp['package']=='Texas_DRB0008A':
            # TI DRB0008A, bottom view. The generic DFN STEP omits the four
            # 0.23 mm tie bars between the exposed pad and the package edge.
            cx,cy=fp['center']
            for pad in fp['lands']:
                x,y=pad['center']
                if pad['pin']=='9' and abs(y-cy)>.5:
                    yy=cy+math.copysign(1.17,y-cy)
                    model.cube(ref+' | exposed pad tie bar',extras,palette['Tinned termination'],
                               (x,yy,.025),(.23,.66,.05),chamfer=.008)
            bpy.context.view_layer.update()
        source=package_objects(board,ref)
        assert source,(board,ref)
        if fp['package'].startswith('R_'):
            for ob in source:
                # The STEP resistor has tinned ends, a ceramic substrate and a top coat.
                if len(ob.data.materials)==3:
                    ob.data.materials[1]=chip_ceramic
        owner=row['Installed by']
        solder.install_package(ref,fp,faces[board][row['Native footprint face']],source,
                               groups[owner],joint_metal[owner],owner=='Team')
bpy.context.view_layer.update()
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

with (ROOT/'Hand BOM.csv').open(newline='') as stream:
    for row in csv.DictReader(stream):
        name = row['Board']
        if row['Manufacturer part'] in ('FDS100','FDS1010') or row['References'] in ('J1','Removable card'):
            continue
        for ref in map(str.strip,row['References'].split(',')):
            objects=package_objects(name,ref)
            assert objects, (name,ref)
            for ob in list(boards[name].all_objects):
                if ob.type=='FONT' and ob.name.split(' device marking')[0]==ref:
                    objects.append(ob)
            for ob in objects:
                model.move_into(ob,hand[name])
for name in boards:
    with (ROOT/name/'Factory CPL.csv').open(newline='') as stream:
        refs={r['Designator'] for r in csv.DictReader(stream)}
    assert len(refs)==(223 if name=='Motherboard' else 15)
    assert all(package_objects(name,ref) for ref in refs), name
detectors = {n:studio.collection(n+' detectors',working.collection) for n in boards}
evidence = json.loads((ROOT/'Mechanical/Rev 3/Evidence/Results.json').read_text())['opened']['instrument']
bodies = []
framing_points={}
with gzip.open(studio.WORK/'Rev 3 geometry.json.gz','rt') as source:
    for group,name,coords,indices in json.load(source):
        vertices = list(zip(*(iter(coords),)*3))
        if group.startswith('1 '):
            framing_points[group,name]=vertices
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
            hand['Motherboard'].objects.link(ob)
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
        record = evidence.get(group+' / '+name,evidence.get(group,{}))
        if 'bounds_mm' in record:
            bounds=[list(map(min,zip(*vertices))),list(map(max,zip(*vertices)))]
            assert max(abs(x-y) for a,b in zip(bounds,record['bounds_mm']) for x,y in zip(a,b))<.07,(group,name)

assert sum(g.startswith('Eighteen') for g,_,_ in bodies)==18
assert sum(n.startswith(('FDS1010 ','FDS100 ')) for _,n,_ in bodies)==64
assert any(g=='Hand fitted keyed J1' for g,_,_ in bodies)

brass=studio.solid_material('Keeper insert | brass',(.55,.31,.09),.33,.9)
stacks={}
for group,name,ob in bodies:
    if name.endswith(('M1.4 x 5 screw','M2.5 x 6')):
        key=fasteners.screw_key(group,name)
        stacks[key]=fasteners.measure_screw(group,name,[v.co[:] for v in ob.data.vertices],len(stacks))
assert len(stacks)==32
for group,name,ob in bodies:
    source=ob.data
    material=joint_metal['Team']
    if group.startswith('Eighteen'):
        pin=name.split()[-1]
        pair=[next(p for p in lands[b][r]['lands'] if p['pin']==str(int(pin)))
              for b,r in [('Motherboard','J2'),('Daughterboard','J1')]]
        bounds=np.array([v.co[:] for v in source.vertices])
        mesh=solder.corner_joint(int(pin),*pair,faces['Motherboard']['front'],faces['Daughterboard']['front'],
                                 (bounds.min(axis=0),bounds.max(axis=0)))
        ob.name='J2.'+pin+' to upright J1.'+pin+' | front solder'
        ob['Joint'],ob['Pad'],ob['Face']='Interboard',str(int(pin)),'front'
    elif name.endswith('solder fillet'):
        station=group[0]
        upper=name.startswith('FDS100 ')
        board='Daughterboard' if upper else 'Motherboard'
        ref='D'+station+'1' if upper else 'D1'+station
        pin={'A':'1','G':'2','K':'3','red':'1','black':'2'}[name.split()[1]]
        side='back' if not upper or source.vertices[0].co.y>0 else 'front'
        land=next(p for p in lands[board][ref]['lands'] if p['face']==side and p['pin']==pin)
        mesh=solder.annular_joint(ref+'.'+pin+' lead fillet',faces[board][side],land,.20 if upper else .128)
        ob['Joint'],ob['Board'],ob['Reference'],ob['Pad'],ob['Face']='Detector',board,ref,pin,side
    elif name.endswith(('M1.4 x 5 screw','M2.5 x 6',' nut',' heat insert')):
        spec=stacks[fasteners.screw_key(group,name)]
        if name.endswith((' nut',' heat insert')):
            insert=name.endswith(' heat insert')
            mesh=fasteners.captured_thread(name,spec,[v.co[:] for v in source.vertices],insert)
            material=brass if insert else palette['Screw and nut steel']
        else:
            mesh=fasteners.screw_head(name,spec)
            material=palette['Screw and nut steel']
            ob['Thread pitch mm'],ob['Under head length mm']=spec.pitch,spec.length
            ob['Drive']='Cross recess' if spec.diameter==1.4 else '2 mm hex socket'
    else:
        if group=='Hand fitted keyed J1':
            solder.seat_straddle(ob,lands['Motherboard']['J1'],faces['Motherboard'])
            solder.connector_joints(ob,lands['Motherboard']['J1'],faces['Motherboard'],hand['Motherboard'],material)
        continue
    ob.data=mesh
    mesh.materials.append(material)
    bpy.data.meshes.remove(source)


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
    quality(scene)
    scene.render.resolution_x,scene.render.resolution_y=scaled_size(size,max(size))
    scene.render.resolution_percentage=100
    camera.data.dof.use_dof=False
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
                scene.collection.children.link(hand[board])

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
        if group not in groups:
            groups[group]=bpy.data.collections.new('Interboard solder on front lands' if group.startswith('Eighteen') else group)
        groups[group].objects.link(ob)
        if stage==4:points.extend(Vector(v)+ob.location for v in framing_points[group,name])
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
        for c in [*boards.values(),*hand.values()]:scene.collection.children.link(c)

def frame(name, collection, direction, size, *, up=None, padding=1.11):
    """Fit an orthographic camera to the projected bounds of its geometry."""
    objects = [ob for part in collection for ob in part.all_objects if ob.type == 'MESH']
    points = [(ob.matrix_world if ob.parent else ob.matrix_basis) @ Vector(v)
              for ob in objects for v in ob.bound_box]
    d = Vector(direction).normalized()
    if up is None:
        basis = d.to_track_quat('Z', 'Y')
        x_axis, y_axis = basis @ Vector((1,0,0)), basis @ Vector((0,1,0))
    else:
        y_axis = Vector(up)
        x_axis = y_axis.cross(d)
    axes = x_axis, y_axis, d
    bounds = [(min(p.dot(axis) for p in points), max(p.dot(axis) for p in points)) for axis in axes]
    center = sum((axis * ((lo + hi) / 2) for axis, (lo, hi) in zip(axes, bounds)), Vector())
    width, height = [hi - lo for lo, hi in bounds[:2]]
    scene = view(name, center, direction, padding * max(width * max(size) / size[0], height * max(size) / size[1]), size, up)
    for part in collection:
        scene.collection.children.link(part)
    return scene


bpy.context.view_layer.update()
for board, part in boards.items():
    mother = board == 'Motherboard'
    fitted = [part] if mother else [part, hand[board]]
    up = (0,1,0) if mother else (0,0,1)
    for face, sign, size in [
        ('front', 1, (2622,1135) if mother else (2584,1740)),
        ('back', -1, (2652,1166) if mother else (2585,1741)),
    ]:
        frame(f'{board} {face} 2', fitted, (0,0,sign) if mother else (0,-sign,0), size, up=up)
    frame(f'{board} perspective', [part], (-.14,-.40,1) if mother else (-.45,1,.20),
          (2292,1144) if mother else (1466,1151))
    frame(f'{board} perspective 2', fitted, (.24,-.80,1) if mother else (.44,-1,.90),
          (1967,1139) if mother else (2077,1449))


# The root cassette views include the current Rev 3 parts in their wider gallery framing.
for name, source, direction, size in [
    ('Cassette assembled', 6, (-.52,-1,.88), (2048,1350)),
    ('Cassette exploded', 7, (-.52,-1,.62), (1660,1680)),
]:
    original = bpy.data.scenes[views[source-1][0]]
    frame(name, [col for col in original.collection.children if col.name != original.name+' studio'],
          direction, size, padding=1.16)

original = bpy.data.scenes[views[4][0]]
cutaway = view('Cassette cutaway', (72,0,16), (-.45,-1,.92), 86, (2048,1350))
for col in original.collection.children:
    if col.name != original.name+' studio':
        cutaway.collection.children.link(col)

seam = view('Solder joint', (75,-1.4,6.3), (-.02,-1,.41), 37.5, (1900,1150))
original = bpy.data.scenes[views[2][0]]
for col in original.collection.children:
    if col.name != original.name+' studio':
        seam.collection.children.link(col)


# Fusion's "Optical centers 1 and 3" removes the material before Y = -10.55 mm.
# Section only station 1, matching the visibility and viewing direction in views3.py.
section_parts = bpy.data.collections.new('Station one at the optical center plane')
cut_palette = {}
plane = Vector((0,-10.55,0))
normal = Vector((0,1,0))
for group, name, original in bodies:
    if not group.startswith('1 '):
        continue
    low = min(v.co.y for v in original.data.vertices)
    high = max(v.co.y for v in original.data.vertices)
    if high < plane.y:
        continue
    if low >= plane.y:
        section_parts.objects.link(original)
        continue
    mesh = original.data.copy()
    ob = bpy.data.objects.new(name+' | optical section', mesh)
    ob['Fusion component'], ob['Fusion body'] = group, name
    section_parts.objects.link(ob)
    material = mesh.materials[0]
    if material.name not in cut_palette:
        color = tuple(max(.075, c*.8) for c in material.diffuse_color[:3])
        cut_palette[material.name] = studio.solid_material(material.name+' cut face', color, .76)
    mesh.materials.append(cut_palette[material.name])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0001)
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=.0001,
                          plane_co=plane, plane_no=normal, clear_inner=True)
    boundary = [e for e in bm.edges if e.is_boundary and
                all(abs(v.co.y-plane.y) < .0002 for v in e.verts)]
    bm.normal_update()
    for face in bmesh.ops.triangle_fill(bm, edges=boundary, use_beauty=True)['geom']:
        if isinstance(face, bmesh.types.BMFace):
            face.material_index = 1
            if face.normal.y > 0:
                face.normal_flip()
    bm.to_mesh(mesh)
    bm.free()

frame('08 Station one optical section', [section_parts], (0,-111.45,2), (1500,1000), padding=1.16)

for key, _, (_, _, width, height), board, pos, direction, span, up in CONNECTOR_PANELS:
    detail = view(key, pos, direction, span, (width, height), up)
    detail.render.resolution_x, detail.render.resolution_y = scaled_size((width, height), max(CONNECTOR_CANVAS))
    detail.collection.children.link(boards[board])

opening=bpy.data.scenes[views[0][0]]
bpy.context.window.scene=opening
bpy.data.scenes.remove(working)
assert len(bpy.data.scenes)==32
if studio_poses:
    assert set(studio_poses)==set(bpy.data.scenes.keys())
    for scene in bpy.data.scenes:
        scale,poses=studio_poses[scene.name]
        scene.camera.data.ortho_scale=scale
        for name,(location,rotation) in poses.items():
            obj=scene.objects[name]
            obj.location=location
            obj.rotation_euler=rotation
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.clip_end=2500
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('V6_GALLERY_BLEND',str(HERE/'V6 Gallery.blend')),compress=True)
