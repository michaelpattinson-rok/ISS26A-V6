"""Wetted joints in the board assembly frame (mm). Land contours come from KiCad."""
from dataclasses import dataclass
from math import cos, pi, sin
from zlib import crc32

import bpy
import numpy as np
from mathutils import Matrix, Vector


@dataclass(frozen=True)
class Face:
    board: str
    side: str
    copper: float

    @property
    def sign(self):
        return 1 if (self.board == 'Motherboard') == (self.side == 'front') else -1

    def project(self, xyz):
        uvw = np.asarray(xyz, dtype=float).copy()
        if self.board == 'Daughterboard':
            uvw = uvw[..., [0, 2, 1]]
        uvw[..., 2] *= self.sign
        return uvw

    def world(self, uvw):
        xyz = np.asarray(uvw, dtype=float).copy()
        xyz[..., 2] *= self.sign
        return xyz if self.board == 'Motherboard' else xyz[..., [0, 2, 1]]


def world_vertices(ob, mesh):
    local = np.empty(len(mesh.vertices)*3, dtype=np.float32)
    mesh.vertices.foreach_get('co', local)
    mat = np.asarray(ob.matrix_world)
    return local.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]


def board_faces(name, collection):
    pad_mesh, = [ob for ob in collection.all_objects if ob.name.startswith('Plated pads,')]
    points = world_vertices(pad_mesh, pad_mesh.data)
    result = {}
    for side in ('front', 'back'):
        normal = Face(name, side, 0)
        result[side] = Face(name, side, float(normal.project(points)[:, 2].max()))
    return result


def closed_mesh(name, rings, *, annular=False):
    """Loft closed section rings. Seal the ends or connect the inner wall."""
    rings = np.asarray(rings)
    layers, n, _ = rings.shape
    faces = []
    for k in range(layers if annular else layers-1):
        start, end = k*n, (k+1)%layers*n
        faces.extend((start+i, start+(i+1)%n, end+(i+1)%n, end+i) for i in range(n))
    if not annular:
        faces.extend([tuple(reversed(range(n))), tuple(range((layers-1)*n, layers*n))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(rings.reshape(-1,3).tolist(), [], faces)
    mesh.update()
    # Some board faces and axial sections use a reflected coordinate frame.
    mesh.calc_loop_triangles()
    tris = np.array([t.vertices[:] for t in mesh.loop_triangles])
    xyz = rings.reshape(-1,3)
    a,b,c = (xyz[tris[:,i]] - xyz[0] for i in range(3))
    if np.einsum('ij,ij->', a, np.cross(b,c)) < 0:
        mesh.flip_normals()
    for poly in mesh.polygons:
        poly.use_smooth = annular or len(poly.vertices)==4
    return mesh


def hull(points):
    """CCW convex boundary, ignoring duplicate points on tessellated planar faces."""
    points = sorted(set(map(tuple, np.round(points, 6))))
    def half(sequence):
        chain = []
        for x,y in sequence:
            while len(chain) >= 2:
                (a,b),(c,d) = chain[-2:]
                if (c-a)*(y-b) - (d-b)*(x-a) > 1e-10:
                    break
                chain.pop()
            chain.append((x,y))
        return chain[:-1]
    return np.array(half(points)+half(reversed(points)), dtype=float)


def clip(subject, boundary):
    """Intersection of CCW convex polygons."""
    for a,b in zip(boundary, np.roll(boundary,-1,axis=0)):
        if len(subject)<3:
            break
        dx,dy = b-a
        dist = dx*(subject[:,1]-a[1])-dy*(subject[:,0]-a[0])
        inside = dist >= -1e-9
        if inside.all():
            continue
        output = []
        for i,p in enumerate(subject):
            if inside[i]!=inside[i-1]:
                t=dist[i-1]/(dist[i-1]-dist[i])
                output.append(subject[i-1]+t*(p-subject[i-1]))
            if inside[i]:
                output.append(p)
        subject = np.array(output)
    return subject


def area(poly):
    if len(poly)<3:
        return 0.
    return abs(np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1)))*.5


def metal_sections(triangles, height):
    """Separate low metal sections, even when several leads share one Blender mesh."""
    below = triangles[:,:,2] < height
    mask = below.any(axis=1) & ~below.all(axis=1)
    tri = triangles[mask]
    if not len(tri):
        return []
    a,b = tri,np.roll(tri,-1,axis=1)
    hits = (a[:,:,2] < height) != (b[:,:,2] < height)
    a,b = a[hits],b[hits]
    ratio = (height-a[:,2])/(b[:,2]-a[:,2])
    segments = np.round(a[:,:2]+ratio[:,None]*(b-a)[:,:2], 5).reshape(-1,2,2)
    neighbors = {}
    for start,end in segments:
        s,e = tuple(start),tuple(end)
        neighbors.setdefault(s,set()).add(e)
        neighbors.setdefault(e,set()).add(s)
    shapes = []
    while neighbors:
        stack = [next(iter(neighbors))]
        points = []
        while stack:
            point = stack.pop()
            if point in neighbors:
                stack.extend(neighbors.pop(point))
                points.append(point)
        if len(points)>=3:
            poly = hull(points)
            if area(poly)>.00005:
                shapes.append(poly)
    return shapes


def largest_contact(sections, land):
    lo,hi = land.min(axis=0),land.max(axis=0)
    candidates = [clip(section,land) for section in sections
                  if np.all(section.max(axis=0)>lo) and np.all(section.min(axis=0)<hi)]
    return max(candidates, key=area, default=np.empty((0,2)))


ANGLES = np.arange(64)*2*pi/64
DIRECTIONS = np.column_stack((np.cos(ANGLES),np.sin(ANGLES)))


def distances(poly, center):
    """Distance to the convex perimeter along each spoke from an interior point."""
    edges=np.roll(poly,-1,axis=0)-poly
    normals=np.column_stack((edges[:,1],-edges[:,0]))
    margin=np.einsum('ij,ij->i',normals,poly-center)
    den=normals@DIRECTIONS.T
    limits=np.full_like(den,np.inf)
    np.divide(margin[:,None],den,out=limits,where=den>1e-10)
    return np.min(limits,axis=0)


def wet_joint(name, face, land, foot, wet, toe, rise, bond, spread, team):
    """A thin bond under the lead joins a concave toe and side menisci."""
    base_center,top_center = foot.mean(axis=0),wet.mean(axis=0)
    foot_radius = distances(foot,base_center)
    top_radius = distances(wet,top_center)
    limit = distances(land,base_center)
    # A hand fillet has modest repeatable volume variation. Pin pitch and the
    # actual land edge limit the toe at every angle, including rounded corners.
    seed = crc32(name.encode())/2**32*2*pi
    outward = DIRECTIONS@toe
    growth = spread*(.50+.50*np.maximum(0,outward))
    if team:
        growth *= 1+.055*np.cos(2*ANGLES+seed)
    base_radius = np.minimum(limit*.97,foot_radius+growth)
    top_radius *= .965
    rings=[]
    for t in (0,.025,.08,.18,.34,.54,.76,1):
        blend=(1-np.sqrt(t))**1.6
        center=top_center+(base_center-top_center)*blend
        radius=top_radius+(base_radius-top_radius)*blend
        xy=center+DIRECTIONS*radius[:,None]
        rings.append(face.world(np.column_stack((xy,np.full(len(xy),face.copper-.002+t*(bond+rise+.002))))))
    return closed_mesh(name,rings)


def metal_geometry(objects, face, fp):
    triangles=[]
    deps=bpy.context.evaluated_depsgraph_get()
    for ob in objects:
        ev=ob.evaluated_get(deps)
        mesh=ev.data
        metal=[m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value>.50 for m in mesh.materials]
        if not any(metal):
            continue
        mesh.calc_loop_triangles()
        ids=[t.vertices[:] for t in mesh.loop_triangles if metal[t.material_index]]
        if ids:
            triangles.append(face.project(world_vertices(ev,mesh))[ids])
    if not triangles:
        raise ValueError('No solderable terminals for '+fp['package'])
    return np.concatenate(triangles)


def install_package(ref, fp, face, objects, target, material, team):
    """Seat a whole package rigidly and join each exposed land to its own metal."""
    tris=metal_geometry(objects,face,fp)
    floor=tris[:,:,2].min()
    bond=.018
    shift=face.copper+bond-floor
    if abs(shift)>.16:
        raise ValueError(f'Inspect the seating datum at {face.board} {ref}: {shift:.3f} mm')
    move=Matrix.Translation(Vector(face.world([0,0,shift])))
    for ob in objects:
        ob.matrix_world=move@ob.matrix_world
        ob['PCB reference']=ref
    lands=fp['lands']
    name=fp['package']
    passive=name.startswith(('R_','C_','Fuse_','L_','D_SOD'))
    flush=any(token in name for token in ('WSON','DRB','VQFN','OT3225'))
    height=min(.33,.33*(tris[:,:,2].max()-floor)) if passive else (.027 if flush else .085)
    low=metal_sections(tris,floor+.0061)
    high=metal_sections(tris,floor+height)
    very_low=metal_sections(tris,floor+.0033)
    for i,p in enumerate(lands):
        assert p['face']==face.side and not p['hole'],(face.board,ref,p['pin'])
        land=hull(p['boundary'])
        foot=largest_contact(low,land)
        label=f"{face.board} {ref}.{p['pin']}"
        if area(foot)<.004:
            raise ValueError(f'No terminal foot over {label} ({name})')
        direction=np.array(p['center'])-fp['center']
        length=np.linalg.norm(direction)
        buried=length<.12
        toe=direction/max(.001,length)
        rise=.0033 if buried else height
        wet=largest_contact(very_low if buried else high,land)
        if area(wet)<.002:
            raise ValueError(f'No wettable metal at {label}, height {rise:.4f} mm')
        spread=0 if buried else (.08 if flush else (.36 if team else .26))
        mesh=wet_joint(label+' fillet',face,land,foot,wet,toe,rise,bond,spread,team)
        ob=bpy.data.objects.new(label+' solder',mesh)
        mesh.materials.append(material)
        target.objects.link(ob)
        ob['Joint']='SMT'
        ob['Board'],ob['Reference'],ob['Pad'],ob['Land index']=face.board,ref,p['pin'],i
        ob['Face'],ob['Bond mm']=face.side,bond


def annular_joint(name, face, land, lead_radius):
    """One visible exit fillet with an open lead bore and exposed trimmed tip."""
    radius=lead_radius
    foot=min(.68,land['hole']/2+.22)
    height=.33 if face.board=='Motherboard' else .245
    phase=crc32(name.encode())/2**32*2*pi
    undulation=1+.019*np.cos(ANGLES+phase)+.011*np.cos(3*ANGLES-phase)
    rings=[]
    for t in (0,.04,.12,.25,.43,.65,.84,1):
        r=radius+(foot-radius)*(1-np.sqrt(t))**1.45
        xy=land['center']+DIRECTIONS*(r*(1+(undulation-1)*(1-t)))[:,None]
        h=face.copper-.002+t*(height+.002)*(1+.035*np.cos(ANGLES-phase))
        rings.append(face.world(np.column_stack((xy,h))))
    for h in (height-.014,-.002):
        xy=land['center']+DIRECTIONS*radius*.96
        rings.append(face.world(np.column_stack((xy,np.full(len(xy),face.copper+h)))))
    return closed_mesh(name,rings,annular=True)


def corner_joint(number, horizontal, vertical, base, upright, bounds):
    """One rounded fillet between the two exposed lands, clear of the bare heel."""
    assert base.side==upright.side=='front' and abs(horizontal['center'][0]-vertical['center'][0])<.002
    x=horizontal['center'][0]
    floor=base.copper
    wall=-upright.copper
    toe=min(wall-min(p[1] for p in horizontal['boundary'])-.11,wall-bounds[0][1])
    rise=min(max(p[1] for p in vertical['boundary'])-.12,bounds[1][2])-floor
    half_width=.45*min(np.ptp(np.array(horizontal['boundary'])[:,0]),np.ptp(np.array(vertical['boundary'])[:,0]))
    # The upright copper begins above the routed edge. Relieve the underside
    # of the bridge so the meniscus clears the mask below that opening.
    start_h=min(p[1] for p in vertical['boundary'])-floor+.24
    start_d=.255
    alpha=np.linspace(0,pi/2,17)
    rings=[]
    for angle in np.linspace(-1.552,1.552,37):
        s=sin(angle)
        fullness=cos(angle)**.77
        run=start_d+(toe*(.91+.035*sin(number*1.73+s))-start_d)*fullness
        high=start_h+(rise*(.91+.035*cos(number*2.11+s))-start_h)*fullness
        def arc(dx,dz):
            return np.column_stack((np.full(len(alpha),x+s*half_width),
                                    wall+.001-dx*(1-np.sin(alpha)),floor-.001+dz*(1-np.cos(alpha))))
        rings.append(np.concatenate((arc(run,high),arc(start_d,start_h)[::-1])))
    return closed_mesh(f'J2 to J1 pin {number:02} negative Y fillet',rings)


def seat_straddle(ob, fp, faces):
    """Set the free tails on the pad planes while retaining the molded body and mating nose."""
    vertices=np.array([v.co[:] for v in ob.data.vertices])
    centers=[p['center'][1] for p in fp['lands']]
    shell=vertices[np.abs(vertices[:,1])>max(centers)+.80]
    entry,exit=shell[:,0].min(),shell[:,0].max()
    # The molding has scalloped bays. Use the actual pin roots inside those
    # bays rather than the frontmost corner of the housing.
    tail_root=min(vertices[list(poly.vertices),0].min() for poly in ob.data.polygons
                  if vertices[list(poly.vertices),0].max()>exit+.05)
    midpoint=(faces['front'].copper-faces['back'].copper)/2
    shifts={}
    for pad in fp['lands']:
        f=faces[pad['face']]
        y=pad['center'][1]
        row=(vertices[:,2]-midpoint)*f.sign>0
        pin=row & (abs(vertices[:,1]-y)<.27)
        free=vertices[pin & (vertices[:,0]>exit+.05)]
        if pad['pin']=='17':
            assert not len(free),'The key must have no tail'
            continue
        # The two rows of bare 0.5 mm square pins have a 1.50 mm free gap.
        # Only the board side leaves are shown set for the installed straddle.
        delta=(f.copper+.018-f.project(free)[:,2].min())*f.sign
        assert abs(delta)<.16,(pad['pin'],delta)
        pin_height=(free[:,2].min()+free[:,2].max())/2
        moved=pin & (vertices[:,0]>=tail_root-.00005) & (abs(vertices[:,2]-pin_height)<.26)
        for index in np.flatnonzero(moved):
            ob.data.vertices[int(index)].co.z+=delta
        shifts[f.side]=round(delta,4)
    ob.data.update()
    for face in ob.data.polygons:
        face.material_index=int(face.center.x<entry-.0001 or face.center.x>exit+.0001)
    ob['Installed front tail set mm']=shifts['front']
    ob['Installed back tail set mm']=shifts['back']


def connector_joints(ob, fp, faces, target, material):
    """Solder only the 33 installed straddle tails. The keyed land stays bare."""
    points=np.array([v.co[:] for v in ob.data.vertices])
    for i,p in enumerate(fp['lands']):
        if p['pin']=='17':
            continue
        face=faces[p['face']]
        uvw=face.project(points)
        y=p['center'][1]
        tail=uvw[(uvw[:,0]>1.5)&(abs(uvw[:,1]-y)<.45)&(uvw[:,2]>face.copper-.20)]
        if face.side=='front':
            tail=tail[tail[:,2]<1]
        assert len(tail)>3,(p['pin'],face.side)
        # The pin is square stock with a clipped projecting end. Wet the toe
        # and the sides on the solder land; leave the mating end bare.
        tip=tail[:,0].max()
        rear=tip-.86
        width=np.ptp(tail[:,1])/2
        top=face.copper+.235
        rectangle=lambda xa,xb,w: hull([(xa,y-w),(xb,y-w),(xb,y+w),(xa,y+w)])
        foot=rectangle(rear,tip-.20,width)
        wet=rectangle(rear+.035,tip-.065,width*.97)
        land=hull(p['boundary'])
        label='MicroLab J1.'+p['pin']
        mesh=wet_joint(label,face,land,foot,wet,np.array([1.,0]),top-face.copper,0,.38,True)
        joint=bpy.data.objects.new(label+' tail solder',mesh)
        mesh.materials.append(material)
        target.objects.link(joint)
        joint['Joint']='Straddle'
        joint['Board'],joint['Reference'],joint['Pad'],joint['Face']='Motherboard','J1',p['pin'],face.side
        joint['Land index']=i
