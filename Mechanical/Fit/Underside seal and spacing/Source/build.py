"""Derive a local fit archive and the two print configurations from the released Fusion archive."""
from pathlib import Path
from math import dist
import hashlib
import importlib
import json
import sys
import traceback
import adsk.core as c
import adsk.fusion as f

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
import article
importlib.reload(article)
from article import FIT, REV, WORK, PRINT, NAME, COPY, g, rev, export


def run(_):
    PRINT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    source=REV/'V6 Rev 3 Mechanical.f3d'
    data=json.loads((REV/'Evidence/Results.json').read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==data['sha256'][source.name]
    app=c.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(source)))
    log=(WORK/'build.log').open('w')
    try:
        doc.name=NAME
        design=f.Design.cast(app.activeProduct)
        design.designType=f.DesignTypes.DirectDesignType
        root=design.rootComponent
        comps={occ.component.name:occ.component for occ in root.occurrences}
        def put(component, body, solid):
            old=comps[component].bRepBodies.itemByName(body)
            assert old and solid.lumps.count==1,(component,body,solid.lumps.count)
            color=old.appearance
            old.deleteMe()
            b=comps[component].bRepBodies.add(solid)
            b.name=body
            b.appearance=color
        def first(name):return COPY(comps[name].bRepBodies.item(0))
        def replace(name,solid):put(name,comps[name].bRepBodies.item(0).name,solid)
        routes=[]
        for st,x,side,t,material in rev.T:
            print('Station',st,file=log,flush=True)
            frame_name=f'{st} Sensor frame'
            cap_name=f'{st} Lower wire cap'
            pack=f'{st} Detector packages and conductors'
            frame=first(frame_name)
            cap=first(cap_name)
            lower=[r for r in data['routes'] if r['station']==st and r['detector']=='FDS1010']
            pads={'pads':{r['pin']:{'at':r['path'][-1][:2]} for r in lower}}
            low=list(g.lower_routes(x,side,pads))
            tape=article.make_seal(frame,cap,x,side,[jacket for pin,jacket,tail in low])
            put(pack,'Lower wire exit tape',tape)
            replace(cap_name,cap)
            article.print_part(f'{st} Overlap cap',cap)
            # Restore the pilot in the print only, using the same delta as the Rev 3 release.
            pilot=rev.previous.frame(x,side,low,pilot=True)
            g.subtract(pilot,rev.previous.frame(x,side,low))
            article.print_part(f'{st} Overlap frame 18.30',g.union(COPY(frame),pilot))
            if st==1:
                article.reduced_frame(frame,x,side)
                fork=article.reduced_fork(first('1 Flange fork'),x,side)
                replace('1 Flange fork',fork)
                article.print_part('1 Flange fork 17.30',fork)
                article.print_part('1 Overlap frame 17.30',g.union(COPY(frame),pilot))
                for name in ('FDS100 keyed metal package','FDS100 glass window'):
                    old=comps[pack].bRepBodies.itemByName(name)
                    put(pack,name,g.located(old,g.translation(0,0,-1)))
                for r in data['routes']:
                    if r['station']!=1 or r['detector']!='FDS100':continue
                    route=article.reduced_lead(r['pin'],r['path'])
                    letter={'1':'A','2':'G','3':'K'}[r['pin']]
                    put(pack,'FDS100 '+letter+' formed leg',g.emit_path(route,.20))
                    routes.append(dict(pin=r['pin'],path=route,length_mm=sum(dist(p,q) for p,q in zip(route,route[1:]))))
            replace(frame_name,frame)
        (WORK/'formed.json').write_text(json.dumps(routes))
        # Use a local exchange archive only. Never save over the release or into its cloud lineage.
        staged=WORK/(NAME+'.f3d')
        assert design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(str(staged),root))
        print('Exported',staged.stat().st_size,file=log,flush=True)
    except BaseException:
        print(traceback.format_exc(),file=log,flush=True)
        raise
    finally:
        log.close()
        doc.close(False)
