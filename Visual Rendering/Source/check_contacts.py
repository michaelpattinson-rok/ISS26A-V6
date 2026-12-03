"""Inspect the saved Blender scene against PCB lands, fitted parts and Rev 3 screw datums."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parent


def triangles(ob, *, metal=False, face=None):
    """World coordinates from the evaluated object, including any package bevels."""
    obj=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=obj.data
    v=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',v)
    mat=np.asarray(obj.matrix_world)
    v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    mesh.calc_loop_triangles()
    idx=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',idx)
    idx=idx.reshape(-1,3)
    if metal:
        keep=np.array([m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value>.5
                       for m in mesh.materials],dtype=bool)
        slots=np.empty(len(idx),dtype=np.int32)
        mesh.loop_triangles.foreach_get('material_index',slots)
        idx=idx[keep[slots]]
    if face is not None:
        board,side=face
        axis=2 if board=='Motherboard' else 1
        sign=1 if (board=='Motherboard')==(side=='front') else -1
        heights=v[:,axis]*sign
        idx=idx[(heights[idx]>heights.max()-.0001).all(axis=1)]
    return v,idx


def tree(parts,**options):
    points,indices=[],[]
    count=0
    for ob in parts:
        v,idx=triangles(ob,**options)
        if len(idx):
            points.append(v)
            indices.append(idx+count)
            count+=len(v)
    assert indices,('No contact geometry',parts)
    return BVHTree.FromPolygons(np.concatenate(points),np.concatenate(indices),all_triangles=True)


def solid(ob):
    """Every edge of the displayed fillet belongs to two oppositely directed faces."""
    mesh=ob.data
    edges=Counter()
    for face in mesh.polygons:
        a=face.vertices[:]
        assert face.area>1e-11,(ob.name,'degenerate area',face.index)
        for i,j in zip(a,a[1:]+a[:1]):
            edges[i,j]+=1
    assert all(n==edges[j,i]==1 for (i,j),n in edges.items()),(ob.name,'open surface')


def inside_land(ob,land,board):
    pts,_=triangles(ob)
    pts=pts[:,:2] if board=='Motherboard' else pts[:,[0,2]]
    boundary=np.array(land['boundary'])
    d=np.roll(boundary,-1,axis=0)-boundary
    keep=np.linalg.norm(d,axis=1)>1e-9
    d,boundary=d[keep],boundary[keep]
    norms=np.column_stack((-d[:,1],d[:,0]))
    side=np.sign(np.sum(norms[0]*(boundary.mean(axis=0)-boundary[0])))
    signed=side*(pts@norms.T-np.sum(norms*boundary,axis=1))/np.linalg.norm(norms,axis=1)
    assert signed.min()>-.00008,(ob.name,'solder beyond land',signed.min())


def scene_joints(scene):
    return [ob for ob in scene.objects if ob.get('Joint')]


def check():
    with gzip.open(HERE/'Inputs/Contact geometry.json.gz','rt') as f:
        native=json.load(f)
    with gzip.open(HERE/'Inputs/Rev 3 geometry.json.gz','rt') as f:
        source={(g,n):np.array(c).reshape(-1,3) for g,n,c,_ in json.load(f)}
    with (ROOT/'Verification/Results/Assembly register.csv').open() as f:
        register=list(csv.DictReader(f))
    assert len(bpy.data.scenes)==32 and all(s.camera for s in bpy.data.scenes)
    assert not len(bpy.data.libraries),'External Blender library required'
    assert not any(im.filepath and not im.packed_file for im in bpy.data.images),'Unpacked image'
    totals=Counter()
    surfaces={}
    masks={}
    for board in native:
        actual={r['Reference']:r for r in register if r['Board']==board}
        full=bpy.data.scenes[board+' front - Hand soldered']
        bpy.context.window.scene=full
        bpy.context.view_layer.update()
        padmesh,=[o for o in full.objects if o.name.startswith('Plated pads,')]
        core,=[ob for ob in full.objects if ob.name.startswith('Routed FR4')]
        laminate=tree([core])
        axis=2 if board=='Motherboard' else 1
        copper_height={}
        for side in ('front','back'):
            surfaces[board,side]=tree([padmesh],face=(board,side))
            points,tops=triangles(padmesh,face=(board,side))
            copper_height[side]=points[tops[0,0],axis]
            mask,=[ob for ob in full.objects if ob.name.lower().startswith(side+' solder mask and pad')]
            masks[board,side]=tree([mask])
        groups={ref:[] for ref in actual}
        for ob in full.objects:
            if ob.get('PCB reference') in groups:
                groups[ob['PCB reference']].append(ob)
        terms={ref:tree(obs,metal=True) for ref,obs in groups.items() if obs}
        for ref in terms:
            side=native[board]['footprints'][ref]['lands'][0]['face']
            sign=1 if (board=='Motherboard')==(side=='front') else -1
            terminal_heights=[]
            for ob in groups[ref]:
                vertices,indices=triangles(ob,metal=True)
                if len(indices):
                    terminal_heights.append((sign*vertices[indices,axis]).min())
            bond=min(terminal_heights)-sign*copper_height[side]
            assert abs(bond-.018)<.002,(board,ref,'seating thickness mm',bond)
            package=tree(groups[ref])
            assert not package.overlap(laminate),(board,ref,'body enters laminate')
            assert not package.overlap(masks[board,side]),(board,ref,'body enters mask')
        package_count=len(terms)
        assert package_count==(224 if board=='Motherboard' else 29),(board,package_count)
        print(f'{board}: {package_count} surface mount packages seated on an 18 µm solder layer.')
        if board=='Motherboard':
            host,=[ob for ob in full.objects if ob.get('Fusion component')=='Hand fitted keyed J1']
            terms['J1']=tree([host],metal=True)
            assert not terms['J1'].overlap(laminate),'Host tail enters the laminate'
            installed,_=triangles(host)
            raw=source['Hand fitted keyed J1',host['Fusion body']]
            nose=raw[:,0]<-1.5
            assert np.max(abs(installed[nose]-raw[nose]))<.00002,'Host mating end moved'
        expected=set()
        for ref,row in actual.items():
            pads=native[board]['footprints'][ref]['lands']
            if row['Manufacturer part'] in ('FDS100','FDS1010'):
                for pin in {p['pin'] for p in pads}:
                    expected.add((ref,'Detector',pin))
            else:
                for j,p in enumerate(pads):
                    if ref!='J1' or p['pin']!='17':
                        expected.add((ref,'Straddle' if ref=='J1' else 'SMT',j))
        seen=set()
        for ob in scene_joints(full):
            kind,ref,pin,side=[ob[k] for k in ('Joint','Reference','Pad','Face')]
            pads=native[board]['footprints'][ref]['lands']
            if kind=='Detector':
                key=(ref,kind,pin)
                p=next(p for p in pads if p['pin']==pin and p['face']==side)
                upper=board=='Daughterboard'
                label={'1':'A','2':'G','3':'K'}[pin] if upper else {'1':'red anode','2':'black cathode'}[pin]
                name=f'FDS100 {label} formed leg' if upper else f'FDS1010 {label} stripped tail'
                lead,=[o for o in full.objects if o.get('Fusion component')==ob['Fusion component'] and o.get('Fusion body')==name]
                terminal=tree([lead])
            else:
                j=ob['Land index']
                key=(ref,kind,j)
                p=pads[j]
                terminal=terms[ref]
            assert key not in seen and key in expected,(board,key)
            seen.add(key)
            assert (p['pin'],p['face'])==(pin,side)
            solid(ob)
            inside_land(ob,p,board)
            joint=tree([ob])
            assert joint.overlap(surfaces[board,side]),(ob.name,'missed plated copper')
            assert joint.overlap(terminal),(ob.name,'missed terminal metal')
            assert not joint.overlap(masks[board,side]),(ob.name,'solder intersects mask')
            totals[kind]+=1
        assert seen==expected,(board,expected-seen,seen-expected)
        for side in ('front','back'):
            factory=bpy.data.scenes[board+' '+side+' - Factory']
            fitted=bpy.data.scenes[board+' '+side+' - Hand soldered']
            factory_joints={o.name for o in scene_joints(full) if actual[o['Reference']]['Installed by']=='JLCPCB'}
            assert {o.name for o in scene_joints(factory)}==factory_joints
            assert {o.name for o in scene_joints(fitted)}=={o.name for o in scene_joints(full)}

    for name,count in [('01 Boards in the lower holder',0),('02 The eighteen mating lands',0),
                       ('03 Soldered joint',18),('Solder joint',18),('05 Four wired stations',18),
                       ('06 Cassette closed',18),('07 Tower closures exploded',18)]:
        assert sum(o.get('Joint')=='Interboard' for o in bpy.data.scenes[name].objects)==count,name
    closed=bpy.data.scenes['06 Cassette closed']
    bpy.context.window.scene=closed
    bpy.context.view_layer.update()
    joints=sorted((o for o in closed.objects if o.get('Joint')=='Interboard'),key=lambda o:int(o['Pad']))
    edges=[]
    for i,ob in enumerate(joints,1):
        assert int(ob['Pad'])==i
        solid(ob)
        geometry=tree([ob])
        v,_=triangles(ob)
        for board,ref in [('Motherboard','J2'),('Daughterboard','J1')]:
            assert geometry.overlap(surfaces[board,'front']),(ob.name,board,'missed front')
            assert not geometry.overlap(surfaces[board,'back']),(ob.name,board,'reached back')
            assert not geometry.overlap(masks[board,'front']),(ob.name,board,'solder intersects mask')
            pad=next(p for p in native[board]['footprints'][ref]['lands'] if int(p['pin'])==i)
            xx=np.array(pad['boundary'])[:,0]
            assert xx.min()<v[:,0].min() and v[:,0].max()<xx.max()
        assert v[:,1].max()<-.75 and v[:,2].min()>-.050
        edges.append([v[:,0].min(),v[:,0].max()])
    gap=min(b[0]-a[1] for a,b in zip(edges,edges[1:]))
    assert gap>.6
    totals['Interboard']=len(joints)

    hardware=Counter()
    for ob in closed.objects:
        group,name=ob.get('Fusion component'),ob.get('Fusion body','')
        if not name.endswith(('M1.4 x 5 screw','M2.5 x 6',' nut',' heat insert')):
            continue
        v,_=triangles(ob)
        raw=source[group,name]
        assert np.max(np.abs(v.min(0)-raw.min(0)))<.075 and np.max(np.abs(v.max(0)-raw.max(0)))<.075,(name,'envelope')
        if not ob.get('Drive'):
            hardware['insert' if name.endswith(' heat insert') else 'nut']+=1
            continue
        small=name.endswith('M1.4 x 5 screw')
        hardware['M1.4' if small else 'M2.5']+=1
        pitch=.30 if small else .45
        axial=np.array([0.,-1.,0.]) if small and name.startswith('M') else np.array([0.,0.,-1. if small else 1.])
        center=(v.min(0)+v.max(0))*.5
        # Measure the actual helical surface three pitches apart, and the driver recess
        # from the tip side of the driver, by casting rays into the saved mesh.
        head=(v@axial).max()
        center+=axial*(head-center@axial)
        body=tree([ob])
        def hit(start,direction):
            pt=body.ray_cast(start,direction)[0]
            assert pt is not None,(ob.name,'missing ray')
            return np.array(pt)
        depth=head-hit(center+axial*.3,-axial)@axial
        assert (.29<depth<.55 if small else 1.19<depth<1.41),(name,'recess depth',depth)
        x=np.array([1.,0.,0.])
        def radial(z):
            pos=center+z*axial
            return (hit(pos+3*x,-x)-pos)@x
        middle=-(1.02 if small else 2.5)-3.2
        sample=np.array([radial(middle+t*pitch/16) for t in range(16)])
        repeated=np.array([radial(middle+(3+t/16)*pitch) for t in range(16)])
        assert np.ptp(sample)>.50*pitch and np.max(abs(sample-repeated))<.024,(name,'thread pitch')
    assert hardware=={'M1.4':12,'M2.5':20,'nut':28,'insert':4},hardware
    print('Verified actual copper and terminal intersections:',dict(totals))
    print(f'Interboard gap {gap:.3f} mm. Verified hardware {dict(hardware)}. All 32 cameras available.')


if __name__=='__main__':
    check()
