"""Verify the release artifacts and preserve the measured source and geometry evidence."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import xml.etree.ElementTree as xml
import zipfile
REV=Path(__file__).resolve().parents[1]
ROOT=REV.parents[1]
WORK=REV/'.work'

def read(name):
    return json.loads((WORK/(name+'.json')).read_text())

def meshcheck(path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        doc=xml.fromstring(archive.read('3D/3dmodel.model'))
    verts=[tuple(round(float(v.attrib[k]),5) for k in ('x','y','z')) for v in doc.findall('.//{*}vertex')]
    edges=Counter()
    directed=Counter()
    assert len(verts)==len(set(verts)),path
    for tri in doc.findall('.//{*}triangle'):
        face=[int(tri.attrib[k]) for k in ('v1','v2','v3')]
        assert len(set(face))==3
        for a,b in zip(face,face[1:]+face[:1]):
            edges[tuple(sorted((a,b)))]+=1
            directed[a,b]+=1
    assert all(directed[a,b]==directed[b,a]==1 for a,b in edges),path
    return dict(vertices=len(set(verts)),triangles=len(doc.findall('.//{*}triangle')),
                unmatched_edges=sum(k!=2 for k in edges.values()),size_mm=[round(max(k)-min(k),3) for k in zip(*verts)])

def run():
    prints=sorted(p for p in (REV/'Print').glob('*.3mf') if 'H2D PETG' not in p.name)
    meshes={p.stem:meshcheck(p) for p in prints}
    assert len(meshes)==29
    board=read('boards')
    for n,r in board.items():
        assert sha256((ROOT/n/(n+'.kicad_pcb')).read_bytes()).hexdigest()==r['sha256']
    data={name:read(name) for name in ('reference','parameter_test','installed','motion','hardware','tools','guide_mesh','light','materials','engraving','soldering','routes','slicing','layers','opened','board_coverage','native_drills','sliced_details','loading_support')}
    pcb=read('footprints')
    pad_matches=[]
    for row in data['routes']:
        upper=row['detector']=='FDS100'
        station=row['station']
        assembly='Daughterboard' if upper else 'Motherboard'
        ref=f'D{station}1' if upper else f'D1{station}'
        pad=pcb[assembly][ref]['pads'][row['pin']]
        tip=row['path'][-1]
        coords=[tip[0],tip[2] if upper else tip[1]]
        assert all(abs(x-y)<.00001 for x,y in zip(coords,pad['at']))
        assert abs(pad['drill']-.8)<.00001 and row['length']<(38.1 if upper else 66.8)
        if upper and row['pin']=='2':assert pad['net']=='GND'
        pad_matches.append(dict(station=station,board=assembly,footprint=ref,pin=row['pin'],
                                net=pad['net'],drill_mm=pad['drill'],pad_center_mm=coords))
    assert len(pad_matches)==20
    coverage=data['board_coverage']
    assert [coverage[n]['factory_count'] for n in ('Motherboard','Daughterboard')]==[221,29]
    assert len(coverage['interboard_contacts'])==18
    assert set(data['native_drills']['Daughterboard'])=={'M1','M2','M3','M4'}
    assert len(data['native_drills']['Motherboard'])==8
    for row in data['loading_support']:
        if row['outboard_offset_mm']<=8:
            assert min(row['two_sides_contact_area_mm2_at_0p02_mm_probe'])>0,row
    expected=[['PP'],['SPECTRUM HDPE'],['NEAT HDPE'],['EMPTY CONTROL']]
    assert [row['legend_before'] for row in data['parameter_test']]==expected
    for category in ('corner_lips','chamber_dividers','rail_pocket_walls'):
        assert all(r['tested']==r['material'] for levels in data['sliced_details'][category].values() for r in levels.values())
    for field in ('blank_lower_panels','quadrant_cells'):
        assert set(data['sliced_details'][field])=={'1','2','3','4'}
    for panel in data['sliced_details']['blank_lower_panels'].values():
        assert panel['points']>0 and panel['cad_recess_points']==panel['sliced_recess_points']==0
    for station in data['sliced_details']['engravings'].values():
        for region in station.values():
            assert region['cad_recess_points'] and region['sliced_recess_at_cad_points']>=.95*region['cad_recess_points']
            assert region['sliced_flat_at_cad_points']>=.88*region['flat_points']
    assert all(row['nominal_thread_engagement_mm']>=2.0 for row in data['tools']['joints'])
    with zipfile.ZipFile(REV/'V6 Rev 3 Mechanical.f3d') as native:
        assert native.testzip() is None
    hardware=list(data['opened']['instrument'])
    counts={'pcb_screws':sum(n.endswith('M1.4 x 5 screw') for n in hardware),
            'mechanical_screws':sum(n.endswith('M2.5 x 6') for n in hardware),
            'keeper_inserts':sum(n.endswith(' heat insert') for n in hardware)}
    assert counts=={'pcb_screws':12,'mechanical_screws':20,'keeper_inserts':4},counts
    data['installed_fasteners']=counts
    data.update(boards=board,mesh_checks=meshes,verified_detector_pad_landings=pad_matches)
    data['mass_series_reference']={'name':'ISS Coupon Mass Series.3mf','plan_mm':[15.5,15.5],'corner_chamfer_leg_mm':3.0,
                    'sha256':sha256((ROOT.parent/'ISS Main'/'ISS Coupon Mass Series.3mf').read_bytes()).hexdigest()}
    data['sha256']={str(p.relative_to(REV)):sha256(p.read_bytes()).hexdigest() for p in
                    [*sorted(REV.glob('*.f3d')),*sorted((REV/'Print').glob('*.3mf')),*sorted((REV/'Views').glob('*.png'))]}
    print('Print topology',[(n,m['unmatched_edges']) for n,m in meshes.items() if m['unmatched_edges']])
    assert not data['installed']['clashes']
    assert not any(r['hits'] for r in data['motion'])
    assert not any(r.get('hits') for r in data['hardware'])
    assert all(all(v>0 for v in r['contact_volumes']) for r in data['hardware'] if 'contact_volumes' in r)
    assert not any(v for r in data['tools']['joints'] for v in r['tool_intersections'].values())
    assert all(not any(r['upper_leg_overlap_with_normal_active_prism_mm3'].values()) for r in data['tools']['projection'].values())
    assert data['light']['closed']['clear']==0 and data['light']['tower removed']['clear']>0
    assert all(r['breakthrough_points']==0 and r['blind_engraving_points']>0 and r['minimum_remaining_wall_mm']>=.85 for r in data['engraving'].values())
    for st,quadrant in enumerate(('upper left','upper right','lower left','lower right'),1):
        marks=data['engraving'][str(st)]['quadrant_depths_as_read_mm']
        assert [n for n,v in marks.items() if v>.20]==[quadrant],(st,marks)
    assert len(data['soldering']['checks'])==38
    assert all(r['reserve_mm']>=0 for r in data['soldering']['checks'])
    assert data['guide_mesh']['intersections']==0
    assert all(m['unmatched_edges']==0 for m in meshes.values())
    assert all(r['missing_material']==0 and r['filled_cavity_points']==0 and r['cad_solid_points']>0 for plate in data['layers'].values() for station in plate.values() for r in station.values())
    assert len(data['slicing'])==4 and len(data['parameter_test'])==4
    embedded=0
    for plate in (REV/'Print').glob('*H2D PETG.3mf'):
        with zipfile.ZipFile(plate) as archive:
            assert archive.testzip() is None
            listing=xml.fromstring(archive.read('3D/3dmodel.model'))
            meta=xml.fromstring(archive.read('Metadata/model_settings.config'))
            objects={o.get('id'):o for o in listing.findall('.//{*}resources/{*}object')}
            for item in meta.findall('object'):
                label=item.find("metadata[@key='name']").get('value')
                fields={n.get('key'):n.get('value') for n in item.find('part').findall('metadata')}
                offsets=[float(fields['source_offset_'+axis]) for axis in 'xyz']
                component=objects[item.get('id')].find('.//{*}component')
                path=next(v.lstrip('/') for k,v in component.attrib.items() if k.endswith('}path'))
                model=xml.fromstring(archive.read(path))
                with zipfile.ZipFile(REV/'Print'/(label+'.3mf')) as individual:
                    source=xml.fromstring(individual.read('3D/3dmodel.model'))
                va=source.findall('.//{*}vertex');vb=model.findall('.//{*}vertex')
                assert len(va)==len(vb)
                assert max(abs(float(a.get(axis))-float(b.get(axis))-offsets[i]) for a,b in zip(va,vb) for i,axis in enumerate('xyz'))<.0001,label
                def faces(tree):return [tuple(int(t.get(k)) for k in ('v1','v2','v3')) for t in tree.findall('.//{*}triangle')]
                assert faces(model)==faces(source),label
                for part in model.findall('.//{*}mesh'):
                    directed=Counter()
                    for tri in part.findall('.//{*}triangle'):
                        face=[int(tri.get('v'+str(i))) for i in (1,2,3)]
                        for a,b in zip(face,face[1:]+face[:1]):directed[a,b]+=1
                    assert all(quantity==1 and directed[b,a]==1 for (a,b),quantity in directed.items()),plate.name
                    embedded+=1
    assert embedded==29
    data['indexed_manifold_plate_objects']=embedded
    if (WORK/'marking_change.json').exists():data['tower_marking_change']=read('marking_change')
    (REV/'Evidence'/'Results.json').write_text(json.dumps(data,indent=1)+'\n')

if __name__=='__main__': run()
