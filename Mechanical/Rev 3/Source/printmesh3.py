"""Share coincident Fusion face vertices so a 3MF slicer sees closed, connected indexed surfaces."""
from collections import defaultdict
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
import zipfile

REV=Path(__file__).resolve().parents[1]
MODEL='3D/3dmodel.model'

def weld(path):
    with zipfile.ZipFile(path) as source:
        root=ET.fromstring(source.read(MODEL))
        namespace=root.tag.split('}')[0][1:]
        ET.register_namespace('',namespace)
        mesh=root.find('.//{*}mesh')
        vertices=mesh.find('{*}vertices')
        triangles=mesh.find('{*}triangles')
        positions={}
        index=[]
        unique=[]
        for vertex in list(vertices):
            point=tuple(float(vertex.get(k)) for k in 'xyz')
            if point not in positions:
                positions[point]=len(unique)
                unique.append(vertex)
            index.append(positions[point])
        edges=defaultdict(list)
        solid_volume=0.
        for face in list(triangles):
            ids=[index[int(face.get(k))] for k in ('v1','v2','v3')]
            if len(set(ids))!=3:
                triangles.remove(face)
                continue
            a,b,c=[tuple(float(unique[i].get(k)) for k in 'xyz') for i in ids]
            solid_volume+=sum(a[j]*(b[(j+1)%3]*c[(j+2)%3]-b[(j+2)%3]*c[(j+1)%3]) for j in range(3))/6
            for key,i in zip(('v1','v2','v3'),ids):face.set(key,str(i))
            for i,j in zip(ids,ids[1:]+ids[:1]):edges[tuple(sorted((i,j)))].append(i<j)
        assert solid_volume>0 and all(len(sides)==2 and sum(sides)==1 for sides in edges.values()),path
        if len(vertices)==len(unique):
            return
        vertices[:]=unique
        xml=ET.tostring(root,encoding='utf-8',xml_declaration=True)
        with tempfile.NamedTemporaryFile(prefix='indexed_',suffix='.3mf',dir=REV/'.work',delete=False) as tmp:
            out=Path(tmp.name)
        try:
            with zipfile.ZipFile(out,'w') as dest:
                for info in source.infolist():
                    dest.writestr(info,xml if info.filename==MODEL else source.read(info))
            with zipfile.ZipFile(out) as result:
                assert result.testzip() is None
            out.chmod(path.stat().st_mode & 0o777)
            out.replace(path)
        finally:
            out.unlink(missing_ok=True)
if __name__=='__main__':
    for path in sorted((REV/'Print').glob('*.3mf')):
        if 'H2D PETG' not in path.name:weld(path)
