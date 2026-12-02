"""Independently reopen both deliverables and verify the artwork and assembly poses."""
from array import array
from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Vector

DEST=Path(__file__).resolve().parents[1]

def bounds(obj):
    points=[obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return tuple((min(col),max(col)) for col in zip(*points))

def require_bounds(obj, expected, tolerance=.025):
    actual=bounds(obj)
    assert all(abs(a-b)<tolerance for left,right in zip(actual,expected)
               for a,b in zip(left,right)), (obj.name,actual,expected)
    return actual

def evaluated_collection(name):
    return bpy.data.collections[name]

def pose(collection):
    return {obj.name:[tuple(round(value,6) for value in row) for row in obj.matrix_world]
            for obj in collection.all_objects if obj.type in ('MESH','CURVE')}

def meshes(collection):
    result={}
    for obj in collection.all_objects:
        if obj.type!='MESH':
            continue
        data=obj.data
        values=array('f',[0.0])*(3*len(data.vertices))
        data.vertices.foreach_get('co',values)
        result[obj.name]=(len(data.polygons),sha256(values.tobytes()).hexdigest())
    return result

def verify_boards():
    expected={
        'Motherboard':((0,112),(-21.9,21.9),(-1.595,-.085)),
        'Daughterboard':((47,104),(-.715,.795),(0,36.4)),
    }
    results={}
    for board,expected_bounds in expected.items():
        group=evaluated_collection(board)
        root=bpy.data.objects[board+' assembly datum']
        source=sha256((DEST.parent/root['Source']).read_bytes()).hexdigest()
        assert root['Source SHA-256']==source, f'{board} Blender artwork is stale'
        substrate=next(obj for obj in group.all_objects if obj.name.startswith('Routed FR4'))
        dims=require_bounds(substrate,expected_bounds)
        silk={obj['Layer']:obj for obj in group.all_objects if obj.get('Layer')}
        assert set(silk)=={'F.Silkscreen','B.Silkscreen'},board
        for name,obj in silk.items():
            assert len(obj.data.polygons)>300,(board,name)
            mat=obj.data.materials[0]
            p=mat.node_tree.nodes.get('Principled BSDF')
            color=tuple(p.inputs['Base Color'].default_value[:3])
            assert min(color)>.85 and max(color)-min(color)<.04,(board,color)
        axis=2 if board=='Motherboard' else 1
        a,b=(sum(bounds(silk[name])[axis])/2 for name in ('F.Silkscreen','B.Silkscreen'))
        gap=a-b if board=='Motherboard' else b-a
        assert 1.49<gap<1.78,(board,a,b)
        count=212 if board=='Motherboard' else 29
        population=next(c for c in group.children if c.name.startswith('Populated components'))
        assert len([o for o in population.objects if o.type=='MESH'])==count,board
        results[board]={'native_packages':count,'board_bounds_mm':dims,
                        'white_silk_faces':{layer:len(obj.data.polygons) for layer,obj in silk.items()}}
    return results

def no_dependencies():
    assert not bpy.data.libraries
    assert not [i for i in bpy.data.images if i.source=='FILE' and i.filepath and not i.packed_file]

def main():
    bpy.ops.wm.open_mainfile(filepath=str(DEST/'MicroLab.blend'),load_ui=False)
    bpy.context.view_layer.update()
    complete=bpy.data.scenes['Complete MicroLab']
    interior=bpy.data.scenes['Exposed MicroLab']
    assert complete.camera and interior.camera
    outer=evaluated_collection('MicroLab provider assembly')
    assert len([obj for obj in outer.all_objects if obj.type=='MESH'])==98
    full_tube=complete.view_layers[0].layer_collection.children[outer.name].children['Clear guide tube']
    interior_tube=interior.view_layers[0].layer_collection.children[outer.name].children['Clear guide tube']
    assert not full_tube.exclude and interior_tube.exclude
    tube=full_tube.collection.objects[0]
    require_bounds(tube,((-4.517,125.983),(-24,24),(-6.717,40.783)))
    assemblies=verify_boards()
    full=evaluated_collection('V6 experiment')
    full_pose=pose(full)
    source_meshes=meshes(full)
    assert abs(bounds(bpy.data.objects['Paired tower 1'])[1][0]+19.92)<.02
    assert abs(bounds(bpy.data.objects['Paired tower 2'])[1][1]-19.92)<.02
    no_dependencies()

    bpy.ops.wm.open_mainfile(filepath=str(DEST/'V6 Boards and Towers.blend'),load_ui=False)
    scene=bpy.context.scene
    assert scene.frame_current==90 and scene.camera
    assert bpy.data.collections.get('MicroLab provider assembly') is None
    expansion=evaluated_collection('V6 experiment')
    final=pose(expansion)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    verify_boards()
    initial=pose(expansion)
    assert meshes(expansion)==source_meshes, 'Appended mesh geometry differs from the full assembly'
    assert initial==full_pose, 'Appended experiment does not exactly return to the registered source pose'
    left=expansion.children['Tower 1 • stations 1 and 3']
    right=expansion.children['Tower 2 • stations 2 and 4']
    assert set(c.name for c in left.children)=={'Station 1','Station 3'}
    assert set(c.name for c in right.children)=={'Station 2','Station 4'}
    moved={name for name in initial if initial[name]!=final[name]}
    assert 'Paired tower 1' in moved and 'Paired tower 2' in moved
    assert 'Removable upper restraint' in moved and len(moved)>125
    no_dependencies()
    print(json.dumps({'provider_solids':98,'boards':assemblies,'experiment_objects':len(initial),
                      'exploded_objects_moved':len(moved),'seated_pose_exact':True},indent=2))

if __name__=='__main__':
    main()
