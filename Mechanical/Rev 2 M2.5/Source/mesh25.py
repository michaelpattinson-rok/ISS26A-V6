"""Check the new hardware against the guide and aim rays at the new joint edges."""
from itertools import product
from pathlib import Path
import sys

REV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REV.parent/'Rev 2'/'Source'))
import mesh_checks as previous

baseline=previous.source_sets
def sources(x,s):
    result=baseline(x,s)
    sign=1 if x==65 else -1
    result['M2.5 head and shutter edges']=[
        (x+sign*dx,y,z) for dx,y,z in product((-9.10,-8.05,-7.32,-5.0,3.30,4.45,5.72,7.10,8.05,9.10),
              (s*21.8,s*22.40),(4.85,6.38,7.66,8.12,10.35,11.58,12.87,22.10,24.55,26.95))]
    result['M2.5 tower head access']=[
        (xx+dx,s*(13.8+dy),38.4) for xx,dx,dy in product((52.30,97.70),(-2.42,0,2.42),(-2.42,0,2.42))]
    return result

if __name__=='__main__':
    previous.WORK=REV/'.work'
    previous.source_sets=sources
    previous.run()
