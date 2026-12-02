from pathlib import Path
import hashlib, os, json, shutil, subprocess, xml.etree.ElementTree as ET

ROOT = Path(os.environ["EE_ROOT"])
RT = Path(os.environ["EE_RUNTIME"])
HERE = ROOT / "Tools/Electrical"
EVIDENCE = ROOT / "Verification/Electrical"
BOARDS = ("Motherboard", "Daughterboard")
APP = RT / "mount/KiCad/KiCad.app/Contents"
CLI = Path(os.environ["KICAD_CLI"])
KP = APP / "Frameworks/Python.framework/Versions/Current/bin/python3"
PYTHON = RT / "venv/bin/python"

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(1024*1024), b''):
            h.update(data)
    return h.hexdigest()

def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True)+'\n')

def sources():
    paths = [p for n in BOARDS for p in (ROOT/n).rglob('*') if p.is_file() and p.name!='AGENTS.md' and not p.name.startswith(('~','.'))]
    paths += list((ROOT/'Verification/Factory review').glob('*.zip'))+[ROOT/'Hand BOM.csv']
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)}

def copy_board(name, dest, checkpoint):
    src = ROOT/name
    if any(p.is_symlink() for p in src.rglob('*')):
        raise RuntimeError('Review external dependency before staging '+name)
    shutil.copytree(src, dest/name, ignore=shutil.ignore_patterns('~*','.*'))
    for path, sha in checkpoint.items():
        if Path(path).parts[0]==name and digest(dest/path)!=sha:
            raise RuntimeError('Source changed during checkpoint: '+path)

def members(xml, board):
    root = ET.parse(xml)
    components = {p.get('ref'): p for p in root.findall('./components/comp')}
    def pin(item):
        ref=item.get('ref')
        sheet=components[ref].find('sheetpath').get('names')
        return [board,sheet,ref,item.get('pin')]
    return sorted(sorted(pin(n) for n in net.findall('node')) for net in root.findall('./nets/net'))

def execute(args, log, cwd=None):
    with log.open('a') as stream:
        print('$',repr([str(a) for a in args]), file=stream,flush=True)
        subprocess.run([str(a) for a in args],cwd=cwd,stdout=stream,stderr=subprocess.STDOUT,check=True)
