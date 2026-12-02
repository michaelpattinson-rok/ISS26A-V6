from pathlib import Path
import struct, json, functools
import numpy as np
root=Path(__file__).resolve().parent.parent/'.work'
data=json.loads((root/'mesh.json').read_text())
p=next((root.parent.parent/'MicroLab/Enclosure').glob('*Metal*'))
r=list(struct.iter_unpack('<12fH',p.read_bytes()[84:]))
t=np.array([row[3:12] for row in r]).reshape(-1,3,3)*1000
a,b,c=t[:,0],t[:,1]-t[:,0],t[:,2]-t[:,0]
det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
nonzero=np.abs(det)>1e-10
a,b,c,det=[k[nonzero] for k in (a,b,c,det)]
@functools.lru_cache(maxsize=None)
def surfaces(side,ax):
    worldx=-6.211616+side
    dx,dz=worldx-a[:,0],ax-a[:,2]
    u=(dx*c[:,2]-dz*c[:,0])/det;v=(b[:,0]*dz-b[:,2]*dx)/det
    ok=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
    levels=np.unique((a[:,1]+u*b[:,1]+v*c[:,1])[ok].round(4))
    assert len(levels)==4,(side,ax,levels)
    return levels[1]+12.3376,levels[-2]+12.3376
mins=[(1e9,None),(1e9,None)]
for ob in data:
    if ob['name']=='Motherboard': continue
    points=np.array(ob['xyz']).reshape(-1,3)
    for ax in (25.15,50.15,75.15,100.15):
        for _,y,z in points:
            floor,roof=surfaces(round(y,4),ax)
            for i,gap in enumerate((z-floor,roof-z)):
                if gap<mins[i][0]:mins[i]=(gap,ob['name'])
print('Worst tube profile margins across component vertices:',mins)
assert all(k[0]>.9 for k in mins)

# Measure the concentric circle vertices on both faces of each exported board.
import runpy
dims=runpy.run_path(str(Path(__file__).with_name('dimensions.py')))
for board,planes in [('Motherboard',(-1.6,0)),('Sensor daughterboard',(-.8,.8))]:
    verts=np.array(next(o['xyz'] for o in data if o['name']==board)).reshape(-1,3)
    if board=='Motherboard':
        holes=[(x,y,1.1) for x,y in dims['BRACKET']+dims['FEET']]
        for _,x,side,_ in dims['STATIONS']:
            lx,ly,d=dims['lower_landing'](x,side)
            holes.extend((lx,ly+d*j*1.27,.4) for j in (-1,1))
        flat=(0,1); normal=2
    else:
        holes=[(x,z,1.1) for x,z in dims['UP_SCREWS']+[dims['UPPER_FIXINGS'][0]]]
        for _,x,s,_ in dims['STATIONS']:
            holes.extend((xx,zz,.4) for xx,zz in dims['upper_leads'](x,s))
        flat=(0,2); normal=1
    for plane in planes:
        face=verts[np.isclose(verts[:,normal],plane)]
        if board=='Sensor daughterboard':
            # Check both circular ends, both tangencies and the lengthwise relief.
            x,z=dims['UPPER_FIXINGS'][1]
            for side in (-1,1):
                dx=face[:,0]-(x+.3*side); dz=face[:,2]-z
                samples=np.isclose(np.hypot(dx,dz),1.1,atol=.001)&(dx*side>=-.001)
                assert abs(np.max(dx[samples]*side)-1.1)<.09
                assert abs(np.max(dz[samples])-1.1)<.02 and abs(np.min(dz[samples])+1.1)<.02
        for x,y,r in holes:
            dx=face[:,flat[0]]-x;dy=face[:,flat[1]]-y
            ring=np.isclose(np.hypot(dx,dy),r,atol=.001)
            angles=np.unique(np.arctan2(dy[ring],dx[ring]).round(4))
            assert len(angles)>=7 and np.diff(np.r_[angles,angles[0]+2*np.pi]).max()<.95,(board,x,y)
    print(f'{board}: {len(holes)} specified drills matched on both faces.')

# Compare the exported solids with the dimensional envelope and cover footprint.
def bounds(name):
    v=np.array(next(o['xyz'] for o in data if o['name']==name)).reshape(-1,3)
    return v.min(axis=0),v.max(axis=0)
lo,hi=bounds('Sensor daughterboard')
x0,x1,z0,z1=dims['UP']
assert np.allclose([lo[0],hi[0],lo[2],hi[2]], [x0,dims['EAR'][1],0,z1],atol=.001)
tower_lo,tower_hi=bounds('Twin tower cassette with four integral feet')
for item in data:
    if item['name']=='Central slide bracket' or item['name'].startswith(('Bracket foot ', 'Upright ')):
        lo,hi=bounds(item['name'])
        assert np.all(lo[:2]>tower_lo[:2]) and np.all(hi[:2]<tower_hi[:2]),item['name']
lo,hi=bounds('Central slide bracket')
cover_lo,cover_hi=bounds('Lift off cover with central filler and drawer locks')
inset=np.minimum(lo[:2]-cover_lo[:2],cover_hi[:2]-hi[:2])
assert min(inset)>1.4
print(f'Bracket inside cover outline: {inset[0]:.2f} mm at ends, {inset[1]:.2f} mm at sides.')
print(f'FAR reserved zone starts {dims["FAR"][0]-tower_hi[0]:.2f} mm beyond the widest tower ear in X; check Y separation as well.')

# Slice the actual triangulated card walls at mid thickness, including both nose steps.
board=next(o for o in data if o['name']=='Motherboard')
v=np.array(board['xyz']).reshape(-1,3)
tri=v[np.array(board['tri']).reshape(-1,3)]
for x,width in [(1,39.8),(4.25,42.8),(7,43.8),(27,41.6),(51,43.8),(72,41.6),(105,43.8)]:
    hits=[]
    for origin,second,third in tri:
        basis=np.stack([(second-origin)[[0,2]],(third-origin)[[0,2]]],axis=1)
        if abs(np.linalg.det(basis))<1e-9:continue
        u,vv=np.linalg.solve(basis,[x-origin[0],-.81-origin[2]])
        if min(u,vv)>=-1e-7 and u+vv<=1+1e-7:
            hits.append(origin[1]+u*(second[1]-origin[1])+vv*(third[1]-origin[1]))
    assert np.allclose([min(hits),max(hits)],[-width/2,width/2],atol=.001),(x,hits)
lo,hi=bounds('Central slide bracket')
assert abs(hi[1]-lo[1]-2*dims['BRACKET_HALF_WIDTH'])<.001
print('Board widths at seven sections match the nose, guide lands and relieved body.')

# The physical mounting holes and shell remain the functional fit datums.
for name in ('Upright contact','Motherboard contact'):
    for pin,x in enumerate(dims['SEAM_X'],1):
        lo,hi=bounds(f'{name} {pin}')
        assert np.isclose((lo[0]+hi[0])/2,x) and np.isclose(hi[0]-lo[0],.90)
        if name=='Upright contact':
            assert np.allclose((lo[1],hi[1],lo[2],hi[2]),(-.835,-.8,.25,2.45))
        else:
            assert np.allclose((lo[1],hi[1]),(-2.40,-.80))
print('18 visible copper pairs align in X. The upright copper is on negative Y.')

# Direct sight lines from the solder face. Check the open assembly and confirm
# the installed shutter intercepts those same rays. Scatter and print porosity
# still require a dark test on the actual cassette.
def ray_hits(tri, source, direction, distance):
    a=tri[:,0];b=tri[:,1]-a;c=tri[:,2]-a
    h=np.cross(direction,c);det=np.einsum('ij,ij->i',b,h)
    valid=np.abs(det)>1e-9
    b,c,h,det,offset=b[valid],c[valid],h[valid],det[valid],source-a[valid]
    u=np.einsum('ij,ij->i',offset,h)/det
    q=np.cross(offset,b);v=q@direction/det
    t=np.einsum('ij,ij->i',c,q)/det
    return np.any((u>=0)&(v>=0)&(u+v<=1)&(t>1e-5)&(t<=distance))

def tris(item):
    p=np.array(item['xyz']).reshape(-1,3)
    return p[np.array(item['tri']).reshape(-1,3)]
blocker=next(item for item in data if item['group']=='shutter')
shutter=tris(blocker)
opaque=np.concatenate([tris(item) for item in data if item['group'] not in ('lid','lid bolts','shutter','ink','far','land')])
for pin,(x,angles) in enumerate(zip(dims['SEAM_X'],dims['TOOL_ANGLES']),1):
    el,yaw=np.radians(angles)
    direction=np.array([np.cos(el)*np.sin(yaw),-np.cos(el)*np.cos(yaw),np.sin(el)])
    for dx,dz in [(0,0),(-.25,-.20),(-.25,.20),(.25,-.20),(.25,.20)]:
        y,z=dims['TOOL_TIP'];source=np.array([x+dx,y,z+dz])
        assert not ray_hits(opaque,source,direction,50),('hidden joint',pin,dx,dz)
        assert ray_hits(shutter,source,direction,50),('shutter misses sight line',pin,dx,dz)
print('90 open sight lines reach the joints. The installed shutter intercepts all 90.')
