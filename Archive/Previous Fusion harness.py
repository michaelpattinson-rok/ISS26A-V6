"""Check the electrical clearance study against the local Fusion archive. Units are mm."""
from pathlib import Path
import math


import runpy
D=runpy.run_path(str(Path(__file__).with_name('dimensions.py')))
# Cubic tangent lengths for the nine plug rows. The final circular bends approach +Y together.
CONTROLS=((22,14.5),(19,14.5),(16.5,14.5),(16,12.5),(16,10.5),(14,10),(12,10),(12,8.5),(12,9))
WIRE_RADIUS=.455

def wire_path(row, column, steps=32):
    """Adjacent pairs enter the positive Y face. Both bare tails are soldered from negative Y."""
    side=(-1,1)[column]
    x=D['HARNESS_X'][column];z=D['HARNESS_Z'][row]
    radius=10.5+side
    tilt=math.radians(30)
    ca,sa=math.cos(tilt),math.sin(tilt)
    rise,reach=CONTROLS[row]
    start=(20-side,2*row-8,9.5)
    first=(start[0],start[1],start[2]+rise+2*side)
    last=(x-radius*ca,.8+radius,z+radius*sa)
    second=(last[0]-reach*ca,last[1],last[2]+reach*sa)
    path=[]
    for i in range(steps+1):
        t=i/steps;s=1-t
        path.append(tuple(s**3*a+3*s*s*t*b+3*s*t*t*c+t**3*d for a,b,c,d in zip(start,first,second,last)))
    for i in range(1,steps+1):
        theta=math.pi*i/(2*steps); along=radius*(1-math.sin(theta))
        path.append((x-ca*along,.8+radius*math.cos(theta),z+sa*along))
    return path


def run(_context):
    import adsk.core as core
    import adsk.fusion as fusion
    import runpy
    source = Path(__file__).resolve().parent
    geometry = runpy.run_path(str(source/'fusion_fit.py'))
    box, rod, manager = (geometry[k] for k in ('box','rod','M'))
    app = core.Application.get()
    archive = source.parent/'ISS26A General Fit.f3d'
    doc = app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(archive)))
    if not doc:
        raise RuntimeError('Could not open local Fusion archive')
    try:
        root = fusion.Design.cast(app.activeProduct).rootComponent
        fixed = [(o.component.name,o.component.bRepBodies.item(0)) for o in root.occurrences]
        def check(body, label, skip=()):
            bounds = body.boundingBox
            for name, other in fixed:
                if name in skip or not bounds.intersects(other.boundingBox):
                    continue
                trial = manager.copy(body)
                if not manager.booleanOperation(trial,other,fusion.BooleanTypes.IntersectionBooleanType):
                    raise ValueError('Intersection failed: '+name)
                if trial.isValid and trial.lumps.count and trial.volume*1000 > 0.0001:
                    raise ValueError(f'{label} overlaps {name}')
        # Maximum external housing and mating/service prism, including grip room.
        check(box(16.5,23.5,-10.2,10.2,0.001,9.5),'mated plug/header')
        check(box(16.5,23.5,-10.2,10.2,9.5,29.5),'plug withdrawal')
        card_space = box(28.0,45.0,-20.6,-5.8,0.001,17.5)
        check(card_space,'hinged card socket and upright lid')
        fixed.append(('Card lid service space',card_space))
        for row in range(len(CONTROLS)):
            for col in range(2):
                wire = wire_path(row,col,32)
                for i,(start,end) in enumerate(zip(wire,wire[1:])):
                    shape = rod(start,end,WIRE_RADIUS)
                    # At its last chord the bare tail enters a proposed electrical hole.
                    exempt = ('Sensor daughterboard',) if i == len(wire)-2 else ()
                    check(shape,f'lead {row*2+col+1}',exempt)
        print(f'Fusion {app.version}, {root.occurrences.count} cassette bodies. Seated header, 20 mm plug withdrawal, SD lid service space and 18 wire envelopes checked.')
    finally:
        doc.close(False)

def wire_dimensions():
    """Measure successive chord lengths and circumradii on the sampled centerlines."""
    lengths = []
    radii = []
    for row in range(len(CONTROLS)):
        for column in range(2):
            points = wire_path(row, column, 512)
            lengths.append(sum(math.dist(a,b) for a,b in zip(points,points[1:])))
            for a,b,c in zip(points,points[1:],points[2:]):
                ab = tuple(y-x for x,y in zip(a,b))
                bc = tuple(y-x for x,y in zip(b,c))
                cross = (ab[1]*bc[2]-ab[2]*bc[1], ab[2]*bc[0]-ab[0]*bc[2], ab[0]*bc[1]-ab[1]*bc[0])
                twice_area = math.hypot(*cross)
                if twice_area > 1e-10:
                    radii.append(math.dist(a,b)*math.dist(b,c)*math.dist(a,c)/(2*twice_area))
    return min(lengths), max(lengths), min(radii)


if __name__ == "__main__":
    low, high, radius = wire_dimensions()
    print(f"Trial centerlines {low:.1f} to {high:.1f} mm. Minimum sampled bend radius {radius:.1f} mm.")
    import numpy as np
    wires=[np.array(wire_path(row,col,256)) for row in range(len(CONTROLS)) for col in (0,1)]
    sampled=min(np.linalg.norm(w[:,None]-v[None,:],axis=2).min() for i,w in enumerate(wires) for v in wires[:i])
    # Bound the distance lost between nearest sampled points on the two chord polylines.
    chord=max(np.linalg.norm(np.diff(w,axis=0),axis=1).max() for w in wires)
    gap=sampled-chord-2*WIRE_RADIUS
    pair_span=max(np.linalg.norm(a-b,axis=1).max() for a,b in zip(wires[::2],wires[1::2]))
    print(f"Minimum conservative wire jacket gap on sampled polylines {gap:.2f} mm; largest same-pair center spacing {pair_span:.2f} mm.")
    assert radius>=9.1 and gap>0
