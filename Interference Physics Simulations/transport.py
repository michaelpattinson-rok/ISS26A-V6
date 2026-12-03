"""Straight primary transport through the registered Rev 3 material meshes. Lengths in mm."""
import gzip
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
# Density (g/cm3), Z/A, mean excitation energy (eV). Effective mixtures are approximate.
MATERIAL = dict(polymer=(1.27,.53,75), PP=(.90,.57,57), HDPE=(.95,.57,57),
                Al=(2.70,.482,166), glass=(2.3,.5,139), steel=(7.85,.466,286),
                ceramic=(3.8,.49,145), solder=(7.4,.43,480), FR4=(1.85,.51,110),
                Cu=(8.96,.456,322), Si=(2.329,.498,173))


def box_interval(origin, direction, lo, hi):
    parallel = abs(direction) < 1e-12
    if np.any(parallel & ((origin < lo) | (origin > hi))):
        return None
    a = (lo-origin)/np.where(parallel,1,direction)
    b = (hi-origin)/np.where(parallel,1,direction)
    start = max(0., np.max(np.where(parallel,-np.inf,np.minimum(a,b))))
    end = np.min(np.where(parallel,np.inf,np.maximum(a,b)))
    return (start,end) if end > start else None


class Solid:
    def __init__(self, material, vertices, faces=None, channel=None):
        self.material, self.channel = material, channel
        self.lo, self.hi = vertices.min(axis=0), vertices.max(axis=0)
        self.mesh = faces is not None
        if self.mesh:
            a,b,c = vertices[faces].transpose(1,0,2)
            self.a, self.e, self.f = a,b-a,c-a

    def intervals(self,o,d):
        bound = box_interval(o,d,self.lo,self.hi)
        if not bound or not self.mesh:
            return [bound] if bound else []
        h = np.cross(d,self.f)
        det = (self.e*h).sum(axis=1)
        good = abs(det)>1e-10
        inv = np.divide(1,det,out=np.zeros_like(det),where=good)
        s = o-self.a
        u = inv*(s*h).sum(axis=1)
        q = np.cross(s,self.e)
        v = inv*(q*d).sum(axis=1)
        t = inv*(q*self.f).sum(axis=1)
        hits = np.sort(t[good & (u>=0) & (v>=0) & (u+v<=1) & (t>=0)])
        hits = hits[np.r_[True,np.diff(hits)>1e-5]] if len(hits) else hits
        if len(hits)%2:
            raise ValueError("Unpaired CAD surface intersection")
        return list(zip(hits[::2],hits[1::2]))


def scene(config):
    solids = []
    for group,name,xyz,faces in json.load(gzip.open(ROOT/'Visual Rendering/Inputs/Rev 3 geometry.json.gz')):
        tag = (group+' '+name).lower()
        if 'active face' in tag:
            continue
        material = 'polymer'
        for token,mat in [('specimen','HDPE' if 'hdpe' in tag else 'PP'),('fastener','steel'),
                          ('screw','steel'),('nut','steel'),('insert','steel'),('metal package','steel'),
                          ('ceramic package','ceramic'),('glass window','glass'),('formed leg','steel'),
                          ('stripped tail','Cu'),('solder fillet','solder')]:
            if token in tag:
                material=mat
                break
        solids.append(Solid(material,np.reshape(xyz,(-1,3)),np.reshape(faces,(-1,3))))
    provider=Path(__file__).with_name('Provider geometry.json.gz')
    for name,xyz,faces in json.load(gzip.open(provider)):
        if name=='EnclosureMetalPrinted': material=config.get('guide_material','Al')
        elif not name.startswith('PCB6019'): material='Al'
        elif 'substrate' in name: material='FR4'
        elif 'Optical' in name: material='glass'
        elif 'Camera assembly' in name: material='Al'
        else: material='polymer'
        solids.append(Solid(material,np.array(xyz),np.array(faces)))
    from board_geometry import materials
    solids.extend(materials(ROOT/'Visual Rendering/Inputs',Solid))
    proj=json.loads((ROOT/'Mechanical/Rev 3/Evidence/Results.json').read_text())['tools']['projection']
    detectors=[]
    for station,record in sorted(proj.items()):
        x,y=record['active_center_xy_mm']
        for family,(side,key) in enumerate([(3.6,'glass_reference_z_mm'),(10,'lower_active_z_mm')]):
            z=record[key]
            dz=config['active_um_upper_lower'][family]*.001
            bounds=[[x-side/2,y-side/2,z-dz],[x+side/2,y+side/2,z]]
            detectors.append(Solid('Si',np.array(bounds),channel=2*(int(station)-1)+family))
    return solids,detectors


def loss(energy,charge,mass,mat,areal):
    # Heavy projectile Bethe mean loss, neglect density and shell corrections.
    gamma=1+energy/(mass*931.5)
    beta2=1-1/gamma**2
    _,za,i=MATERIAL[mat]
    s=.307075*za*charge**2/max(beta2,.001)*(np.log(max(1.01,1.022*beta2*gamma**2/(i*1e-6)))-beta2)
    return min(energy,max(0.,s)*areal)


def simulate(c,rng):
    solids,detectors=scene(c)
    radius=42.  # disk enclosing projections of every active die in every direction
    center=np.array([75.,0,19.])
    assert all(np.linalg.norm(np.maximum(abs(d.lo-center),abs(d.hi-center)))<radius for d in detectors)
    n=rng.poisson(c['intensity_per_cm2_sr_s']*4*np.pi**2*(radius/10)**2*c['seconds'])
    times=np.sort(rng.uniform(0,c['seconds'],n))
    truth=[]
    weights=[s[3] for s in c['species']]
    for primary,time in enumerate(times):
        d=rng.normal(size=3);d/=np.linalg.norm(d)
        axis=np.cross(d,[0,0,1]);axis/=np.linalg.norm(axis)
        phi=rng.uniform(0,2*np.pi)
        o=center-250*d+radius*np.sqrt(rng.random())*(np.cos(phi)*axis+np.sin(phi)*np.cross(d,axis))
        hits=[(a,b,obj) for obj in detectors for a,b in obj.intervals(o,d)]
        if not hits:
            continue
        for obj in solids:
            hits.extend((a,b,obj) for a,b in obj.intervals(o,d))
        name,z,m,_=c['species'][rng.choice(len(weights),p=weights)]
        lo,hi=c['energy_MeV_per_nucleon']; power=1-c['spectral_index']
        initial=(lo**power+rng.random()*(hi**power-lo**power))**(1/power)
        energy=m*initial
        energy-=loss(energy,z,m,'Al',c['surrounding_al_g_cm2'])
        for a,b,obj in sorted(hits,key=lambda h:h[0]):
            dep=loss(energy,z,m,obj.material,(b-a)*.1*MATERIAL[obj.material][0])
            energy-=dep
            if obj.channel is not None:
                fc=dep*1e6/3.6*1.602176634e-4*c['collection_fraction'][obj.channel%2]
                truth.append((primary,time,name,initial,obj.channel,b-a,dep,fc))
    return n,truth
