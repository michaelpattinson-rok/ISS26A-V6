"""Visible fastener surfaces inside the registered Rev 3 hardware envelopes, in mm."""
from dataclasses import dataclass
from math import pi

import numpy as np

from solder import closed_mesh


ANGLE=np.arange(96)*2*pi/96


@dataclass
class Screw:
    seat: np.ndarray
    basis: np.ndarray
    diameter: float
    length: float
    pitch: float
    clock: float

    def ring(self, radius, z):
        x,y=radius*np.cos(ANGLE),radius*np.sin(ANGLE)
        return np.column_stack((x,y,np.full(len(ANGLE),z)))@self.basis.T+self.seat

    def radius(self, z):
        """Truncated 60 degree flanks, one right handed start, rounded crest and root."""
        phase=(z/self.pitch-(ANGLE-self.clock)/(2*pi))%1
        flank=np.clip((np.abs(phase-.5)-.0625)/.3542,0,1)
        # Small corner breaks retain a straight middle on each thread flank.
        near=np.minimum(flank,1-flank)
        relief=np.where(near<.07,(.07-near)**2/.28,0)
        flank+=np.where(flank<.5,relief,-relief)
        return self.diameter/2-.6134*self.pitch*flank


def screw_key(group,name):
    for suffix in (' M1.4 x 5 screw',' M1.4 nut',' M2.5 x 6',' captive nut',' heat insert'):
        if name.endswith(suffix):
            return group,name.removesuffix(suffix)
    raise ValueError('Unknown fastener: '+name)


def measure_screw(group, name, coords, index):
    small='M1.4' in name
    axis=np.array([0.,-1.,0.]) if small and name.startswith('M') else np.array([0.,0.,-1. if small else 1.])
    u=np.array([1.,0.,0.])
    basis=np.column_stack((u,np.cross(axis,u),axis))
    xyz=np.asarray(coords)@basis
    cap_z=xyz[:,2].max()
    cap=xyz[np.abs(xyz[:,2]-cap_z)<.001,:2]
    approx=(cap.min(axis=0)+cap.max(axis=0))/2
    rim=cap[np.linalg.norm(cap-approx,axis=1)>(1.19 if small else 2.15)]
    local=rim-approx
    solution=np.linalg.lstsq(np.column_stack((2*local,np.ones(len(rim)))),
                              np.sum(local**2,axis=1),rcond=None)[0]
    center=approx+solution[:2]
    z=cap_z-(1.02 if small else 2.5)
    assert abs(z-xyz[:,2].min()-(5 if small else 6))<.015,name
    return Screw(basis@np.array([*center,z]),basis,1.4 if small else 2.5,
                 5 if small else 6,.30 if small else .45,(index*.731)%pi)


def hex_radius(af, angle):
    return af/2 / np.cos((angle+pi/6)%(pi/3)-pi/6)


def cross_radius(angle,arm,width):
    off=np.abs((angle+pi/4)%(pi/2)-pi/4)
    return np.minimum(arm/np.cos(off),width/np.maximum(np.sin(off),1e-8))


def screw_head(name, spec):
    major=spec.diameter/2
    pitch=spec.pitch
    rings=[]
    # Narrow lead chamfer at the tip and a short full shank below the bearing face.
    steps=round(spec.length/pitch*16)
    for z in np.linspace(-spec.length,-.08,steps+1):
        runout=np.clip((-z-.08)/(.65*pitch),0,1)
        radius=major+(spec.radius(z)-major)*runout
        nose=major-.57*pitch+max(0,z+spec.length)
        rings.append(spec.ring(np.minimum(radius,nose),z))
    rings.append(spec.ring(major,0))
    angle=ANGLE-spec.clock
    if spec.diameter==1.4:
        # Catalogue pan head and tapered cross recess, inside the project head gauge.
        for r,z in [(1.13,0),(1.21,.018),(1.248,.080),(1.25,.21),(1.23,.35),
                    (1.18,.49),(1.09,.64),(.96,.78),(.83,.89),(.72,.951)]:
            rings.append(spec.ring(r,z))
        drive=cross_radius(angle,.63,.145)
        crown=1.02-.056*(drive/.63)**2
        for rad,level in [(drive*1.035,crown),(drive,crown-.016),
                          (drive*.81,crown-.13),(cross_radius(angle,.29,.092),.63),
                          (cross_radius(angle,.15,.072),.58)]:
            rings.append(spec.ring(rad,level))
    else:
        for r,z in [(2.08,0),(2.19,.026),(2.25,.11),(2.25,2.31),
                    (2.23,2.36),(2.12,2.475),(2.07,2.5)]:
            rings.append(spec.ring(r,z))
        for af,z in [(2.12,2.5),(2.00,2.44),(2.00,1.34),(1.94,1.30)]:
            rings.append(spec.ring(hex_radius(af,angle),z))
        rings.append(spec.ring(.32,1.20))
    mesh=closed_mesh(name+' thread and drive',rings)
    mesh.set_sharp_from_angle(angle=pi/5)
    return mesh


def captured_thread(name, spec, coords, insert):
    points=(np.asarray(coords)-spec.seat)@spec.basis
    lo,hi=points[:,2].min(),points[:,2].max()
    if insert:
        # Opposed knurl bands, a central relief and lead chamfers within the Ø4 insert.
        rings=[]
        for z in np.linspace(lo,hi,85):
            h=z-lo
            span=hi-lo
            tooth=np.abs(((ANGLE/(2*pi)*28+(h if h<span/2 else -h)/.78) % 1)*2-1)
            outer=2.-.12*tooth
            waist=1.80+min(.20,abs(h-span/2))
            rings.append(spec.ring(np.minimum(outer,min(1.83+min(h,span-h),waist)),z))
    else:
        af=3. if spec.diameter==1.4 else 5.
        # Use the flats on the registered hardware, including the horizontal upright nuts.
        xy=points[:,:2]
        tip=xy[np.argmax(np.linalg.norm(xy,axis=1))]
        normal_angle=np.arctan2(tip[1],tip[0])+pi/6
        hexagon=hex_radius(af,ANGLE-normal_angle)
        bevel=.14 if af==3 else .23
        rings=[spec.ring(np.minimum(hexagon,af/2+min(z-lo,hi-z)/bevel*(hexagon.max()-af/2)),z)
               for z in (lo,lo+.45*bevel,lo+bevel,hi-bevel,hi-.45*bevel,hi)]
    # Keep the mating phase of the installed screw. At free ends the bore has a lead in.
    for z in np.linspace(hi,lo,max(4,round((hi-lo)/spec.pitch*16))):
        r=spec.radius(z)+.040
        mouth=spec.diameter/2+.065-min(z-lo,hi-z)
        rings.append(spec.ring(np.maximum(r,mouth),z))
    mesh=closed_mesh(name+' with lead in',rings,annular=True)
    if not insert:
        # The hex flats and the conical face breaks have separate shading.
        for face in list(mesh.polygons)[:5*len(ANGLE)]:
            if 2*len(ANGLE)<=face.index<3*len(ANGLE):
                face.use_smooth=False
    mesh.set_sharp_from_angle(angle=pi/5)
    return mesh
