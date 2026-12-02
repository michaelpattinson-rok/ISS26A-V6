"""Millimetre geometry for the editable Fusion cassette."""
from math import cos, pi, sin, sqrt
import adsk.core as core
import adsk.fusion as fusion

BREP = fusion.TemporaryBRepManager.get()
VEC = core.Vector3D.create
STATIONS = ((1, 65, -1, 8.3785), (2, 65, 1, 6.8551),
            (3, 85, -1, 7.9375), (4, 85, 1, 0))
BOARD_FIXINGS = (55, 95)
TOWER_FEET = (54, 96)
TOWER_JOINTS = (53.7, 96.3)
UPPER_FIXINGS = (50, 101)
LOWER_FIXINGS = (60, 90)

def point(x, y, z):
    return core.Point3D.create(x / 10, y / 10, z / 10)

def box(x0, x1, y0, y1, z0, z1):
    bounds = core.OrientedBoundingBox3D.create(
        point((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), VEC(1,0,0), VEC(0,1,0),
        (x1-x0)/10, (y1-y0)/10, (z1-z0)/10)
    return BREP.createBox(bounds)

def sidebox(side, x0, x1, y0, y1, z0, z1):
    return box(x0, x1, *sorted((side*y0, side*y1)), z0, z1)

def cylinder(start, end, radius, end_radius=None):
    r1 = radius if end_radius is None else end_radius
    return BREP.createCylinderOrCone(point(*start), radius/10, point(*end), r1/10)

def vertical(x, y, bottom, top, radius, end_radius=None):
    return cylinder((x, y, bottom), (x, y, top), radius, end_radius)

def lateral(x, near, far, z, radius):
    return cylinder((x, near, z), (x, far, z), radius)

def operation(body, other, kind):
    if not BREP.booleanOperation(body, other, kind):
        raise ValueError(f"Fusion Boolean {kind} failed near {bounds(other)}")
    return body

def subtract(body, *tools):
    for tool in tools:
        operation(body, tool, fusion.BooleanTypes.DifferenceBooleanType)
    return body

def union(body, *tools):
    for tool in tools:
        operation(body, tool, fusion.BooleanTypes.UnionBooleanType)
    return body

def intersection(body, other):
    if not body.boundingBox.intersects(other.boundingBox):
        return 0
    overlap = operation(BREP.copy(body), other, fusion.BooleanTypes.IntersectionBooleanType)
    return overlap.volume * 1000 if overlap.isValid and overlap.lumps.count else 0

def bounds(body):
    b = body.boundingBox
    return [[round(getattr(p, axis)*10,5) for axis in 'xyz'] for p in (b.minPoint, b.maxPoint)]

def located(body, matrix):
    copy = BREP.copy(body)
    if not BREP.transform(copy, matrix):
        raise RuntimeError('Fusion could not transform a solid')
    return copy

def translation(dx, dy, dz):
    m = core.Matrix3D.create()
    m.translation = VEC(dx/10, dy/10, dz/10)
    return m

def rounded(x, y, width, depth, low, high, r):
    w, d = width/2, depth/2
    blank = box(x-w+r, x+w-r, y-d, y+d, low, high)
    union(blank, box(x-w, x+w, y-d+r, y+d-r, low, high))
    for sx in (-1, 1):
        for sy in (-1, 1):
            union(blank, vertical(x+sx*(w-r), y+sy*(d-r), low, high, r))
    return blank

def hexagon(x, y, z, lo, hi, across, axis):
    r = across/sqrt(3) + .02
    blank = vertical(x,y,lo,hi,r) if axis == 'Z' else lateral(x,lo,hi,z,r)
    for deg in (0, 60, 120):
        a = deg*pi/180
        normal = VEC(cos(a),sin(a),0) if axis == 'Z' else VEC(cos(a),0,sin(a))
        parallel = VEC(0,0,1) if axis == 'Z' else VEC(0,1,0)
        center = point(x,y,(lo+hi)/2) if axis == 'Z' else point(x,(lo+hi)/2,z)
        cutter = BREP.createBox(core.OrientedBoundingBox3D.create(center, normal, parallel,
                                 across/10, (hi-lo+.1)/10, across/5))
        operation(blank, cutter, fusion.BooleanTypes.IntersectionBooleanType)
    return blank

def screw(x, y, z, axis, start, direction, length):
    tip = start + direction*length
    top = start - direction*2
    socket = start - direction*.9
    floor = top - direction*.02
    if axis == 'Z':
        body = vertical(x,y,*sorted((start,tip)),.98)
        union(body, vertical(x,y,*sorted((start,top)),1.90))
    else:
        body = lateral(x,*sorted((start,tip)),z,.98)
        union(body, lateral(x,*sorted((start,top)),z,1.90))
    return subtract(body, hexagon(x,y,z,*sorted((floor,socket)),1.5,axis))

def nut(x, y, z, lo, axis):
    hole = vertical(x,y,lo-.1,lo+1.7,.99) if axis == 'Z' else lateral(x,lo-.1,lo+1.7,z,.99)
    return subtract(hexagon(x,y,z,lo,lo+1.6,4,axis), hole)

def emit_path(path, radius):
    """Use tangent sections with spherical joins at the measured wire gauge."""
    first = cylinder(path[0], path[1], radius)
    for p,q in zip(path[1:-1], path[2:]):
        union(first, BREP.createSphere(point(*p),(radius+.004)/10), cylinder(p,q,radius))
    return first

def bezier(a, b, c, d, segments=8):
    def sample(t):
        u = 1-t
        return tuple(u**3*p+3*u*u*t*q+3*u*t*t*r+t**3*s for p,q,r,s in zip(a,b,c,d))
    return [sample(i/segments) for i in range(segments+1)]

def lower_routes(x, s, board_site):
    direction = 1 if x == 65 else -1
    y = s * 10.55
    for number in ('1','2'):
        px, py = board_site['pads'][number]['at']
        sign = 1 if py > y else -1
        # Stock exits and bend are provisional gauges pending a detector sample.
        lead_y = y+sign*2.5
        start_x = x+7.4*direction
        z = 9.25
        radius = 1.4
        tangent_x = start_x+.26*direction
        leg_x = tangent_x+direction*radius
        arc = [(tangent_x+direction*radius*sin(a*pi/16),lead_y,
                z-radius*(1-cos(a*pi/16))) for a in range(9)]
        end_y = lead_y
        transition = bezier((leg_x,end_y,7.85),(leg_x,end_y,5.8),
                            (px,py,4.5),(px,py,3.0))
        jacket = [(start_x,lead_y,z)] + arc + transition[1:] + [(px,py,.35)]
        bare = [(px,py,.38),(px,py,-2.12)]
        yield number, jacket, bare

def upper_routes(x, s, board_site):
    cy, plane = s*10.55, 30.15
    center = board_site['at'][0]
    # Observed side is the manufacturer's bottom view. The keyed tab is opposite G,
    # on the A side. A and K remain ordered left to right on all four PCB footprints.
    for number, dx, dy, height in (('1',-2.55,0,32.08),('2',0,2.55,32.26),('3',2.55,0,32.08)):
        px, pz = board_site['pads'][number]['at']
        start = (x+dx,cy+dy,plane)
        tangent = (x+dx,cy+dy,plane+.32)
        landing = (px,s*3.55,height)
        curve = bezier(tangent,(x+dx,cy+dy,height+.45),
                       (px,s*5.50,height),landing)
        end = (px,s*1.19,pz)
        approach = bezier(landing,(px,s*2.95,height),(px,s*1.95,pz),end,5)
        yield number, [start]+curve+approach[1:]+[(px,-s*1.16,pz)]

def lower_bracket():
    b = box(54.8,95.2,3.14,5.05,2.65,6.45)
    for x,tx,jx in zip(BOARD_FIXINGS,TOWER_FEET,TOWER_JOINTS):
        for s in (-1,1):
            union(b, rounded(x,s*4.1,5.40,4.65,0,6.45,.8),
                  rounded(tx,s*10.5,5.25,5.1,0,6.45,1.05),
                  sidebox(s,min(x,tx)-1.8,max(x,tx)+1.8,4.3,11.0,4.10,6.45),
                  rounded(jx,s*13.8,5.50,5.30,3.85,6.45,1),
                  sidebox(s,min(tx,jx)-1.6,max(tx,jx)+1.6,10.2,14.25,4.85,6.45))
        union(b, box(x-1.95,x+1.95,-4.1,4.1,1.55,6.45))
        subtract(b,box(x-2.8,x+2.8,-1.12,1.12,2.38,6.5))
    for x in LOWER_FIXINGS:
        union(b,box(x-2.85,x+2.85,.8,4.6,2.6,6.45))
        subtract(b,lateral(x,.73,4.8,4.55,1.12),
                 hexagon(x,0,4.55,3.37,5.18,4.31,'Y'),
                 box(x-2.17,x+2.17,3.37,5.19,4.65,6.6))
    # Avoid C73 and R76, preserving a continuous 2.1 mm thick spine above them.
    subtract(b,box(79.7,88.25,2.9,5.2,2.4,4.31))
    for x,jx,tx in zip(BOARD_FIXINGS,TOWER_JOINTS,TOWER_FEET):
        for s in (-1,1):
            for bx,by in ((x,s*4.1),(tx,s*10.5)):
                subtract(b,vertical(bx,by,-.1,6.62,1.13),
                         hexagon(bx,by,0,4.48,6.6,4.33,'Z'))
            jy=s*13.8
            subtract(b,vertical(jx,jy,4.18,6.60,1.12),
                     hexagon(jx,jy,0,4.38,6.01,4.33,'Z'),
                     sidebox(s,jx-2.18,jx+2.18,13.78,17,4.38,6.02))
    return b

def station_number(x, side):
    return 1 + 2 * (x == 85) + (side > 0)

def station_profile(number):
    # All coordinates are in the viewer's face plane with Z pointing up.
    bars = {
        'a': (-2.46,-.70,.77,1.34), 'b': (-1.26,-.70,-.07,1.34),
        'c': (-1.26,-.70,-1.34,.07), 'd': (-2.46,-.70,-1.34,-.77),
        'e': (-2.46,-1.90,-1.34,.07), 'f': (-2.46,-1.90,-.07,1.34),
        'g': (-2.46,-.70,-.285,.285),
    }
    strokes = ('bc','abged','abgcd','fgbc')[number-1]
    shapes = [bars[key] for key in strokes]
    if number == 1:
        shapes.extend(((-1.87,-1.01,.77,1.34),(-1.88,-.58,-1.34,-.77)))
    # Same two-by-two key as the PCB, read upright on either outer wall.
    left,right,bottom,top,mid = -.12,2.58,-1.35,1.35,1.23
    edge, split = .52,.45
    shapes.extend(((left,left+edge,bottom,top),(right-edge,right,bottom,top),
                   (left,right,bottom,bottom+edge),(left,right,top-edge,top),
                   (mid-split/2,mid+split/2,bottom,top),(left,right,-split/2,split/2)))
    columns=((left,mid+split/2),(mid-split/2,right))
    rows=((-split/2,top),(bottom,split/2))
    shapes.append((*columns[(number-1)%2],*rows[(number-1)//2]))
    return shapes

def raise_station_mark(body, x, side, z, outer):
    number=station_number(x,side)
    relief=.52
    q=1/sqrt(2)
    for a,b,c,d in station_profile(number):
        xmin,xmax=sorted((x-side*a,x-side*b))
        # Both edges taper at 45 degrees outward. The drawer prints upright
        # and the tower inverted, so neither part starts an unsupported shelf.
        feature=sidebox(side,xmin,xmax,outer-.055,outer+relief,z+c-.04,z+d+.04)
        for edge,end in ((c,-1),(d,1)):
            center=point((xmin+xmax)/2,side*(outer+2*q),z+edge+end*2*q)
            plane=BREP.createBox(core.OrientedBoundingBox3D.create(
                center,VEC(1,0,0),VEC(0,side*q,end*q),.5,.4,1.0))
            subtract(feature,plane)
        union(body,feature)
    return body

def station_key(x,s):
    return x+(-5.75,-2.10,2.10,5.75)[station_number(x,s)-1]

def tower(s, upper_data):
    b = sidebox(s,51.1,98.9,3.5,19.4,8.08,33.82)
    # The vertical end cheeks are supported by the bracket. The lengthwise web
    # provides the uninterrupted optical split between stations.
    for x in (65,85):
        subtract(b,sidebox(s,x-8.78,x+8.78,4.43,18.35,10.25,34.00))
        d = 1 if x == 65 else -1
        floor_pocket = sorted((x-7.09*d, x+7.72*d))
        subtract(b,sidebox(s,*floor_pocket,4.46,16.67,8.87,10.26))
        a,c = sorted((x+7.00*d,x+9.52*d))
        for offs in (-2.5,2.5):
            yy = s*10.55+offs
            subtract(b,box(a,c,yy-.60,yy+.60,7.9,10.04))
        # Side insertion of the coupon. Mouth step also captures the opaque plug.
        subtract(b,sidebox(s,x-8.48,x+8.48,17.91,20,12.16,22.39),
                 sidebox(s,x-8.74,x+8.74,18.85,19.55,11.73,22.83))
        key=station_key(x,s)
        subtract(b,sidebox(s,key-1.18,key+1.18,18.82,19.57,22.68,23.43))
        raise_station_mark(b,x,s,26.15,19.4)
        for k in (-1,1):
            x0,x1=sorted((x+k*7.96,x+k*8.80))
            union(b,sidebox(s,x0,x1,4.42,18.39,11.22,12.17))
        # Detector decks load from the top and land on four ledges.
        for k in (-1,1):
            x0,x1=sorted((x+k*7.38,x+k*8.80))
            union(b,sidebox(s,x0,x1,5.47,16.67,26.7,27.76))
        mount=upper_data[1+((x==85)*2)+(s==1)]
        center=mount['at'][0]
        subtract(b,sidebox(s,center-2.63,center+2.63,2.7,5.38,31.27,35))
        # Shallow outer relief avoids component/lead envelopes on the facing PCB.
        for xx in (x-4.5*s,):
            subtract(b,sidebox(s,xx-5.4,xx+5.4,3.29,3.88,22.35,35.0))
    if s<0:
        for xx in (52.6,97.4):
            subtract(b,sidebox(s,xx-.64,xx+.64,18.90,19.47,8.04,8.55))
    if s>0:
        subtract(b,sidebox(s,51.06,52.80,3.4,5.22,24.48,34.10),
                 sidebox(s,98.31,99.0,3.4,5.22,24.48,34.10))
    for x in TOWER_JOINTS:
        union(b,rounded(x,s*13.8,5.08,4.88,6.45,8.23,.74))
        subtract(b,vertical(x,s*13.8,6.40,35,1.12),
                 vertical(x,s*13.8,8.25,35,2.13))
    return b

def lower_retainer(x,s):
    y=s*10.55
    d=1 if x==65 else -1
    blank=box(x-6.94,x+6.94,y-6.05,y+6.05,10.16,10.99)
    subtract(blank,box(x-5.08,x+5.08,y-5.08,y+5.08,10.0,11.2),
             box(*sorted((x+6.0*d,x+7.1*d)),y-4.35,y+4.35,10.10,11.1))
    for dx in (-6.48,6.48):
        for dy in (-5.35,5.35):
            union(blank,box(x+dx-.31,x+dx+.31,y+dy-.31,y+dy+.31,10.90,12.16))
    return blank

def upper_seat(x,s):
    y=s*10.55
    blank=sidebox(s,x-8.53,x+8.53,4.55,18.17,27.76,29.00)
    subtract(blank,vertical(x,y,27.6,29.12,4.32))
    # Capture the tab with one pair of stops on the manufacturer bottom view.
    q=1/sqrt(2)
    for side in (-1,1):
        radial,tangent=5.10,side*.89
        center=point(x-radial*q+tangent*q,y-radial*q-tangent*q,29.38)
        stop=BREP.createBox(core.OrientedBoundingBox3D.create(
            center,VEC(-q,-q,0),VEC(q,-q,0),.112,.022,.087))
        union(blank,stop)
    # Through openings clear the assembly and tool reservations at the corners.
    for sx in (-1,1):
        for sy in (-1,1):
            cx,cy=x+sx*5.78,y+sy*4.30
            subtract(blank,rounded(cx,cy,1.90,3.3,27.6,29.13,.35))
    return blank

def upper_lid(x,s,roof=.40, trial=False):
    y=s*10.55
    high=35.2
    xmin,xmax=(51.27,74.89) if x==65 else (75.11,98.73)
    if trial:
        xmin,xmax=x-7.35,x+7.35
    blank=sidebox(s,xmin,xmax,3.56 if not trial else 3.85,19.33 if not trial else 17.25,33.82,high)
    subtract(blank,vertical(x,y,33.7,high-roof,3.38))
    if trial:
        return blank
    # Clear the registered sloping host roof while retaining the outer rim.
    q=1/sqrt(2)
    bevel=BREP.createBox(core.OrientedBoundingBox3D.create(
        point(x,s*(18.69+4*q),high+4*q),VEC(1,0,0),VEC(0,s*q,q),3.1,.8,1.7))
    subtract(blank,bevel)
    if s>0 and x==65:
        # The restraint leg passes this outside corner during its offset drop.
        subtract(blank,sidebox(s,51.19,52.08,3.43,5.55,30,35.4))
    # A relieved peripheral skirt overlaps the tower wall.
    union(blank,sidebox(s,x-8.52,x+8.52,17.64,18.20,33.03,33.89))
    for k in (-1,1):
        ax,bx=sorted((x+k*8.12,x+k*8.52))
        union(blank,sidebox(s,ax,bx,5.72,18.19,32.91,33.88))
    for sign in (-1,1):
        # Preload only near the flange edge, leaving the lead roots untouched.
        u=x+sign*4.31
        union(blank,box(u-.32,u+.32,y-.63,y+.63,30.20,33.9))
    return blank

def coupon(x,s,thickness):
    y=s*10.55
    height=12.38+thickness+.97
    if thickness == 0:
        height=21.74
    b=sidebox(s,x-8.21,x+8.21,4.61,19.02,12.31,13.03)
    subtract(b,box(x-6.28,x+6.28,y-6.0,y+6.0,12.18,13.14))
    for k in (-1,1):
        a,c=sorted((x+k*7.82,x+k*8.21))
        union(b,sidebox(s,a,c,4.62,18.91,12.94,min(height,22.1)))
    # The deeper step enters first. The outer stop is wider and closes the seam.
    union(b,sidebox(s,x-8.21,x+8.21,17.91,19.07,12.29,22.26),
          sidebox(s,x-8.63,x+8.63,18.96,19.26,12.31,22.67),
          sidebox(s,x-3.2,x+3.2,19.23,20.15,15.33,19.18))
    key=station_key(x,s)
    union(b,sidebox(s,key-.88,key+.88,18.98,19.22,22.54,23.21))
    return raise_station_mark(b,x,s,17.24,20.15)

def restraint():
    b=box(49.7,101.6,-1.36,1.54,37.04,38.22)
    for x,x0,x1 in ((50,48.35,54.28),(101,96.52,102.9)):
        union(b,box(x0,x1,-8.05,8.05,37.04,38.22),
              rounded(x,2.82,3.65,3.30,26.92,37.16,.63),
              box(x-1.74,x+1.74,.84,3.81,24.58,28.24))
        for s in (-1,1):
            union(b,sidebox(s,x0,x1,5.82,7.99,35.39,37.09))
        subtract(b,lateral(x,.66,4.57,27,1.10),
                 hexagon(x,0,27,3.02,4.72,4.31,'Y'),
                 box(x-2.17,x+2.17,3.02,4.76,27.10,29.59))
        # Retain the upright land while relieving nearby package and lid envelopes.
        subtract(b,box(x-1.9,x+1.9,.73,2.52,29.63,36.7),
                 box(x-2.0,x+2.0,3.49,4.65,29.75,35.31))
    return b

def shutter():
    b=box(51.35,98.65,-19.4,-18.42,4.72,7.98)
    union(b,box(51.35,98.65,-19.72,-19.48,7.56,8.55),
          box(51.35,98.65,-19.60,-19.23,7.63,7.98))
    for x in (52.6,97.4):
        union(b,box(x-.45,x+.45,-19.61,-19.02,7.76,8.40))
    return b

def upper_exit(x,s,paths):
    mid=x+4.5*s
    lower=sidebox(s,mid-2.54,mid+2.54,3.5,4.43,31.37,32.30)
    upper=sidebox(s,mid-2.54,mid+2.54,3.5,4.43,32.30,33.76)
    # Both halves carry the same outboard adhesive face. The inboard step
    # remains behind it so a lifted tape edge cannot see into the chamber.
    union(lower,sidebox(s,mid-2.54,mid+2.54,3.24,3.52,31.42,32.30))
    union(upper,sidebox(s,mid-2.54,mid+2.54,3.24,3.52,32.30,33.76),
          sidebox(s,mid-2.54,mid+2.54,4.40,4.84,32.40,33.71))
    tape=sidebox(s,mid-2.46,mid+2.46,3.12,3.23,31.47,33.70)
    for _,path in paths:
        gauge=emit_path(path,.286)
        subtract(lower,gauge)
        subtract(upper,gauge)
        subtract(tape,emit_path(path,.225))
    return lower,upper,tape

def lower_exit(x,s,paths):
    d=1 if x==65 else -1
    center=x+9.06*d
    y=s*10.55
    a,b=sorted((x+6.91*d,x+9.61*d))
    parts=[]
    for lo,hi in ((a,center),(center,b)):
        part=box(lo,hi,y-3.82,y+3.82,7.11,8.02)
        for _,path,_ in paths:
            subtract(part,emit_path(path,.435))
        parts.append(part)
    tape=box(a,b,y-3.76,y+3.76,6.97,7.09)
    for _,path,_ in paths:
        subtract(tape,emit_path(path,.373))
    return *parts,tape

def detector_upper(x,s):
    y=s*10.55
    can=vertical(x,y,26.65,29,4.15)
    flange=vertical(x,y,29,30.15,4.55)
    # A 10.2 mm span measured across the flange and its tab puts the tab tip
    # at radius 5.65 mm, 45 degrees from the A lead.
    q=1/sqrt(2)
    tab=BREP.createBox(core.OrientedBoundingBox3D.create(
        point(x-4.99*q,y-4.99*q,29.50),VEC(-q,-q,0),VEC(q,-q,0),.132,.126,.10))
    union(can,flange,tab)
    subtract(can,box(x-1.8,x+1.8,y-1.8,y+1.8,26.56,26.76))
    glass=box(x-1.8,x+1.8,y-1.8,y+1.8,26.75,26.77)
    return can,glass

def detector_lower(x,s):
    y=s*10.55
    d=1 if x==65 else -1
    substrate=box(x+.8*d-6.6,x+.8*d+6.6,y-5.7,y+5.7,8.9,9.5)
    package=box(x+.8*d-6.6,x+.8*d+6.6,y-5.7,y+5.7,9.5,10.1)
    subtract(package,box(x-5,x+5,y-5,y+5,10.08,10.2))
    face=box(x-5,x+5,y-5,y+5,10.08,10.10)
    return union(substrate,package),face
