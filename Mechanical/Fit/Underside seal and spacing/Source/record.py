"""Publish the local comparison archive and the measured fit, light and print evidence."""
from hashlib import sha256
from pathlib import Path
import json
import shutil
import zipfile
from slice_trial import TRIAL_PLATES

FIT = Path(__file__).resolve().parents[1]
REV = FIT.parents[1]/'Rev 3'
WORK = FIT/'.work'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def print_checksums(root):
    names=[name+'.3mf' for plate,parts in TRIAL_PLATES for name in (plate,*parts)]
    assert len(names)==len(set(names))==12
    extras=sorted(p.name for p in (root/'Print').glob('*.3mf') if p.name not in names)
    if extras:
        print('Additional print files outside the trial inventory:', ', '.join(extras))
    return {'Print/'+n:digest(root/'Print'/n) for n in sorted(names)}


def run():
    def read(name):
        return json.loads((WORK/name).read_text())

    source = REV/'V6 Rev 3 Mechanical.f3d'
    refhash = digest(source)
    assert refhash==json.loads((REV/'Evidence/Results.json').read_text())['sha256'][source.name]
    archive = WORK/'Rev 3 underside seal and station 1 spacing trial.f3d'
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and any(n.endswith('.smb') for n in z.namelist())
    fit, guide, rays = read('fit.json'),read('guide.json'),read('port rays.json')
    slices,sections = read('slicing.json'),read('print sections.json')
    assert (WORK/'check.log').read_text().splitlines()[-1]=='PASS'
    assert fit['reopened_printed_components']==29 and not fit['failures']
    assert len(guide['parts'])==18 and sum(r['hits'] for r in guide['parts'].values())==0
    assert len(rays)==4*2*5*3
    assert all(r['clear']==0 for r in rays if r['version']=='trial' and r['cap'] in ('seated','offset 0.20')
               and r['witness'] in ('ceramic lead pocket','split lands'))
    assert sum(r['clear'] for r in rays if (r['version'],r['cap'],r['witness'])==('trial','frame and cap removed','ceramic lead pocket'))>0
    assert set(slices)==set(sections) and sum(s['reopened_single_manifold_objects'] for s in slices.values())==10
    for p,objects in sections.items():
        assert set(objects)==set(slices[p]['extrusions'])
        assert slices[p]['layer_height_mm']==slices[p]['first_layer_mm']==.16
        assert slices[p]['nozzle_mm']==.4 and slices[p]['filament']=='black PETG'
        for item in objects.values():
            assert item['closed'] and item['plate_mesh_max_vertex_delta_mm']<.00001
            for k,test in item['sections'].items():
                d=test['nearest_bead_edge_mm']
                assert d<=.025 if test['printed_solid'] else d>(.34999 if k.startswith('jacket') else .10)
            for slot in item['support_access']['open_slots'].values():
                assert slot['nearest_part_bead_edge_mm']>=slot['pick_diameter_mm']/2
    assert set(slices)=={plate+'.3mf' for plate,_ in TRIAL_PLATES}
    checksums=print_checksums(FIT)
    checksums[archive.name]=digest(archive)
    checksums['Station 1 fit views.svg']=digest(FIT/'Station 1 fit views.svg')
    checksums['H2D slice sections.svg']=digest(FIT/'H2D slice sections.svg')
    results={'comparison_archive':str(source.relative_to(FIT.parents[1])),'comparison_archive_sha256':refhash,
             'trial_artifact_sha256':checksums,'fusion':fit,'guide_travel':guide,'underside_rays':rays,
             'bambu_projects':slices,'sliced_sections':sections}
    evidence=WORK/'Evidence.json'
    evidence.write_text(json.dumps(results,indent=2)+'\n')
    staged=WORK/'publication.f3d'
    shutil.copyfile(archive,staged)
    assert digest(staged)==checksums[archive.name]
    staged.replace(FIT/archive.name)
    evidence.replace(FIT/'Evidence.json')


if __name__=='__main__':
    run()
