"""Electrostatic enclosure transfer on a dielectric finite volume grid (mm)."""
import numpy as np
from transport import scene

EPS={'polymer':3.0,'FR4':4.1,'glass':4.5,'HDPE':2.3,'PP':2.2,'ceramic':9.,'Si':11.7}


def fill(s, axes, array, value, shell):
    x,y,z=axes
    if not s.mesh:
        mask=[(a>=lo)&(a<=hi) for a,lo,hi in zip(axes,s.lo,s.hi)]
        array[np.ix_(*mask)]=value
        return
    # Column projection of triangles onto yz, then even/odd fill along x.
    a,e,f=s.a,s.e,s.f
    det=e[:,1]*f[:,2]-e[:,2]*f[:,1]
    inv=np.divide(1,det,out=np.zeros_like(det),where=abs(det)>1e-10)
    for j in np.flatnonzero((y>s.lo[1])&(y<s.hi[1])):
        dy=y[j]-a[:,1]
        for k in np.flatnonzero((z>s.lo[2])&(z<s.hi[2])):
            dz=z[k]-a[:,2]
            u=(dy*f[:,2]-dz*f[:,1])*inv
            v=(dz*e[:,1]-dy*e[:,2])*inv
            ok=(inv!=0)&(u>=0)&(v>=0)&(u+v<=1)
            hits=np.sort((a[:,0]+u*e[:,0]+v*f[:,0])[ok])
            if len(hits):
                hits=hits[np.r_[True,np.diff(hits)>1e-5]]
            for lo,hi in zip(hits[::2],hits[1::2]):
                array[(x>=lo)&(x<=hi),j,k]=value
                if shell and hi-lo<x[1]-x[0]:
                    array[np.argmin(abs(x-(lo+hi)/2)),j,k]=value


def solve(c,pitch):
    solids,diodes=scene(c)
    axes=[np.arange(lo+.137,hi,pitch) for lo,hi in [(-24,150),(-44,45),(-24,62)]]
    shape=tuple(map(len,axes))
    eps=np.ones(shape)
    metal=np.zeros(shape,bool)
    # Floating screws and embedded conductors are omitted from this low frequency field grid.
    for s in solids:
        if s.material in EPS:
            fill(s,axes,eps,EPS[s.material],False)
        elif s.material=='Al':
            fill(s,axes,metal,True,True)
    boundary=np.zeros(shape,bool)
    for i in range(3):
        np.swapaxes(boundary,0,i)[[0,-1]]=True
    field_axis={'X':0,'Y':1,'Z':2}[c.get('field_axis','Y')]
    dims=[1,1,1]
    dims[field_axis]=len(axes[field_axis])
    phi=np.broadcast_to(axes[field_axis].reshape(dims),shape).copy()*.001
    phi[metal]=0
    fixed=boundary|metal
    parity=np.indices(shape).sum(axis=0)%2
    weights=[]
    for axis in range(3):
        for step in (-1,1):
            other=np.roll(eps,step,axis)
            weights.append((2*other*eps/(other+eps),axis,step))
    denom=sum(w for w,_,_ in weights)
    for iteration in range(3000):
        change=0
        for color in (0,1):
            delta=sum(w*np.roll(phi,step,axis) for w,axis,step in weights)/denom-phi
            delta[fixed|(parity!=color)]=0
            phi+=1.65*delta
            change=max(change,float(np.abs(delta).max()))
        if change<1e-8: break
    else: raise RuntimeError('Electrostatic solve did not converge')
    projected=-np.gradient(phi,pitch*.001,axis=field_axis)
    fields=[]
    for s in diodes:
        idx=tuple(np.argmin(abs(a-v)) for a,v in zip(axes,(s.lo+s.hi)/2))
        fields.append(float(projected[idx]))
    return dict(pitch_mm=pitch,iterations=iteration+1,field_axis=c.get('field_axis','Y'),relative_projected_field=fields,
                grounded_cells=int(metal.sum()),dielectric_cells=int((eps!=1).sum()))
