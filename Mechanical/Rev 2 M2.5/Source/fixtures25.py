"""The precision contact plate uses M2.5 without changing its probe axes."""
from geometry import BREP, box, hexagon, lateral, rounded, sidebox, subtract, union, vertical
from hardware25 import BORE, PROBE_NUT, TOWER_X, TOWER_NUT, pocket
from mounts import holder as pcb_holder, bench as pcb_bench

def holder(main,upright):
    a=pcb_holder(main,upright,practice=True)
    station_feet=[m for m in main.values() if m.role=='Shared lower holder feet']
    for m in station_feet:
        x,y=m.x,m.transverse
        s=1 if y>0 else -1
        bracket=55 if x<75 else 95
        joint=min(TOWER_X,key=lambda j:abs(j-x))
        union(a,rounded(x,y,5.25,5.1,0,6.45,1.05),
              sidebox(s,x-1.8,bracket+1.8,4.3,11.0,4.10,6.45) if x<bracket else
              sidebox(s,bracket-1.8,x+1.8,4.3,11.0,4.10,6.45),
              rounded(joint,s*13.8,6.05,6.29,3.18,6.45,.73),
              sidebox(s,min(x,joint)-1.6,max(x,joint)+1.6,10.1,14.25,4.85,6.45))
        edge=-1 if x<75 else 1
        x0,x1=sorted((x+edge*3.18,x-edge*.04))
        subtract(a,m.bore(6.60),m.pocket(3.13),
                 box(x0,x1,y-1.87,y+1.87,1.65,3.13))
        subtract(a,vertical(joint,s*13.8,3.04,6.58,BORE),
                 pocket(s,joint,13.8,0,'Z',TOWER_NUT,5.74),
                 sidebox(s,joint-2.68,joint+2.68,13.79,17.20,TOWER_NUT,5.74))
    subtract(a,box(79.7,88.25,2.9,5.2,2.4,4.31))
    # The extra standoff bridges also cross the four top-loading PCB nut pockets.
    for m in main.values():
        if m.role=='Upright bracket feet':
            subtract(a,m.bore(6.60),m.pocket(6.60))
    return a

def bench(upright,seam):
    nest,plate=pcb_bench(upright,seam)
    for x in (55.2,94.8):
        # Replace the oversized legacy holes locally before cutting the M2.5 seats.
        b=box(x-1.72,x+1.72,-8,3.7,-2.46,.96)
        union(nest,b)
        union(plate,box(x-1.72,x+1.72,-12,-8,-2.46,.96))
        union(nest,box(x-2.80,x+2.80,-4.62,-2.18,-4.10,2.37))
        subtract(nest,lateral(x,-8.10,-1.78,-.75,BORE),
                 pocket(1,x,0,-.75,'Y',PROBE_NUT,PROBE_NUT+2.13),
                 box(x-2.67,x+2.67,PROBE_NUT,PROBE_NUT+2.13,-7.35,-.72))
        subtract(plate,lateral(x,-12.10,-7.90,-.75,BORE))
    return nest,plate
