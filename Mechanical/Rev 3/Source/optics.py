"""Optical and mechanical interfaces, with dimensions in millimetres."""
from math import hypot, sqrt
import adsk.core as c
import adsk.fusion as f
import geometry as g
import hardware25 as h
import stations25 as previous
from geometry import BREP, VEC, box, sidebox, vertical, rounded, union, subtract, point
from build import coordinate_system

BASE=13.03
HEADER=25.00
FACE=HEADER+3.4
Y=10.55
TOWER_X=(50.70,99.30)
TOWER_Y=11.65
T=((1,65,-1,8.3785,'PP'),(2,65,1,6.8551,'SPECTRUM HDPE'),
   (3,85,-1,7.9375,'NEAT HDPE'),(4,85,1,0.0,'EMPTY CONTROL'))
NAMES=('Sensor frame','Flange fork','Ceramic keeper','Coupon rail','Upper lead cap','Lower wire cap')

def clip(part,tool):
    return g.operation(part,tool,f.BooleanTypes.IntersectionBooleanType)

def beam(p,q,width,z0,z1):
    dx,dy=q[0]-p[0],q[1]-p[1]
    n=hypot(dx,dy)
    return BREP.createBox(c.OrientedBoundingBox3D.create(point((p[0]+q[0])/2,(p[1]+q[1])/2,(z0+z1)/2),
             VEC(dx/n,dy/n,0),VEC(-dy/n,dx/n,0),n/10,width/10,(z1-z0)/10))

def rectpoints(p,q,width):
    dx,dy=q[0]-p[0],q[1]-p[1]
    n=hypot(dx,dy)*2/width
    a,b=-dy/n,dx/n
    return [(p[0]+a,p[1]+b),(q[0]+a,q[1]+b),(q[0]-a,q[1]-b),(p[0]-a,p[1]-b)]

def sample_points(x,y):
    a,b=7.75,4.75
    return [(x+i,y+j) for i,j in ((-b,-a),(b,-a),(a,-b),(a,b),(b,a),(-b,a),(-a,b),(-a,-b))]

def leads(x,s,site):
    cy=s*Y
    for n,dx,dy in (('1',-2.55,0),('2',0,-2.55),('3',2.55,0)):
        px,pz=site['pads'][n]['at']
        sx,sy=x+dx,cy+dy
        root=(sx,sy,HEADER)
        straight=(sx,sy,HEADER-1.25)
        trough=(sx,s*7.0,22.98)
        knee=(px,s*4.20,25.65)
        crest=(px,s*3.35,31.16)
        landing=(px,s*2.35,pz)
        if n=='2' and s<0:
            # On this handed pair the grounded case exits on the far side of the can.
            # Form its low return around the active square, before turning toward the board.
            far=(x-2.24,s*12.60,22.04)
            near=(x-2.24,s*8.65,22.04)
            route=[root]+g.bezier(straight,(sx,sy,22.60),(far[0],s*13.10,22.04),far,8)
            route+=[near]+g.bezier(near,(near[0],s*8.00,22.04),(x-.70,s*7.30,22.48),trough,8)[1:]
            route+=g.bezier(trough,(x+.20,s*6.25,23.30),(px,s*4.38,23.05),knee,8)[1:]
        else:
            route=[root]+g.bezier(straight,(sx,sy,23.10),(sx,trough[1]+(sy-trough[1])*.38,22.98),trough,5)
            route+=g.bezier(trough,(trough[0],trough[1]-s*.90,22.98),(px,s*4.38,23.05),knee,7)[1:]
        route+=g.bezier(knee,(px,s*4.03,27.85),(px,s*3.52,30.25),crest,5)[1:]
        route+=g.bezier(crest,(px,s*3.23,31.83),(px,s*2.82,pz),landing,5)[1:]
        route.append((px,-s*1.16,pz))
        yield n,route

def detector(x,s):
    # The drawing specifies an 8.3 mm can, a 9.1 mm flange and a 5.8 mm circular window.
    y=s*Y
    can=vertical(x,y,HEADER,HEADER+1.15,4.55)
    union(can,vertical(x,y,HEADER+1.15,HEADER+3.5,4.15),
          beam((x-4.1/sqrt(2),y+4.1/sqrt(2)),(x-5.65/sqrt(2),y+5.65/sqrt(2)),1.26,HEADER+.15,HEADER+1.05))
    subtract(can,vertical(x,y,FACE,HEADER+3.55,2.90))
    glass=vertical(x,y,FACE,HEADER+3.47,2.9)
    return can,glass

def axes(x):
    d=previous.lead_end(x)
    return {'Frame':(x-d*10.80,6.15,9.20,3.70),
            'Fork':(x-d*7.43,10.55,27.73,22.25),
            'Keeper':(*previous.lock_axis(x),h.KEEPER_SEAT,h.KEEPER_NUT),
            'Rail':(x-d*10.50,16.50,19.53,14.05)}

def tallcorner(x,s,k,outer):
    sign=1 if outer else -1
    def pt(rad):
        return (x+k*rad,s*(Y+sign*rad))
    return pt

def lip_polygon(x,s,k,outer):
    p=tallcorner(x,s,k,outer)
    return rectpoints(p(5.91),p(6.91),2.2)

def adjust_holder(body):
    for st,x,s,_,_ in T:
        ax,ay,seat,nut=axes(x)['Frame']
        d=previous.lead_end(x)
        end=55 if x==65 else 95
        oldwell=h.TOWER_X[0 if x==65 else 1]
        newwell=TOWER_X[0 if x==65 else 1]
        union(body,rounded(oldwell,s*13.8,6.05,6.29,3.18,6.45,.73),
              rounded(newwell,s*TOWER_Y,5.96,6.20,3.18,6.45,.72),
              beam((newwell,s*TOWER_Y),(oldwell,s*13.8),4.7,4.15,6.45))
        pcb=54 if x==65 else 96
        subtract(body,vertical(pcb,s*10.5,3.13,6.59,.89),vertical(newwell,s*TOWER_Y,3.06,6.58,h.BORE),
                 h.pocket(s,newwell,TOWER_Y,0,'Z',h.TOWER_NUT,h.TOWER_NUT+2.14),
                 sidebox(s,newwell-2.66,newwell+2.66,TOWER_Y-.01,19.30,h.TOWER_NUT,h.TOWER_NUT+2.14))
        union(body,beam((end,s*7.05),(ax,s*ay),4,4.2,6.4),
              rounded(ax,s*ay,6.0,6.15,3.48,7.98,.6))
        subtract(body,vertical(ax,s*ay,3.0,8.15,h.BORE),h.pocket(s,ax,ay,0,'Z',nut,nut+2.12),
                 sidebox(s,*sorted((ax,ax-d*9.5)),ay-3.08,ay+3.08,nut,nut+2.12))
    for tx in TOWER_X:
        for side in (-1,1):
            subtract(body,vertical(tx,side*TOWER_Y,6.45,8.25,2.91))
    for xx in (58.50,91.50):
        subtract(body,sidebox(1,xx-.16,xx+.16,3.53,3.76,3.60,5.52))
    return body

def tower(s):
    b=sidebox(s,51.1,98.9,3.50,19.76,7.83,35.20)
    q=1/sqrt(2)
    subtract(b,BREP.createBox(c.OrientedBoundingBox3D.create(point(75,s*(18.69+4*q),35.2+4*q),
             VEC(1,0,0),VEC(0,s*q,q),5.1,.8,1.7)))
    for x in (65,85):
        d=previous.lead_end(x)
        # Inboard apron follows the sample edges, leaving the PCB exposed at the screw ends.
        union(b,sidebox(s,x-9.00,x+9.00,2.62,3.68,34.09,34.83))
        subtract(b,sidebox(s,x-9.15,x+9.15,2.62,19.06,7.70,34.10),
                 vertical(x,s*Y,34.03,34.80,3.48))
        ax,ay,*_=axes(x)['Frame']
        subtract(b,sidebox(s,ax-3.19,ax+3.19,ay-3.23,ay+3.23,7.70,12.02))
        ax,ay,*_=axes(x)['Fork']
        subtract(b,sidebox(s,ax-2.93,ax+2.93,ay-2.93,ay+2.93,7.70,30.40))
        ax,ay,*_=axes(x)['Rail']
        subtract(b,sidebox(s,ax-3.02,ax+3.02,ay-2.95,19.55,7.70,22.28))
        mid=x+s*4.5
        subtract(b,sidebox(s,mid-2.90,mid+2.90,1.82,2.75,7.70,33.44))
        # Lower jackets turn down into the motherboard just outside the main floor.
        for yy in (8.05,13.05):
            e=sorted((x+d*7.2,x+d*9.61))
            subtract(b,sidebox(s,*e,yy-.67,yy+.67,7.70,9.83))
        e=sorted((x+d*8.73,x+d*9.78))
        subtract(b,sidebox(s,*e,6.44,14.65,7.65,8.16))
    if s>0:
        subtract(b,sidebox(s,51.05,52.81,3.35,5.24,24.47,34.13),
                 sidebox(s,98.30,99.01,3.35,5.24,24.47,34.13),
                 sidebox(s,51.03,52.11,3.35,5.59,33.81,35.3))
    if s<0:
        subtract(b,sidebox(s,51.02,99.02,18.39,19.86,7.70,8.02),
                 sidebox(s,51.32,98.68,19.45,19.85,7.98,8.62))
        for xx in (52.6,97.4):
            subtract(b,sidebox(s,xx-.64,xx+.64,18.86,19.90,7.93,8.60))
    for xx in TOWER_X:
        union(b,vertical(xx,s*TOWER_Y,6.45,9.55,2.68))
        subtract(b,vertical(xx,s*TOWER_Y,6.3,36,h.BORE),vertical(xx,s*TOWER_Y,h.TOWER_SEAT,36,h.HEAD_CLEAR))
    return b

def quadrant(b,x,s,st):
    # Blind quadrant engraving at each material identification.
    x0=x+6.4*s
    for i in (-1,1):
        for j in (-1,1):
            xx=x0-s*i*.66
            z=28.15+j*.66
            punch=sidebox(s,xx-.52,xx+.52,19.48,19.89,z-.52,z+.52)
            if (i,j)!=((-1,1),(1,1),(-1,-1),(1,-1))[st-1]:
                subtract(punch,sidebox(s,xx-.28,xx+.28,19.43,19.93,z-.28,z+.28))
            subtract(b,punch)
    return b

def station(x,s,low,up):
    d=previous.lead_end(x)
    cy=s*Y
    # Keep the proven ceramic guides and bearing surfaces below the coupon.
    core=previous.frame(x,s,low)
    clip(core,sidebox(s,x-10,x+10,2.1,19.05,4.25,10.88))
    keeper=previous.lock(x,s)
    lower,lo_cap,lo_tape=g.lower_exit(x,s,low)
    if d<0: lower,lo_cap=lo_cap,lower
    union(core,lower,sidebox(s,x-8.8,x+8.8,2.86,18.94,8.10,8.81))
    for _,jacket,bare in low:
        subtract(core,g.emit_path(jacket,.455),g.emit_path(bare,.22))
    link=sorted((x+d*7.18,x+d*8.40))
    union(core,sidebox(s,*link,Y-.76,Y+.76,7.79,8.38))
    # The replaceable lower cap keys into the floor from the wire exit end.
    subtract(core,lo_cap)
    for k in (-1,1):
        xx=x+k*8.32
        union(core,sidebox(s,xx-.52,xx+.52,9.63,11.47,8.74,25.0))
        # Continuous loading ledges below the specimen exclude the lower active square.
        union(core,sidebox(s,xx-.51,xx+.51,3.86,17.91,12.18,13.03),
              sidebox(s,min(xx,x+k*7.07),max(xx,x+k*7.07),3.89,17.92,12.18,13.03))
    # Hard annular bearing and a single 1.6 mm wide bridge parallel to the board.
    bridge=vertical(x,cy,23.80,25.0,4.88)
    union(bridge,sidebox(s,x-8.81,x+8.81,Y-.80,Y+.80,23.80,25.0))
    subtract(bridge,vertical(x,cy,23.72,25.10,4.26))
    union(core,bridge)
    # The tab is indexed in world XY so flipping the board side never swaps pins 1 and 3.
    q=1/sqrt(2)
    for k in (-1,1):
        a=(x-4.55*q+k*.94*q,cy+4.55*q+k*.94*q)
        b=(x-5.7*q+k*.94*q,cy+5.7*q+k*.94*q)
        union(core,beam(a,b,.43,24.37,25.85))
    subtract(core,vertical(x,cy,25.0001,25.94,4.64))
    ax,ay,seat,nt=axes(x)['Fork']
    union(core,rounded(ax,s*ay,5.64,5.55,21.98,26.30,.57))
    subtract(core,vertical(ax,s*ay,21.25,26.48,h.BORE),h.pocket(s,ax,ay,0,'Z',nt,nt+2.12),
             sidebox(s,ax-2.65,ax+2.65,ay-.05,ay+3.05,nt,nt+2.12))
    fork=vertical(x,cy,26.30,27.13,4.85)
    subtract(fork,vertical(x,cy,26.20,27.23,4.29),
             box(*sorted((x+d*.75,x+d*5.15)),cy-5,cy+5,26.17,27.23))
    union(fork,beam((ax,s*ay),(x-d*4.60,cy),1.60,26.30,27.13),
          vertical(ax,s*ay,26.30,seat,2.22))
    subtract(fork,vertical(ax,s*ay,26.20,seat+.10,h.BORE))
    # Slide the fork along X. The open mouth passes the can above the flange.
    mouth=box(*sorted((x+d*.0,x+d*1.0)),cy-4.27,cy+4.27,26.20,27.20)
    subtract(fork,mouth)
    # PCB screw rule uses a separate M2.5 frame ear over the holder.
    ax,ay,seat,nt=axes(x)['Frame']
    union(core,rounded(ax,s*ay,5.5,5.55,8.00,seat,.62))
    subtract(core,vertical(ax,s*ay,7.85,10,h.BORE),vertical(ax,s*ay,seat,13,h.HEAD_CLEAR))
    # The outboard rail and the fixed pockets slide over opposite pairs of chamfers.
    rail=sidebox(s,x-7.15,x+7.15,18.36,18.94,12.23,14.12)
    for k in (-1,1):
        for outer,part in ((False,core),(True,rail)):
            p=tallcorner(x,s,k,outer)
            relief=.07 if outer and k==1 else 0
            union(part,beam(p(5.82),p(7.46),2.20,12.25,BASE-relief),
                  beam(p(6.41),p(6.98),2.20,12.31,22.42))
            if outer:
                # A second bearing land toward the flat clears the adjacent keeper head.
                extra=g.located(beam(p(5.72),p(7.42),1.9,12.25,BASE-relief),g.translation(-k*1.10,s*1.10,0))
                clip(extra,sidebox(s,x-9,x+9,14.5,18.92,12.19,13.06))
                union(part,extra)
                join=p(6.74)
                union(part,beam(join,(join[0],s*18.66),1.25,13.22,14.08))
                a=p(7.28)
                union(part,beam(a,(a[0],s*18.64),1.23,12.25,12.96))
            else:
                a=p(6.93)
                union(part,beam(a,(x+k*8.31,s*4.05),1.3,12.25,12.98))
    ax,ay,seat,nt=axes(x)['Rail']
    post=x-d*8.48
    union(core,sidebox(s,post-.46,post+.46,10.15,16.73,13.79,18.68),
          rounded(ax,s*ay,5.85,5.35,13.83,18.71,.72))
    edge=sorted((x-d*7.94,x-d*6.95))
    subtract(core,sidebox(s,*edge,12.83,19.90,13.55,18.84),
             sidebox(s,x-8.91,x+8.91,15.45,19.05,12.12,13.06))
    subtract(core,vertical(ax,s*ay,13.36,18.9,h.BORE),h.pocket(s,ax,ay,0,'Z',nt,nt+2.13),
             sidebox(s,ax-2.65,ax+2.65,ay-.02,19.80,nt,nt+2.13))
    ear=vertical(ax,s*ay,18.73,seat,2.33)
    anchor=(x-d*6.83,s*(Y+6.83))
    union(rail,ear,beam((ax,s*ay),anchor,1.42,18.73,seat))
    subtract(rail,vertical(ax,s*ay,18.64,seat+.13,h.BORE))
    kx,ky,seat,nt=axes(x)['Keeper']
    subtract(rail,vertical(kx,s*ky,9.15,13.09,h.HEAD_CLEAR))
    subtract(core,vertical(kx,s*ky,4.19,9.83,h.BORE),vertical(kx,s*ky,4.56,8.92,2.0),
             vertical(kx,s*ky,seat,13.09,h.HEAD_CLEAR),vertical(kx,s*ky,12.89,34.10,2.43))
    fx,fy,fseat,_=axes(x)['Frame']
    subtract(core,vertical(fx,s*fy,fseat,34.1,2.43))
    tx=TOWER_X[0 if x==65 else 1]
    subtract(core,vertical(tx,s*TOWER_Y,12.80,22.45,2.88))
    # The fixed inboard panel steps around the populated PCB above the tallest specimen.
    mid=x+s*4.50
    union(core,sidebox(s,x-8.87,x+8.87,1.82,2.53,8.13,22.03),
          sidebox(s,x-8.87,x+8.87,1.83,3.33,21.94,22.11),
          sidebox(s,x-8.87,x+8.87,2.66,3.34,22.02,34.03),
          sidebox(s,x-8.87,x+8.87,3.22,4.05,33.49,34.02),
          sidebox(s,x-8.87,x+8.87,1.84,3.26,8.13,8.76))
    subtract(core,sidebox(s,mid-2.79,mid+2.79,1.75,3.83,32.0999,33.44))
    union(core,
          sidebox(s,mid-2.63,mid+2.63,2.00,3.27,31.42,32.10))
    cap=sidebox(s,mid-2.75,mid+2.75,1.96,3.30,32.10,33.38)
    union(cap,sidebox(s,mid-2.76,mid+2.76,3.20,3.73,32.23,33.33))
    for k in (-1,1):
        ax=mid+k*3.18
        union(core,sidebox(s,ax-.36,ax+.36,2.99,3.74,31.31,33.71))
    union(core,sidebox(s,mid-3.37,mid+3.37,3.15,3.74,31.35,31.58))
    up_tape=sidebox(s,mid-3.51,mid+3.51,3.75,3.85,31.35,33.46)
    for _,path in up:
        tool=g.emit_path(path,.32)
        subtract(core,tool)
        subtract(cap,tool)
        subtract(up_tape,g.emit_path(path,.225))
    return (core,fork,keeper,rail,cap,lo_cap),(up_tape,lo_tape),bridge
