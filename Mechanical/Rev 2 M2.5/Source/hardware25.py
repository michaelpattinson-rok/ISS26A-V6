"""The M2.5 mechanical stacks use nominal ISO style hardware envelopes in mm."""
from math import sqrt
from geometry import box, lateral, vertical, hexagon, subtract, union

BORE=1.42
HEAD=2.25
HEAD_CLEAR=2.42
HEAD_HEIGHT=2.50
NUT_AF=5.00
NUT_HEIGHT=2.00
POCKET=5.25
CORNER=POCKET/sqrt(3)
TOWER_X=(52.30,97.70)
TOWER_SEAT=9.18
TOWER_NUT=3.60
KEEPER_SEAT=10.36
KEEPER_NUT=4.84
ARM_SEAT=18.08
ARM_NUT=12.56
PROBE_HEAD=-12.00
PROBE_NUT=-4.46

def axis(side,x,y,z,axis,lo,hi,r):
    if axis=='Z': return vertical(x,side*y,lo,hi,r)
    return lateral(x,*sorted((side*lo,side*hi)),z,r)

def screw25(side,x,y,z,which,seat,direction,length):
    other=seat+direction*length
    head=seat-direction*HEAD_HEIGHT
    shaft=axis(side,x,y,z,which,*sorted((other,seat)),1.25)
    cap=axis(side,x,y,z,which,*sorted((seat,head)),HEAD)
    lo,hi=sorted((head+direction*1.20,head-direction*.02))
    if which=='Y': lo,hi=sorted((side*lo,side*hi))
    subtract(cap,hexagon(x,side*y,z,lo,hi,2.00,which))
    return union(shaft,cap)

def pocket(side,x,y,z,which,lo,hi,af=POCKET):
    if which=='Y': lo,hi=sorted((side*lo,side*hi))
    return hexagon(x,side*y,z,lo,hi,af,which)

def nut25(side,x,y,z,which,at):
    return subtract(pocket(side,x,y,z,which,at,at+NUT_HEIGHT,NUT_AF),
                    axis(side,x,y,z,which,at-.05,at+NUT_HEIGHT+.05,1.26))
