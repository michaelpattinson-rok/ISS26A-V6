"""Generate STL files in millimetres for the bench only, using Blender in background mode."""
from math import pi
from pathlib import Path
import bpy
import bmesh

OUT = Path(__file__).resolve().parent


def box(name, x0, x1, y0, y1, z0, z1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (x1-x0, y1-y0, z1-z0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def post(x, y, radius, top):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=top-1,
                                        location=(x, y, (top+1)/2))
    return bpy.context.object


def boolean(base, tool, operation):
    mod = base.modifiers.new(name='tool', type='BOOLEAN')
    mod.object = tool
    mod.operation = operation
    mod.solver = 'EXACT'
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def export(base):
    mesh = bmesh.new()
    mesh.from_mesh(base.data)
    bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=1e-5)
    assert mesh.faces and all(edge.is_manifold for edge in mesh.edges), base.name
    seen = set()
    pending = [next(iter(mesh.faces))]
    while pending:
        face = pending.pop()
        if face not in seen:
            seen.add(face)
            pending.extend(f for e in face.edges for f in e.link_faces if f not in seen)
    assert len(seen) == len(mesh.faces) and mesh.calc_volume(signed=True)>0
    mesh.to_mesh(base.data)
    mesh.free()
    bpy.ops.object.select_all(action='DESELECT')
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.wm.stl_export(filepath=str(OUT/(base.name+'.stl')), export_selected_objects=True)
    bpy.data.objects.remove(base,do_unlink=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
# A removable hood over the whole host or fixture. The tray includes a third,
# inboard cable fence with an offset exit. The hood prints on its roof.
tray = box('Cable tray',0,178,0,88,0,12)
boolean(tray,box('cavity',2.4,175.6,2.4,85.6,2.4,14),'DIFFERENCE')
boolean(tray,box('cord slot',-1,3,10,17,3.4,13),'DIFFERENCE')
boolean(tray,box('baffle',12,14.4,1,30,1,12),'UNION')
export(tray)
hood = box('Dark hood',-3,181,-3,91,0,62)
boolean(hood,box('cavity',-.5,178.5,-.5,88.5,2.4,63),'DIFFERENCE')
# In installed orientation the hood is inverted about X. Its cable opening then
# faces the tray slot at y=10..17. The inboard baffle blocks line of sight.
boolean(hood,box('cord slot',-4,0,70,79,53.4,63),'DIFFERENCE')
export(hood)
# Open-ended pitch gauges release sideways after checking the formed tails.
# The lower mandrel gives a nominal 1.4 mm wire centerline radius for 0.70 jacket.
gauge = box('Lead forming gauge',0,38,0,22,0,2.4)
boolean(gauge,box('three tail comb',2,15,3,7,2,5.2),'UNION')
for x in (6.5,8.5,10.5):
    boolean(gauge,box('upper groove',x-.32,x+.32,2.9,7.1,3.8,6),'DIFFERENCE')
boolean(gauge,box('two tail comb',20,35,3,7,2,5.2),'UNION')
for x in (26.23,28.77):
    boolean(gauge,box('lower groove',x-.4,x+.4,2.9,7.1,3.8,6),'DIFFERENCE')
boolean(gauge,post(27.5,14,1.05,6.0),'UNION')
# Two indexing ridges identify the ceramic end by touch.
for x in (31,33):
    boolean(gauge,box('index',x,x+.8,12,16,2,3),'UNION')
export(gauge)
