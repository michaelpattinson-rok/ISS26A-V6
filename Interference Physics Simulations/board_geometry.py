"""Register the exported KiCad substrates and populated package envelopes in cassette mm."""
import hashlib
import itertools
import json
import struct

import numpy as np



def read_glb(path):
    with path.open('rb') as f:
        if f.read(4)!=b'glTF': raise ValueError(path)
        f.read(8)
        length,_=struct.unpack('<II',f.read(8))
        model=json.loads(f.read(length))
        f.read(8)
        return model,f.read()


def materials(root,solid):
    for board in ('Motherboard','Daughterboard'):
        board_file=root.parents[1]/board/(board+'.kicad_pcb')
        if hashlib.sha256(board_file.read_bytes()).hexdigest()!=(root/(board+'.sha256')).read_text().strip():
            raise ValueError(f'Refresh the {board} KiCad geometry export')
        def register(vertices):
            x,y,z=(np.asarray(vertices)*1000).T
            if board=='Motherboard': return np.column_stack((x,-z,y-1.595))
            return np.column_stack((x,.795-y,-z))
        model,blob=read_glb(root/f'{board} surfaces.glb')
        def accessor(index):
            a=model['accessors'][index]
            v=model['bufferViews'][a['bufferView']]
            dtype={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]
            count={'VEC3':3,'SCALAR':1}[a['type']]
            width=np.dtype(dtype).itemsize
            return np.ndarray((a['count'],count),dtype,blob,
                              v.get('byteOffset',0)+a.get('byteOffset',0),
                              (v.get('byteStride',width*count),width))
        mesh=next(m for m in model['meshes'] if m['name']==board+'_PCB')
        triangles=[]
        for p in mesh['primitives']:
            positions=accessor(p['attributes']['POSITION'])
            triangles.append(positions[accessor(p['indices']).ravel()])
        points=register(np.concatenate(triangles))
        yield solid('FR4',points,np.arange(len(points)).reshape(-1,3))
        model,_=read_glb(root/f'{board} packages.glb')
        nodes=model['nodes']
        def vertices(idx,matrix):
            node=nodes[idx]
            local=np.eye(4)
            local[:3,3]=node.get('translation',[0,0,0])
            x,y,z,w=node.get('rotation',[0,0,0,1])
            skew=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
            local[:3,:3]=np.eye(3)+2*(w*skew+skew@skew)
            transform=matrix@local
            if 'mesh' in node:
                for prim in model['meshes'][node['mesh']]['primitives']:
                    a=model['accessors'][prim['attributes']['POSITION']]
                    corners=np.array(list(itertools.product(*zip(a['min'],a['max']))))
                    yield corners@transform[:3,:3].T+transform[:3,3]
            for child in node.get('children',[]): yield from vertices(child,transform)
        for idx in nodes[0]['children']:
            ref=nodes[idx].get('name','')
            pts=register(np.vstack(list(vertices(idx,np.eye(4)))))
            yield solid('ceramic' if ref.startswith(('C','R')) else 'polymer',
                        np.array([pts.min(axis=0),pts.max(axis=0)]))
