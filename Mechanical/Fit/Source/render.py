"""Render fit geometry in Blender. The optional --populated argument adds KiCad GLBs.
Export both GLBs to Fit/.work with pads, solder mask and silkscreen enabled.
Use KiCad origins 100x100mm for Motherboard and 0x70mm for Daughterboard.
The assembly plates use closed.png, inside.png and bracket.png. Gallery renders
use a separate gallery- prefix so they never replace the fit plates.
"""
import bpy,json,math, pathlib,sys
from mathutils import Matrix
from mathutils import Vector
here=pathlib.Path(__file__).resolve().parent.parent/'.work'
populated='--populated' in sys.argv
data=json.loads((here/'mesh.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def material(name,col,metal=0):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*col,1);mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.43
    return mat
def linear(v):return ((v/255+.055)/1.055)**2.4
materials={}; objs=[]
for r in data:
    if populated and r['group'] in ('pcb','ink','far','land'):continue
    x=r['xyz']; t=r['tri']; color=tuple(r['color'])
    mesh=bpy.data.meshes.new(r['name'])
    mesh.from_pydata(list(zip(x[::3],x[1::3],x[2::3])),[],list(zip(t[::3],t[1::3],t[2::3])));mesh.update()
    ob=bpy.data.objects.new(r['name'],mesh);scene.collection.objects.link(ob)
    if color not in materials: materials[color]=material(str(color),tuple(linear(c) for c in color),.45 if r['group'] in ('fastener','lid bolts') or 'FDS100 package' in r['name'] else .02)
    ob.data.materials.append(materials[color]);objs.append((ob,r))
    # Cosmetic edge rounding in the illustration only.
    if r['group'] in ('bracket','deck','pcb','tower','lid','tray'):
        bevel=ob.modifiers.new('Edge highlights','BEVEL');bevel.width=.12;bevel.segments=2
        n=ob.modifiers.new('Planar shading','WEIGHTED_NORMAL')
if populated:
    # GLB axes after import are X along host-to-far, Y along the board and Z normal.
    # KiCad places the FR4 top plane at 1.595 mm relative to its GLB floor.
    for name in ('Motherboard','Daughterboard'):
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(here/(name+'.glb')),loglevel=4)
        imported=set(bpy.data.objects)-before
        rotation=Matrix.Identity(4) if name=='Motherboard' else Matrix.Rotation(math.pi/2,4,'X')
        offset=(0,0,-1.595) if name=='Motherboard' else (0,.795,0)
        position=Matrix.Translation(Vector(offset))@rotation@Matrix.Scale(1000,4)
        root=bpy.data.objects.new(name+' assembly',None)
        scene.collection.objects.link(root);root.matrix_world=position
        for obj in imported:
            if obj.parent is None: obj.parent=root
        objs.append((root,dict(name=name+' assembly',group='populated')))
bpy.ops.mesh.primitive_plane_add(size=2000,location=(55,0,-3.64))
floor=bpy.context.object;floor.data.materials.append(material('Warm studio floor',(.68,.71,.70)))
def look(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Orthographic');cam=bpy.data.objects.new('Camera',camd);scene.collection.objects.link(cam)
camd.type='ORTHO';camd.clip_end=2000;scene.camera=cam
def camera(target,offset,scale):cam.location=Vector(target)+Vector(offset);look(cam,target);camd.ortho_scale=scale
def panel(name,pos,size,power):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.size=size
    o=bpy.data.objects.new(name,l);scene.collection.objects.link(o);o.location=pos;look(o,(65,0,12))
panel('Softbox',(-22,-70,135),95,190000);panel('Back edge',(95,58,108),68,230000);panel('Front fill',(120,-80,40),75,75000)
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.74,.77,.78,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.50
scene.render.engine='CYCLES';scene.cycles.samples=18;scene.cycles.use_denoising=True
scene.render.resolution_x=1220;scene.render.resolution_y=760;scene.render.resolution_percentage=100;scene.render.threads_mode='FIXED';scene.render.threads=6
if populated:
    scene.render.resolution_x=2048;scene.render.resolution_y=1350
    scene.cycles.samples=28
def render(name):
    scene.render.filepath=str(here/(('gallery-' if populated else '')+name+'.png'))
    bpy.ops.render.render(write_still=True)
camera((56,0,13),(-66,-145,89),134);render('closed')
# Remove lid and section the near chamber wall for the internal view.
for ob,r in objs:
    if r['group'] in ('lid','lid bolts','shutter') or r['name'].startswith('Cover '):ob.hide_render=True
    if r['group']=='tower':
        bpy.ops.mesh.primitive_cube_add(size=1,location=(75,-15,20.2))
        cutter=bpy.context.object;cutter.dimensions=(36,18,36);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        mod=ob.modifiers.new('Front wall section','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
        ob.modifiers.move(len(ob.modifiers)-1,0);cutter.hide_render=True
    if r['name'].startswith('FDS100 flange seat ') and r['name'][-1] in '13':
        ob.hide_render=True
    if r['group'] in ('tray','sample') and r['name'][-1]=='1': ob.hide_render=True
    if r['group'] in ('tray','sample') and r['name'][-1]=='3': ob.location.y-=4.5
camera((72,0,16),(-48,-150,103),104);render('inside')

if populated:
    # The permanent PCB pair moves together. Spread only parts that detach in service.
    for ob,r in objs:
        ob.hide_render=False
        g,n=r['group'],r['name']
        if g=='tower': ob.modifiers['Front wall section'].show_render=False
        if g=='lid':ob.location.z+=34
        if g=='lid bolts':ob.location.z+=43
        if g=='shutter':ob.location.y-=16;ob.location.z+=9
        if g in ('sample','tray'):
            sign=-1 if n[-1] in '13' else 1
            ob.location.y=sign*18
        if n.startswith('Tower tie '):
            ob.location.y+= 9 if ' nut ' in n else -9
    scene.render.resolution_x=1660;scene.render.resolution_y=1680
    camera((57,0,31),(-75,-185,83),138);render('exploded')
    # Expose the two populated circuit boards and the working bracket for the
    # assembly close-up. Pads come from KiCad; solder volume is not simulated.
    for ob,r in objs:
        n=r['name'];g=r['group']
        ob.hide_render=not(g in ('bracket','populated') or n.startswith(('Bracket foot ','Upright ')))
    scene.render.resolution_x=1900;scene.render.resolution_y=1150
    camera((75,0,6),(6,-160,80),50);render('seam')
else:
    # Look up from the motherboard side. Tint the bracket to show its footprint inside the towers.
    floor.hide_render=True
    for ob,r in objs:
        ob.hide_render=not(r['group'] in ('bracket','tower','lid') or r['name'].startswith(('Bracket foot','Upright ','Tower foot')))
        if r['group']=='tower':
            ob.modifiers['Front wall section'].show_render=False
        if r['group']=='bracket':
            ob.data.materials[0]=material('Bracket highlight in underside view',(.14,.30,.38))
    camera((75,0,12),(-3,-28,-140),94);render('bracket')
