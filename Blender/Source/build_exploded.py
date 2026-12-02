"""Append only the V6 experiment and lay out its assembly along the mating axes."""
from pathlib import Path
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import scene_tools as st

FRAME_END=90

def append_experiment(scene):
    with bpy.data.libraries.load(str(st.DEST/'MicroLab.blend'),link=False) as (source, destination):
        if 'V6 experiment' not in source.collections:
            raise RuntimeError('V6 experiment collection missing from MicroLab.blend')
        destination.collections=['V6 experiment']
    assembly=destination.collections[0]
    scene.collection.children.link(assembly)
    return assembly

def move_group(group, label, offset, start, finish):
    members=[ob for ob in group.all_objects if ob.parent is None]
    control=st.empty(label,group)
    for ob in members:
        ob.parent=control
    pose(control,offset,start,finish)
    return control

def pose(obj, offset, start, finish):
    installed=obj.location.copy()
    obj['Installed origin in mm']=list(installed)
    obj['Exploded offset in mm']=list(offset)
    obj.keyframe_insert(data_path='location',frame=1)
    if start>1:
        obj.keyframe_insert(data_path='location',frame=start)
    obj.location=installed+Vector(offset)
    obj.keyframe_insert(data_path='location',frame=finish)

def explode_fasteners(group):
    for obj in group.objects:
        name=obj.name
        point=obj.location
        side=-1 if point.y<0 else 1
        if name.startswith(('Bracket foot','Tower standoff')):
            offset=(0,0,8) if 'nut' in name else (0,0,-10)
            phase=(62,85)
        elif name.startswith('Removable tower'):
            offset=(0,side*31,33) if 'screw' in name else (0,0,8)
            phase=(18,56) if 'screw' in name else (62,85)
        elif name.startswith('Upper upright'):
            offset=(0,14 if 'nut' in name else -13,24)
            phase=(1,55)
        else:
            offset=(0,13 if 'nut' in name else -13,13)
            phase=(40,69)
        pose(obj,offset,*phase)

def explode_tower(group, side):
    body=next(obj for obj in group.objects if obj.get('Assembly component','').startswith('Paired tower'))
    pose(body,(0,side*31,6),55,83)
    for station in group.children:
        for component in station.children:
            name=component.name
            if 'Aperture lid' in name:
                move=(0,side*31,49);phase=(7,46)
            elif 'carrier' in name.lower() or 'Reference coupon' in name:
                move=(0,side*62,3);phase=(23,52)
            elif 'FDS100' in name:
                move=(0,side*22,26);phase=(35,72)
            elif 'Upper flange' in name:
                move=(0,side*30,20);phase=(41,72)
            elif 'Upper' in name:
                move=(0,side*13,24);phase=(29,63)
            elif 'FDS1010' in name:
                move=(0,side*40,11);phase=(36,70)
            elif 'retainer' in name:
                move=(0,side*39,16);phase=(38,72)
            else:
                move=(0,side*19,6);phase=(36,72)
            move_group(component,'Assembly travel | '+name,move,*phase)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='V6 boards and tower assembly'
    scene['Geometry']='Appended V6 experiment collection from MicroLab.blend'
    scene['Operation']='Assembly illustration. The installed view is frame 1 and the exploded view is frame 90.'
    assembly=append_experiment(scene)
    explode_tower(assembly.children['Tower 1 • stations 1 and 3'],-1)
    explode_tower(assembly.children['Tower 2 • stations 2 and 4'],1)
    explode_fasteners(assembly.children['Fasteners and captive nuts'])
    move_group(assembly.children['Daughterboard'],'Installed daughterboard datum',(0,0,21),59,84)
    move_group(assembly.children['Upper restraint'],'Upper restraint removal',(0,0,49),1,35)
    lower=assembly.children['Lower bracket and solder shutter']
    for obj in lower.objects:
        shutter=obj.get('Assembly component')=='Solder access shutter'
        pose(obj,(0,-48,0) if shutter else (0,0,8),24 if shutter else 65,66 if shutter else 87)
    studio=st.studio(scene,'Exploded assembly studio',-14.2,target=(70,0,28),resolution=(1920,1460))
    scene.camera=st.camera('Exploded assembly orthographic',studio,(61,0,35),(160,-137,157),205)
    scene.frame_start=1
    scene.frame_end=FRAME_END
    scene.render.fps=24
    for frame,label in ((1,'Installed'),(18,'Restraint and lids'),(36,'Carriers and seats'),
                        (58,'Separate towers and upright'),(90,'Exploded')):
        scene.timeline_markers.new(label,frame=frame)
    scene.frame_set(FRAME_END)
    if not os.environ.get('V6_BLEND_PREVIEW'):
        st.save(scene,'V6 Boards and Towers.blend',(61,0,35),205)
    st.render(scene,'Boards and towers exploded.png')

if __name__=='__main__':
    main()
