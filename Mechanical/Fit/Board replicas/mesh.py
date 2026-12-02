"""Closed printable meshes, KiCad GLB access and native macOS polygon tessellation."""
import ctypes as C
import json
import math
import struct
from collections import Counter


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.colors = []
        self.indices = {}

    def vertex(self, xyz):
        point = tuple(round(v, 6) for v in xyz)
        if point not in self.indices:
            self.indices[point] = len(self.vertices)
            self.vertices.append(point)
        return self.indices[point]

    def face(self, a, b, c, paint=None):
        if len({a, b, c}) == 3:
            self.faces.append((a, b, c))
            self.colors.append(paint)

    def add(self, mesh):
        ids = [self.vertex(p) for p in mesh.vertices]
        for (a, b, c), color in zip(mesh.faces, mesh.colors):
            self.face(ids[a], ids[b], ids[c], color)

    def bounds(self):
        return [[fn(axis) for axis in zip(*self.vertices)] for fn in (min, max)]

    def topology(self):
        edges = Counter()
        direction = Counter()
        for a, b, c in self.faces:
            for i, j in ((a,b),(b,c),(c,a)):
                k = (min(i,j), max(i,j))
                edges[k] += 1
                direction[k] += 1 if i < j else -1
        return dict(open=sum(v==1 for v in edges.values()), multiple=sum(v>2 for v in edges.values()),
                    misoriented=sum(direction[k]!=0 for k,v in edges.items() if v==2))


class GLB:
    def __init__(self, path):
        with open(path, 'rb') as f:
            assert f.read(4) == b'glTF'
            f.seek(12)
            length, kind = struct.unpack('<II', f.read(8))
            assert kind == 0x4e4f534a
            self.doc = json.loads(f.read(length))
            length, kind = struct.unpack('<II', f.read(8))
            assert kind == 0x004e4942
            self.buffer = memoryview(f.read(length))

    def values(self, idx):
        item = self.doc['accessors'][idx]
        view = self.doc['bufferViews'][item['bufferView']]
        offset = view.get('byteOffset',0) + item.get('byteOffset',0)
        fmt = '<'+{'SCALAR':'','VEC3':'3'}[item['type']] + {5126:'f',5125:'I',5123:'H',5121:'B'}[item['componentType']]
        size = struct.calcsize(fmt)
        stride = view.get('byteStride',size)
        if stride == size:
            return list(struct.iter_unpack(fmt, self.buffer[offset:offset+size*item['count']]))
        return [struct.unpack_from(fmt, self.buffer, offset+i*stride) for i in range(item['count'])]

    def primitives(self, mesh):
        for prim in mesh['primitives']:
            assert prim.get('mode',4) == 4
            pts = self.values(prim['attributes']['POSITION'])
            ids = [a for a, in self.values(prim['indices'])]
            yield pts, zip(*([iter(ids)]*3)), self.doc['materials'][prim['material']]['pbrMetallicRoughness']['baseColorFactor']


def rotate(p, quat):
    x,y,z = p
    i,j,k,w = quat
    u,v,t = 2*(j*z-k*y), 2*(k*x-i*z), 2*(i*y-j*x)
    return (x+w*u+j*t-k*v, y+w*v+k*u-i*t, z+w*t+i*v-j*u)


# GLU respects interior contours. The edge flag callback requests separate
# triangles instead of fans and strips. No graphics context is required.
glu = C.CDLL('/System/Library/Frameworks/OpenGL.framework/OpenGL')
ptr, integer, dbl = C.c_void_p, C.c_uint, C.c_double
for name, ret, args in (
    ('gluNewTess',ptr,[]),('gluDeleteTess',None,[ptr]),('gluTessBeginPolygon',None,[ptr,ptr]),
    ('gluTessEndPolygon',None,[ptr]),('gluTessBeginContour',None,[ptr]),('gluTessEndContour',None,[ptr]),
    ('gluTessProperty',None,[ptr,integer,dbl]),('gluTessNormal',None,[ptr,dbl,dbl,dbl]),
    ('gluTessVertex',None,[ptr,C.POINTER(dbl),ptr]),('gluTessCallback',None,[ptr,integer,ptr])):
    fn=getattr(glu,name)
    fn.restype, fn.argtypes = ret, args


class Tessellator:
    def __init__(self):
        self.tess = glu.gluNewTess()
        self.callbacks = []
        def register(flag, signature, callback):
            proc = C.CFUNCTYPE(None,*signature)(callback)
            self.callbacks.append(proc)
            glu.gluTessCallback(self.tess,flag,C.cast(proc,ptr))
        register(100100,[integer],lambda mode:self.modes.append(mode))
        register(100101,[ptr],lambda i:self.triangles.append(i-1))
        register(100103,[integer],lambda cause:self.errors.append(cause))
        register(100104,[C.c_ubyte],lambda edge:None)
        def combine(point, data, weights, output):
            self.points.append((point[0],point[1]))
            output[0]=len(self.points)
        register(100105,[C.POINTER(dbl),C.POINTER(ptr),C.POINTER(C.c_float),C.POINTER(ptr)],combine)
        glu.gluTessProperty(self.tess,100140,100130)
        glu.gluTessNormal(self.tess,0,0,1)

    def polygon(self, rings):
        self.triangles, self.errors, self.points, self.modes = [],[],[],[]
        glu.gluTessBeginPolygon(self.tess,None)
        for ring in rings:
            glu.gluTessBeginContour(self.tess)
            for x,y in ring:
                self.points.append((x,y))
                glu.gluTessVertex(self.tess,(dbl*3)(x,y,0),len(self.points))
            glu.gluTessEndContour(self.tess)
        glu.gluTessEndPolygon(self.tess)
        assert not self.errors and all(m==4 for m in self.modes),(self.errors,self.modes)
        return self.points, zip(*([iter(self.triangles)]*3))


tessellator = Tessellator()


def prism(rings, low, high):
    mesh=Mesh()
    raw, triangles=tessellator.polygon(rings)
    ids={}
    pts=[]
    for p in raw:
        if p not in ids:
            ids[p]=len(pts)
            pts.append(p)
    faces=[]
    cuts={}
    for tri in triangles:
        a,b,c=(ids[raw[i]] for i in tri)
        if len({a,b,c})<3:continue
        ax,ay=pts[a]; bx,by=pts[b]; cx,cy=pts[c]
        cross=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(cross)<1e-12:
            # GLU joins collinear hole contours with zero-area triangles. Split
            # the adjoining real triangle at the middle vertex to keep its
            # boundary conforming without adding a spurious vertical wall.
            l,m,r=sorted((a,b,c),key=lambda i:pts[i])
            cuts.setdefault(tuple(sorted((l,r))),set()).add(m)
        else:
            faces.append((a,b,c) if cross>0 else (a,c,b))
    bottom=[mesh.vertex((x,y,low)) for x,y in pts]
    top=[mesh.vertex((x,y,high)) for x,y in pts]
    sides={}
    while faces:
        a,b,c=faces.pop()
        split=False
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            mid=cuts.get(tuple(sorted((i,j))))
            if mid:
                path=[i,*sorted(mid,key=lambda t:pts[t],reverse=pts[i]>pts[j]),j]
                faces.extend((p,q,k) for p,q in zip(path,path[1:]))
                split=True
                break
        if split:
            continue
        mesh.face(top[a],top[b],top[c])
        mesh.face(bottom[c],bottom[b],bottom[a])
        for i,j in ((a,b),(b,c),(c,a)):
            key=(bottom[j],bottom[i])
            if key in sides:
                del sides[key]
            else:
                sides[bottom[i],bottom[j]]=(i,j)
    for i,j in sides.values():
        mesh.face(bottom[i],bottom[j],top[j])
        mesh.face(bottom[i],top[j],top[i])
    return mesh


def rounded_rect(cx,cy,w,h,r=0):
    if not r:
        return [(cx-w/2,cy-h/2),(cx+w/2,cy-h/2),(cx+w/2,cy+h/2),(cx-w/2,cy+h/2)]
    pts=[]
    for dx,dy,angle in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for a in range(angle,angle+91,15):
            t=math.radians(a)
            pts.append((cx+dx*(w/2-r)+r*math.cos(t),cy+dy*(h/2-r)+r*math.sin(t)))
    return pts
