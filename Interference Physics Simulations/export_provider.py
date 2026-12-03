"""Run in Blender background mode. Export only registered provider geometry."""
import gzip
import json
from pathlib import Path

import bpy
import numpy as np

here=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(here.parent/'Blender/MicroLab.blend'),load_ui=False)
rows=[]
for obj in bpy.data.collections['MicroLab provider assembly'].all_objects:
    if obj.type!='MESH': continue
    mesh=obj.data
    mesh.calc_loop_triangles()
    coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',coords)
    transform=np.array(obj.matrix_world)
    xyz=coords.reshape(-1,3)@transform[:3,:3].T+transform[:3,3]
    tris=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',tris)
    rows.append((obj.name,xyz.round(5).tolist(),tris.reshape(-1,3).tolist()))
if len(rows)!=98: raise ValueError(f'Expected 98 provider bodies, found {len(rows)}')
with gzip.open(here/'Provider geometry.json.gz','wt') as out:
    json.dump(rows,out,separators=(',',':'))
