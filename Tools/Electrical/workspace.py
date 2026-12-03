"""Project-local entry point. Production design files are read-only inputs."""
from collections import Counter
import tempfile
import argparse, datetime, fcntl, html, platform, re, sys, time, traceback, uuid
from common import *

def prepare_config():
    cfg=Path(os.environ['KICAD_CONFIG_HOME'])/'10.0'
    cfg.mkdir(parents=True,exist_ok=True)
    for name in ('fp-lib-table','sym-lib-table'):
        if not (cfg/name).exists(): shutil.copy2(APP/'SharedSupport/template'/name,cfg/name)
    common=cfg/'kicad_common.json'
    if not common.exists(): dump(common,{'environment':{'vars':{}},'do_not_show_again':{'update_check':True}})

def doctor(out):
    commands={'kicad':[CLI,'version'],'python':[PYTHON,'--version'],'uv':[RT/'bin/uv','--version'],
              'ngspice':[RT/'spice/bin/ngspice','-v'],'pcbnew':[KP,'-B','-c','import pcbnew;print(pcbnew.GetBuildVersion())']}
    for label,args in commands.items(): execute(args,out/(label+'.log'))
    for args in ('sch erc','pcb drc','sch export svg','pcb export svg','pcb render','pcb export gerbers','pcb export drill','sch export netlist','pcb export pos'):
        execute([CLI,*args.split(),'--help'],out/'capabilities.log')
    dump(out/'environment.json',{'arch':platform.machine(),'os':platform.mac_ver()[0],'git':git_state(),
        'executables':{k:str(v[0]) for k,v in commands.items()},'environment':{k:os.environ[k] for k in os.environ if k.startswith(('KICAD','UV_','EE_','XDG_','MPLCONFIG'))},
        'versions':{k:(out/(k+'.log')).read_text().splitlines()[1:9] for k in commands}})
def git_state():
    p=subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True)
    return {'revision':p.stdout.strip(),'dirty':subprocess.check_output(['git','status','--porcelain'],text=True)} if p.returncode==0 else {'revision':None,'dirty':None,'reason':p.stderr.strip()}
def stage(work,initial):
    for n in BOARDS: copy_board(n,work,initial)
    for rel in ['Hand BOM.csv','Mechanical/Fit/.work/mesh.json','Mechanical/Fit/Source/dimensions.py']:
        dest=work/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,dest)
    shutil.copytree(ROOT/'Verification/Factory review',work/'Verification/Factory review')
    (work/'Tools').mkdir()
    for p in (ROOT/'Tools').glob('*.py'):shutil.copy2(p,work/'Tools'/p.name)

def gui(project,editor,out):
    if editor=='kicad':exe=APP/'MacOS/kicad'; suffix='.kicad_pro'
    else:exe=APP/f'Applications/{editor}.app/Contents/MacOS/{editor}';suffix='.kicad_sch' if editor=='eeschema' else '.kicad_pcb'
    path=project.with_suffix(suffix)
    cfg=out/'editor-config'
    shutil.copytree(Path(os.environ['KICAD_CONFIG_HOME']),cfg)
    env=dict(os.environ,KICAD_CONFIG_HOME=str(cfg))
    with (out/(editor+'.log')).open('w') as log:
        proc=subprocess.Popen([exe,path],cwd=path.parent,env=env,stdout=log,stderr=log,start_new_session=True)
    time.sleep(4)
    if proc.poll() is not None: raise RuntimeError(f'{editor} exited {proc.returncode}')
    cmd=subprocess.check_output(['ps','-p',str(proc.pid),'-o','command='],text=True).strip()
    if str(path) not in cmd or str(exe) not in cmd: raise RuntimeError('Unexpected GUI process '+cmd)
    if editor!='kicad':
        deadline=time.monotonic()+60
        while not (path.parent/('~'+path.name+'.lck')).exists():
            if proc.poll() is not None or time.monotonic()>deadline:raise RuntimeError('GUI file lock not observed; inspect the new editor for a first-run dialog')
            time.sleep(.5)
    dump(out/(editor+'-process.json'),{'pid':proc.pid,'command':cmd,'config':str(cfg),'version':subprocess.check_output([CLI,'version'],text=True).strip()})

def compare(a,b,out):
    for base in (a,b):
        if not base.is_dir():raise ValueError('Comparison requires two checkpoint directories')
    changed=[]
    def findings(file):
        data=json.loads(file.read_text())
        return Counter(json.dumps([v.get('type'),v.get('severity'),v.get('description'),
                        sorted(i.get('uuid','') for i in v.get('items',[]))])
                       for group in [data,*data.get('sheets',[])]
                       for key in ('violations','unconnected_items','schematic_parity')
                       for v in group.get(key,[]))
    for n in BOARDS:
        variants=[]
        for side,base in [('before',a),('after',b)]:
            d=out/n/side;d.mkdir(parents=True)
            src=base/n
            if any(p.is_symlink() for p in src.rglob('*')) or list(src.rglob('~*.lck')):
                raise ValueError('Comparison requires a closed, saved project: '+str(src))
            with tempfile.TemporaryDirectory(dir=d) as tmp:
                private=Path(tmp)/n
                shutil.copytree(src,private)
                p=private/(n+'.kicad_pcb')
                execute([CLI,'sch','export','netlist','--format','kicadxml','-o',d/'nets.xml',p.with_suffix('.kicad_sch')],d/'commands.log')
                execute([PYTHON,HERE/'views.py',p,d],d/'commands.log')
                for domain,path,switches in [('sch',p.with_suffix('.kicad_sch'),['erc']),('pcb',p,['drc','--schematic-parity','--all-track-errors','--severity-all'])]:
                    execute([CLI,domain,*switches,'--format','json','-o',d/(domain+'.json'),path],d/'commands.log')
            variants.append((members(d/'nets.xml',n),json.loads((d/'geometry.json').read_text()),findings(d/'sch.json')+findings(d/'pcb.json')))
        old,new=variants
        added=new[2]-old[2]
        dump(out/n/'comparison.json',{'pin_groups_equal':old[0]==new[0],
             'removed_pin_groups':[g for g in old[0] if g not in new[0]],'added_pin_groups':[g for g in new[0] if g not in old[0]],
             'changed_footprints':[ref for ref in sorted(old[1]['parts'].keys()|new[1]['parts'].keys()) if old[1]['parts'].get(ref)!=new[1]['parts'].get(ref)],
             'old_or_retained_violations':list((old[2]&new[2]).elements()),'resolved_violations':list((old[2]-new[2]).elements()),'new_violations':list(added.elements())})
        execute([PYTHON,HERE/'pixels.py',out/n/'before',out/n/'after',out/n],out/'diff.log')
        if old[0]!=new[0] or added:changed.append(n)
    if changed:raise ValueError('Changed connectivity or new native findings: '+', '.join(changed))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['bootstrap','doctor','inventory','baseline','open','render','check','simulate','compare','demo','bom','fabricate','review'])
    parser.add_argument('--board',choices=BOARDS);parser.add_argument('--region');parser.add_argument('--before',type=Path);parser.add_argument('--after',type=Path)
    parser.add_argument('--editor',choices=['pcbnew','eeschema','kicad'],default='kicad')
    parser.add_argument('--extended', action='store_true', help='Run power, overload recovery and interference regressions with simulate')
    args=parser.parse_args()
    if args.extended and args.command!='simulate':parser.error('--extended requires simulate')
    selected=[args.board] if args.board else BOARDS
    if args.region and not args.board:parser.error('--region requires --board')
    lock=(RT/'writer.lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:sys.exit('Another Electrical run owns the writer lock')
    initial=sources();source_view=initial.copy();cmd=args.command
    run=RT/'runs'/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+cmd+'-'+uuid.uuid4().hex[:6])
    run.mkdir(parents=True);work=run/'checkpoint';work.mkdir()
    results={}
    def step(label,fn):
        try:fn();results[label]={'status':'passed'}
        except Exception as exc:
            status='blocked' if isinstance(exc,FileNotFoundError) else 'failed'
            results[label]={'status':status,'detail':str(exc)}
            with (run/'errors.log').open('a') as f:traceback.print_exc(file=f)
    dump(run/'sources.json',initial)
    def finish():
        if sources()!=initial:results['production hash guard']={'status':'failed','detail':'Production changed during run; inspect concurrent changes'}
        else:results['production hash guard']={'status':'passed'}
        inventory={str(p.relative_to(run)):digest(p) for p in run.rglob('*') if p.is_file() and work not in p.parents}
        report={'command':vars(args)|{'before':str(args.before),'after':str(args.after)},'results':results,
                'source_manifest':'sources.json','support_inputs':{str(p.relative_to(ROOT)):digest(p) for p in [ROOT/'Mechanical/Fit/.work/mesh.json',ROOT/'Mechanical/Fit/Source/dimensions.py'] if p.exists()},
                'dependencies':{str(p.relative_to(ROOT)):digest(p) for p in list(HERE.glob('*'))+list((ROOT/'Tools').glob('*.py')) if p.is_file()},
                 'exit_status':int(any(v['status'] in ('failed','blocked') for v in results.values())),
                'scope':{'measured_hardware':'not run','vendor_amplifier_overload':results.get('recovery',{'status':'not run'})['status'],'physical_overload_recovery':'not measured','full_detector_and_cassette_3d':'unsupported'},
                'versions':{'KiCad':subprocess.check_output([CLI,'version'],text=True).strip() if CLI.exists() else None,'macOS':platform.mac_ver()[0],'uv':subprocess.check_output([RT/'bin/uv','--version'],text=True).strip() if (RT/'bin/uv').exists() else None},
                'outputs':inventory,'git':git_state(),'toolchain':{str(p):digest(p) for p in (CLI,KP,PYTHON,RT/'spice/bin/ngspice',RT/'bin/uv') if p.is_file()}}
        dump(run/'report.json',report)
        (run/'report.md').write_text('# Electrical '+cmd+'\n\n'+'\n'.join(f"* {k} ({v['status']}) {v.get('detail','')}" for k,v in results.items())+'\n')
        from gallery import write_gallery
        write_gallery(run,cmd,results,source_view)
        print(run,flush=True)
        return int(any(v['status'] in ('failed','blocked') for v in results.values()))
    if cmd=='bootstrap':
        step(cmd,lambda:execute([HERE/'bootstrap'],run/'bootstrap.log'));return finish()
    step('configuration',prepare_config)
    if results['configuration']['status']!='passed':return finish()
    if cmd=='doctor':step(cmd,lambda:doctor(run));return finish()
    if cmd=='compare':
        if not args.before or not args.after:parser.error('--before and --after required')
        step(cmd,lambda:compare(args.before.resolve(),args.after.resolve(),run));return finish()
    def checkpoint():
        if not args.before:
            stage(work,initial)
            return
        src=args.before.resolve()
        if src.parent.parent != RT/'runs' or src.name!='checkpoint':
            raise ValueError('Select a previous Electrical run checkpoint')
        paths=list(src.rglob('*'))
        if any(p.is_symlink() or p.name.startswith('~') and p.suffix=='.lck' for p in paths):
            raise ValueError('Input checkpoint contains a symlink or an open editor')
        hashes={str(p.relative_to(src)):digest(p) for p in paths if p.is_file()}
        shutil.copytree(src,work,dirs_exist_ok=True)
        for rel,sha in hashes.items():
            if digest(work/rel)!=sha or digest(src/rel)!=sha:raise RuntimeError('Input checkpoint changed: '+rel)
        dump(run/'production-at-start.json',initial)
        dump(run/'checkpoint-inputs.json',hashes)
        source_view.clear()
        source_view.update(hashes)
        dump(run/'sources.json',source_view)
    step('checkpoint',checkpoint)
    if results['checkpoint']['status']!='passed':return finish()
    for n in selected:
        d=run/n;d.mkdir();pcb=work/n/(n+'.kicad_pcb');sch=pcb.with_suffix('.kicad_sch')
        def call(label,argv):step(n+' '+label,lambda:execute(argv,d/(label+'.log')))
        if cmd in ('baseline','inventory','review','demo','simulate','check'):
            call('netlist',[CLI,'sch','export','netlist','--format','kicadxml','-o',d/'nets.xml',sch])
            call('geometry',[KP,HERE/'native.py',pcb,d/'geometry.json'])
            if (d/'nets.xml').exists():dump(d/'connectivity.json',members(d/'nets.xml',n))
        if cmd in ('render','review','baseline'):
            call('render',[PYTHON,HERE/'views.py',pcb,d,*([args.region] if args.region else [])])
        if cmd in ('check','review','baseline','demo'):
            call('ERC',[CLI,'sch','erc','--exit-code-violations','--format','json','-o',d/'erc.json',sch])
            call('DRC',[CLI,'pcb','drc','--schematic-parity','--all-track-errors','--severity-all','--exit-code-violations','--format','json','-o',d/'drc.json',pcb])
        if cmd in ('bom','review','fabricate'):
            call('assembly',[PYTHON,HERE/'assembly.py',pcb,d])
        if cmd in ('fabricate','review'):
            call('gerbers',[CLI,'pcb','export','gerbers','--check-zones','--use-drill-file-origin','--no-protel-ext','--precision','6','--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts','-o',d/'draft',pcb])
            call('drills',[CLI,'pcb','export','drill','--excellon-separate-th','--drill-origin','plot','-o',d/'draft',pcb])
        if cmd=='open':step(n+' GUI',lambda:gui(pcb,args.editor,d))
    if cmd in ('check','review'):
        scripts=[('electrical',[PYTHON,'check_electrical.py','--layout','--jlc-silk']),('joint',[KP,'check_joint.py']),('CAM',[PYTHON,'check_cam.py','--factory-archives','--stress']),('capacity',[PYTHON,'check_upright_fit.py','--kicad-python',KP]),('lower fit',[PYTHON,'check_lower_fit.py'])]
        os.environ['EE_CAM_RENDERER']='resvg'
        for label,(py,script,*opts) in scripts:step(label,lambda:execute([py,work/'Tools'/script,*opts],run/(label+'.log')))
        step('upright fit',lambda:execute([PYTHON,work/'Daughterboard/check_layout.py',KP],run/'upright-fit.log'))
    if cmd in ('simulate','review'):
        if len(selected)!=2:parser.error('Joined simulations need both boards')
        for label,argv in [('receiver',[PYTHON,work/'Tools/check_receiver_spice.py',*[run/n/'nets.xml' for n in BOARDS]]),('noise',[PYTHON,work/'Tools/receiver_noise.py']),('sweeps',[PYTHON,HERE/'sweep.py',run])]:
            step(label,lambda:execute(argv,run/(label+'.log'),run))
    if args.extended:
        suite=work/'Tools/Electrical/regression'
        if not suite.exists():
            shutil.copytree(HERE/'regression',suite)
        dump(run/'regression-inputs.json',{str(p.relative_to(work)):digest(p) for p in suite.rglob('*') if p.is_file()})
        def run_study(label):
            dest=run/label
            dest.mkdir()
            if label=='recovery':
                for url,archive,*_ in json.loads((suite/'models.json').read_text()).values():
                    if not (RT/'models'/archive).is_file():
                        raise FileNotFoundError(f'Missing pinned model {archive}. Source: {url}')
            options = ['--json', dest/'results.json'] if label == 'bias_filter' else []
            execute([PYTHON,suite/(label+'.py'),run,*options],dest/'run.log',dest)
        for label in ('power','bias_filter','recovery','interference','midpoint_noise'):
            step(label,lambda:run_study(label))
        step('extended summary',lambda:execute([PYTHON,suite/'report.py',run],run/'extended-summary.log',run))
    if cmd=='review':step('inspection sheets',lambda:execute([PYTHON,HERE/'contact.py',run],run/'inspection.log'))
    if cmd=='demo':step('bounded edits and fault',lambda:execute([PYTHON,HERE/'demo.py',run,*selected],run/'demo.log'))
    return finish()
if __name__=='__main__':sys.exit(main())
