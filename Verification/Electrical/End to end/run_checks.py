"""Run the existing V6 electrical and acquisition checks and retain their exit status and source evidence."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PY = ROOT / '.tools/electrical/venv/bin/python'
EE = ROOT / 'Tools/Electrical/ee'
CAP = ROOT / 'Firmware/Capture'
SDK = ROOT / '.tools/microlab/pico-sdk'


def fingerprint():
    paths = set()
    for board in ('Motherboard', 'Daughterboard'):
        paths.update(p for p in (ROOT / board).rglob('*') if p.is_file() and
                     (p.suffix.startswith('.kicad_') or p.name in ('sym-lib-table','fp-lib-table')))
    for folder in ('Firmware/Capture', 'Firmware/MicroLab/V6Acquisition', 'Firmware/recovery',
                   'Tools/Electrical', 'Verification/Electrical/Rear sensitivity'):
        paths.update(p for p in (ROOT/folder).rglob('*') if p.is_file() and
                     p.suffix in ('.py','.c','.cpp','.h','.ino','.json') and
                     not any(part.startswith(('.', 'tmp')) for part in p.relative_to(ROOT/folder).parts))
    for folder in ('Firmware','Tools'):
        paths.update((ROOT/folder).glob('*.py'))
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False)+'\n')


def sdk(out):
    cache=ROOT/'.tools/microlab/pico-sdk/CMakeCache.txt'
    if not cache.is_file():
        dump(out/'sdk.json',{'status':'blocked','missing':str(cache)})
        return 2
    settings={line.split(':',1)[0]:line.split('=',1)[1] for line in cache.read_text().splitlines()
              if ':' in line and '=' in line and not line.startswith(('#','//'))}
    cmake=Path(settings['CMAKE_COMMAND'])
    ninja=Path(settings['CMAKE_MAKE_PROGRAM'])
    sdk=Path(settings['PICO_SDK_PATH'])
    compiler=Path(settings['PICO_TOOLCHAIN_PATH'])
    needed=[cmake,ninja,sdk/'external/pico_sdk_import.cmake',compiler/'bin/arm-none-eabi-gcc']
    if any(not f.is_file() for f in needed):
        dump(out/'sdk.json',{'status':'blocked','missing':[str(f) for f in needed if not f.is_file()]})
        return 2
    with tempfile.TemporaryDirectory(dir=ROOT/'.tools/electrical/tmp',prefix='v6-sdk-') as tmp:
        build=Path(tmp)
        env=dict(os.environ,PICO_SDK_PATH=str(sdk),PICO_TOOLCHAIN_PATH=str(compiler),
                 TMPDIR=str(build),XDG_CACHE_HOME=str(ROOT/'.tools/electrical/cache'))
        subprocess.run([cmake,'-S',CAP,'-B',build,'-G','Ninja','-DPICO_BOARD=pico2',
                        '-DPICO_NO_PICOTOOL=1','-DFETCHCONTENT_FULLY_DISCONNECTED=ON',
                        '-DCMAKE_MAKE_PROGRAM='+str(ninja)],env=env,check=True)
        subprocess.run([cmake,'--build',build,'--target','v6_capture'],env=env,check=True)
        lib=build/'libv6_capture.a'
        dump(out/'sdk.json',{'status':'passed','board':'pico2','sdk':str(sdk),
            'cmake':str(cmake),'ninja':str(ninja),'compiler':str(compiler),'library_bytes':lib.stat().st_size,
            'library_sha256':hashlib.sha256(lib.read_bytes()).hexdigest()})
    return 0


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', VECLIB_MAXIMUM_THREADS='1',
               XDG_CACHE_HOME=str(ROOT/'.tools/electrical/cache'), MPLCONFIGDIR=str(ROOT/'.tools/electrical/cache/matplotlib'))
    results = {}
    before = fingerprint()
    dump(out/'sources.json', before)
    def step(name, args):
        args = list(map(str, args))
        start = time.monotonic()
        log = out/(name+'.log')
        with log.open('w') as file:
            while True:
                p = subprocess.run(args, cwd=ROOT, env=env, stdout=file, stderr=subprocess.STDOUT)
                file.flush()
                if not (args[0]==str(EE) and p.returncode and
                        log.read_text(errors='replace').splitlines()[-1:] == ['Another Electrical run owns the writer lock']
                        and time.monotonic()-start < 600):
                    break
                time.sleep(5)
        row = {'command':args, 'returncode':p.returncode, 'seconds':round(time.monotonic()-start,2), 'log':log.name}
        print(f"{name}: {p.returncode} ({row['seconds']} s)", flush=True)
        if args[0]==str(EE):
            for line in reversed(log.read_text(errors='replace').splitlines()):
                path = Path(line)
                if line.startswith(str(ROOT/'.tools/electrical/runs/') ) and (path/'report.json').is_file():
                    row['run'] = str(path.relative_to(ROOT))
                    report=json.loads((path/'report.json').read_text())
                    row['gates']=report['results']
                    row['versions']=report['versions']
                    break
        results[name]=row
        return row

    def boards():
        step('doctor',[EE,'doctor'])
        extended=step('extended',[EE,'simulate','--extended'])
        review=step('review',[EE,'review'])
        if 'run' in extended:
            step('rate-shaping',[PY,'-B',HERE.parent/'Rear sensitivity/shaping.py',ROOT/extended['run']])
        if 'run' in review:
            step('build-split',[PY,'-B',ROOT/'Tools/Electrical/check_build_split.py',ROOT/review['run']])

    def numerical():
        step('rear-sensitivity',[PY,'-B',HERE.parent/'Rear sensitivity/compare.py'])
        step('isolated-loop',[PY,'-B',HERE.parent/'Improvement review/stability.py',out/'ideal-loop.csv'])
        step('supplementary',[PY,'-B',HERE.parent/'Improvement review/reproduce.py',out/'supplementary'])

    def capture():
        for test in ('check_setup','check_frames','check_timing','check_pipeline','check_recovery','check_charge'):
            step(test,[PY,'-B',CAP/'tests'/(test+'.py')])
        step('recovery-month',[PY,'-B',CAP/'tests/check_recovery.py','--month'])
        step('replay',[PY,'-B',ROOT/'Firmware/replay.py'])

    def target():
        step('standalone-sdk',[sys.executable,'-B',HERE/'run_checks.py','--sdk-only',out])
        for bits in (16,24):
            row=step(f'iss300-{bits}',[sys.executable,'-B',CAP/'build_provider.py','--bits',bits,'--clean'])
            if row['returncode']==0:
                shutil.copyfile(ROOT/f'.tools/microlab/iss300-{bits}/link-report.json',out/f'iss300-{bits}.json')

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for future in [pool.submit(group) for group in (boards,numerical,capture,target)]:
            future.result()
    if results['extended'].get('run') and results['review'].get('run'):
        step('native-evidence',[PY,'-B',HERE/'preserve.py',out,ROOT/results['review']['run'],ROOT/results['extended']['run']])
    after=fingerprint()
    changed=[p for p in sorted(before.keys()|after.keys()) if before.get(p)!=after.get(p)]
    meta={'revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'dirty_electrical':subprocess.check_output(['git','status','--short','--','Motherboard','Daughterboard',
                                                     'Tools/Electrical','Firmware'],cwd=ROOT,text=True).splitlines(),
          'source_changes_during_run':changed,'platform':platform.platform(),'results':results}
    dump(out/'suites.json',meta)
    return bool(changed) or any(r['returncode'] for r in results.values())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='new evidence directory')
    parser.add_argument('--sdk-only',action='store_true',help='run the standalone Pico SDK capture library build')
    args=parser.parse_args()
    sys.exit(sdk(args.output.resolve()) if args.sdk_only else run(args.output.resolve()))
