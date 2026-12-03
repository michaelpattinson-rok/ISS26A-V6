"""Fusion solids for a reversible Rev 3 wire seal and station 1 spacing trial."""
from math import cos, pi, sqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIT = HERE.parent
MECH = FIT.parents[1]
REV = MECH / 'Rev 3'
sys.dont_write_bytecode = True
sys.path[:0] = [str(REV/'Source'), str(MECH/'Rev 2 M2.5'/'Source'), str(MECH/'Rev 1'/'Source')]
import geometry as g
import hardware25 as hw
import optics as rev
import build as export
import printmesh3

COPY = g.BREP.copy
NAME = 'Rev 3 underside seal and station 1 spacing trial'
PRINT = FIT/'Print'
WORK = FIT/'.work'


def make_seal(frame, cap, x, side, jackets):
    """The fixed shelves open toward the cap; the removable tongue opens toward the frame."""
    d = rev.previous.lead_end(x)
    cy = side*rev.Y

    def block(u0, u1, v0, v1, z0, z1):
        return g.box(*sorted((x+d*u0, x+d*u1)), cy+v0, cy+v1, z0, z1)

    web = block(6.81, 7.41, -3.82, 3.82, 2.45, 7.27)
    g.union(web, block(6.81, 8.16, -3.82, 3.82, 2.45, 3.15),
            block(6.81, 8.94, -3.82, 3.82, 4.65, 5.37),
            block(6.81, 8.90, -3.82, 3.82, 6.57, 7.16))
    for sign in (-1, 1):
        v0, v1 = sorted((sign*3.80, sign*4.38))
        g.union(web, block(6.81, 9.86, v0, v1, 2.45, 7.10))
    shoe = block(7.61, 9.61, -3.58, 3.58, 5.57, 6.37)
    g.union(shoe, block(9.12, 9.61, -3.58, 3.58, 2.45, 7.29),
            block(7.61, 9.61, -3.58, 3.58, 3.35, 4.05),
            block(8.26, 9.61, -3.58, 3.58, 2.45, 3.15))
    tape = block(6.82, 9.73, -3.56, 3.56, 2.32, 2.44)
    g.union(tape, block(9.61, 9.73, -3.56, 3.56, 2.32, 7.78))

    for path in jackets:
        # The actual jacket is circular. Open a lateral mouth from the round
        # relief in each shelf so unsoldered wires never have to be threaded.
        guide = g.emit_path(path, .49)
        g.subtract(web,guide)
        g.subtract(shoe,guide)
        g.subtract(tape,g.emit_path(path,.373))
        for z0,z1,body,opens_out in ((4.64,5.38,web,True),(6.56,7.28,web,True),
                                     (5.56,7.30,shoe,False),(3.34,4.06,shoe,False)):
            points = [p for p in path if z0 <= p[2] <= z1]
            for a,b in zip(path,path[1:]):
                for z in (z0,z1):
                    if b[2] < z < a[2]:
                        t = (z-a[2])/(b[2]-a[2])
                        points.append(tuple(v+t*(w-v) for v,w in zip(a,b)))
            us = [d*(p[0]-x) for p in points]
            vs = [p[1]-cy for p in points]
            u0,u1 = (min(us),10.1) if opens_out else (6.5,max(us))
            g.subtract(body,block(u0,u1,min(vs)-.50,max(vs)+.50,z0,z1))
    g.union(frame,web)
    g.union(cap,shoe)
    return tape


def reduced_frame(frame, x, side):
    """Drop the upper bearing and indexing rails; retain the original fork screw stack."""
    y = side*rev.Y
    ax,ay,_,nut = rev.axes(x)['Fork']
    relief = g.box(x-9.02,x+9.02,y-6.1,y+6.1,22.65,26.04)
    g.subtract(relief,g.rounded(ax,side*ay,5.64,5.55,21.95,26.37,.57))
    for k in (-1,1):
        center=x+k*8.32
        g.subtract(relief,g.box(center-.52,center+.52,y-.93,y+.93,22.5,26.1))
    g.subtract(frame,relief)
    seat=g.vertical(x,y,22.80,24.00,4.88)
    g.union(seat,g.box(x-8.81,x+8.81,y-.80,y+.80,22.80,24.00))
    g.subtract(seat,g.vertical(x,y,22.72,24.10,4.26))
    q=1/sqrt(2)
    for k in (-1,1):
        a=(x-4.55*q+k*.94*q,y+4.55*q+k*.94*q)
        b=(x-5.7*q+k*.94*q,y+5.7*q+k*.94*q)
        g.union(seat,rev.beam(a,b,.43,23.37,24.85))
    g.subtract(seat,g.vertical(x,y,24.0001,24.94,4.64),
               g.vertical(ax,side*ay,21.25,26.48,hw.BORE),
               hw.pocket(side,ax,ay,0,'Z',nut,nut+2.12),
               g.sidebox(side,ax-2.65,ax+2.65,ay-.05,ay+3.05,nut,nut+2.12))
    return g.union(frame,seat)


def reduced_fork(fork, x, side):
    y=side*rev.Y
    skirt=g.vertical(x,y,25.30,26.35,4.85)
    g.subtract(skirt,g.vertical(x,y,25.2,26.45,4.29),
               g.box(x+.75,x+5.15,y-5,y+5,25.15,26.5),
               g.box(x,x+1,y-4.27,y+4.27,25.15,26.5))
    ax,ay,_,_=rev.axes(x)['Fork']
    g.subtract(skirt,g.rounded(ax,side*ay,5.94,5.85,24.9,26.3,.57))
    return g.union(fork,skirt)


def reduced_lead(pin, path):
    """Reform the header end only. Keep the pad approach, solder tail and far case detour."""
    sx,sy,_=path[0]
    x,y=65.,-10.55
    px=path[-1][0]
    root=(sx,sy,24.)
    straight=(sx,sy,22.75)
    trough=(sx,-7.,22.18)
    knee=(px,-4.20,25.65)
    if pin=='2':
        far=(x-2.24,-12.60,22.03)
        near=(x-2.24,-8.65,22.03)
        route=[root]+g.bezier(straight,(sx,sy,22.37),(far[0],-13.10,22.03),far,8)
        route+=[near]+g.bezier(near,(near[0],-8.,22.03),(x-.70,-7.30,22.07),trough,8)[1:]
        route+=g.bezier(trough,(x+.20,-6.25,22.26),(px,-4.38,23.05),knee,8)[1:]
    elif pin=='1':
        # Move the anode outward under the header before it turns toward the board.
        # This keeps it clear of the transverse part of the guard leg.
        sidebend=(sx-.76,-9.45,22.29)
        route=[root]+g.bezier(straight,(sx,sy,22.52),(sx-.72,-10.02,22.34),sidebend,7)
        route+=g.bezier(sidebend,(sx-.85,-8.72,22.24),(sx-.58,-7.48,22.18),trough,6)[1:]
        route+=g.bezier(trough,(sx+.28,-6.41,22.18),(px,-4.38,23.05),knee,8)[1:]
    else:
        route=[root]+g.bezier(straight,(sx,sy,22.42),(sx,-7.+(sy+7.)*.38,22.18),trough,5)
        route+=g.bezier(trough,(sx,-6.10,22.18),(px,-4.38,23.05),knee,7)[1:]
    i=next(i for i,p in enumerate(path) if all(abs(a-b)<1e-5 for a,b in zip(p,knee)))
    if pin in ('2','3'):
        # Let the guard and cathode pass underneath the lowered ring before rising to the pads.
        half_width=1.35 if pin=='2' else 1.30
        route=[(x,y,z-.15*(1+cos(pi*(y+5.5)/half_width))) if abs(y+5.5)<half_width else (x,y,z)
               for x,y,z in route]
    return route+path[i+1:]


def print_part(name, solid):
    if solid.lumps.count!=1:
        raise ValueError(f'{name}: disconnected {solid.lumps.count} solids')
    vertices,faces=export.mesh(solid)
    dest=PRINT/(name+'.3mf')
    export.write_3mf(dest,name,vertices,faces,'+Z')
    origin=printmesh3.REV
    try:
        printmesh3.REV=FIT
        printmesh3.weld(dest)
    finally:
        printmesh3.REV=REV if origin==FIT else origin
