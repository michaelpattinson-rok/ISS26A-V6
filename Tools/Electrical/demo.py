"""Apply literal, UUID-preserving edits only to private KiCad projects."""
import re,sys,tempfile
from common import *
from views import schematic,image,crop
from PIL import Image,ImageChops

def replace(path,old,new,expected):
    if RT/'runs' not in path.resolve().parents or digest(path)!=expected or list(path.parent.glob('~*.lck')):
        raise RuntimeError('Checkpoint not exclusively owned or source changed')
    data=path.read_bytes()
    if data.count(old)!=1:raise ValueError('Expected one unique annotation')
    tmp=path.with_name(path.name+'.pending');tmp.write_bytes(data.replace(old,new))
    if digest(path)!=expected or list(path.parent.glob('~*.lck')):
        raise RuntimeError('File changed or editor opened during replacement')
    os.replace(tmp,path)

def capture(n,pcb,d):
    d.mkdir();log=d/'commands.log'
    schematic(pcb.with_suffix('.kicad_sch'),d)
    execute([CLI,'pcb','export','svg','--mode-single','--exclude-drawing-sheet','--layers','F.SilkS,Edge.Cuts','-o',d/'board.svg',pcb],log)
    execute([KP,HERE/'native.py',pcb,d/'geometry.json'],log)
    geo=json.loads((d/'geometry.json').read_text())
    image(crop((d/'board.svg').read_text(),geo['bounds'],False),d/'board.png',2200)
    execute([CLI,'sch','export','netlist','--format','kicadxml','-o',d/'nets.xml',pcb.with_suffix('.kicad_sch')],log)
    return members(d/'nets.xml',n),geo

def violations(path):
    obj=json.loads(path.read_text())
    return sorted((r.get('type',''),r.get('description',''),r.get('severity','')) for s in [obj,*obj.get('sheets',[])] for key in ('violations','unconnected_items','schematic_parity') for r in s.get(key,[]))

run=Path(sys.argv[1]).resolve()
for n in sys.argv[2:]:
    pcb=run/'checkpoint'/n/(n+'.kicad_pcb');sch=pcb.with_suffix('.kicad_sch');out=run/n
    original={p:digest(p) for p in (pcb,sch)}
    before=capture(n,pcb,out/'before')
    note=(b'(text "Local bypass"' if n=='Motherboard' else b'(text "V6 Daughterboard"')
    for p,token in [(sch,note),(pcb,b'(gr_text "FRONT"')]:
        replace(p,token,token,original[p]);assert digest(p)==original[p]
    replace(sch,note,b'(text "Local bypass capacitors"' if n=='Motherboard' else b'(text "V6 upright daughterboard"',original[sch])
    # Use case change with comparable ink width in the existing face label.
    replace(pcb,b'(gr_text "FRONT"',b'(gr_text "Front"',original[pcb])
    after=capture(n,pcb,out/'after');assert before==after
    execute([PYTHON,HERE/'pixels.py',out/'before',out/'after',out],out/'demo.log')
    changes=json.loads((out/'visual-differences.json').read_text())
    assert all(changes[k]['changed_bounds_px'] for k in ('sheet-1.png','board.png'))
    for domain,file in [('erc',sch),('drc',pcb)]:
        execute([CLI,'sch' if domain=='erc' else 'pcb',domain,*(['--severity-all','--schematic-parity','--all-track-errors'] if domain=='drc' else []),'--format','json','-o',out/('after-'+domain+'.json'),file],out/'demo.log')
        assert violations(out/(domain+'.json'))==violations(out/('after-'+domain+'.json'))
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        fault=Path(tmp)/n;shutil.copytree(pcb.parent,fault);bad=fault/pcb.name
        source=bad.read_bytes()
        tracks=re.findall(rb'\n\t\(segment\s.*?\n\t\)',source,re.S)
        def length(seg):
            import math
            coords=re.findall(rb'\((?:start|end) ([^ )]+) ([^ )]+)\)',seg)
            return math.dist(*[list(map(float,xy)) for xy in coords])
        segment=max((seg for seg in tracks if re.search(rb'\(net "/?OUT1A"\)',seg)),key=length)
        replace(bad,segment,b'',digest(bad))
        res=subprocess.run([CLI,'pcb','drc','--exit-code-violations','--format','json','-o',out/'fault.json',bad],capture_output=True,text=True)
        (out/'fault.log').write_text(res.stdout+res.stderr)
        assert res.returncode==5 and json.loads((out/'fault.json').read_text())['unconnected_items']
    dump(out/'edit-proof.json',{'before':{p.name:v for p,v in original.items()},'after':{p.name:digest(p) for p in original},'pin_groups':len(after[0]),'parts':len(after[1]['parts']),'fault':'Removed one routed segment on a discarded copy. DRC detected unconnected copper.'})
