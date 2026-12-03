"""Replot the two releases, audit the keyed witness, and check the three seam coupons."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile

import pcbnew as k
import nose

AREA = Path(__file__).resolve().parents[1]
ROOT = AREA.parents[2]
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
LAYERS = 'F.Cu,In1.Cu,In2.Cu,B.Cu,Edge.Cuts,F.Paste,F.Mask,B.Mask,B.Paste,F.SilkS,B.SilkS'


def stamp_free(data):
    stamps = (b'%TF.CreationDate,', b'G04 Created by KiCad (PCBNEW ',
              b'; DRILL file KiCad ', b'; #@! TF.CreationDate,')
    return [line for line in data.splitlines() if not line.startswith(stamps)]


def plot(pcb, output):
    output.mkdir()
    for args in (['gerbers','--precision','6','--no-protel-ext','--layers',LAYERS,
                  '--use-drill-file-origin','--check-zones'],
                 ['drill','--excellon-separate-th','--excellon-units','mm','--drill-origin','plot']):
        subprocess.run([CLI,'pcb','export',*args,'-o',str(output),str(pcb)],
                       check=True,stdout=subprocess.DEVNULL)
    return {p.name:p.read_bytes() for p in output.iterdir() if p.suffix in ('.gbr','.drl')}


def drc(path, dest):
    subprocess.run([CLI,'pcb','drc','--format','json','-o',str(dest),str(path)],
                   check=True,stdout=subprocess.DEVNULL)
    report=json.loads(dest.read_text())
    counts=Counter((r['severity'],r['type']) for r in report['violations'])
    assert not report['unconnected_items'] and not any(s=='error' for s,t in counts),counts
    return {'unconnected':0,'diagnostics':{f'{s} {t}':v for (s,t),v in counts.items()}}


def pad_signature(p):
    return (p.GetNumber(),tuple(p.GetPosition()),tuple(p.GetSize()),tuple(p.GetLayerSet().Seq()),
            p.GetShape(),p.GetOrientationDegrees(),tuple(p.GetDrillSize()))


def pad_table(board, ref):
    return {int(p.GetNumber()):p for p in board.FindFootprintByReference(ref).Pads()}


def flashes(data):
    apertures={}
    result={}
    d=None
    for line in data.decode().splitlines():
        a=re.fullmatch(r'%ADD(\d+)(.+)\*%',line)
        if a:
            apertures[a[1]]=a[2]
        select=re.fullmatch(r'D(\d+)\*',line)
        if select:
            d=apertures[select[1]]
        point=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)
        if point:
            result[int(point[1]),int(point[2])]=d
    return result


def edges(data):
    """KiCad Gerber at 4.6 precision. Preserve the signed arc center and sense."""
    moves=[]
    mode='G01'
    for line in data.decode().splitlines():
        if line in ('G01*','G02*','G03*'):
            mode=line[:3]
        point=re.fullmatch(r'X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([12])\*',line)
        if point:
            end=tuple(map(int,point.group(1,2)))
            if point[5]=='1':
                if mode=='G01':
                    moves.append(('line',*sorted((start,end))))
                else:
                    center=(start[0]+int(point[3]),start[1]+int(point[4]))
                    moves.append(('arc',center,*( (start,end) if mode=='G02' else (end,start) )))
            start=end
    return set(moves)


def nose_test(board, directory, production, publish):
    cut=directory/'nose'
    cut.mkdir()
    # Give the disposable project the same relative library location as the issued coupon.
    for ext in ('.kicad_pcb','.kicad_pro'):
        shutil.copy2((AREA/nose.NAME).with_suffix(ext),cut)
    table=(AREA/'fp-lib-table').read_text().replace('${KIPRJMOD}/../../../Motherboard',
                                                   str(ROOT/'Motherboard'))
    (cut/'fp-lib-table').write_text(table)
    path=cut/nose.NAME
    assert not drc(path,cut/'drc.json')['diagnostics']
    witness=k.LoadBoard(str(path))
    regenerated=directory/'derived.kicad_pcb'
    nose.build(regenerated)
    other=k.LoadBoard(str(regenerated))
    def signatures(b):
        return sorted(pad_signature(p) for p in b.GetPads())
    assert signatures(other)==signatures(witness)==sorted(pad_signature(p) for p in pad_table(board,'J1').values())
    fresh=plot(path,cut/'artwork')
    repeat=plot(regenerated,directory/'regenerated plots')
    # Project IDs differ with the temporary filename. Compare geometry of all four mating layers and profile.
    compared={}
    for layer in ('F_Cu','B_Cu','F_Mask','B_Mask'):
        actual=flashes(fresh[f'{path.stem}-{layer}.gbr'])
        expected=flashes(production[f'Motherboard-{layer}.gbr'])
        assert len(actual)==17 and actual==flashes(repeat[f'derived-{layer}.gbr'])
        assert actual=={xy:expected[xy] for xy in actual}
        assert set(actual)=={(2600000,i*2000000) for i in range(-8,9)}
        compared[layer]=len(actual)
    key='Edge_Cuts.gbr'
    reference=edges(production[f'Motherboard-{key}'])
    stop=22000000
    cropped=set()
    for move in reference:
        shape,*pts=move
        if shape=='arc':
            if max(p[0] for p in pts)<=stop:
                cropped.add(move)
        else:
            a,b=pts
            if a[0]<stop:
                if b[0]>stop:
                    assert a[1]==b[1]
                    b=(stop,a[1])
                cropped.add(('line',a,b))
    rear=('line',(stop,-20800000),(stop,20800000))
    measured=edges(fresh[f'{path.stem}-{key}'])
    assert measured==cropped|{rear}==edges(repeat[f'derived-{key}'])
    assert not list(witness.GetTracks()) and not list(witness.Zones())
    assert all(p.GetNetCode()==0 for p in witness.GetPads())
    board.BuildConnectivity()
    mapping={}
    for pin in range(17,23):
        pad=pad_table(board,'J1')[pin]
        tracks=len(board.GetConnectivity().GetConnectedTracks(pad))
        assert (pad.GetNetname()=='GND' and tracks>0) if pin==18 else (pad.GetNetname().startswith('unconnected-') and tracks==0)
        mapping[pin]={'production_net':pad.GetNetname(),'directly_contacting_tracks':tracks}
    assert board.GetCopperLayerCount()==witness.GetCopperLayerCount()==4
    assert board.GetDesignSettings().GetBoardThickness()==witness.GetDesignSettings().GetBoardThickness()==1600000
    bundle=AREA/'Host nose coupon fabrication.zip'
    assert len(fresh)==13
    if publish:
        temp=directory/bundle.name
        with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for name,data in sorted(fresh.items()):
                z.writestr(name,data)
        temp.replace(bundle)
    with zipfile.ZipFile(bundle) as z:
        assert set(z.namelist())==set(fresh) and z.testzip() is None
        assert all(stamp_free(z.read(n))==stamp_free(fresh[n]) for n in fresh)
    return dict(gerber_flashes_matching_full_board=compared,common_outline_primitives=len(cropped),
                common_arcs=sum(m[0]=='arc' for m in cropped),new_rear_edge_x_mm=22,
                copper_layers=4,nominal_thickness_mm=1.6,unrouted_isolated_lands=34,drc='clean',
                native_sha256=sha256(path.read_bytes()).hexdigest(),generated_and_saved_profiles_equal=True,
                production_key_ground_and_reserved_pads=mapping,fabrication_files_verified=len(fresh),
                fabrication_zip_sha256=sha256(bundle.read_bytes()).hexdigest())


def seam_coupon(pcb, board, work):
    upright=pcb.stem.startswith('Upright')
    local=work/pcb.stem
    local.mkdir()
    for candidate in (pcb,pcb.with_suffix('.kicad_dru')):
        if candidate.is_file():
            shutil.copy2(candidate,local)
    coupon=k.LoadBoard(str(local/pcb.name))
    coupon.BuildConnectivity()
    joints=pad_table(coupon,'J1')
    reference=pad_table(board,'J1' if upright else 'J2')
    nets=set()
    longer='2.30' in pcb.name
    for pin,pad in joints.items():
        rp=reference[pin]
        bounds,ref_box=pad.GetBoundingBox(),rp.GetBoundingBox()
        assert pad.GetPosition().x==rp.GetPosition().x and bounds.GetTop()==ref_box.GetTop()
        assert bounds.GetBottom()-ref_box.GetBottom()==(500000 if longer else 0)
        assert pad.GetSize().x==rp.GetSize().x==900000
        assert set(pad.GetLayerSet().Seq())==set(rp.GetLayerSet().Seq())
        pads=[k.Cast_to_PAD(x) for x in coupon.GetConnectivity().GetConnectedItems(pad) if x.GetClass()=='PAD']
        assert {(p.GetParentFootprint().GetReference(),p.GetNumber()) for p in pads}=={('J1',str(pin)),('J2',str(pin))}
        nets.add(pad.GetNetCode())
    assert len(nets)==len(joints)==18 and 0 not in nets
    mounts=[p for p in coupon.GetPads() if p.GetAttribute()==k.PAD_ATTRIB_NPTH]
    expected=[next(iter(board.FindFootprintByReference(ref).Pads())) for ref in
              (('M1','M2') if upright else ('H1','H2','H3','H4'))]
    def holes(pads):
        return sorted((tuple(p.GetPosition()),tuple(p.GetDrillSize())) for p in pads)
    assert holes(mounts)==holes(expected)
    return dict(joint_length_mm=k.ToMM(joints[1].GetSize().y),matched_mounts=len(mounts),
                connected_numbered_paths=18,distinct_net_pairs=153,
                drc=drc(local/pcb.name,local/'drc.json'))


def run(publish):
    result={'factory_plots':{},'seam_coupons':{}}
    with TemporaryDirectory(dir=AREA) as tmp:
        work=Path(tmp)
        native={}
        for name in ('Motherboard','Daughterboard'):
            source=ROOT/name/(name+'.kicad_pcb')
            native[name]=k.LoadBoard(str(source))
            local=work/name
            local.mkdir()
            for ext in ('.kicad_pcb','.kicad_pro','.kicad_dru'):
                if source.with_suffix(ext).is_file():
                    shutil.copy2(source.with_suffix(ext),local)
            files=plot(local/source.name,local/'output')
            release=ROOT/'Verification/Factory review'/(name+' fabrication.zip')
            with zipfile.ZipFile(release) as z:
                assert len(files)==13 and set(files)==set(z.namelist())
                assert all(stamp_free(files[n])==stamp_free(z.read(n)) for n in files)
            result['factory_plots'][name]=dict(matching_layers_and_drills=len(files),
                pcb_sha256=sha256(source.read_bytes()).hexdigest(),fab_sha256=sha256(release.read_bytes()).hexdigest())
            if name=='Motherboard':
                result['host_nose']=nose_test(native[name],work,files,publish)
        for pcb in sorted((AREA.parent/'Joint coupon').glob('*.kicad_pcb')):
            board=native['Daughterboard' if pcb.stem.startswith('Upright') else 'Motherboard']
            result['seam_coupons'][pcb.stem]=seam_coupon(pcb,board,work)
        assert len(result['seam_coupons'])==3
        # Save the same conservative package envelopes Electrical uses, in cassette coordinates.
        sys.path.insert(0,str(ROOT/'Tools'))
        from check_joint import board_obstacles
        result['motherboard_package_boxes_mm']=sorted(board_obstacles(native['Motherboard']))
        mount=next(iter(native['Daughterboard'].FindFootprintByReference('M4').Pads()))
        assert tuple(mount.GetDrillSize())==(2200000,1600000) and tuple(mount.GetPosition())==(101000000,43000000)
    (AREA/'Board checks.json').write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish-nose',action='store_true',help='Replace the isolated nose manufacturing ZIP after matching its mating geometry')
    run(parser.parse_args().publish_nose)
