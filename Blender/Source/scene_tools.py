"""Shared Blender geometry, materials and studio setup for both V6 scenes."""
from math import pi
from pathlib import Path
import os

import bpy
from mathutils import Vector

DEST = Path(__file__).resolve().parents[1]
WORK = DEST/'.work'

def collection(name, parent):
    result=bpy.data.collections.new(name)
    parent.children.link(result)
    return result

def empty(name, group, location=(0,0,0)):
    obj=bpy.data.objects.new(name,None)
    group.objects.link(obj)
    obj.location=location
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=1.25
    return obj

def solid_material(name, color, roughness=.4, metal=0, transmission=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=roughness
    p.inputs['Metallic'].default_value=metal
    p.inputs['Transmission Weight'].default_value=transmission
    return mat

def set_appearance(mat, name, color, roughness, metal=0., alpha=1.):
    mat.name=name
    mat.diffuse_color=(*color,alpha)
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=roughness
    p.inputs['Metallic'].default_value=metal
    p.inputs['Alpha'].default_value=alpha
    return mat

def texture_bump(mat, distance, strength, *, grain=None, bands=None):
    tree=mat.node_tree
    n,l=tree.nodes,tree.links
    geometry=n.new('ShaderNodeNewGeometry')
    if bands:
        sep=n.new('ShaderNodeSeparateXYZ')
        scale=n.new('ShaderNodeMath'); scale.operation='MULTIPLY';scale.inputs[1].default_value=2*pi/bands
        sine=n.new('ShaderNodeMath');sine.operation='SINE'
        l.new(geometry.outputs['Position'],sep.inputs[0])
        l.new(sep.outputs['Z'],scale.inputs[0]);l.new(scale.outputs[0],sine.inputs[0])
        height=sine.outputs[0]
    else:
        scale=n.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=grain
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.0
        noise.inputs['Detail'].default_value=2.
        l.new(geometry.outputs['Position'],scale.inputs[0]);l.new(scale.outputs[0],noise.inputs['Vector'])
        height=noise.outputs['Fac']
    bump=n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=strength
    bump.inputs['Distance'].default_value=distance
    l.new(height,bump.inputs['Height'])
    l.new(bump.outputs['Normal'],n.get('Principled BSDF').inputs['Normal'])

def look_at(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def camera(name, group, target, offset, width):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    group.objects.link(obj)
    obj.location=Vector(target)+Vector(offset)
    look_at(obj,target)
    data.type='ORTHO'
    data.ortho_scale=width
    data.clip_start=.05
    data.clip_end=2500
    data.passepartout_alpha=.92
    return obj

def area(name, group, position, target, size, energy, color):
    data=bpy.data.lights.new(name,'AREA')
    data.shape='DISK'
    data.size=size
    data.energy=energy
    data.color=color
    obj=bpy.data.objects.new(name,data)
    group.objects.link(obj)
    obj.location=position
    look_at(obj,target)

def studio(scene, name, floor_z, *, target=(60,0,14), resolution=(1760,1140), floor=True):
    group=collection(name,scene.collection)
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.001
    scene.unit_settings.length_unit='MILLIMETERS'
    world=bpy.data.worlds.new(name)
    world.use_nodes=True
    background=world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value=(.66,.77,.86,1)
    background.inputs['Strength'].default_value=.44
    scene.world=world
    if floor:
        poly=bpy.data.meshes.new('Studio surface')
        poly.from_pydata([(-1500,-1500,floor_z),(1500,-1500,floor_z),
                          (1500,1500,floor_z),(-1500,1500,floor_z)],[],[(0,1,2,3)])
        surface=bpy.data.objects.new('Studio surface',poly)
        group.objects.link(surface)
        poly.materials.append(solid_material(name+' matte surface',(.33,.38,.42),.82))
        surface.hide_select=True
    area('Large overhead softbox',group,(-55,-75,140),target,115,268000,(1,.93,.83))
    area('Long rim light',group,(95,85,114),target,95,275000,(.79,.87,1))
    area('Front softbox',group,(161,-82,73),target,80,120000,(.89,.94,1))
    scene.render.engine='CYCLES'
    scene.cycles.samples=int(os.environ.get('V6_BLEND_SAMPLES','32'))
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=10
    scene.cycles.transmission_bounces=8
    scene.cycles.transparent_max_bounces=8
    scene.render.resolution_x,scene.render.resolution_y=resolution
    scene.render.resolution_percentage=int(os.environ.get('V6_BLEND_SCALE','100'))
    scene.render.image_settings.file_format='PNG'
    scene.render.threads_mode='FIXED'
    scene.render.threads=8
    scene.view_settings.view_transform='AgX'
    return group

def workspace_view(scene, target, distance):
    for screen in bpy.data.screens:
        for area_view in screen.areas:
            if area_view.type!='VIEW_3D':
                continue
            space=area_view.spaces.active
            space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective='ORTHO'
            space.region_3d.view_location=target
            space.region_3d.view_distance=distance
            space.clip_end=2000
            space.overlay.show_floor=False
            space.overlay.show_axis_x=False
            space.overlay.show_axis_y=False
            space.overlay.show_relationship_lines=False
            space.overlay.show_extras=False
            space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO'
            space.shading.studiolight_rotate_z=.35
            space.shading.show_cavity=True
            space.shading.cavity_type='BOTH'

def save(scene, filename, target, distance):
    bpy.context.window.scene=scene
    workspace_view(scene,target,distance)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/filename),compress=True)

def render(scene, filename):
    bpy.context.window.scene=scene
    root=WORK if os.environ.get('V6_BLEND_PREVIEW') else DEST/'Views'
    root.mkdir(exist_ok=True)
    scene.render.filepath=str(root/filename)
    bpy.ops.render.render(write_still=True,scene=scene.name)
