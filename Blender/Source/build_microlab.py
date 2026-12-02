"""Build the registered MicroLab, with native KiCad surface meshes."""
import gzip
import json
import os
from math import atan2, cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import scene_tools as st

HOST={'Guide tube','Processor end cover','Processor back cover','Distal end cap','PCB6019 host module'}
BOARD_ROOTS={'Motherboard populated':'Motherboard','Daughterboard populated':'Daughterboard'}

def materials():
    specs={
        'PETG tower':((.030,.035,.040),.46,.03),
        'PETG lid':((.048,.054,.060),.42,.03),
        'PETG carrier and seat':((.051,.060,.066),.48,.02),
        'Black tape':((.020,.024,.027),.56,0),
        'Anode insulation':((.47,.045,.031),.38,0),
        'Cathode insulation':((.018,.022,.029),.41,0),
        'Gold plate and leads':((.67,.44,.20),.31,.78),
        'Tinned termination':((.55,.60,.64),.29,.82),
        'Screw and nut steel':((.41,.46,.50),.25,.87),
        'Solder':((.51,.56,.61),.24,.87),
        'Detector ceramic':((.50,.43,.33),.44,.04),
        'Optical window':((.040,.103,.20),.18,.29),
        'Reference coupon':((.38,.30,.23),.47,.16),
        'Package moulding':((.022,.028,.033),.49,.03),
        'Host solder mask':((.034,.173,.097),.41,.04),
        'Black connector':((.027,.028,.031),.45,.01),
        'Dimensioned clearance envelope':((.32,.17,.13),.6,.02),
        'Camera barrel':((.24,.28,.32),.25,.82),
        'Aluminum end assemblies':((.47,.52,.55),.31,.77),
        'Fuse ceramic':((.71,.70,.60),.46,.03),
    }
    palette={key:st.solid_material(key,*v) for key,v in specs.items()}
    acrylic=st.solid_material('Clear guide polymer',(.91,.97,1),.095,0,1)
    acrylic.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value=1.47
    acrylic.diffuse_color=(.64,.78,.86,.22)
    palette['Clear guide polymer']=acrylic
    lens=st.solid_material('Camera lens glass',(.16,.32,.47),.12,.15,.65)
    palette['Camera lens glass']=lens
    for name in ('PETG tower','PETG lid','PETG carrier and seat'):
        st.texture_bump(palette[name],.008,.16,bands=.20)
    st.texture_bump(palette['Aluminum end assemblies'],.011,.22,grain=(3.,.27,9.))
    st.texture_bump(palette['Package moulding'],.007,.14,grain=(12.,12.,12.))
    return palette

def category(item):
    name=item['name']
    path=item['path']
    source=item['material']
    if path[0]=='Guide tube':
        return 'Clear guide polymer'
    if path[0] in HOST and path[0]!='PCB6019 host module':
        return 'Aluminum end assemblies'
    if path[0]=='PCB6019 host module':
        return {'Plastic - Matte (Green)':'Host solder mask','Aluminum - Satin':'Camera barrel',
                'Camera lens':'Camera lens glass'}.get(source,'Package moulding')
    if name=='J1 keyed provider plug':
        return 'Black connector'
    return {
        'Rev 1 printed':'PETG tower','Rev 1 lid':'PETG lid','Rev 1 closure':'PETG carrier and seat',
        'Rev 1 tape':'Black tape','Rev 1 red':'Anode insulation','Rev 1 black':'Cathode insulation',
        'Rev 1 wire':'Gold plate and leads','Rev 1 sensor':'Gold plate and leads',
        'Rev 1 solder':'Solder','Rev 1 ceramic':'Detector ceramic','Rev 1 glass':'Optical window',
        'Rev 1 sample':'Reference coupon','Rev 1 fastener':'Screw and nut steel',
        'Rev 1 reference':'Dimensioned clearance envelope',
    }.get(source,'Package moulding')

def move_into(obj, group):
    group.objects.link(obj)
    for old in tuple(obj.users_collection):
        if old!=group:
            old.objects.unlink(obj)

def from_fusion(item, group, palette):
    verts=list(zip(*(iter(item['vertices']),)*3))
    tris=list(zip(*(iter(item['indices']),)*3))
    center=Vector(tuple((min(r)+max(r))/2 for r in zip(*verts)))
    mesh=bpy.data.meshes.new(item['name'])
    mesh.from_pydata([tuple(Vector(v)-center) for v in verts],[],tris)
    mesh.update()
    normals=list(zip(*(iter(item['normals']),)*3))
    if len(normals)==len(verts):
        mesh.polygons.foreach_set('use_smooth',[True]*len(tris))
        mesh.normals_split_custom_set_from_vertices(normals)
    obj=bpy.data.objects.new(item['name'],mesh)
    group.objects.link(obj)
    obj.location=center
    mesh.materials.append(palette[category(item)])
    obj['Fusion component']=' / '.join(item['path'])
    obj['Fusion body']=item['name']
    obj['Solid volume in mm³']=item['volume_mm3']
    if item['name']=='J1 keyed provider plug':
        mesh.materials.append(palette['Gold plate and leads'])
        for face in mesh.polygons:
            projected=face.center.x+center.x
            if projected<-3.30 or projected>1.48:
                face.material_index=1
    return obj

def import_kicad(name, group, *, expected_packages=None):
    root=st.empty(name+' assembly datum',group)
    root['Source']=f'{name}/{name}.kicad_pcb'
    root['Source SHA-256']=(st.WORK/f'{name}.sha256').read_text().strip()
    rotation=Matrix.Identity(4) if name=='Motherboard' else Matrix.Rotation(pi/2,4,'X')
    offset=(0,0,-1.595) if name=='Motherboard' else (0,.795,0)
    root.matrix_world=Matrix.Translation(Vector(offset))@rotation@Matrix.Scale(1000,4)
    for kind in ('surfaces','packages'):
        source=st.WORK/f'{name} {kind}.glb'
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(source),loglevel=4)
        imported=sorted(set(bpy.data.objects)-before,key=lambda ob:ob.name)
        dest=st.collection('Fabrication surfaces' if kind=='surfaces' else 'Populated components',group)
        for obj in imported:
            if obj.parent is None:
                obj.parent=root
                obj.name=f'{name} KiCad {kind} origin'
            move_into(obj,dest)
        bpy.context.view_layer.update()
        if kind=='surfaces':
            surfaces=[obj for obj in imported if obj.type=='MESH']
            if len(surfaces)!=8:
                raise RuntimeError(f'{name} surfaces: expected eight layers/meshes')
            assign_surface_appearance(name,surfaces)
        else:
            package_roots=[obj for obj in imported if obj.type=='EMPTY' and obj.parent in imported]
            expected=expected_packages if expected_packages is not None else (212 if name=='Motherboard' else 29)
            if len(package_roots)!=expected:
                raise RuntimeError(f'{name}: expected {expected} component references, got {len(package_roots)}')
            update_packages(name,imported)

def equivalent_local_position(obj, axis):
    data=obj.data
    return sum((obj.matrix_world@v.co)[axis] for v in data.vertices)/len(data.vertices)

def assign_surface_appearance(name,surfaces):
    axis=2 if name=='Motherboard' else 1
    front=1 if name=='Motherboard' else -1
    for obj in surfaces:
        identity=obj.data.name
        if '_silkscreen' in identity or '_soldermask' in identity:
            coordinate=equivalent_local_position(obj,axis)
            threshold=-.795 if name=='Motherboard' else 0
            surface='Front' if (coordinate-threshold)*front>0 else 'Back'
            if '_silkscreen' in identity:
                obj.name=surface+' white legends and ISS logo'
                st.set_appearance(obj.data.materials[0],name+' '+surface+' white screen ink',
                                  (.90,.92,.90),.56)
                obj['Layer']=('F.Silkscreen' if surface=='Front' else 'B.Silkscreen')
                obj['Source']=f'{name}.kicad_pcb fabrication artwork'
            else:
                obj.name=surface+' solder mask and pad apertures'
                mask=st.set_appearance(obj.data.materials[0],name+' '+surface+' green solder mask',
                                       (.021,.128,.075),.39,.06,.94)
                bsdf=mask.node_tree.nodes.get('Principled BSDF')
                bsdf.inputs['Coat Weight'].default_value=.18
                bsdf.inputs['Coat Roughness'].default_value=.36
        elif '_PCB' in identity:
            obj.name='Routed FR4 outline, cutouts and drill walls'
            st.set_appearance(obj.data.materials[0],name+' FR4 substrate',(.16,.19,.096),.65)
        elif '_pad' in identity:
            obj.name='Plated pads, fingers and solder lands'
            st.set_appearance(obj.data.materials[0],name+' exposed plated pads',(.54,.39,.18),.28,.79)
        elif '_via' in identity:
            obj.name='Plated via barrels'
            st.set_appearance(obj.data.materials[0],name+' routed copper',(.37,.26,.095),.39,.67)
        else:
            obj.name='Outer copper routing and pours'
            st.set_appearance(obj.data.materials[0],name+' routed copper',(.37,.26,.095),.39,.67)

def update_packages(name, imported):
    material_set={m for obj in imported if obj.type=='MESH' for m in obj.data.materials if m}
    for mat in material_set:
        p=mat.node_tree.nodes.get('Principled BSDF')
        c=tuple(p.inputs['Base Color'].default_value[:3])
        if c[0]>.41 and abs(c[0]-c[1])<.09:
            st.set_appearance(mat,name+' plated package terminations',(.51,.54,.56),.30,.78)
        elif c[0]>.085 and c[0]>c[1]*1.5:
            st.set_appearance(mat,name+' MLCC dielectric',(.28,.17,.101),.46)
        elif max(c)<.10:
            st.set_appearance(mat,name+' semiconductor and resistor housings',tuple(max(v,.018) for v in c),.49)
        else:
            st.set_appearance(mat,name+' package finish',c,.44,.23)
    for obj in imported:
        if obj.type=='MESH' and obj.parent is not None:
            obj.name=f'{obj.parent.name} | {obj.data.name}'

def cube(name, group, material, center, dims, *, angle=0., chamfer=0.):
    x,y,z=[a/2 for a in dims]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                     (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[],
                    [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    obj.location=center
    obj.rotation_euler.z=angle
    mesh.materials.append(material)
    if chamfer:
        bevel=obj.modifiers.new('Formed and moulded edges','BEVEL')
        bevel.width=chamfer
        bevel.segments=3
        bevel.harden_normals=True
        weighted=obj.modifiers.new('Shaded flat faces','WEIGHTED_NORMAL')
        weighted.keep_sharp=True
    return obj

def rod(name, group, mat, start, end, radius):
    a,b=Vector(start),Vector(end)
    path=bpy.data.curves.new(name,'CURVE')
    path.dimensions='3D'
    line=path.splines.new('POLY')
    line.points.add(1)
    line.points[0].co=(*a,1)
    line.points[1].co=(*b,1)
    path.bevel_depth=radius
    path.bevel_resolution=3
    path.use_fill_caps=True
    ob=bpy.data.objects.new(name,path)
    group.objects.link(ob)
    path.materials.append(mat)
    return ob

def proxy_parts(parent, palette, placements=None):
    sizes={'U6':(5.0,5.0,1.48),'U43':(3.,3.,.96),'U44':(3.,3.,.96)}
    if placements is None:
        placements=json.loads((st.WORK/'placements.json').read_text())
    dark=palette['Package moulding']
    tin=palette['Tinned termination']
    for ref,data in placements.items():
        group=st.collection(ref+' | dimensioned visual model',parent)
        x,y=data['center']
        angle=radians(data['angle'])
        def part(label, material, offset, dims, chamfer=.04, rotation=angle):
            dx,dy,dz=offset
            cc,ss=cos(rotation),sin(rotation)
            return cube(ref+' | '+label,group,material,(x+cc*dx-ss*dy,y+ss*dx+cc*dy,dz),
                        dims,angle=rotation,chamfer=chamfer)
        if ref=='F1':
            part('NANO² body',palette['Fuse ceramic'],(0,0,1.35),(6.10,2.69,2.68),.13)
            for offset in (-2.24,2.24):
                part('Plated end cap',tin,(offset,0,1.33),(1.55,2.72,2.68),.09)
        elif ref=='J4':
            part('microSD insulator',dark,(0,0,.49),(14.9,13.3,.94),.20)
            part('Stainless hinge lid',tin,(0,-.16,1.58),(14.7,12.70,.31),.10)
            part('Stamped lid panel',tin,(0,-.40,1.76),(13.6,10.45,.10),.05)
            for side in (-1,1):
                part('Rolled side rail',tin,(side*7.16,-.12,1.11),(.26,12.25,1.13),.06)
                part('Release latch',tin,(side*7.28,3.8,.77),(.42,1.54,.55))
            for a,b in ((-6.55,-4.15),(-2.55,2.55),(4.15,6.55)):
                rod(ref+' | hinge knuckle',group,tin,(x+a,y+6.50,1.21),(x+b,y+6.50,1.21),.36)
            for index,pad in enumerate(data['pads']):
                if pad['name'].isdigit():
                    xx,yy=pad['center']
                    cube(ref+f' | contact {index+1}',group,palette['Gold plate and leads'],
                         (xx,yy,.105),(.26,1.1,.12),chamfer=.025)
        elif ref.startswith('RT'):
            part('0805 ceramic',dark,(0,0,.47),(2.,1.20,.91),.08)
            for dx in (-.77,.77):
                part('Wraparound termination',tin,(dx,0,.45),(.43,1.24,.90),.05)
        else:
            width,depth,h=sizes.get(ref,(3.,3.,.95))
            part('Moulded package',dark,(0,0,.09+h/2),(width,depth,h),.11)
            for pad in data['pads']:
                if pad['name'] in ('','9') and ref!='U6':
                    continue
                px,py=pad['center']
                v=Vector((px-x,py-y))
                if v.length<1.:
                    continue
                direction=v.normalized()
                if ref=='U6':
                    near=Vector((x,y))+v/max(abs(v.x),abs(v.y))*2.42
                    outer=Vector((px,py))
                    elbow=near.lerp(outer,.60)
                    rod(ref+' | terminal '+pad['name'],group,tin,(*near,.54),(*elbow,.24),.098)
                    rod(ref+' | foot '+pad['name'],group,tin,(*elbow,.24),(*outer,.095),.098)
                else:
                    q=Vector((x,y))+v/max(abs(v.x),abs(v.y))*1.51
                    cube(ref+' | terminal '+pad['name'],group,tin,
                         (*q,.12),(.58,.26,.21),angle=atan2(direction.y,direction.x),chamfer=.035)
            mark=next(p['center'] for p in data['pads'] if p['name']=='1')
            dx,dy=mark[0]-x,mark[1]-y
            ux=cos(angle)*dx+sin(angle)*dy
            uy=-sin(angle)*dx+cos(angle)*dy
            part('Pin 1 reference dimple',st.solid_material(ref+' darker pin index',(.008,.010,.012),.6),
                 (width*.33 if ux>0 else -width*.33,depth*.33 if uy>0 else -depth*.33,.09+h+.003),
                 (.30,.30,.011),.004)
        for obj in group.objects:
            obj['Geometry basis']='Visual model from routed footprint positions and the registered Fusion envelope'

def assembly(scene):
    with gzip.open(st.WORK/'geometry.json.gz','rt') as source:
        data=json.load(source)
    palette=materials()
    vehicle=st.collection('MicroLab provider assembly',scene.collection)
    tube=st.collection('Clear guide tube',vehicle)
    ends=st.collection('Aluminum end assemblies',vehicle)
    host=st.collection('PCB6019 host module',vehicle)
    experiment=st.collection('V6 experiment',scene.collection)
    motherboard=st.collection('Motherboard',experiment)
    upright=st.collection('Daughterboard',experiment)
    seams=st.collection('Interboard solder joint',experiment)
    lower=st.collection('Lower bracket and solder shutter',experiment)
    upper=st.collection('Upper restraint',experiment)
    fittings=st.collection('Fasteners and captive nuts',experiment)
    towers={1:st.collection('Tower 1 • stations 1 and 3',experiment),
            2:st.collection('Tower 2 • stations 2 and 4',experiment)}
    stations={i:st.collection(f'Station {i}',towers[1 if i%2 else 2]) for i in range(1,5)}
    reference=st.collection('Construction references',scene.collection)
    reference.hide_render=True
    reference.hide_viewport=True
    reference['Includes']='Stock leads, roof trials and package bounds from the Fusion archive'
    proxy=st.collection('Hand and library package substitutes',motherboard)
    grouped={}
    for item in data['parts']:
        ancestry,name=item['path'],item['name']
        top=ancestry[0]
        if any('Stock leads' in segment for segment in ancestry) or top.startswith('Independent roof'):
            dest=reference
        elif top=='Guide tube':
            dest=tube
        elif top.startswith(('Processor','Distal')):
            dest=ends
        elif top=='PCB6019 host module':
            dest=host
        elif top in BOARD_ROOTS:
            if item['material']=='Rev 1 reference':
                dest=reference
            elif name=='J1 keyed provider plug':
                dest=motherboard
            else:
                # KiCad repeats the board and population and adds the native finish artwork.
                continue
        elif top=='Eighteen solder fillet allowances':
            dest=seams
        elif top.startswith(('Inverted','Solder access')):
            dest=lower
        elif top.startswith('Removable upper'):
            dest=upper
        elif top.startswith('M2 sleeves'):
            dest=fittings
        elif top.startswith('Paired tower'):
            dest=towers[int(top[-1])]
        else:
            if top not in grouped:
                grouped[top]=st.collection(top,stations[int(top[0])])
            dest=grouped[top]
        ob=from_fusion(item,dest,palette)
        ob['Assembly component']=top
    import_kicad('Motherboard',motherboard)
    import_kicad('Daughterboard',upright)
    proxy_parts(proxy,palette)
    return tube,experiment

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Complete MicroLab'
    scene['Geometry']='Registered V6 Rev 1 Mechanical and provider MicroLab Host CAD'
    scene['Display finish']='Clear polymer center shell follows the current V6 interpretation'
    tube,experiment=assembly(scene)
    studio=st.studio(scene,'Complete MicroLab studio',-6.74)
    scene.camera=st.camera('Complete instrument',studio,(57,0,15),(105,-159,101),164)
    interior=bpy.data.scenes.new('Exposed MicroLab')
    for group in scene.collection.children:
        if group.name in ('MicroLab provider assembly','V6 experiment'):
            interior.collection.children.link(group)
    interior_studio=st.studio(interior,'Exposed MicroLab studio',-6.74)
    interior.camera=st.camera('Exposed instrument',interior_studio,(57,0,14.7),(72,-163,113),161)
    bpy.context.window.scene=interior
    bpy.context.view_layer.update()
    parent=bpy.context.view_layer.layer_collection.children['MicroLab provider assembly']
    parent.children[tube.name].exclude=True
    artwork=bpy.data.scenes.new('Board surface markings')
    for group in ('Motherboard','Daughterboard'):
        artwork.collection.children.link(bpy.data.collections[group])
    markstudio=st.studio(artwork,'Board markings studio',-5.0,target=(81,0,13),resolution=(1760,1050))
    artwork.camera=st.camera('Silkscreen and routing',markstudio,(77,-3,12),(62,-127,107),106)
    if not os.environ.get('V6_BLEND_PREVIEW'):
        st.save(scene,'MicroLab.blend',(57,0,15),166)
    st.render(scene,'Complete MicroLab.png')
    st.render(interior,'Exposed MicroLab.png')
    st.render(artwork,'Board surface markings.png')

if __name__=='__main__':
    main()
