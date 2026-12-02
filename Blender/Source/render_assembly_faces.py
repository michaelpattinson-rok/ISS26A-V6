"""Render orthographic inspection views from the registered MicroLab.blend assembly.

Run Blender in background with MicroLab.blend and this script. Supply an output
directory after -- and optionally the board names to render. The default renders
both boards. The scene on disk is never modified. Coordinates are mm.
"""
import re
import sys
import subprocess
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
arguments = sys.argv[sys.argv.index('--') + 1:]
OUT = Path(arguments[0]).resolve()
BOARDS = ('Motherboard', 'Daughterboard')
requested_boards = arguments[1:] or BOARDS
if any(name not in BOARDS for name in requested_boards):
    raise ValueError(f'Choose board names from {BOARDS}')
OUT.mkdir(exist_ok=True, parents=True)
HAND = {'J1', 'U41'}


def part_reference(obj):
    for name in (obj.name, obj.parent.name if obj.parent else ''):
        found = re.match(r'^(?:Motherboard[_ ])?(RT[12]|J[14]|F1|L1|U41)(?![A-Za-z0-9])', name)
        if found:
            return found.group(1)
    return None


def add_package_views(group):
    # Two custom footprints lack library models. Their package bodies are visual envelopes.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_microlab import cube
    import scene_tools as st
    native = (st.DEST.parent/'Motherboard/Motherboard.kicad_pcb').read_text()
    footprints = re.findall(r'\n\t\(footprint .*?\n\t\)',native,re.S)
    dark = st.solid_material('Relay moulding', (.035,.03,.028))
    metal = st.solid_material('Tin finish', (.65,.65,.64), .3,.8)
    for ref, size, mat in [('U41',(4.4,4.3,2.0),dark), ('Y1',(3.2,2.5,.8),metal)]:
        if any(part_reference(obj) == ref or obj.name.startswith(ref+' |') for obj in group.all_objects):
            continue
        fp = next(f for f in footprints if f'(property "Reference" "{ref}"' in f)
        at = re.search(r'\(at ([-.\d]+) ([-.\d]+)(?: ([-.\d]+))?\)',fp)
        assert float(at[3] or 0) == 0
        x,y = float(at[1])-100,100-float(at[2])
        cube(ref+' | body',group,mat,(x,y,size[2]/2+.08),size,chamfer=.1)
        for pin,dx,dy in re.findall(r'\(pad "(\d+)" [^\n]+\n\s*\(at ([-.\d]+) ([-.\d]+)',fp):
            px,py = x+float(dx),y-float(dy)
            if ref == 'U41':
                cube(ref+' | pin '+pin,group,metal,((x+px*3)/4,py,.14),(1.65,.4,.23),chamfer=.03)


def refresh_surfaces(board, group):
    """Load current mask, copper, drills and print from the PCB at the scene datum."""
    root = Path(__file__).resolve().parents[2]
    cli = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
    origin = '100x100mm' if board == 'Motherboard' else '0x70mm'
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        path = Path(tmp)/'board.glb'
        subprocess.run([cli, 'pcb', 'export', 'glb', '--force', '--user-origin', origin,
                        '--no-components', '--include-pads', '--include-tracks', '--include-zones',
                        '--include-silkscreen', '--include-soldermask', '--cut-vias-in-body',
                        '-o', str(path), str(root/board/(board+'.kicad_pcb'))], check=True,
                       stdout=subprocess.DEVNULL)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path), loglevel=4)
    imported = set(bpy.data.objects) - before
    surfaces = next(c for c in group.children if c.name.startswith('Fabrication surfaces'))
    old = [ob for ob in surfaces.all_objects if ob.type == 'MESH']
    fresh = [ob for ob in imported if ob.type == 'MESH']

    def layer_key(ob):
        # The paired copper-side layers share a name stem and have different heights.
        layer = next((part for part in ('silkscreen', 'soldermask', 'PCB', 'pad', 'via', 'track')
                      if '_'+part in ob.data.name), 'copper')
        height = sum(v.co.y for v in ob.data.vertices) / len(ob.data.vertices)
        return layer, round(height, 6)

    assert len(old) == len(fresh) == 8
    for target, source in zip(sorted(old, key=layer_key), sorted(fresh, key=layer_key)):
        assert layer_key(target)[0] == layer_key(source)[0], (target.name, source.name)
        material = target.data.materials[0]
        target.data = source.data.copy()
        target.data.materials.clear()
        target.data.materials.append(material)
    for ob in imported:
        bpy.data.objects.remove(ob, do_unlink=True)


def studio():
    scene = bpy.data.scenes.new('Orthographic inspection')
    bpy.context.window.scene = scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = True
    scene.world = bpy.data.worlds.new('Diffuse studio')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.90,.93,1.,1.)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    lens = bpy.data.cameras.new('Orthographic lens')
    lens.type = 'ORTHO'
    camera = bpy.data.objects.new('Inspection camera', lens)
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene, camera


def render_board(board):
    scene, camera = studio()
    mother = board == 'Motherboard'
    group = bpy.data.collections[board]
    scene.collection.children.link(group)
    refresh_surfaces(board, group)
    if mother:
        add_package_views(group)
        substitutes = bpy.data.collections['Hand and library package substitutes']
        for child in substitutes.children:
            if child.name.split(' | ')[0] in {'RT1','RT2'}:
                child.hide_render = True
    # Formed assemblies include the leads and installed package, excluding stock leads.
    family = 'FDS1010' if mother else 'FDS100'
    detectors = [bpy.data.collections[f'{i} {family} formed'] for i in range(1,5)]
    for collection in detectors:
        scene.collection.children.link(collection)
    hand_parts = []
    if mother:
        hand_parts = [obj for obj in group.all_objects if obj.type in {'MESH', 'CURVE'}
                      and part_reference(obj) in HAND]
        present = {part_reference(obj) for obj in hand_parts}
        assert present == HAND, (present, sorted(o.name for o in group.all_objects if 'L1' in o.name)[:15])
    else:
        import csv
        hand_bom = Path(__file__).resolve().parents[2] / 'Hand BOM.csv'
        with hand_bom.open(newline='') as stream:
            front = {ref.strip() for row in csv.DictReader(stream)
                     if row['Board'] == board and row['Manufacturer part'] != 'FDS100'
                     for ref in row['References'].split(',')}
        hand_parts = [obj for obj in group.all_objects if obj.type == 'MESH' and obj.parent
                      and obj.parent.name.split('.')[0] in front]
        assert {obj.parent.name.split('.')[0] for obj in hand_parts} == front
    target = Vector((54,0,0) if mother else (75.5,0,18.2))
    span = 126.0 if mother else 65.0
    scene.render.resolution_x = 2520 if mother else 1560
    scene.render.resolution_y = 1020 if mother else 1200
    scene.render.resolution_percentage = 100
    camera.data.ortho_scale = span
    camera.data.clip_end = 500
    for side in ('front','back'):
        direction = Vector((0,0,1) if mother else (0,-1,0))
        if side == 'back':
            direction.negate()
        up = Vector((0,1,0) if mother else (0,0,1))
        right = up.cross(direction)
        camera.rotation_euler = Matrix((right,up,direction)).transposed().to_euler()
        camera.location = target + direction * 120
        lamp = bpy.data.lights.new('Softbox','AREA')
        lamp.energy = 125000
        lamp.shape = 'DISK'
        lamp.size = 85
        light = bpy.data.objects.new('Softbox',lamp)
        scene.collection.objects.link(light)
        light.location = target + direction * 105 + up * 40 - right * 30
        light.rotation_euler = (target-light.location).to_track_quat('-Z','Y').to_euler()
        for state in ('before','after'):
            for obj in hand_parts:
                obj.hide_render = state == 'before'
            for collection in detectors:
                collection.hide_render = state == 'before'
            scene.render.filepath = str(OUT/f'{board} {side} {state}.png')
            bpy.ops.render.render(write_still=True,scene=scene.name)
        bpy.data.objects.remove(light,do_unlink=True)


for name in requested_boards:
    render_board(name)
