"""Bottom loaded frames, M2.5 keepers and load bearing yoke hooks in mm."""
from hardware25 import (ARM_SEAT, ARM_NUT, BORE, HEAD_CLEAR, KEEPER_NUT,
                       KEEPER_SEAT, TOWER_X, TOWER_SEAT, pocket)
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

def lead_end(x):
    return 1 if x==65 else -1

def ears(x):
    return ((x+lead_end(x)*5.72,24.55),)

def lock_axis(x):
    return x-lead_end(x)*7.32,16.40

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
        # Recess the head at a continuous outboard wall and keep its shank outside the aperture.
        for xx,z in ears(x):
            union(shell,side_bore(s,xx,17.51,19.55,z,2.89))
            subtract(shell,side_bore(s,xx,17.44,19.78,z,BORE),
                     side_bore(s,xx,ARM_SEAT,19.78,z,HEAD_CLEAR))
        xx,yy=lock_axis(x)
        subtract(shell,vertical(xx,s*yy,7.70,13.10,HEAD_CLEAR))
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
    for x in TOWER_X:
        foot=rounded(x,s*13.8,5.42,5.65,6.45,9.55,.72)
        edge=(55.93,56.17) if x<75 else (93.83,94.07)
        subtract(foot,sidebox(s,*edge,10.88,16.72,6.37,9.63))
        union(shell,foot)
        subtract(shell,vertical(x,s*13.8,6.36,36,BORE),
                 vertical(x,s*13.8,TOWER_SEAT,36,HEAD_CLEAR))
    return shell

def frame(x,s,lower_path,*,pilot=False):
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
        a,c=sorted((x+k*7.59,x+k*8.98))
        subtract(b,sidebox(s,a,c,16.20,18.36,9.02,10.53))
    for xx,z in ears(x):
        subtract(b,sidebox(s,xx-3.32,xx+3.32,12.22,18.56,z-3.34,z+3.20),
                 sidebox(s,xx-3.02,xx+3.02,17.40,18.57,z-3.02,33.81))
    a,c=sorted((x+d*8.68,x+d*7.40))
    p,q=sorted((x+d*8.69,x+d*7.42))
    subtract(b,sidebox(s,a,c,14.94,18.55,10.65,11.24),
             sidebox(s,p,q,17.44,18.55,10.67,12.93))
    xx,yy=lock_axis(x)
    # The insert is installed from underneath. Print its pilot separately from the seated envelope.
    union(b,rounded(xx,s*yy,4.50,4.55,4.64,7.65,.62),
            rounded(xx,s*(yy-.08),3.26,3.34,7.59,8.884,.48))
    relief=sorted((x+6.80*d,x+9.80*d))
    subtract(b,sidebox(s,*relief,6.5,14.45,6.87,8.06),
             vertical(xx,s*yy,4.28,10.58,BORE),
             vertical(xx,s*yy,4.59,8.91,1.85 if pilot else 2.0),
             vertical(xx,s*yy,10.105,34.10,HEAD_CLEAR))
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
    lo,hi=sorted((x-d*8.89,x+d*5.86))
    b=sidebox(s,lo,hi,16.49,18.11,9.08,10.22)
    lo,hi=sorted((x-d*3.10,x+d*5.47))
    union(b,sidebox(s,lo,hi,16.34,16.63,9.08,9.63))
    p,q=sorted((x-d*7.98,x-d*8.89))
    union(b,sidebox(s,p,q,15.26,17.46,10.15,10.23),
          vertical(xx,s*yy,10.135,KEEPER_SEAT,1.79))
    subtract(b,vertical(xx,s*yy,9.00,10.54,BORE),
             sidebox(s,x-1.94,x+1.94,17.72,18.55,9.02,10.26))
    return b

def coupon_blank(x,s,t):
    return rounded(x,s*COUPON_CENTER,*COUPON_SIZE,COUPON_Z,COUPON_Z+t,.68)

def yoke(x,s,t):
    # Bottom ring retains mount height. Flat broad rails bear on the coupon perimeter.
    b=sidebox(s,x-7.96,x+7.96,4.78,18.18,12.18,13.03)
    subtract(b,box(x-6.52,x+6.52,s*10.55-5.75,s*10.55+5.75,12.04,13.15))
    xx,yy=lock_axis(x)
    low,high=sorted((xx-HEAD_CLEAR,xx+HEAD_CLEAR))
    # The yoke passes over the keeper head from the outside.
    subtract(b,sidebox(s,low,high,4.73,19.25,12.06,12.92))
    union(b,sidebox(s,x-7.96,x-7.46,5.02,18.19,12.69,24.83),
          sidebox(s,x+7.46,x+7.96,5.02,18.19,12.69,24.83),
          sidebox(s,x-7.80,x+7.80,17.59,17.79,22.05,23.35))
    # Lower yoke arm keys beneath the frame ledge. The upper screw holds it on that ledge.
    d=lead_end(x)
    lo,hi=sorted((x+d*8.58,x+d*7.47))
    union(b,sidebox(s,lo,hi,15.05,17.84,10.75,11.19),
            sidebox(s,lo,hi,17.48,18.04,10.78,12.83))
    for xx,z in ears(x):
        lo,hi=max(x-8.95,xx-3.16),min(x+8.95,xx+3.16)
        union(b,sidebox(s,lo,hi,12.31,18.39,z-3.00,z+3.16))
    if t:
        # The coupon slides between the bottom rim and two lips over its inactive margin.
        cap=COUPON_Z+t+.18
        for sign in (-1,1):
            lo,hi=sorted((x+sign*6.72,x+sign*7.78))
            union(b,sidebox(s,lo,hi,5.28,16.90,cap,cap+.55))
        # Inboard end stop closes the coupon guide.
        union(b,sidebox(s,x-7.96,x+7.96,4.78,4.825,12.63,14.07))
    for xx,z in ears(x):
        bot,top=sorted((s*ARM_NUT,s*(ARM_NUT+2.14)))
        edge=sorted((xx,xx+(3.46 if xx>x else -3.46)))
        subtract(b,side_bore(s,xx,12.04,18.62,z,BORE),
                 pocket(s,xx,0,z,'Y',ARM_NUT,ARM_NUT+2.14),
                 box(*edge,bot,top,z-3.06,z+3.06),
                 sidebox(s,xx-3.02,xx+3.02,17.40,18.57,z-3.02,33.82))
    # Recess the matching station and quadrant into a pad above the tallest coupon.
    d=lead_end(x)
    lo,hi=sorted((x-d*7.97,x-d*6.94))
    union(b,sidebox(s,lo,hi,7.58,13.47,22.20,25.20))
    for a,c,u,v in station_profile(station_number(x,s)):
        y0,y1=sorted((s*10.55-d*a,s*10.55-d*c))
        x0,x1=sorted((x-d*8.01,x-d*7.73))
        subtract(b,box(x0,x1,y0,y1,23.70+u,23.70+v))
    # These cuts face the detector and the vertical keeper head, respectively.
    xx,yy=lock_axis(x)
    subtract(b,vertical(x,s*10.55,26.47,28.10,4.35),
             sidebox(s,xx-HEAD_CLEAR,xx+HEAD_CLEAR,4.73,19.25,12.06,12.93))
    # The shell key closes the loading side once the populated frame slides home.
    subtract(b,sidebox(s,x-1.94,x+1.94,17.72,18.57,7.52,27.1))
    return b
