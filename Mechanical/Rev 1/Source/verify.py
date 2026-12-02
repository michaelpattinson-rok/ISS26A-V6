"""Interference checks for the new instrument bodies, in mounted coordinates."""
from collections import Counter
import itertools

from geometry import bounds, intersection

def installed(assembly):
    ignore={'stock','trial','package','land'}
    hardware={'pcb','plug','package','land','solder','fastener','detector','upper wire',
              'lower wire','detector solder'}
    records=[]
    parts=[(key,(body,group,bounds(body))) for key,(body,group,_) in assembly.parts.items()]
    for ((o1,n1),(b1,g1,p)),((o2,n2),(b2,g2,q)) in itertools.combinations(parts,2):
        if o1==o2 or g1 in ('stock','trial') or g2 in ('stock','trial'):
            continue
        if g1 in ignore and g2 in ignore:
            continue
        if g1 in hardware and g2 in hardware and (g1,g2) not in (
                ('package','upper wire'),('package','lower wire'),('upper wire','package'),
                ('lower wire','package'),('upper wire','upper wire'),('lower wire','lower wire'),
                ('detector','upper wire'),('detector','lower wire'),('upper wire','detector'),
                ('lower wire','detector'),('fastener','package'),('package','fastener')):
            continue
        if any(p[1][i]<=q[0][i]+1e-5 or q[1][i]<=p[0][i]+1e-5 for i in range(3)):
            continue
        try:
            v=intersection(b1,b2)
        except ValueError:
            records.append([n1,n2,'kernel',g1,g2])
            continue
        if v>.0004:
            records.append([n1,n2,round(v,5),g1,g2])
    return records
