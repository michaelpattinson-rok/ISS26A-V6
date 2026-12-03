"""Draw the center section of the actual seal and the three formed station 1 leads."""
from collections import defaultdict
from pathlib import Path
import json

FIT=Path(__file__).resolve().parents[1]


def cut(mesh, y):
    xyz,indices=mesh
    vertices=list(zip(*(iter(xyz),)*3))
    links=defaultdict(set)
    for ids in zip(*(iter(indices),)*3):
        tri=[vertices[i] for i in ids]
        hits=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if (a[1]<y)==(b[1]<y):
                continue
            t=(y-a[1])/(b[1]-a[1])
            hits.append(tuple(round(a[i]+t*(b[i]-a[i]),4) for i in (0,2)))
        if len(hits)==2 and hits[0]!=hits[1]:
            a,b=hits
            links[a].add(b)
            links[b].add(a)
    assert all(len(v)==2 for v in links.values())
    loops=[]
    while links:
        start=next(iter(links))
        prev=None
        p=start
        points=[]
        while True:
            points.append(p)
            nxt=next(q for q in links[p] if q!=prev)
            if nxt==start:
                break
            prev,p=p,nxt
        loops.append(points)
        for p in points:
            del links[p]
    return loops


def run():
    meshes=json.loads((FIT/'.work/port meshes.json').read_text())
    fit=json.loads((FIT/'.work/fit.json').read_text())
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="655" viewBox="0 0 1120 655">',
         '<title>Station 1 underside seal section and formed FDS100 legs</title>',
         '<desc>Left, a section midway between the lower wire passages. Right, three formed legs projected from the header to their existing upright pads. Both views use reopened Fusion geometry.</desc>',
         '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#18292d} .title{font-size:30px;font-weight:700}.heading{font-size:21px;font-weight:700}.note{font-size:15px}.label{font-size:15px;font-weight:700}</style>',
         '<defs><clipPath id="seal"><rect x="35" y="131" width="490" height="383"/></clipPath></defs>',
         '<rect width="1120" height="655" fill="white"/>',
         '<path d="M555 94 V613 M35 82 H1085" stroke="#bfcccf"/>']
    def txt(x,y,s,cls='note',anchor='start'):
        out.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{s}</text>')
    def draw(points,mapxy,closes=True):
        pts=' '.join(f'{x:.2f},{y:.2f}' for x,y in (mapxy(*p) for p in points))
        return 'M'+pts+(' Z ' if closes else ' ')
    txt(35,50,'Station 1 fit article','title')
    txt(1085,49,'Black PETG  /  dimensions in mm','note','end')
    txt(35,117,'Lower wire seal · section between the jackets','heading')
    txt(582,117,'FDS100 leads · looking down on station 1','heading')
    section=lambda x,z:(90+(x-70.4)*63,516-(z-2.1)*63)
    out.append('<g clip-path="url(#seal)">')
    for name,color in [('1 Sensor frame','#247c79'),('1 Lower wire cap','#c97836'),
                       ('1 Detector packages and conductors / Lower wire exit tape','#474e57')]:
        paths=''.join(draw(loop,section) for loop in cut(meshes[name],-10.513))
        out.append(f'<path d="{paths}" fill="{color}" fill-rule="evenodd"/>')
    out.append('</g>')
    # The dimension lines show the overlapping extent of the actual upper shelf and tongue.
    x0,_=section(72.61,0);x1,_=section(73.90,0)
    out.append(f'<path d="M{x0:.2f} 216 v12 m0 -6 H{x1:.2f} m0 -6 v12" stroke="white" stroke-width="1.7" fill="none"/>')
    txt(35,541,'Upper shelf overlap 1.29 mm · vertical running gap 0.20 mm')
    for x,col,word in [(35,'#247c79','Frame'),(142,'#c97836','Removable cap'),(332,'#474e57','Secondary tape')]:
        out.append(f'<rect x="{x}" y="562" width="15" height="15" fill="{col}"/>')
        txt(x+23,575,word)
    txt(35,611,'The cap slides in from the frame end before the tails are soldered.')
    plan=lambda x,y:(653+(x-56.5)*21,148+(y+15.2)*21)
    left,top=plan(56.5,-.8)
    _,bottom=plan(56.5,.8)
    out.append(f'<rect x="{left}" y="{top}" width="403" height="{bottom-top}" fill="#d8e6e4" stroke="#8eaba8"/>')
    txt(1051,bottom-8,'upright','note','end')
    # In plan, Y increases toward the upright. Use equal x/y scale for the header circle.
    cx,cy=plan(65,-10.55)
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{21*4.55}" fill="#f1f3f4" stroke="#9caaad" stroke-dasharray="5 4"/>')
    for r,color,letter in zip(fit['upper_routes'],['#245baa','#994b77','#976400'],'AGK'):
        points=[p[:2] for p in r['path']]
        line=draw(points,plan,False)
        out.append(f'<path d="{line}" fill="none" stroke="{color}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>')
        for p in (points[0],points[-1]):
            a,b=plan(*p)
            out.append(f'<circle cx="{a}" cy="{b}" r="4" fill="{color}"/>')
        a,b=plan(*points[-1])
        txt(a,b+25,letter,'label','middle')
    txt(583,541,'Glass datum 17.30 mm above the lower active face')
    txt(583,575,'Minimum bare leg gap 0.299 mm · minimum leg to coupon 0.418 mm')
    txt(583,611,'Trace each lead to its pad. Use the native geometry for bend heights.')
    out.append('</svg>')
    (FIT/'Station 1 fit views.svg').write_text('\n'.join(out))


if __name__=='__main__':
    run()
