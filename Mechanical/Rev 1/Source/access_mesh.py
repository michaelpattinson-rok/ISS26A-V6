"""Check clearance along service directions using Fusion mesh and PCB envelopes."""
from itertools import product
import json
import math
from pathlib import Path
import runpy

from mathutils import Vector
from mathutils.bvhtree import BVHTree

REV=Path(__file__).resolve().parent.parent
WORK=REV/'.work'
LEGACY=runpy.run_path(str(REV.parent/'Fit'/'Source'/'dimensions.py'))

class Surface:
    def __init__(self,mesh):
        self.mesh=mesh
        self.bounds={name:extrema(data) for name,data in mesh.items()}
        self.local={}
        vertices,triangles=[],[]
        self.names=[]
        for name,(xyz,indices) in mesh.items():
            start=len(vertices)
            vertices.extend(zip(*(iter(xyz),)*3))
            triangles.extend((i+start,j+start,k+start) for i,j,k in zip(*(iter(indices),)*3))
            self.names.extend([name]*(len(indices)//3))
        self.tree=BVHTree.FromPolygons(vertices,triangles,all_triangles=True)

    def nearest(self,p):
        near,normal,i,distance=self.tree.find_nearest(Vector(p),12)
        if i is None:
            return None
        delta=Vector(p)-near
        name=self.names[i]
        negative=delta.dot(normal)<-1e-5
        bound=self.bounds[name]
        if negative and all(bound[2*k]<value<bound[2*k+1] for k,value in enumerate(p)):
            local=self.local.get(name)
            if local is None:
                local=Surface({name:self.mesh[name]})
                self.local[name]=local
            inside=local.inside(p)
        else:
            inside=False
        return (-distance if inside else distance,name,list(p),list(near))

    def inside(self,p):
        direction=Vector((.731,.357,.582)).normalized()
        origin=Vector(p)
        crossings=0
        for _ in range(70):
            hit,_,index,_=self.tree.ray_cast(origin,direction,150)
            if index is None:
                return bool(crossings%2)
            crossings+=1
            origin=hit+direction*.001
        return False

    def stroke(self,a,direction,travel):
        hit,normal,face,d=self.tree.ray_cast(Vector(a),Vector(direction),travel)
        if face is not None:
            return (self.names[face],d,tuple(hit))
        return None

def xyzmesh(bounds):
    x0,x1,y0,y1,z0,z1=bounds
    xyz=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    ts=((0,3,2),(0,2,1),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),
        (2,3,7),(2,7,6),(3,0,4),(3,4,7))
    return [[v for p in xyz for v in p],[i for tri in ts for i in tri]]

def samples(mesh):
    xyz,faces=mesh
    points=list(zip(*(iter(xyz),)*3))
    sample=set(points)
    edges={(min(a,b),max(a,b)) for i,j,k in zip(*(iter(faces),)*3)
                              for a,b in ((i,j),(j,k),(i,k))}
    for a,b in edges:
        v,w=points[a],points[b]
        n=max(2,math.ceil(math.dist(v,w)))
        sample.update(tuple(x+(y-x)*t/n for x,y in zip(v,w)) for t in range(1,n))
    return sample

def housing(moving,fixed,direction,travel):
    hits=[]
    candidates=[]
    for p in samples(moving):
        for offset in (0,.1,.25,.5,.75,1,2,4,8,12):
            a=tuple(x+offset*y for x,y in zip(p,direction))
            closest=fixed.nearest(a)
            if closest:
                candidates.append(closest)
        a=tuple(x+0.02*y for x,y in zip(p,direction))
        impact=fixed.stroke(a,direction,travel)
        if impact and impact[1]>.005:
            hits.append((p,impact))
    return {'sample_points':len(candidates)//10,'nearest_clearance_mm':min(candidates,default=None),
            'ray_hits':len(hits),'hit_witnesses':hits[:12]}

def tool_samples(x,angles,sides=16,spacing=.5):
    theta,psi=map(math.radians,angles)
    dv=Vector((math.cos(theta)*math.sin(psi),-math.cos(theta)*math.cos(psi),math.sin(theta)))
    normal=dv.cross(Vector((0,0,1))).normalized()
    vertical=dv.cross(normal).normalized()
    y,z=LEGACY['TOOL_TIP']
    for i,((a,ra),(b,rb)) in enumerate(zip(LEGACY['TOOL_PROFILE'],LEGACY['TOOL_PROFILE'][1:])):
        steps=math.ceil((b-a)/spacing)
        for j in range(steps+1):
            t=j/steps
            length=a+(b-a)*t
            radius=ra+(rb-ra)*t+LEGACY['TOOL_MARGIN']
            center=Vector((x,y,z))+length*dv
            for step in range(sides):
                angle=step*2*math.pi/sides
                vector=normal*math.cos(angle)+vertical*math.sin(angle)
                yield tuple(center+radius*vector)
    return

def height(ref,foot):
    name=foot['land']
    if name.startswith(('C_0402','R_0402')): return .75
    if name.startswith(('C_0603','R_0603','R_0805')): return 1.10
    if name.startswith('C_0805'): return 1.55
    if name.startswith(('SOT-23','WSON-8')): return 1.80
    if name.startswith(('C_1206','C_1210')): return 3.0
    if ref in ('J1','J4','U41','F1','L1'):return {'J1':4.0,'J4':2.15,'U41':3.,'F1':3.05,'L1':3.2}[ref]
    return 2.05

def board_envelopes(board, upright=False):
    envelopes={}
    for ref,foot in board.items():
        if foot['value'] in ('M2','M2 tower','FDS100','FDS1010','Upright joint','Upright solder joint'):
            continue
        x0,x1,y0,y1=foot['courtyard']
        h=height(ref,foot)
        if upright:
            side=-1 if foot['side']=='front' else 1
            a,b=sorted((side*.8,side*(.8+h)))
            envelopes['Upright '+ref]=(x0,x1,a,b,y0,y1)
        else:
            envelopes['Motherboard '+ref]=(x0,x1,y0,y1,0,h)
    return envelopes

def opening_clearance(box,other):
    return math.sqrt(sum(max(box[2*i]-other[2*i+1],other[2*i]-box[2*i+1],0)**2 for i in range(3)))

def extrema(mesh):
    xyz=mesh[0]
    return tuple(v for k in range(3) for v in (min(xyz[k::3]),max(xyz[k::3])))

def cable_mesh(points, radius):
    """Tube around centerline witnesses from the reopened Fusion assembly."""
    points=[Vector(p) for p in points]
    rings = []
    n=12
    for i,p in enumerate(points):
        axis=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        reference=Vector((0,1,0))
        u=axis.cross(reference).normalized()
        v=axis.cross(u).normalized()
        rings.extend(tuple(p+radius*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n)))
                     for j in range(n))
    verts=[v for p in rings for v in p]
    faces=[]
    for i in range(len(points)-1):
        for j in range(n):
            a=i*n+j
            b=i*n+(j+1)%n
            faces.extend((a,b,a+n,b,b+n,a+n))
    tip=(len(points)-1)*n
    for i in range(1,n-1):
        faces.extend((0,i+1,i,tip,tip+i,tip+i+1))
    return verts,faces

def search_tool(surface,x,angles,unobstructed_top=False):
    elevations=(8,9,10,11,12,13,14,15,16,16.5,17,18,19,20)
    if unobstructed_top:
        elevations+=(21,22,23,24,25,26)
    grid=list(product(elevations,range(-40,41,4)))
    options=[angles]+sorted(grid,key=lambda a:(a[0]-angles[0])**2+((a[1]-angles[1])*.3)**2)
    best=None
    best_angles=angles
    def minimum(route, sides, spacing):
        samples=(surface.nearest(p) for p in tool_samples(x,route,sides,spacing))
        return min(c for c in samples if c)
    for route in options:
        fast=(surface.nearest(p) for p in tool_samples(x,route,sides=8,spacing=1))
        if any(c and c[0]<-.02 for c in fast):
            continue
        clearance=minimum(route,48,.19)
        if not best or clearance[0]>best[0]:
            best,best_angles=clearance,route
        if clearance[0]>.045:
            break
    if best is None:
        best=minimum(angles,48,.19)
    if best[0]<.045:
        elev,yaw=best_angles
        nearby=product((elev-1,elev-.5,elev,elev+.5,elev+1),
                       (yaw-3,yaw-2,yaw-1,yaw,yaw+1,yaw+2,yaw+3))
        for route in nearby:
            measured=minimum(route,48,.19)
            if measured[0]>best[0]:
                best,best_angles=measured,route
    return best,best_angles

def run():
    printed={name:data for name,data in json.loads((WORK/'optical_mesh.json').read_text()).items()
             if not name.startswith('Roof specimen')}
    placements=json.loads((WORK/'board_data.json').read_text())
    mother=board_envelopes(placements['Motherboard'])
    upright=board_envelopes(placements['Daughterboard'],True)
    structure={n:k for n,k in printed.items() if 'Paired tower' in n or
               n=='Inverted lower bracket'}
    body_groups={**structure, **{name:xyzmesh(dat) for name,dat in {**mother,**upright}.items()
                              if dat[0]<109 and dat[1]>38 and dat[4]<13}}
    top=Surface(body_groups)
    early=Surface({n:mesh for n,mesh in body_groups.items() if not n.startswith('Paired tower')})
    result={'method':'Directional mesh rays and signed sampled distances. PCB courtyards use height allowances.',
            'removal':{},'iron':{},'sd':{},'upright':{}}
    for name,data in printed.items():
        if 'carrier' not in name.lower() and 'aperture lid' not in name.lower():
            continue
        st=int(name[0])
        sign=-1 if st%2 else 1
        dr=(0,sign,0) if 'carrier' in name.lower() else (0,0,1)
        fixed={n:m for n,m in structure.items() if 'Paired tower' in n}
        result['removal'][name]=housing(data,Surface(fixed),dr,30)
    full={**body_groups,**{n:m for n,m in printed.items() if 'Lower comb' in n or 'Lower tape' in n}}
    archive=json.loads((WORK/'fusion.json').read_text())
    for lead in archive['leads']:
        if lead['device']!='FDS1010':
            continue
        name=f"Station {lead['station']} "+lead['terminal']
        full[name]=cable_mesh(lead['route'][:-2],.355)
    assembled=Surface(full)
    file=WORK/'loaded_refinement.json'
    refined=json.loads(file.read_text()) if file.exists() else {}
    result['iron_angles_degrees']={}
    result['staged_iron']={}
    result['staged_iron_angles_degrees']={}
    result['loaded_iron']={}
    result['loaded_iron_angles_degrees']={}
    for pin,(x,angles) in enumerate(zip(LEGACY['SEAM_X'],LEGACY['TOOL_ANGLES']),1):
        staged,staged_route=search_tool(early,x,angles,True)
        result['staged_iron'][pin]=staged
        result['staged_iron_angles_degrees'][pin]=staged_route
        best,route=search_tool(top,x,angles)
        if str(pin) in refined:
            loaded_route=refined[str(pin)]['new_angles']
            sampled=(assembled.nearest(p) for p in tool_samples(x,loaded_route,48,.19))
            loaded=min(v for v in sampled if v)
        else:
            loaded,loaded_route=search_tool(assembled,x,route)
        result['iron'][pin]=best
        result['iron_angles_degrees'][pin]=route
        result['loaded_iron'][pin]=loaded
        result['loaded_iron_angles_degrees'][pin]=loaded_route
        print(pin,route,round(best[0],4),loaded_route,round(loaded[0],4),loaded[1],flush=True)
    opts={n:m for n,m in printed.items() if n.startswith('Paired') or n in ('Removable upper restraint','Inverted lower bracket')}
    print_surfaces=Surface(opts)
    for play in (-.2,0,.2):
        candidates=[]
        for name,bounds in upright.items():
            a,b,c,d,e,f=bounds
            corners=xyzmesh((a+play,b+play,c,d,e,f))
            for p in samples(corners):
                nearest=print_surfaces.nearest(p)
                if nearest:
                    candidates.append((nearest[0],name,*nearest[1:]))
        result['upright'][str(play)]=min(candidates)
    sdbox=(28,45,-20.6,-5.8,.001,17.5)
    result['sd']['reserve']=min((opening_clearance(sdbox,extrema(m)),n)
                                for n,m in printed.items())
    (WORK/'access_mesh.json').write_text(json.dumps(result,indent=2))
    for k,v in result['removal'].items():
        print(k,'contact rays',v['ray_hits'],'clearance',v['nearest_clearance_mm'])
    print('Iron positive reserved before towers',sum(v[0]>=0 for v in result['staged_iron'].values()),'of 18')
    print('Iron positive reserved',sum(v[0]>=0 for v in result['iron'].values()),'of 18')
    print('Loaded iron positive reserved',sum(v[0]>=0 for v in result['loaded_iron'].values()),'of 18')
    print('SD bound',result['sd'],'upright lower bounds',result['upright'])

if __name__=='__main__':
    run()
