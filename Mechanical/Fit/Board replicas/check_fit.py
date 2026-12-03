"""Reopen the saved 3MF and register its actual triangle meshes in the Rev 3 cassette."""
import gzip
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=HERE/'.work'
P='{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}'
BOARD_BOX={'Motherboard':(-8,-24,115,24),'Daughterboard':(44,-2,107,39)}


def values(node):
    return {a.get('key'):a.get('value') for a in node.findall('metadata') if a.get('key')}


def parts(z):
    cfg=ET.fromstring(z.read('Metadata/model_settings.config'))
    main=ET.fromstring(z.read('3D/3dmodel.model'))
    for obj in cfg.findall('object'):
        board=values(obj)['name'].split(' ')[1]
        names={p.get('id'):(values(p)['name'],p.get('subtype')) for p in obj.findall('part')}
        group=next(o for o in main.findall('.//{*}object') if o.get('id')==obj.get('id'))
        entries={c.get('objectid'):c for c in group.findall('.//{*}component')}
        paths={c.get(P+'path').lstrip('/') for c in entries.values()}
        assert len(paths)==1
        with z.open(paths.pop()) as source:
            for event,entry in ET.iterparse(source,events=('end',)):
                if not entry.tag.endswith('}object'):continue
                key=entry.get('id')
                mat=np.fromstring(entries[key].get('transform'),sep=' ').reshape(4,3)
                vert=np.asarray([(float(v.get('x')),float(v.get('y')),float(v.get('z'))) for v in entry.findall('.//{*}vertex')])
                tri=np.asarray([(int(t.get('v1')),int(t.get('v2')),int(t.get('v3'))) for t in entry.findall('.//{*}triangle')],dtype=np.int32)
                yield board,*names[key],vert@mat[:3]+mat[3],tri
                entry.clear()


def in_assembly(v,board):
    if board=='Motherboard':return v-[0,0,1.60]
    return np.column_stack((v[:,0],.80-v[:,2],v[:,1]))


class Solid:
    def __init__(self,v,t):
        self.tri=v[t]
        self.lo=self.tri.min(axis=1);self.hi=self.tri.max(axis=1)
        self.bounds=np.stack((self.lo.min(axis=0),self.hi.max(axis=0)))

    @staticmethod
    def hits(p,delta,tris,include_ends=False):
        # A proper crossing excludes a surface merely sitting on its seat.
        if not len(tris):return False
        u=tris[:,1]-tris[:,0];v=tris[:,2]-tris[:,0]
        h=np.cross(delta,v); det=np.einsum('ij,ij->i',u,h)
        usable=abs(det)>1e-10
        if not usable.any():return False
        a=tris[usable,0];u=u[usable];v=v[usable];h=h[usable];det=det[usable]
        p=np.broadcast_to(p,tris[:,0].shape)[usable];delta=np.broadcast_to(delta,tris[:,0].shape)[usable]
        s=p-a; q=np.cross(s,u)
        b=np.einsum('ij,ij->i',s,h)/det
        c=np.einsum('ij,ij->i',q,delta)/det
        t=np.einsum('ij,ij->i',q,v)/det
        eps=-1e-8 if include_ends else 1e-7
        return bool(((b>eps)&(c>eps)&(b+c<1-eps)&(t>1e-7)&(t<1-1e-7)).any())

    def overlaps(self,points,tris):
        lo,hi=points.min(axis=0),points.max(axis=0)
        eps=1e-5
        if (hi<=self.bounds[0]+eps).any() or (lo>=self.bounds[1]-eps).any():return False
        region=(self.hi>=lo-eps).all(axis=1)&(self.lo<=hi+eps).all(axis=1)
        if not region.any():return False
        other=self.tri[region];ol=self.lo[region];oh=self.hi[region]
        for a in points[tris]:
            amin=a.min(axis=0);amax=a.max(axis=0)
            match=(oh>=amin-eps).all(axis=1)&(ol<=amax+eps).all(axis=1)
            b=other[match]
            if not len(b):continue
            for i in range(3):
                if self.hits(a[i],a[(i+1)%3]-a[i],b):return True
                if self.hits(b[:,i],b[:,(i+1)%3]-b[:,i],np.broadcast_to(a,b.shape)):return True
        return False


def art_image(board,face,v,t):
    box=BOARD_BOX[board];x0,y0,x1,y1=box;s=36
    img=Image.new('L',(round(s*(x1-x0)),round(s*(y1-y0))),0)
    draw=ImageDraw.Draw(img)
    peak=v[:,2].max() if face=='Front' else v[:,2].min()
    select=t[np.all(abs(v[t,2]-peak)<1e-5,axis=1)]
    for q in v[select]:
        draw.polygon([((x-x0)*s,(y1-y)*s) for x,y,_ in q],fill=255)
    img.save(WORK/f'{board} {face} artwork.png')


def check(path, *, printed_host_plug=True):
    manifest=json.loads((WORK/'manifest.json').read_text())
    fusion=json.loads(gzip.open(ROOT/'Visual Rendering/Inputs/Rev 3 geometry.json.gz','rb').read())
    holders={};screws={};fillets={}
    for group,name,flat,ids in fusion:
        v=np.asarray(flat).reshape(-1,3);t=np.asarray(ids).reshape(-1,3)
        if group in ('Shared lower holder','Removable upper restraint'):
            holders[group]=Solid(v,t)
        elif group=='M1.4 PCB screws and captive nuts' and 'screw' in name:
            screws[name.split()[0]]=(v.min(axis=0)+v.max(axis=0))/2
        elif group=='Eighteen solder fillet allowances':
            fillets[int(name.split()[-1])]=np.stack((v.min(axis=0),v.max(axis=0)))
    assert len(holders)==2 and len(screws)==12 and len(fillets)==18
    row={};record={}
    for n in manifest:
        record[n]={'checked_packages':0,'max_package_bound_difference_mm':0,'mount_axes_mm':{},'detector_centers_mm':[],
                   'bracket_crossings':[],'mesh_boundary_edges':0,'mesh_nonmanifold_edges':0}
    with zipfile.ZipFile(path) as z:
        settings=ET.fromstring(z.read('Metadata/model_settings.config'))
        matrices={i.get('object_id'):np.fromstring(i.get('transform'),sep=' ').reshape(4,3)
                  for i in settings.findall('assemble/assemble_item')}
        assert len(matrices)==2
        witnesses=np.asarray([(0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,0.,1.),(62.25,0.,1.60)])
        for obj in settings.findall('object'):
            board=values(obj)['name'].split()[1]
            mat=matrices[obj.get('id')]
            transformed=witnesses@mat[:3]+mat[3]
            assert np.allclose(transformed,in_assembly(witnesses,board)+[110,155,5],atol=1e-5,rtol=0),board
        for n,label,kind,v,t in parts(z):
            if kind!='normal_part':continue
            r=record[n];info=manifest[n]
            raw_edges=np.sort(np.concatenate((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]])),axis=1)
            edge_key=raw_edges[:,0].astype(np.int64)*len(v)+raw_edges[:,1]
            _,count=np.unique(edge_key,return_counts=True)
            r['mesh_boundary_edges']+=int((count==1).sum())
            r['mesh_nonmanifold_edges']+=int((count>2).sum())
            if 'white silkscreen' in label:art_image(n,label.split()[0],v,t)
            if label=='Front gold lands':
                row[n]=v
            if label=='Green board core':
                lo,hi=v.min(axis=0),v.max(axis=0)
                r['outline_mm']=[round(i,4) for i in hi[:2]-lo[:2]]
                r['through_drills']=len(info['drills'])
                # Recover the circular or slotted boundary from the actual
                # top vertices in the green laminate, rather than the manifest.
                cap=v[abs(v[:,2]-hi[2])<1e-5]
                for d in info['drills']:
                    p=np.asarray(d['xy']);wh=np.asarray(d['size'])
                    ring=cap[(np.abs(cap[:,:2]-p)<wh/2+.025).all(axis=1)]
                    assert len(ring)>=15,(n,d)
                    center=(ring[:,:2].min(axis=0)+ring[:,:2].max(axis=0))/2
                    diam=np.ptp(ring[:,:2],axis=0)
                    assert np.linalg.norm(center-p)<.003 and np.max(abs(diam-wh))<.006,(n,d,center,diam)
                    if d['ref'] in screws:
                        axes=[0,1] if n=='Motherboard' else [0,2]
                        error=float(np.linalg.norm(center-screws[d['ref']][axes]))
                        r['mount_axes_mm'][d['ref']]=round(error,5)
                    else:r['detector_centers_mm'].append([d['ref'],d['pin'],*np.round(center,4)])
                # Extend the central core to both actual faces. This tests the
                # entire laminate envelope, including the flush artwork.
                v=v.copy()
                v[:,2]=np.where(v[:,2]>(hi[2]+lo[2])/2,1.598,.002)
            elif re.match(r'^[A-Z]+\d+  ',label):
                ref=label.split()[0];previous=info['placements'][ref]
                seen=np.stack((v.min(axis=0),v.max(axis=0)))
                diff=float(np.abs(seen-previous['bounds']).max())
                assert diff<.001 and label==previous['volume'],(ref,diff)
                r['checked_packages']+=1
                r['max_package_bound_difference_mm']=max(round(diff,6),r['max_package_bound_difference_mm'])
            else:continue
            ws=in_assembly(v,n)
            for h,solid in holders.items():
                if solid.overlaps(ws,t):r['bracket_crossings'].append([label,h])
    errors=[]
    for i in range(1,19):
        ends=[]
        for n,conn in [('Motherboard','J2'),('Daughterboard','J1')]:
            p=manifest[n]['contacts'][f'{conn}.{i}']['xy'];v=row[n]
            pad=v[(np.abs(v[:,:2]-p)<[.455,1.105]).all(axis=1)&(np.abs(v[:,2]-1.60)<1e-5)]
            assert len(pad)>=4,(n,i)
            corners=np.stack((pad.min(axis=0),pad.max(axis=0)))
            ws=in_assembly(corners,n)
            x=ws[:,0].mean();ends.append(x)
            fillet=fillets[i]
            assert fillet[0,0]<=x<=fillet[1,0]
            axis=1 if n=='Motherboard' else 2
            assert min(ws[:,axis].max(),fillet[1,axis])-max(ws[:,axis].min(),fillet[0,axis])>.6,(n,i)
        errors.append(abs(ends[0]-ends[1]))
    record['seam']={'lands':18,'angle_degrees':90,'pitch_mm':1.5,'max_center_mismatch_mm':round(float(max(errors)),6),
                    'fillet_positions_overlapping_both_lands':18,'saved_assembly_view_checked':True}
    reference=json.loads((ROOT/'Mechanical/Rev 3/Evidence/Results.json').read_text())
    for n in manifest:
        out=record[n]
        target={(a['footprint'],str(a['pin'])):a['pad_center_mm'] for a in reference['verified_detector_pad_landings'] if a['board']==n}
        for ref,pin,x,y in out['detector_centers_mm']:
            assert np.linalg.norm(np.asarray(target[(ref,pin)])-[x,y])<.003
        expected=(225 if printed_host_plug else 224,8,8,[112.,43.8]) if n=='Motherboard' else (29,4,12,[57.,36.4])
        assert (out['checked_packages'],len(out['mount_axes_mm']),len(out['detector_centers_mm']),out['outline_mm'])==expected,n
        assert not out['bracket_crossings'],(n,out['bracket_crossings'])
        assert out['mesh_boundary_edges']==out['mesh_nonmanifold_edges']==0,(n,out)
        assert max(out['mount_axes_mm'].values())<.005,(n,out['mount_axes_mm'])
    assert max(errors)<.005
    return record


if __name__=='__main__':
    from hashlib import sha256
    project=Path(sys.argv[1]) if len(sys.argv)>1 else WORK/'sliced'/'V6 Mech.3mf'
    data=check(project)
    data['project_sha256']=sha256(project.read_bytes()).hexdigest()
    (WORK/'assembled.json').write_text(json.dumps(data,indent=2))
    for k in ('Motherboard','Daughterboard','seam'):
        print(k,{n:m for n,m in data[k].items() if n not in ('detector_centers_mm','mount_axes_mm')})
