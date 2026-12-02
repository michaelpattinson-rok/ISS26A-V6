"""Render the revised solids with the current detailed Blender boards and provider enclosure."""
import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

REV=Path(__file__).resolve().parents[1]
BLENDER=REV.parents[1]/'Blender'
sys.path.insert(0,str(BLENDER/'Source'))
from build_microlab import from_fusion, materials
import scene_tools as st

def append(scene, names):
    with bpy.data.libraries.load(str(BLENDER/'MicroLab.blend'),link=False) as (_, targets):
        targets.collections=names
    for group in targets.collections:
        scene.collection.children.link(group)

def station_delta(name):
    side=-1 if int(name[0])%2 else 1
    if 'frame' in name:
        return 0,side*16,3
    if name.endswith('keeper'):
        return 0,side*35,0
    if name.endswith('yoke'):
        return 0,side*31,8
    if 'Rounded coupon' in name:
        return 0,side*39,16
    if 'FDS1010 formed' in name:
        return 0,side*25,3
    if 'FDS100 formed' in name:
        return 0,side*15,15
    if 'Captive keeper' in name:
        return 0,side*57,4
    return 0,side*12,0

def exploded(name):
    if name[0].isdigit():
        return station_delta(name)
    if name.startswith('Inverted tower'):
        side=-1 if name.endswith('1') else 1
        return 0,side*21,44 if side<0 else 39
    if name=='Shared lower holder':
        return 0,0,-11
    if name=='Solder access shutter':
        return 0,-38,-8
    if name=='Removable upper restraint':
        return 0,0,62
    return 0,0,0

def detail(item):
    name=item['path'][0]
    if name.endswith('frame'):
        return 0,0,0
    if 'FDS100' in name and 'FDS1010' not in name:
        return 0,0,15
    if 'FDS1010 formed' in name:
        return 0,-18,2
    if name.endswith('keeper'):
        return 0,-28,0
    if 'Coupon yoke' in name:
        return 0,-15,8
    if 'Rounded coupon' in name:
        return 0,-22,21
    if 'keeper screw' in item['name']:
        return 0,-28,7
    if 'keeper heat insert' in item['name']:
        return 0,0,-2
    if 'Arm' in item['name']:
        return 0,-22,7
    return 0,0,0

def render(items,mode,*,name,target,offset,width,floor_z,resolution):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    group=st.collection('Rev 2 native mechanical geometry',scene.collection)
    palette=materials()
    det=mode=='detail'
    close=mode=='closed'
    if not det:
        collections=['Motherboard','Daughterboard','Interboard solder joint']
        if close:
            collections.append('MicroLab provider assembly')
        append(scene,collections)
    for item in items:
        top=item['path'][0]
        if det:
            if not top.startswith('1 ') or 'tape seal' in top or 'comb' in top:
                continue
            if 'formed' in top and not item['name'].startswith(('Ceramic','10 mm','TO-5','3.6 mm')):
                continue
            move=detail(item)
        elif mode=='explode':
            # The four paths are separated while the PCB and upright remain registered.
            if top.startswith('M2 sleeves') and not item['name'].startswith('Removable tower'):
                continue
            move=exploded(top)
            if top.startswith('M2 sleeves'):
                left=min(item['vertices'][1::3])<0
                move=(0,(-1 if left else 1)*18,58 if 'screw' in item['name'] else -6)
        else:
            move=(0,0,0)
        obj=from_fusion(item,group,palette)
        obj.location+=Vector(move)
    lights=st.studio(scene,'Mechanical render',floor_z,target=target,resolution=resolution)
    scene.camera=st.camera('Assembly',lights,target,offset,width)
    (REV/'Views').mkdir(exist_ok=True)
    scene.render.filepath=str(REV/'Views'/(name+'.png'))
    bpy.ops.render.render(write_still=True,scene=scene.name)

def main():
    with gzip.open(REV/'.work'/'mesh.json.gz','rt') as mesh:
        parts=json.load(mesh)
    render(parts,'explode',name='Exploded boards and towers',target=(61,0,34),
           offset=(116,-153,146),width=182,floor_z=-12.7,resolution=(1700,1400))
    render(parts,'detail',name='Coupon arms and FDS1010 keeper',target=(65,-23,23),
           offset=(72,-66,52),width=73,floor_z=3.0,resolution=(1450,1130))
    render(parts,'closed',name='Installed in MicroLab',target=(57,0,15),
           offset=(106,-157,96),width=153,floor_z=-6.74,resolution=(1600,1060))

if __name__=='__main__':
    main()
