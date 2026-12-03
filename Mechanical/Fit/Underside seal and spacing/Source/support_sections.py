"""Locate actual support beads and check straight pick access in the unassembled prints."""
from layers3 import sample


def horizontal_distance(a,b,u0,u1,v):
    if (a[1]-v)*(b[1]-v)<0:
        u=a[0]+(b[0]-a[0])*(v-a[1])/(b[1]-a[1])
        if u0<=u<=u1:
            return 0.
    c,d=(u0,v),(u1,v)
    return min(sample(c,a,b),sample(d,a,b),sample(a,c,d),sample(b,c,d))


class SupportSections:
    def __init__(self,name,kind,origin,du,dv,zmin,keeper_v):
        self.origin,self.du,self.dv,self.zmin=origin,du,dv,zmin
        self.kind=kind
        self.views={}
        for part,title,z,uc,vc in [
                ('1 Overlap frame 18.30','Fixed lower slot and support',1.44,8.35,0),
                ('1 Overlap frame 18.30','Fixed middle shelf',2.56,8.35,0),
                ('1 Overlap cap','Sliding lower tongue',1.28,8.55,0),
                ('1 Overlap frame 17.30','Short frame insert pilot',4.32,-7.32,keeper_v),
                ('1 Flange fork 17.30','Fork screw bore',1.60,-7.43,0),
                ('1 Flange fork 17.30','Lowered flange finger',.48,0,0)]:
            if part==name:
                self.views[z]={'title':title,'part':name,'layer':z,'center':(uc,vc),'segments':[]}
        self.slots=[]
        if kind=='Sensor frame':
            specs=[('lower frame slot',3.15,4.65),('upper frame slot',5.37,6.57)]
            bounds=(7.41,9.86)
            approach=(7.76,10.20)
        elif kind=='Lower wire cap':
            specs=[('lower cap slot',4.05,5.57),('upper cap slot',6.37,7.11)]
            bounds=(7.61,9.12)
            approach=(6.90,8.77)
        else:
            specs=[]
        for label,z0,z1 in specs:
            self.slots.append(dict(name=label,z0=z0,z1=z1,bounds=bounds,approach=approach,
                                   support_layers=set(),support_pieces=0,deepest_support_mm=0.,approach_layers=set(),
                                   lane_clearance={v:None for v in (-3,-2,-1,0,1,2,3)}))
        self.bores=[]
        if kind in ('Sensor frame','Lower wire cap'):
            self.bores.extend((f'lower jacket {s:+d}',8.20,s*1.27,2.45,3.09,.35) for s in (-1,1))
        if kind=='Sensor frame':
            self.bores.append(('heat insert pilot',-7.32,keeper_v,4.68,8.85,1.80))
        if kind=='Flange fork':
            self.bores.append(('fork screw',-7.43,0,26.42,27.65,1.35))
        self.bore_layers={site:set() for site,*_ in self.bores}
        self.open_radius={site:{} for site,*_ in self.bores}

    def point(self,p):
        x,y=p[0]-self.origin[0],p[1]-self.origin[1]
        return x*self.du[0]+y*self.du[1],x*self.dv[0]+y*self.dv[1]

    def inspect(self,p,q,w,z,layer,support):
        center_z=self.zmin+z-layer/2
        if center_z>8.95 and self.kind!='Flange fork':
            return
        if self.kind=='Flange fork' and not (26.42<=center_z<=27.65 or z in self.views):
            return
        if min(p[0],q[0])>self.origin[0]+13 or max(p[0],q[0])<self.origin[0]-13 or min(p[1],q[1])>self.origin[1]+13 or max(p[1],q[1])<self.origin[1]-13:
            return
        a,b=self.point(p),self.point(q)
        if z in self.views:
            view=self.views[z]
            u,v=view['center']
            extent=5.4 if view['title']=='Lowered flange finger' else 4
            if min(a[0],b[0])<=u+extent and max(a[0],b[0])>=u-extent and min(a[1],b[1])<=v+6.4 and max(a[1],b[1])>=v-6.4:
                view['segments'].append((a,b,w,support))
        for site,u,v,z0,z1,radius in self.bores:
            if not z0<=center_z<=z1:
                continue
            free=sample((u,v),a,b)-w/2
            if support and free<radius:
                self.bore_layers[site].add(z)
            if not support:
                profile=self.open_radius[site]
                profile[z]=min(free,profile.get(z,float('inf')))
        for slot in self.slots:
            z0,z1=slot['z0'],slot['z1']
            if not z0<center_z<z1:
                continue
            if support:
                # A bead touching this open rectangle counts, including at the entrance.
                lo,hi=slot['bounds']
                if max(a[0],b[0])+w/2<lo or min(a[0],b[0])-w/2>hi or max(a[1],b[1])+w/2<-3.50 or min(a[1],b[1])-w/2>3.50:
                    continue
                touch=any(lo<=p[0]<=hi and -3.50<=p[1]<=3.50 for p in (a,b))
                # Distances to all four rectangle edges handle long crossing moves.
                aa,bb=(a[1],a[0]),(b[1],b[0])
                if touch or min(horizontal_distance(a,b,lo,hi,v) for v in (-3.50,3.50))<=w/2 or min(horizontal_distance(aa,bb,-3.50,3.50,u) for u in (lo,hi))<=w/2:
                    slot['support_layers'].add(z)
                    slot['support_pieces']+=1
                    # Conservative inward extent inside the lateral slot band.
                    if a[1]!=b[1]:
                        vfrom,vto=sorted(((-3.50-w/2-a[1])/(b[1]-a[1]),(3.50+w/2-a[1])/(b[1]-a[1])))
                        ts=(max(0.,vfrom),min(1.,vto))
                    else:ts=(0.,1.)
                    us=[a[0]+t*(b[0]-a[0]) for t in ts]
                    depth=hi-min(us)+w/2 if self.kind=='Sensor frame' else max(us)+w/2-lo
                    slot['deepest_support_mm']=max(slot['deepest_support_mm'],min(hi-lo,depth))
            elif abs(center_z-(z0+z1)/2)<=.15+layer/2:
                slot['approach_layers'].add(z)
                for v,old in slot['lane_clearance'].items():
                    sep=horizontal_distance(a,b,*slot['approach'],v)-w/2
                    slot['lane_clearance'][v]=min(old,sep) if old is not None else sep

    def result(self):
        slots={}
        for s in self.slots:
            assert s['approach_layers'] and all(q is not None for q in s['lane_clearance'].values()),s['name']
            slots[s['name']]={'support_layers_mm':sorted(s['support_layers']),'support_segments':s['support_pieces'],
                              'furthest_support_from_open_end_mm':round(s['deepest_support_mm'],3),
                              'clearance_layers_mm':sorted(s['approach_layers']),'pick_diameter_mm':.30,
                              'tested_lanes_v_mm':list(s['lane_clearance']),'u_travel_mm':list(s['approach']),
                              'nearest_part_bead_edge_mm':round(min(s['lane_clearance'].values()),4)}
        assert all(self.open_radius.values()),self.kind
        return {'open_slots':slots,'support_in_bore_layers_mm':{k:sorted(v) for k,v in self.bore_layers.items()},
                'axis_to_part_bead_by_layer_mm':{k:{str(z):round(d,4) for z,d in sorted(values.items())}
                                                for k,values in self.open_radius.items()}}


def draw_sections(views,path):
    views.sort(key=lambda v:('17.30' in v['part'],v['part']=='1 Overlap cap',v['part'].startswith('1 Flange'),-v['layer'] if 'Flange' in v['part'] else v['layer']))
    assert len(views)==6 and all(v['segments'] for v in views)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="615" viewBox="0 0 1080 615">',
         '<title>Station 1 H2D toolpath sections at 0.16 mm</title><rect width="1080" height="615" fill="white"/>',
         '<g font-family="Arial,Helvetica,sans-serif" fill="#192e33"><text x="32" y="41" font-size="27" font-weight="bold">Station 1 · sliced fit parts</text>',
         '<text x="32" y="69" font-size="16">H2D · 0.4 mm nozzle · 0.16 mm layers · black PETG</text>',
         '<path d="M695 45 h23" stroke="#1c706e" stroke-width="8"/><text x="725" y="50">Part extrusion</text>',
         '<path d="M863 45 h23" stroke="#cc823d" stroke-width="8"/><text x="893" y="50">Tree support</text>']
    for i,view in enumerate(views):
        x,y=32+(i%3)*345,103+(i//3)*248
        uc,vc=view['center']
        out.append(f'<text x="{x}" y="{y}" font-size="18" font-weight="bold">{view["title"]}</text>')
        out.append(f'<text x="{x}" y="{y+22}" font-size="14">{view["part"]} · layer Z {view["layer"]:.2f} mm</text>')
        out.append(f'<clipPath id="p{i}"><rect x="{x}" y="{y+32}" width="318" height="192"/></clipPath><rect x="{x}" y="{y+32}" width="318" height="192" fill="#f2f5f5"/>')
        out.append(f'<g clip-path="url(#p{i})" stroke-linecap="round">')
        scale=18.0 if view['title']=='Lowered flange finger' else 25.
        for a,b,w,support in sorted(view['segments'],key=lambda s:not s[3]):
            color='#cc823d' if support else '#1c706e'
            def point(p):return f'{x+159+(p[1]-vc)*scale:.2f} {y+128-(p[0]-uc)*scale:.2f}'
            out.append(f'<path d="M{point(a)} L{point(b)}" stroke="{color}" stroke-width="{w*scale:.3f}"/>')
        out.append('</g>')
    out.append('</g></svg>')
    path.write_text('\n'.join(out))
