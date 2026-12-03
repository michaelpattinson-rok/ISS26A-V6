"""Use Blender's mesh kernel on the released provider, routed boards and Fusion solids."""
from hashlib import sha256
from itertools import product
from math import cos, pi, radians, sin, tan
from pathlib import Path
import csv
import gzip
import json
import sys
import xml.etree.ElementTree as ET
import zipfile

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AREA=Path(__file__).resolve().parents[1]
ROOT=AREA.parents[2]
REV=ROOT/'Mechanical/Rev 3'
TRIAL=AREA.parent/'Underside seal and spacing'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'Visual Rendering/Source'),str(TRIAL/'Source'),str(REV.parent/'Rev 1/Source')]
from check_contacts import triangles
from check_ports import trace_ports
from guide_mesh import choose_pose, ray


class Solid:
    def __init__(self, vertices, faces):
        self.v=np.asarray(vertices,dtype=float).reshape(-1,3)
        self.f=np.asarray(faces,dtype=int).reshape(-1,3)
        self.lo,self.hi=self.v.min(axis=0),self.v.max(axis=0)
        self.tree=BVHTree.FromPolygons(self.v,self.f,all_triangles=True)

    def mesh(self):
        return [self.v.ravel().tolist(),self.f.ravel().tolist()]

    def hit(self, start, direction, length):
        return self.tree.ray_cast(Vector(start),Vector(direction),length)[3]

    def contains(self, point):
        # Parity catches the working end entirely inside a maximum fillet box.
        direction=Vector((.317,.544,.771)).normalized()
        p=Vector(point)
        count=0
        while True:
            hit=self.tree.ray_cast(p,direction)[0]
            if hit is None:
                return count%2==1
            count+=1
            p=hit+direction*.0001


def rnd(value):
    return np.round(value,5).tolist()


def native_solids(record):
    src=ROOT/'Visual Rendering/Inputs/Rev 3 geometry.json.gz'
    bodies={}
    worst=0
    for group,body,v,f in json.load(gzip.open(src,'rt')):
        name=group if group in record else group+' / '+body
        s=Solid(v,f)
        if name in record:
            worst=max(worst,float(np.max(np.abs(np.array([s.lo,s.hi])-record[name]['bounds_mm']))))
        else:
            assert group=='Hand fitted keyed J1'
            name=group
        assert name not in bodies
        bodies[name]=s
    assert len(bodies)==187 and set(record)==set(bodies)-{'Hand fitted keyed J1'} and worst<.025,worst
    return bodies,worst


def board_solids():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Visual Rendering/V6 Gallery.blend'),load_ui=False)
    parts={}
    counts={}
    native=json.load(gzip.open(ROOT/'Visual Rendering/Inputs/Contact geometry.json.gz','rt'))
    for name in ('Motherboard','Daughterboard'):
        digest=sha256((ROOT/name/(name+'.kicad_pcb')).read_bytes()).hexdigest()
        assert digest==native[name]['board_hash']==(ROOT/'Visual Rendering/Inputs'/(name+'.sha256')).read_text().strip()
        scene=bpy.data.scenes[name+' front - Hand soldered']
        bpy.context.window.scene=scene
        bpy.context.view_layer.update()
        refs=set()
        for o in scene.objects:
            if o.type!='MESH':
                continue
            ref=o.get('PCB reference')
            if not ref and not o.name.startswith('Routed FR4'):
                continue
            if ref:
                refs.add(ref)
            key=name+' / '+o.name
            parts[key]=Solid(*triangles(o))
        factory={r['Designator'] for r in csv.DictReader((ROOT/name/'Factory CPL.csv').open())}
        assert factory<=refs,(name,factory-refs)
        counts[name]={'factory_placements':len(factory),'modeled_references':len(refs),'pcb_sha256':digest}
    return parts,counts,native


def provider(plug,core):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Blender/MicroLab.blend'),load_ui=False)
    objects={o.name:o for o in bpy.data.collections['MicroLab provider assembly'].all_objects if o.type=='MESH'}
    assert len(objects)==98
    socket=Solid(*triangles(objects['PCB6019 075 | Experiment card socket']))
    endcap=Solid(*triangles(objects['EnclosureBackEndcapMachined']))
    keys=[]
    rows=[]
    for pin in range(1,35):
        z=-1.75 if pin%2 else .25
        y=16-2*((pin-1)//2)
        shafts=[plug.hit((x,y-.75,z),(0,1,0),1.5) for x in (-5,-4,-3)]
        assert all(d is None for d in shafts) or all(d is not None for d in shafts)
        if shafts[0] is None:
            keys.append(pin)
        recess=socket.hit((-1.4,y,z),(-1,0,0),8)
        assert recess is not None
        front=socket.hit((-1.4,y,-.75),(-1,0,0),8)
        tip=plug.hit((-7,y,z),(1,0,0),4)
        rows.append({'pin':pin,'shaft_present':shafts[0] is not None,'socket_center_depth_mm':rnd(recess-front),
                     'male_tip_x_mm':None if tip is None else rnd(-7+tip),
                     'first_socket_surface_x_mm':rnd(-1.4-recess)})
    assert keys==[17] and all(r['socket_center_depth_mm']>3 for r in rows)
    offsets=[r['first_socket_surface_x_mm']-r['male_tip_x_mm'] for r in rows if r['shaft_present']]
    assert len(offsets)==33
    cap=[endcap.hit((core.hi[0],y,z),(1,0,0),20) for y,z in product((-20,-10,0,10,20),(-1.5,-.8,-.1))]
    assert all(x is not None for x in cap)
    return dict(socket_bounds_mm=rnd([socket.lo,socket.hi]),missing_male_pins=keys,rows=rows,
                male_tip_beyond_first_socket_surface_mm=rnd([min(offsets),max(offsets)]),
                full_card_trailing_edge_to_cap_at_15_rays_mm=rnd([min(cap),max(cap)]))


def guides(bodies,boards):
    pose,tube,grooves=choose_pose()
    count=0
    failures=[]
    for name,solid in {**bodies,**boards}.items():
        # Vertices plus triangle centroids include intermediate points on wide faces.
        cloud=np.unique(np.round(np.concatenate([solid.v,solid.v[solid.f].mean(axis=1)]),5),axis=0)
        count+=len(cloud)
        for p in cloud:
            hit=ray(tube,p,(1,0,0),129-float(p[0]))[1]
            if hit is not None:
                failures.append((name,rnd(p),rnd(hit)))
    return dict(registration_sign=pose,groove_openings_mm=rnd([a+b for a,b in grooves]),
                end_x_mm=129,trajectories=count,intersections=len(failures),examples=failures[:12])


def slot(bodies,boards):
    core=next(v for n,v in boards.items() if n.startswith('Daughterboard / Routed FR4'))
    restraint=bodies['Removable upper restraint']
    rows=[]
    for x,ref in ((50,'M3'),(101,'M4')):
        screw=bodies[f'M1.4 PCB screws and captive nuts / {ref} M1.4 x 5 screw']
        shank=screw.hit((x-1,0,27),(1,0,0),2)
        assert shank is not None and .28<shank<.32
        for dx in (-.30,0,.30):
            def radial(part,ys):
                directions=(np.arange(64)+.217)*2*pi/64
                hits=[part.hit((x+dx,y,27),(cos(a),0,sin(a)),2.5) for y,a in product(ys,directions)]
                assert all(d is not None for d in hits),(ref,dx,part.lo,[(ys[i//64],i%64) for i,d in enumerate(hits) if d is None][:5])
                return float(min(hits))
            fixed=radial(restraint,(.93,1.55,2.25))
            # Use nominal shaft radius, not the triangulation's faceted minimum.
            rows.append(dict(site=ref,offset_mm=dx,board_min_radial_gap_mm=rnd(radial(core,(-.65,0,.65))-.70),
                             fixed_restraint_min_radial_gap_mm=rnd(fixed-.70)))
    return rows


def bracket(bodies,boards):
    readings={}
    dirs=(np.arange(32)+.217)*2*pi/32
    for prefix,n in (('H',8),('M',4)):
        board='Motherboard' if prefix=='H' else 'Daughterboard'
        core=next(v for k,v in boards.items() if k.startswith(board+' / Routed FR4'))
        for i in range(1,n+1):
            site=f'{prefix}{i}'
            screw=bodies[f'M1.4 PCB screws and captive nuts / {site} M1.4 x 5 screw']
            nut=bodies[f'M1.4 PCB screws and captive nuts / {site} M1.4 nut']
            center=(screw.lo+screw.hi)/2
            printed=bodies['Removable upper restraint' if prefix=='M' and i>=3 else 'Shared lower holder']
            m=2 if prefix=='H' else 1
            def section(s,depth):
                p=center.copy()
                p[m]=depth
                directions=[(cos(a),sin(a),0) if m==2 else (cos(a),0,sin(a)) for a in dirs]
                hits=[s.hit(p,d,2.5) for d in directions]
                assert all(h is not None for h in hits),(site,depth)
                return min(hits)-.70
            readings[site]=dict(board_radial_gap_mm=rnd(section(core,-.8 if m==2 else 0)),
                                print_radial_gap_mm=rnd(section(printed,1. if m==2 else 1.55)),
                                nut_stack_height_mm=rnd(nut.hi[m]-nut.lo[m]),
                                screw_tip_beyond_nut_mm=rnd(screw.hi[m]-nut.hi[m]))
    assert all(min(r['board_radial_gap_mm'],r['print_radial_gap_mm'])>.08 for r in readings.values())
    return readings


def clearance(a,b):
    """Bidirectional vertex and edge midpoint witness, plus triangle intersection."""
    gap=float('inf')
    for left,right in ((a,b),(b,a)):
        edge=left.f[:,[0,1,1,2,2,0]].reshape(-1,2)
        cloud=np.unique(np.concatenate([left.v,left.v[edge].mean(axis=1)]),axis=0)
        value=min(right.tree.find_nearest(Vector(p))[3] for p in cloud)
        gap=min(gap,value)
    return {'sampled_surface_gap_mm':rnd(gap),'intersecting_triangle_pairs':len(a.tree.overlap(b.tree))}


def station(bodies,release,trial,lands):
    pre='1 Detector packages and conductors / '
    coupon=bodies['1 PP specimen / 1 PP specimen']
    legs={k:bodies[pre+'FDS100 '+k+' formed leg'] for k in 'AGK'}
    groups={}
    for name,s in {**legs,'upper package':bodies[pre+'FDS100 keyed metal package']}.items():
        groups[name]=clearance(coupon,s)
    for x,y in ('AG','AK','GK'):
        groups[x+'/'+y]=clearance(legs[x],legs[y])
    for color in ('red anode','black cathode'):
        jacket=bodies[pre+'FDS1010 '+color+' jacket']
        for name in ('1 Sensor frame','1 Lower wire cap'):
            groups[color+' to '+name]=clearance(jacket,bodies[name])
    faces=bodies[pre+'FDS1010 active face'],bodies[pre+'FDS100 glass window']
    datum=faces[1].lo[2]-faces[0].hi[2]
    # Both routes must still end on their own mapped KiCad pad, after emerging from the opposite package face.
    route_results={}
    for label,routes in [('18.30',[r for r in release['routes'] if r['station']==1 and r['detector']=='FDS100']),
                         ('17.30',trial['fusion']['upper_routes'])]:
        rows=[]
        for r in routes:
            p=np.array(r['path'])
            pad=next(x for x in lands['Daughterboard']['footprints']['D11']['lands'] if x['pin']==r['pin'])
            miss=np.linalg.norm(p[-1,[0,2]]-pad['center'])
            axes=np.diff(p,axis=0)
            length=np.linalg.norm(axes,axis=1).sum()
            assert miss<.001 and length<38.1 and abs(np.linalg.norm(axes[0])-1.25)<.001
            rows.append(dict(pin=r['pin'],length_mm=rnd(length),root_straight_mm=rnd(np.linalg.norm(axes[0])),
                             tail_xyz_mm=rnd(p[-1]),pad_axis_miss_mm=rnd(miss)))
        assert len(rows)==3
        route_results[label]=rows
    assert abs(datum-18.30)<.001 and not any(r['intersecting_triangle_pairs'] for r in groups.values())
    low=trial['fusion']['print_bounds_mm']
    trial_frame=printed('1 Overlap frame 17.30',low['1 Sensor frame'][0])
    fork=printed('1 Flange fork 17.30',low['1 Flange fork'][0])
    near={}
    for r in trial['fusion']['upper_routes']:
        p=np.asarray(r['path'])
        centers=[]
        for a,b in zip(p,p[1:]):
            count=max(1,int(np.ceil(np.linalg.norm(a-b)/.04)))
            centers.extend(np.linspace(a,b,count+1))
        # Spherical radius covers the circular cross section in every direction.
        # Nearest-distance is 1-Lipschitz. Subtract half the .04 mm interval
        # for a lower bound on clearance between sampled centers and the mesh.
        near[r['pin']]={}
        for name,s in [('coupon',coupon),('short frame',trial_frame),('short fork',fork),
                       ('upper cap',bodies['1 Upper lead cap'])]:
            distance=min(s.tree.find_nearest(Vector(q))[3] for q in centers)
            near[r['pin']][name]=rnd(distance-.20-.02)
    assert min(v for row in near.values() for v in row.values())>0
    supports={}
    for name,frame in [('released',bodies['1 Sensor frame']),('17.30 trial',trial_frame)]:
        samples=[]
        for out in (8,6,4,2,0):
            hits=[0,0]
            for x,y in product(np.arange(-7.625,7.75,.25),np.arange(-7.625,7.75,.25)):
                if abs(x)<6.75 or abs(x)+abs(y)>12.5:
                    continue
                d=frame.hit((65+x,-10.55-out+y,13.05),(0,0,-1),.06)
                if d is not None and .018<=d<=.022:
                    hits[int(x>0)]+=1
            assert min(hits)>0,(name,out,hits)
            samples.append(dict(outboard_offset_mm=out,left_and_right_ledge_witnesses=hits))
        supports[name]=samples
    return dict(coupon_bounds_mm=rnd([coupon.lo,coupon.hi]),package_datum_mm=rnd(datum),
                nominal_surface_checks=groups,original_stock_routes=route_results,
                short_trial_route_lower_bounds_to_mesh_mm=near,tallest_coupon_ledge_witnesses=supports)


def card(parts,mechanical):
    reader=next(v for n,v in parts.items() if n.startswith('Motherboard / J4 |'))
    start=min(v.lo[0] for n,v in mechanical.items() if n in ('Shared lower holder','Removable upper restraint',
              'Tower 1 and 3','Tower 2 and 4') or n.startswith(('1 ','2 ','3 ','4 ')))
    # Either edge hinge up to 90 degrees, allowing 2 mm lid thickness. Include
    # space towards negative Y for a 15 mm card. A bounding box only.
    lo=reader.lo+np.array([-2,-17,0])
    hi=reader.hi+np.array([2,2,17])
    nearby=[n for n,v in parts.items() if 'Routed FR4' not in n and not n.startswith('Motherboard / J4 |')
            and (v.hi>=lo).all() and (v.lo<=hi).all()]
    return dict(reader_bounds_mm=rnd([reader.lo,reader.hi]),swept_service_box_mm=rnd([lo,hi]),
                closed_reader_to_first_print_x_mm=rnd(start-reader.hi[0]),
                expanded_box_to_first_print_x_mm=rnd(start-hi[0]),nearby_board_geometry=sorted(nearby))


def service(bodies,boards,record,boxes):
    profile=np.array(record['profile_mm'],dtype=float)
    allowance=record['radial_reserve_mm']
    early={n:v for n,v in bodies.items() if n=='Shared lower holder' or
           (n.startswith('M1.4 PCB screws') and not any((' / '+s+' ') in n for s in ('M3','M4'))) or
           ('captive nut' in n and ('tower fasteners' in n or 'Frame captive' in n)) or n.startswith('Eighteen')}
    loaded={n:v for n,v in bodies.items() if n!='Solder access shutter'}
    exposed={n:v for n,v in loaded.items() if n not in ('Removable upper restraint','Tower 1 and 3','Tower 2 and 4')
             and not n.startswith('M2.5 tower fasteners') and not any(f' / M{i} ' in n for i in (3,4))}
    detector={n:v for n,v in exposed.items() if not n.endswith(('Upper lead cap','Upper lead exit tape'))}

    def check(tip,axis,obstacles,exclude,reserve=allowance):
        # A straight withdrawal by up to 8 mm is the union of the monotone taper
        # and an 8 mm shaft extension. 64 circumscribed flats enclose each circle.
        axis=np.array(axis)/np.linalg.norm(axis)
        t=np.array(tip)
        u=np.cross(axis,[1,0,0])
        u/=np.linalg.norm(u)
        v=np.cross(axis,u)
        angle=(np.arange(64)+.5)*2*pi/64
        unit=np.outer(np.cos(angle),u)+np.outer(np.sin(angle),v)
        ext=np.vstack([profile,[58,profile[-1,1]]])
        points=np.concatenate([t+l*axis+(radius+reserve)*unit/cos(pi/64) for l,radius in ext])
        faces=[]
        for j in range(len(ext)-1):
            for i in range(64):
                a=j*64+i
                b=j*64+(i+1)%64
                faces.extend(((a,b,b+64),(a,b+64,a+64)))
        for i in range(1,63):
            last=64*(len(ext)-1)
            faces.extend(((0,i+1,i),(last,last+i,last+i+1)))
        gauge=Solid(points,faces)
        hits=[]
        for n,s in {**obstacles,**boards}.items():
            if n in exclude or (s.lo>gauge.hi).any() or (s.hi<gauge.lo).any():
                continue
            if gauge.tree.overlap(s.tree):
                hits.append(n)
                continue
            # Enclosed small packages need not cross the surface of the gauge.
            offsets=s.v-t
            along=offsets@axis
            keep=(along>=0)&(along<=58)
            if keep.any():
                distances=np.linalg.norm(offsets[keep]-np.outer(along[keep],axis),axis=1)
                if (distances < np.interp(along[keep],ext[:,0],ext[:,1])+reserve).any():
                    hits.append(n)
        target_touched=any(gauge.tree.overlap(bodies[n].tree) for n in exclude)
        # A bare tip must reach the target as well. Test its first 0.30 mm
        # without the clearance allowance, using inscribed circular sections.
        nose_pts=np.vstack((t+.30*unit,t+.30*axis+.33*unit))
        nose_faces=faces[:128]+[(0,i+1,i) for i in range(1,63)]+[(64,64+i,65+i) for i in range(1,63)]
        nose=Solid(nose_pts,nose_faces)
        targets=[bodies[n] for n in exclude if 'fillet' in n]
        meets=any(nose.tree.overlap(s.tree) or s.contains(t+.12*axis) for s in targets)
        return {'body_intersections':sorted(hits),'gauge_reaches_target':target_touched,'bare_working_end_reaches_target':meets}

    def seam(pin,elevation,yaw,group,tip_yz):
        e,y=map(radians,(elevation,yaw))
        axis=np.array((cos(e)*sin(y),-cos(e)*cos(y),sin(e)))
        tip=np.array([62.25+(pin-1)*1.5,*tip_yz])
        own=f'Eighteen solder fillet allowances / Joint {pin:02d}'
        result=check(tip,axis,group,{own})
        # Independent conservative courtyard check. 0.03 mm covers the half
        # sample interval and radius slope over it, at 0.05 mm axial spacing.
        d=np.arange(0,50.0001,.05)
        path=tip+d[:,None]*axis
        radius=np.interp(d,profile[:,0],profile[:,1])+allowance+.03
        best=(float('inf'),'')
        for ref,x0,x1,y0,y1,h in boxes:
            dx=np.maximum(0,np.maximum(x0-path[:,0],path[:,0]-x1))
            dy=np.maximum(0,np.maximum(y0-path[:,1],path[:,1]-y1))
            dz=np.maximum(0,path[:,2]-h)
            best=min(best,((np.sqrt(dx*dx+dy*dy+dz*dz)-radius).min(),ref))
        result.update(pin=pin,tip_mm=rnd(tip),elevation_yaw_deg=[elevation,yaw],
                      package_envelope_reserve_mm=rnd(best[0]),limiting_courtyard=best[1])
        return result
    open_row=[seam(pin,26,0,early,(-1.15,.65)) for pin in range(1,19)]
    loaded_rows={}
    for pin,el,yaw in ((1,16.5,0),(3,15,-12),(16,15,12)):
        for name,group in (('shutter out',loaded),('shells and restraint removed',exposed)):
            loaded_rows[f'{pin} {name}']=seam(pin,el,yaw,group,(-1.15,.65))
        # Try the released toe-side target and direction from the open Rev 3 record
        # again with the wired frames installed, then with the caps and towers on.
        row=next(r for r in record['checks'] if r['joint']==f'J2 {pin}')
        for name,group in (('shutter out',loaded),('shells and restraint removed',exposed)):
            loaded_rows[f'{pin} toe {name}']=seam(pin,*row['elevation_and_yaw_deg'],group,row['tip'][1:])
        candidates=[(26,0),(22,0),(20,0),(18,0),(24,-8),(24,8),(20,-8),(20,8),
                    (18,-16),(18,16),(22,-18),(22,18),(28,0)]
        for e,y in candidates:
            alternate=seam(pin,e,y,loaded,(-1.15,.65))
            if not alternate['body_intersections'] and alternate['bare_working_end_reaches_target'] and alternate['package_envelope_reserve_mm']>=.10:
                loaded_rows[f'{pin} candidate shutter out']=alternate
                break
        affected=3 if pin==16 else 1
        # Only the negative Y tower covers the servicing side. Retain the
        # opposite tower, adjacent wired frames and the undisturbed base nuts.
        side_open={n:v for n,v in loaded.items() if n not in ('Removable upper restraint','Tower 1 and 3')
                   and not any(f' / M{i} ' in n for i in (3,4))
                   and not (n.startswith('M2.5 tower fasteners') and v.hi[1]<0 and 'nut' not in n)}
        frame_out={n:v for n,v in side_open.items() if not n.startswith(str(affected)+' ') or n.endswith('Frame captive nut')}
        for label,configuration in [('negative shell removed',side_open),(f'frame {affected} removed',frame_out)]:
            loaded_rows[f'{pin} {label}']=seam(pin,26,0,configuration,(-1.15,.65))
        loaded_rows[f'{pin} shutter installed']=seam(pin,el,yaw,bodies,(-1.15,.65))
    stations=[]
    for st,term in ((1,'G'),(4,'A')):
        row=next(r for r in record['checks'] if r.get('station')==st and r['joint']=='FDS100 '+term)
        ax,ay=map(radians,row['slope_degrees_from_vertical'])
        axis=(tan(ax),(-1 if st==4 else 1)*tan(ay),1.)
        names={f'{st} Detector packages and conductors / FDS100 {term} {s}' for s in ('formed leg','solder fillet')}
        result=check(row['tip'],axis,detector,names)
        def measured_allowance(tip,axis,stage):
            if check(tip,axis,stage,names,0)['body_intersections']:
                return None
            lo,hi=0.,.75
            if not check(tip,axis,stage,names,hi)['body_intersections']:
                return [hi,None]
            for _ in range(10):
                mid=(lo+hi)/2
                if check(tip,axis,stage,names,mid)['body_intersections']:
                    hi=mid
                else:
                    lo=mid
            return [rnd(lo),rnd(hi)]
        result['radial_allowance_at_first_contact_mm']=measured_allowance(row['tip'],axis,detector)
        result.update(station=st,terminal=term,tip_mm=row['tip'],slopes_deg=row['slope_degrees_from_vertical'],
                      archived_sampled_spherical_reserve_mm=row['reserve_mm'])
        # Rank alternative entries on or just outside the actual solder fillet.
        # The spherical coarse screen ranks candidates. The delivered direction
        # is checked against all triangles, including the pad-side PCB core.
        side=1 if st==1 else -1
        fillet=bodies[next(n for n in names if n.endswith('fillet'))]
        cx,_,cz=(fillet.hi+fillet.lo)/2
        objects=[v for n,v in {**boards,**detector}.items() if n not in names and v.hi[2]>=cz-1
                 and v.lo[2]<=cz+61 and v.lo[0]<=cx+53 and v.hi[0]>=cx-53]
        offsets=np.cumsum([0,*[len(s.v) for s in objects[:-1]]])
        env=Solid(np.vstack([s.v for s in objects]),np.vstack([s.f+i for s,i in zip(objects,offsets)]))
        samples=np.r_[np.arange(0,10.1,.5),np.arange(11,27),np.arange(29,59,2)]
        radii=np.interp(samples,profile[:,0],profile[:,1])
        options=[]
        for dx,dz in product((-.27,0,.27),(-.18,0,.18)):
            point=fillet.tree.ray_cast(Vector((cx+dx,side*2,cz+dz)),Vector((0,-side,0)),2)[0]
            if point is None:
                continue
            for stand in (.06,.18,.24):
                tip=np.array(point)+[0,side*stand,0]
                for ax,ay in product(range(-48,57,6),(2,8,14,20,26,32)):
                    direction=np.array([tan(radians(ax)),side*tan(radians(ay)),1])
                    direction/=np.linalg.norm(direction)
                    score=min(env.tree.find_nearest(Vector(tip+l*direction))[3]-r
                              for l,r in zip(samples,radii))
                    options.append((score,tip.tolist(),[ax,ay],direction.tolist()))
        for score,tip,angles,axis in sorted(options,reverse=True):
            candidate=check(tip,axis,detector,names)
            if not candidate['body_intersections'] and candidate['bare_working_end_reaches_target']:
                candidate.update(tip_mm=rnd(tip),slopes_deg=angles,coarse_spherical_reserve_mm=rnd(score-allowance),
                                 radial_allowance_at_first_contact_mm=measured_allowance(tip,axis,detector))
                result['alternative']=candidate
                break
        opposite=2 if st==1 else 3
        first={n:v for n,v in detector.items() if not n.startswith(str(opposite)+' ') or n.endswith('Frame captive nut')}
        tip=[cx,side*1.16,cz]
        for axis in ([0,side,0],[0,side,.25],[.1,side,.5],[-.1,side,.5],[0,side,1]):
            candidate=check(tip,axis,first,names)
            if not candidate['body_intersections'] and candidate['bare_working_end_reaches_target']:
                candidate.update(tip_mm=rnd(tip),outward_direction=axis,
                                 radial_allowance_at_first_contact_mm=measured_allowance(tip,axis,first))
                result['before_opposite_frame']=candidate
                break
        stations.append(result)
    followers=[]
    other_joints=[]
    for row in record['checks']:
        station=row.get('station')
        if station is None:
            continue
        pre=f'{station} Detector packages and conductors / '
        if row['joint'].startswith('FDS1010'):
            color='red anode' if row['joint'].endswith('1') else 'black cathode'
            names={pre+'FDS1010 '+color+s for s in (' stripped tail',' solder fillet')}
            fillet=bodies[pre+'FDS1010 '+color+' solder fillet']
            tip=[row['tip'][0],row['tip'][1],fillet.lo[2]+.025]
            checked=check(tip,(0,0,-1),detector,names)
            other_joints.append(dict(station=station,joint=row['joint'],tip_mm=rnd(tip),direction=[0,0,-1],**checked))
            continue
        term=row['joint'][-1]
        if station in (1,4):
            if (station,term) in ((1,'G'),(4,'A')):
                continue
            opposite=2 if station==1 else 3
            first={n:v for n,v in detector.items() if not n.startswith(str(opposite)+' ') or n.endswith('Frame captive nut')}
            fillet=bodies[pre+'FDS100 '+term+' solder fillet']
            tip=(fillet.lo+fillet.hi)/2
            sign=1 if station==1 else -1
            tip[1]=sign*1.16
            names={pre+'FDS100 '+term+' '+s for s in ('formed leg','solder fillet')}
            checked=check(tip,(0,sign,0),first,names)
            other_joints.append(dict(station=station,joint=row['joint'],tip_mm=rnd(tip),direction=[0,sign,0],**checked))
            continue
        ax,ay=map(radians,row['slope_degrees_from_vertical'])
        axis=(tan(ax),(-1 if station==2 else 1)*tan(ay),1)
        names={f'{station} Detector packages and conductors / FDS100 {term} {s}' for s in ('formed leg','solder fillet')}
        checked=check(row['tip'],axis,detector,names)
        checked.update(station=station,terminal=term,tip_mm=row['tip'],slopes_deg=row['slope_degrees_from_vertical'])
        followers.append(checked)
    assert len(open_row)==18 and all(r['gauge_reaches_target'] for r in open_row),open_row
    return dict(circumscribed_faces=64,radial_allowance_mm=allowance,straight_withdrawal_mm=8,
                open_seam=open_row,service=loaded_rows,detector_service=stations,later_frame_upper_joints=followers,
                remaining_first_pass_joints=other_joints)


def printed(name,low):
    with zipfile.ZipFile(TRIAL/'Print'/(name+'.3mf')) as z:
        model=ET.fromstring(z.read('3D/3dmodel.model'))
    vertices=[[float(e.get(k))+low[i] for i,k in enumerate('xyz')] for e in model.findall('.//{*}vertex')]
    faces=[[int(e.get(k)) for k in ('v1','v2','v3')] for e in model.findall('.//{*}triangle')]
    return Solid(vertices,faces)


def exits(bodies,release,trial):
    geometry={n:b.mesh() for n,b in bodies.items() if 'FDS1010' in n}
    for st in range(1,5):
        for part,file in [('Sensor frame',f'{st} Overlap frame 18.30'),('Lower wire cap',f'{st} Overlap cap')]:
            key=f'{st} {part}'
            low=trial['fusion']['print_bounds_mm'][key][0]
            geometry[key]=printed(file,low).mesh()
    rows=trace_ports(geometry,release)
    sums={}
    for r in rows:
        key=' / '.join([r['version'],r['cap'],r['witness']])
        acc=sums.setdefault(key,{'tested':0,'clear':0,'station_clear':[]})
        acc['tested']+=r['tested']
        acc['clear']+=r['clear']
        acc['station_clear'].append(r['clear'])
    return sums


def run():
    release=json.loads((REV/'Evidence/Results.json').read_text())
    trial=json.loads((TRIAL/'Evidence.json').read_text())
    record=release['opened']['instrument']
    bodies,deviation=native_solids(record)
    boards,counts,lands=board_solids()
    info=dict(Fusion_tessellation_bodies=len(bodies),max_reopened_bounds_difference_mm=rnd(deviation),
              board_models=counts)
    sources=('Mechanical/MicroLab/MicroLab Host.f3d','Mechanical/MicroLab/ISS300_Exp_Template.step',
             'Mechanical/MicroLab/Enclosure/Assembly 1 - EnclosureMetalPrinted.stl','Blender/MicroLab.blend',
             'Visual Rendering/V6 Gallery.blend','Visual Rendering/Inputs/Rev 3 geometry.json.gz')
    info['geometry_file_sha256']={n:sha256((ROOT/n).read_bytes()).hexdigest() for n in sources}
    assert b"PRODUCT('877583416_key_pin_removed'" in (ROOT/sources[1]).read_bytes()
    core=next(v for n,v in boards.items() if n.startswith('Motherboard / Routed FR4'))
    info['host']=provider(bodies['Hand fitted keyed J1'],core)
    info['mounts']=slot(bodies,boards)
    info['centered_PCB_fasteners']=bracket(bodies,boards)
    rows={r['offset_mm']:r for r in info['mounts'] if r['site']=='M4'}
    screw=bodies['M1.4 PCB screws and captive nuts / M4 M1.4 x 5 screw']
    nut=bodies['M1.4 PCB screws and captive nuts / M4 M1.4 nut']
    # Moving just the hole by delta is equivalent to probing -delta in the
    # native slot. The screw, its nut, M3, the lower mounts and the throat stay put.
    info['M4_local_hole_displacement']={
        'M3_centered_and_M4_screw_fixed':True,'nut_stack_height_mm':rnd(nut.hi[1]-nut.lo[1]),
        'screw_tip_beyond_nut_mm':rnd(screw.hi[1]-nut.hi[1]),
        'positions':[{'slot_center_shift_mm':d,'limiting_radial_gap_mm':min(rows[-d]['board_min_radial_gap_mm'],
                     rows[0]['fixed_restraint_min_radial_gap_mm'])} for d in (-.30,0,.30)]}
    info['J4']=card(boards,bodies)
    info['station_1']=station(bodies,release,trial,lands)
    boxdata=json.loads((AREA/'Board checks.json').read_text())['motherboard_package_boxes_mm']
    info['solder']=service(bodies,boards,release['soldering'],boxdata)
    info['guide']=guides(bodies,boards)
    info['lower_exits']=exits(bodies,record,trial)
    assert info['guide']['trajectories']>100000 and not info['guide']['intersections']
    assert min(r['limiting_radial_gap_mm'] for r in info['M4_local_hole_displacement']['positions'])>.08
    solder=info['solder']
    assert len(solder['remaining_first_pass_joints'])==12 and len(solder['later_frame_upper_joints'])==6
    accepted=[*solder['open_seam'],*solder['later_frame_upper_joints'],*solder['remaining_first_pass_joints'],
              *(r['before_opposite_frame'] for r in solder['detector_service'])]
    accepted.extend(solder['service'][f'{pin} frame {1 if pin<=3 else 3} removed'] for pin in (1,3,16))
    assert all(not r['body_intersections'] and r['bare_working_end_reaches_target'] for r in accepted)
    (AREA/'Assembly checks.json').write_text(json.dumps(info,indent=1)+'\n')


if __name__=='__main__':
    run()
