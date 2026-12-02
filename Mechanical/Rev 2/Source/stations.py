"""V6 bottom loaded tower and detector frame geometry. All values are mm."""
from math import sqrt

from geometry import (BREP, VEC, STATIONS, TOWER_JOINTS, box, sidebox, point, core,
                      vertical, lateral, hexagon, rounded, subtract, union,
                      emit_path, raise_station_mark, station_number, station_profile)

CHAMBER_HALF=9.1
CHAMBER_IN=4.36
CHAMBER_OUT=18.52
SHELL_OUT=19.66
ROOF_TOP=35.20
ROOF_RIM_Z=33.82
ROOF_SKIN=.40
FRAME_FLOOR=8.895
FRAME_Y=(4.54,18.30)
COUPON_Z=13.03
COUPON_SIZE=(14.60,12.85)
COUPON_CENTER=11.25
FDS1010_INSERT_OD=3.22

def lead_end(x):
    return 1 if x==65 else -1

def ears(x):
    """Two staggered screws capture the coupon yoke and station frame to its shell."""
    d=lead_end(x)
    return ((x-d*6.80,10.52),(x+d*6.16,23.89))

def lock_axis(x):
    return x+lead_end(x)*6.96,16.35

def side_bore(s,x,y0,y1,z,r):
    return lateral(x,*sorted((s*y0,s*y1)),z,r)

def tower(s):
    shell=sidebox(s,51.1,98.9,3.50,SHELL_OUT,7.83,ROOF_TOP)
    q=1/sqrt(2)
    roof_cut=BREP.createBox(core.OrientedBoundingBox3D.create(
        point(75,s*(18.69+4*q),ROOF_TOP+4*q),VEC(1,0,0),VEC(0,s*q,q),5.1,.8,1.7))
    subtract(shell,roof_cut)
    for _,x,side,_ in STATIONS:
        if s!=side:
            continue
        subtract(shell,sidebox(s,x-CHAMBER_HALF,x+CHAMBER_HALF,CHAMBER_IN,CHAMBER_OUT,7.72,ROOF_RIM_Z),
                 vertical(x,s*10.55,ROOF_RIM_Z-.02,ROOF_TOP-ROOF_SKIN,3.38))
        # The outboard rib stops the coupon and keys the frame during bottom insertion.
        union(shell,sidebox(s,x-1.80,x+1.80,17.845,18.60,7.83,33.84))
        # Two roof fingers restrain the outer lip of the upper detector flange.
        for end in (-1,1):
            xx=x+end*2.82
            union(shell,sidebox(s,xx-.38,xx+.38,13.40,14.06,30.24,33.84))
        # The open underside and the inner guide let the shell pass around the wired frame.
        d=lead_end(x)
        edge=sorted((x+7.20*d,x+9.55*d))
        for yy in (8.05,13.05):
            subtract(shell,sidebox(s,*edge,yy-.71,yy+.71,7.72,9.86))
        lead_exit=sorted((x+8.75*d,x+9.72*d))
        subtract(shell,sidebox(s,*lead_exit,6.53,14.57,7.71,8.13))
        mid=x+s*4.5
        subtract(shell,sidebox(s,mid-2.98,mid+2.98,3.40,4.50,7.71,33.79))
        # Local shell wall with round clearance. Screw heads stay within the host side envelope.
        for i,(xx,z) in enumerate(ears(x)):
            seat=19.04 if i==0 else 18.62
            subtract(shell,side_bore(s,xx,18.40,19.76,z,1.10),
                     side_bore(s,xx,seat,19.76,z,1.98))
        raise_station_mark(shell,x,s,26.85,SHELL_OUT)
    if s>0:
        subtract(shell,sidebox(s,51.06,52.80,3.4,5.22,24.48,34.10),
                 sidebox(s,98.31,99.0,3.4,5.22,24.48,34.10),
                 sidebox(s,51.08,52.09,3.40,5.58,33.81,35.29))
    if s<0:
        subtract(shell,sidebox(s,51.02,99.02,18.39,19.80,7.70,8.02),
                 sidebox(s,51.32,98.68,19.45,19.81,7.98,8.62))
        for x in (52.6,97.4):
            subtract(shell,sidebox(s,x-.64,x+.64,18.86,19.69,7.93,8.60))
    for x in TOWER_JOINTS:
        foot=rounded(x,s*13.8,5.08,4.88,6.45,8.25,.74)
        relief=(55.97,56.40) if x<75 else (93.50,94.03)
        subtract(foot,sidebox(s,*relief,11.10,16.50,6.30,8.30))
        union(shell,foot)
        subtract(shell,vertical(x,s*13.8,6.40,36,1.12),
                 vertical(x,s*13.8,8.25,36,2.13))
    return shell

def frame(x,s,lower_path):
    y=s*10.55
    d=lead_end(x)
    cx=x+d*.8
    # The bottom panel slides with the frame. Its shoulder closes the tower opening.
    b=sidebox(s,x-8.64,x+8.64,*FRAME_Y,8.08,FRAME_FLOOR)
    for p,q in ((x-8.89,x-8.03),(x+8.03,x+8.89)):
        union(b,sidebox(s,p,q,4.54,17.95,8.80,33.58))
    center=x+s*4.5
    # Inside baffle overlaps the inner wall slot. The split lead comb closes its top.
    union(b,sidebox(s,max(x-8.89,center-3.38),min(x+8.89,center+3.38),4.54,4.78,8.83,31.37))
    # Flange loads from above and only bears on the TO-5 outer flange.
    deck=sidebox(s,x-8.89,x+8.89,4.54,18.10,27.78,29.0)
    subtract(deck,vertical(x,y,27.64,29.15,4.32))
    union(b,deck)
    k=1/sqrt(2)
    for side in (-1,1):
        radial,tangent=5.10,side*.89
        center_p=point(x-radial*k+tangent*k,y-radial*k-tangent*k,29.38)
        union(b,BREP.createBox(core.OrientedBoundingBox3D.create(
            center_p,VEC(-k,-k,0),VEC(k,-k,0),.112,.022,.087)))
    # Ceramic enters from the exterior side before the leads are formed.
    for sign in (-1,1):
        p,q=sorted((cx+sign*6.76,cx+sign*7.12))
        # Do not put a rail across either wire exit or stretch a retaining lip over the active area.
        for yy0,yy1 in ((5.00,7.14),(8.68,12.42),(13.96,14.70)) if sign==d else ((5.00,16.22),):
            union(b,sidebox(s,p,q,yy0,yy1,8.83,10.48))
            a,c=sorted((cx+sign*6.31,cx+sign*7.10))
            union(b,sidebox(s,a,c,yy0,yy1,10.225,10.48))
            if sign==d:
                a,c=sorted((cx+sign*6.93,x+sign*8.17))
                union(b,sidebox(s,a,c,yy0,yy1,9.90,10.48))
    # Rear stop contacts the inactive ceramic perimeter, and captures no part of the window.
    union(b,sidebox(s,cx-6.65,cx+6.65,4.56,4.76,8.83,9.37))
    # Carrier lands on two side supports. The opening remains clear over the 10 x 10 sensing area.
    for k in (-1,1):
        a,c=sorted((x+k*7.40,x+k*8.16))
        union(b,sidebox(s,a,c,5.06,17.42,11.29,12.18))
    # Edge capture for the sliding keeper. The screw acts on the keeper and never on ceramic.
    for k in (-1,1):
        a,c=sorted((x+k*7.80,x+k*8.89))
        union(b,sidebox(s,a,c,16.23,18.12,8.83,10.87))
        a,c=sorted((x+k*7.63,x+k*8.89))
        union(b,sidebox(s,a,c,16.24,18.15,10.57,10.87))
    for k in (-1,1):
        a,c=sorted((x+k*7.60,x+k*8.47))
        subtract(b,sidebox(s,a,c,16.26,18.36,9.02,10.53))
    for xx,z in ears(x):
        subtract(b,sidebox(s,xx-2.54,xx+2.54,15.72,18.55,z-2.92,z+2.77))
    xx,yy=lock_axis(x)
    union(b,rounded(xx,s*yy,3.52,3.72,6.18,8.90,.40))
    subtract(b,vertical(xx,s*yy,10.11,12.44,2.01),
             vertical(xx,s*yy,8.90,10.24,1.13),
             vertical(xx,s*yy,6.38,9.04,FDS1010_INSERT_OD/2),
             vertical(xx,s*yy,6.07,6.47,1.06))
    # The preformed ceramic and straight leads approach the frame laterally.
    entry=sorted((x+7.39*d,x+9.0*d))
    subtract(b,sidebox(s,*entry,7.58,18.53,8.77,9.79),
             sidebox(s,x-1.94,x+1.94,17.72,18.57,7.97,33.66))
    for _,jacket,bare in lower_path:
        subtract(b,emit_path(jacket,.48),emit_path(bare,.22))
    return b

def lock(x,s):
    xx,yy=lock_axis(x)
    # Center finger pushes on the ceramic rear margin, while two tongues slide under the side lips.
    d=lead_end(x)
    lo,hi=sorted((x-d*3.15,x+d*8.13))
    b=sidebox(s,lo,hi,16.49,17.92,9.08,10.22)
    lo,hi=sorted((x-d*3.10,x+d*5.47))
    union(b,sidebox(s,lo,hi,16.34,16.63,9.08,9.63),
          sidebox(s,max(x-8.20,xx-1.38),min(x+8.20,xx+1.38),16.36,17.18,9.51,10.22))
    # A closed eye above the ceramic edge prevents the tightened screw from slipping out.
    union(b,vertical(xx,s*yy,10.125,10.47,1.48))
    subtract(b,vertical(xx,s*yy,9.00,10.53,1.10),
             sidebox(s,x-1.94,x+1.94,17.72,18.55,9.02,10.26))
    return b

def insert(x,s):
    xx,y=lock_axis(x)
    b=vertical(xx,s*y,6.44,9.04,FDS1010_INSERT_OD/2)
    return subtract(b,vertical(xx,s*y,6.34,9.19,.99))

def coupon_blank(x,s,t):
    return rounded(x,s*COUPON_CENTER,*COUPON_SIZE,COUPON_Z,COUPON_Z+t,.68)

def yoke(x,s,t):
    # Bottom ring retains mount height. Flat broad rails bear on the coupon perimeter.
    b=sidebox(s,x-7.96,x+7.96,4.78,18.18,12.18,13.03)
    subtract(b,box(x-6.52,x+6.52,s*10.55-5.75,s*10.55+5.75,12.04,13.15))
    # Small recess over the detector keeper screw head.
    xx,yy=lock_axis(x)
    subtract(b,vertical(xx,s*yy,9.98,12.49,2.05))
    # The two straight side posts key the coupon and link both screw ears to the ring.
    union(b,sidebox(s,x-7.96,x-7.46,5.02,18.19,12.69,24.83),
          sidebox(s,x+7.46,x+7.96,5.02,18.19,12.69,24.83))
    for i,(xx,z) in enumerate(ears(x)):
        x0,x1=max(x-8.94,xx-2.38),min(x+8.94,xx+2.38)
        union(b,sidebox(s,x0,x1,16.34 if i==0 else 15.85,18.39,z-(2.85 if i==0 else 2.43),z+(2.46 if i==0 else 2.64)))
    if t:
        # The coupon slides between the bottom rim and two lips over its inactive margin.
        cap=COUPON_Z+t+.18
        for sign in (-1,1):
            lo,hi=sorted((x+sign*6.72,x+sign*7.78))
            union(b,sidebox(s,lo,hi,5.28,16.90,cap,cap+.55))
        # Inboard end stop closes the coupon guide.
        union(b,sidebox(s,x-7.96,x+7.96,4.78,4.825,12.63,14.07))
    for xx,z in ears(x):
        p,q=sorted((s*16.27,s*17.98))
        subtract(b,side_bore(s,xx,15.56,18.60,z,1.15),
                 hexagon(xx,0,z,p,q,4.30,'Y'))
        # Nut seats from the end of the ear before sliding the frame into the tower.
        pickup=sorted((xx,xx+(-1 if xx<x else 1)*2.51))
        bottom,top=sorted((s*16.27,s*17.98))
        subtract(b,box(*pickup,bottom,top,z-2.37,z+2.37))
    # Recess the matching station and quadrant into a pad above the tallest coupon.
    d=lead_end(x)
    lo,hi=sorted((x-d*7.97,x-d*6.94))
    union(b,sidebox(s,lo,hi,7.58,13.47,22.20,25.20))
    for a,c,u,v in station_profile(station_number(x,s)):
        y0,y1=sorted((s*10.55-d*a,s*10.55-d*c))
        x0,x1=sorted((x-d*8.01,x-d*7.73))
        subtract(b,box(x0,x1,y0,y1,23.70+u,23.70+v))
    # The shell key closes the loading side once the populated frame slides home.
    subtract(b,sidebox(s,x-1.94,x+1.94,17.72,18.57,7.52,27.1))
    return b
