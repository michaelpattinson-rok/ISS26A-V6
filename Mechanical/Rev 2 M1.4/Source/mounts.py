"""PCB clamps and local fastener geometry. All dimensions are millimetres."""
from dataclasses import dataclass

from geometry import (TOWER_JOINTS, box, hexagon, lateral, rounded, sidebox, subtract,
                      union, vertical)

NUT_AF=3.0
NUT_HEIGHT=1.20
NUT_POCKET_AF=3.24
SHANK_RADIUS=.70
BORE_RADIUS=.91
HEAD_RADIUS=1.25
HEAD_HEIGHT=1.02
MOUNT_LENGTH=5
PITCH=.30

@dataclass(frozen=True)
class Mount:
    ref: str
    role: str
    x: float
    transverse: float
    axis: str
    under_head: float
    nut_seat: float

    def cylinder(self, lo, hi, radius, *, offset=0):
        if self.axis=='Z':
            return vertical(self.x+offset,self.transverse,lo,hi,radius)
        return lateral(self.x+offset,lo,hi,self.transverse,radius)

    def hex(self,lo,hi,af):
        if self.axis=='Z':
            return hexagon(self.x,self.transverse,0,lo,hi,af,'Z')
        return hexagon(self.x,0,self.transverse,lo,hi,af,'Y')

    def bore(self, far):
        return self.cylinder(self.under_head+.85,far,BORE_RADIUS)

    def pocket(self, far):
        return self.hex(self.nut_seat,far,NUT_POCKET_AF)

    def screw(self):
        return union(self.cylinder(self.under_head,self.under_head+MOUNT_LENGTH,SHANK_RADIUS),
                     self.cylinder(self.under_head-HEAD_HEIGHT,self.under_head,HEAD_RADIUS))

    def nut(self):
        return subtract(self.hex(self.nut_seat,self.nut_seat+NUT_HEIGHT,NUT_AF),
                        self.cylinder(self.nut_seat-.05,self.nut_seat+NUT_HEIGHT+.05,.71))

    def schedule(self):
        head_to_nut=round(self.nut_seat-self.under_head,5)
        return {'axis':self.axis,'center_mm':[self.x,self.transverse],
                'part':self.role,'length_mm':MOUNT_LENGTH,'board_stack_mm':1.6,
                'plastic_stack_mm':round(head_to_nut-1.6,5),'head_to_nut_mm':head_to_nut,
                'engagement_mm':NUT_HEIGHT,'thread_pitch_mm':PITCH,
                'tip_past_nut_mm':round(MOUNT_LENGTH-head_to_nut-NUT_HEIGHT,5)}

def read_mounts(data):
    by_board={}
    for name,entry in data.items():
        by_board[name]={}
        for ref,d in sorted(entry['mounts'].items()):
            x,v=d['native_mm']
            if name in ('Motherboard','Base coupon','Base coupon 2.30 mm'):
                role='Shared lower holder feet' if int(ref[1:])>4 else 'Upright bracket feet'
                site=Mount(ref,role,x-100,100-v,'Z',-1.60,1.65)
            else:
                role='Upper restraint' if ref in ('M3','M4') else 'Lower upright clamp'
                site=Mount(ref,role,x,70-v,'Y',-.80,2.45)
            by_board[name][ref]=site
    return by_board

def holder(main,upright,*,practice=False):
    main=list(main.values())
    support=[m for m in main if m.role=='Upright bracket feet']
    feet=[m for m in main if m.role=='Shared lower holder feet']
    x_min=min(m.x for m in support)
    x_max=max(m.x for m in support)
    a=box(x_min-.2,x_max+.2,3.14,5.05,2.65,6.45)
    for mount in support:
        x,y=mount.x,mount.transverse
        union(a,rounded(x,y,5.40,4.65,0,6.45,.8))
    for x in (x_min,x_max):
        union(a,box(x-1.95,x+1.95,-4.1,4.1,1.55,6.45))
        subtract(a,box(x-2.8,x+2.8,-1.12,1.12,2.38,6.5))
    if not practice:
        for foot in feet:
            x,y=foot.x,foot.transverse
            s=1 if y>0 else -1
            bracket=min(support,key=lambda b:abs(b.x-x)+abs(abs(b.transverse)-abs(y)))
            joint=min(TOWER_JOINTS,key=lambda j:abs(j-x))
            union(a,rounded(x,y,5.25,5.1,0,6.45,1.05),
                  sidebox(s,min(x,bracket.x)-1.8,max(x,bracket.x)+1.8,4.3,11.0,4.10,6.45),
                  rounded(joint,s*13.8,5.50,5.30,3.85,6.45,1),
                  sidebox(s,min(x,joint)-1.6,max(x,joint)+1.6,10.2,14.25,4.85,6.45))
            jy=s*13.8
            subtract(a,vertical(joint,jy,4.18,6.60,1.12),
                     hexagon(joint,jy,0,4.38,6.01,4.33,'Z'),
                     sidebox(s,joint-2.18,joint+2.18,13.78,17,4.38,6.02))
    for m in upright.values():
        if m.role=='Lower upright clamp':
            union(a,box(m.x-2.85,m.x+2.85,.8,4.6,2.6,6.45))
    if not practice:
        subtract(a,box(79.7,88.25,2.9,5.2,2.4,4.31))
    for m in upright.values():
        if m.role=='Lower upright clamp':
            subtract(a,m.bore(5.16),m.pocket(5.17))
    for mount in support:
        subtract(a,mount.bore(6.60),mount.pocket(6.60))
    for mount in feet:
        x,y=mount.x,mount.transverse
        direction=-1 if x<75 else 1
        x0,x1=sorted((x+direction*3.18,x-direction*.04))
        subtract(a,mount.bore(6.60),mount.pocket(3.13),
                 box(x0,x1,y-1.87,y+1.87,1.65,3.13))
    return a

def restraint(upright):
    a=box(49.7,101.6,-1.36,1.54,37.04,38.22)
    for ref,x0,x1 in (('M3',48.35,54.28),('M4',96.52,102.9)):
        m=upright[ref]
        x=m.x
        union(a,box(x0,x1,-8.05,8.05,37.04,38.22),
              rounded(x,2.82,3.65,3.30,26.92,37.16,.63),
              box(x-1.74,x+1.74,.84,3.81,24.58,28.24))
        for s in (-1,1):
            union(a,sidebox(s,x0,x1,5.82,7.99,35.39,37.09))
        subtract(a,m.bore(4.57),m.pocket(4.75),
                 box(x-1.9,x+1.9,.73,2.52,29.63,36.7),
                 box(x-2.0,x+2.0,3.49,4.65,29.75,35.31))
    return a

def bench(upright, seam_x):
    nest=box(44.8,104.5,-9.0,6.0,-7.2,-4.6)
    union(nest,box(46.2,103.5,.8,5.4,-5.0,8.3))
    for ref in ('M1','M2'):
        m=upright[ref]
        subtract(nest,m.bore(5.55),m.pocket(5.55))
    union(nest,box(44.8,46.8,-1.8,3.4,-5.2,30.75))
    for x0,x1 in ((56.8,59.0),(90.9,93.2)):
        union(nest,box(x0,x1,-.35,2.2,-4.75,2.4))
    plate=box(52.7,97.3,-12,-8,-3.7,4.5)
    for x in (55.2,94.8):
        union(nest,box(x-1.95,x+1.95,-8,3.7,-4.8,3.85))
        subtract(nest,box(x-2.05,x+2.05,-8.1,.8,2.1,4.0),
                 lateral(x,-8.2,5.7,-.75,1.6))
        subtract(plate,lateral(x,-12.1,-7.9,-.75,1.6))
    for x in seam_x:
        subtract(plate,lateral(x,-12.1,-7.9,1.35,.495))
    return nest,plate
