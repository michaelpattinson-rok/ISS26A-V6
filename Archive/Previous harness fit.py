"""Historical analysis for the retired JST layout. Screen the seated 18 wire fan using the top entry J2 pin order. All lengths are mm."""
from pathlib import Path
import json
import math
import struct
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
FIT = PROJECT / 'Mechanical' / 'Fit'
# Common rise and its column difference, approach length and its column difference,
# lateral pair twist and fan offset, terminal bend radius and its column difference.
CONTROLS = (
    (26.5097, -1.2891, 16.2992, -0.9496, 1.7069, -1.9613, 10.8220, 0.8411),
    (23.6653, -1.1272, 16.8403, 0.7038, 1.6987, -2.6223, 10.4161, 0.6067),
    (15.9170, -0.9539, 18.4082, 0.6732, 1.3104, -1.5185, 10.5252, 0.4543),
    (19.0177, -1.3738, 13.3062, -0.9088, 0.9239, -1.6464, 10.3680, 0.8171),
    (20.4150, -0.0169, 12.1883, -1.5762, 1.2040, 1.1530, 10.2291, 0.4621),
    (18.8254, -1.3942, 11.6170, 0.7559, 1.0884, 0.0251, 10.1477, 0.6143),
    (12.4024, 1.5738, 9.2059, -1.1955, 1.7046, 0.7946, 10.6668, 0.6119),
    (16.0635, 1.8367, 8.0404, -1.1784, 1.3839, 0.3160, 12.2003, 0.8263),
    (11.6191, 1.4361, 9.6661, -1.8369, 1.2592, 0.9048, 12.4772, 0.4591),
)
JACKET = 0.91
DESIGN_RADIUS = 10 * JACKET

def centerline(row, column, samples=1025):
    rise, d_rise, reach, d_reach, twist, offset, radius, d_radius = CONTROLS[row]
    side = (-1, 1)[column]
    target_x, target_z = (48.2, 50.1)[column], 29.3 - 2 * row
    radius += side * d_radius
    cosine, sine = math.cos(math.pi / 6), math.sin(math.pi / 6)
    start = np.array((20 + side, 2 * row - 8, 9.5))
    first = start + np.array((0, 0, rise + side*d_rise))
    end = np.array((target_x-radius*cosine, .8+radius, target_z+radius*sine))
    second = end + np.array((-(reach+side*d_reach)*cosine, 0, (reach+side*d_reach)*sine))
    t = np.linspace(0, 1, samples)[:, None]
    s = 1-t
    fan = s**3*start + 3*s*s*t*first + 3*s*t*t*second + t**3*end
    fan[:, 1] += ((twist*side+offset)*16*s*s*t*t)[:, 0]
    angle = np.linspace(0, math.pi/2, samples)[1:]
    forward = radius * (1 - np.sin(angle))
    bend = np.stack((target_x-cosine*forward, .8+radius*np.cos(angle),
                     target_z+sine*forward), axis=1)
    return np.concatenate((fan,bend))

def closest_sample(a,b):
    best = float('inf')
    for chunk in np.array_split(a, max(1,len(a)//100)):
        d = chunk[:, None, :] - b[None, :, :]
        best = min(best, np.einsum('ijk,ijk->ij',d,d).min())
    return math.sqrt(best)

def triangle_distances(points, triangle):
    a,b,c=triangle
    ab,ac=b-a,c-a
    normal=np.cross(ab,ac)
    axis=normal@normal
    d=points-a
    # Barycentric coordinates of the closest point on the infinite triangle plane.
    if axis>1e-16:
        u=((d@ab)*(ac@ac)-(d@ac)*(ab@ac))/axis
        v=((d@ac)*(ab@ab)-(d@ab)*(ab@ac))/axis
        inside=(u>=0)&(v>=0)&(u+v<=1)
        best=np.where(inside,np.abs(d@normal)/np.sqrt(axis),np.inf)
    else:best=np.full(len(points),np.inf)
    for x,y in ((a,b),(b,c),(c,a)):
        e=y-x
        t=np.clip(((points-x)@e)/max(e@e,1e-18),0,1)
        best=np.minimum(best,np.linalg.norm(points-x-t[:,None]*e,axis=1))
    return best

def tube_profile():
    enclosure = PROJECT / 'Mechanical' / 'MicroLab' / 'Enclosure'
    wall = next(enclosure.glob('*Metal*'))
    triangles = np.array([r[3:12] for r in struct.iter_unpack('<12fH', wall.read_bytes()[84:])]).reshape(-1,3,3)*1000
    a = triangles[:,0]
    b,c = triangles[:,1]-a, triangles[:,2]-a
    det = b[:,0]*c[:,2]-b[:,2]*c[:,0]
    keep = np.abs(det)>1e-10
    a,b,c,det = [v[keep] for v in (a,b,c,det)]
    def height(y,ax):
        dx,dz = -6.211616+y-a[:,0], ax-a[:,2]
        u,v = (dx*c[:,2]-dz*c[:,0])/det,(b[:,0]*dz-b[:,2]*dx)/det
        inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
        levels=np.unique((a[:,1]+u*b[:,1]+v*c[:,1])[inside].round(4))
        if len(levels)!=4:raise ValueError((y,ax,levels))
        return levels[1]+12.3376,levels[-2]+12.3376
    return height

def main():
    wires=np.array([centerline(row,column) for row in range(9) for column in (0,1)])
    chords=np.linalg.norm(np.diff(wires,axis=1),axis=2)
    lengths=chords.sum(axis=1)
    u=wires[:,1:-1]-wires[:,:-2]
    v=wires[:,2:]-wires[:,1:-1]
    twice_area=2*np.linalg.norm(np.cross(u,v),axis=2)
    radii=chords[:,:-1]*chords[:,1:]*np.linalg.norm(u+v,axis=2)/np.maximum(twice_area,1e-20)
    # Each wire's distance to its nearest sample is bounded by half its longest sample interval.
    closest=min(closest_sample(w,other)-.5*(chords[i].max()+chords[j].max())
                for i,w in enumerate(wires) for j,other in enumerate(wires[:i]))
    print(f'Centers {lengths.min():.2f} to {lengths.max():.2f}, minimum sampled bend {radii.min():.2f}, conservative wire gap {closest-JACKET:.3f}.')
    pair_spans = []
    for signal, ground in zip(wires[0:8:2], wires[1:8:2]):
        pair_tangent = np.gradient((signal + ground) / 2, axis=0)
        normal_span = np.linalg.norm(np.cross(signal - ground, pair_tangent), axis=1)
        pair_spans.append(np.max(normal_span / np.linalg.norm(pair_tangent, axis=1)))
    print(f'Maximum analog pair separation normal to the pair centerline {max(pair_spans):.2f}.')
    lo,hi=np.array((28.,-20.6,0)),np.array((45.,-5.8,17.5))
    clearance=np.linalg.norm(np.maximum(np.maximum(lo-wires,wires-hi),0),axis=2).min()-JACKET/2-chords.max()/2
    print(f'Seated jacket to SD lid service box at least {clearance:.2f}.')
    roof=tube_profile()
    wire_margin=float('inf')
    # Conservative profile band per sampled centerline point at the four reference axial sections.
    for wire in wires[:,::16,:]:
        for _,y,z in wire:
            for ax in (25.15,50.15,75.15,100.15):
                for sy in (y-JACKET/2,y+JACKET/2):
                    floor,ceil=roof(sy,ax)
                    wire_margin=min(wire_margin,ceil-z-JACKET/2,z-JACKET/2-floor)
    print(f'Sampled margins to nominal tube profiles {wire_margin:.2f}.')
    # The part of each seated jacket behind the upright tongue cannot reach any
    # cassette body whose minimum X is beyond the wire centerline maximum plus radius.
    mesh=json.loads((FIT/'.work'/'mesh.json').read_text())
    envelope=wires.reshape(-1,3)
    nearest=(3.,'outside 3 mm search')
    for body in mesh:
        if body['group']=='ink' or body['name'] in ('Motherboard','Sensor daughterboard'):continue
        verts=np.array(body['xyz']).reshape(-1,3)
        tri=verts[np.array(body['tri']).reshape(-1,3)]
        low,high=tri.min(axis=1),tri.max(axis=1)
        near=np.all(low < envelope.max(axis=0)+3,axis=1)&np.all(high > envelope.min(axis=0)-3,axis=1)
        for face,mn,mx in zip(tri[near],low[near],high[near]):
            nearby=np.all((envelope>=mn-nearest[0])&(envelope<=mx+nearest[0]),axis=1)
            if np.any(nearby):
                nearest=min(nearest,(triangle_distances(envelope[nearby],face).min(),body['name']))
    body_margin=nearest[0]-JACKET/2-chords.max()/2
    print(f'Conservative seated clearance to cassette meshes {body_margin:.2f} at {nearest[1]}. The upright tongue receives stripped terminals.')
    # For a wire leaving vertically up and ending horizontally, angle from +Z is
    # bounded by s/R, pi and pi/2+(L-s)/R. Integrating cos(angle) bounds downward reach.
    for i in (14,15,16,17):
        dz=9.5+20-(29.3-2*(i//2))
        minimum=(1.5*math.pi-1)*DESIGN_RADIUS+dz
        print(f'Contact {i+1}: nominal {lengths[i]:.2f}, lower bound {minimum:.2f} for a 20 mm vertical lift at fixed upright.')
    assert closest>JACKET and radii.min()>DESIGN_RADIUS and clearance>0 and wire_margin>0 and body_margin>0

if __name__=='__main__':
    main()
