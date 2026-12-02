"""Build the registered Rev 3 cassette inside Autodesk Fusion."""
from pathlib import Path
import importlib
import json
import math
import sys
import traceback
import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 2 M2.5'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import build as base
import geometry as g
import hardware25 as h
import optics as o
importlib.reload(o)
NAME='V6 Rev 3 Mechanical'

def status(s):
    with (WORK/'build.log').open('a') as out: print(s,file=out)

def run(_):
    app=c.Application.get()
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(WORK/'reference.f3d')))
    try:
        (WORK/'build.log').write_text('')
        a=base.Assembly(app,doc)
        doc.name=NAME
        a.appearances.update({k:v for k in base.COLORS if (v:=a.design.appearances.itemByName('Rev 1 '+k))})
        old={occ.component.name:occ for occ in a.root.occurrences}
        oldholder=old['Shared lower holder'].component.bRepBodies.item(0)
        old['M2.5 tower fasteners'].deleteMe()
        wells=a.create('M2.5 tower fasteners')
        for side in (-1,1):
            for ax in o.TOWER_X:
                tag=f'Tower {ax:.1f} {side:+d}'
                a.body(wells,tag+' M2.5 x 6',h.screw25(side,ax,o.TOWER_Y,0,'Z',h.TOWER_SEAT,-1,6),'fastener','screw')
                a.body(wells,tag+' captive nut',h.nut25(side,ax,o.TOWER_Y,0,'Z',h.TOWER_NUT),'fastener','thread')
        newholder=o.adjust_holder(g.BREP.copy(oldholder))
        old['Shared lower holder'].deleteMe()
        a.component('Shared lower holder',newholder,'printed','holder',print_axis='-Z')
        for side in (-1,1):
            b=o.tower(side)
            for st,x,s,t,material in o.T:
                if s==side: o.quadrant(b,x,s,st)
            a.component('Tower '+('1 and 3' if side<0 else '2 and 4'),b,'printed','tower',print_axis='-Z')
        data=json.loads((WORK/'footprints.json').read_text())
        routing=[]
        for st,x,s,t,material in o.T:
            status(f'Station {st}')
            lower=tuple(g.lower_routes(x,s,data['Motherboard'][f'D1{st}']))
            upper=tuple(o.leads(x,s,data['Daughterboard'][f'D{st}1']))
            parts,tapes,bridge=o.station(x,s,lower,upper)
            for solid,name in zip(parts,o.NAMES):
                status((name,solid.lumps.count,[g.bounds(chunk) for chunk in solid.lumps]))
                a.component(f'{st} {name}',solid,'printed' if name=='Sensor frame' else 'closure',
                            'station',print_axis='+Z')
            ref=a.create(f'{st} Detector packages and conductors')
            for body,title,col in zip(o.detector(x,s),('FDS100 keyed metal package','FDS100 glass window'),('sensor','glass')):
                a.body(ref,title,body,col,'detector')
            for body,title,col in zip(g.detector_lower(x,s),('FDS1010 ceramic package','FDS1010 active face'),('ceramic','glass')):
                a.body(ref,title,body,col,'detector')
            for pin,path in upper:
                title={'1':'A','2':'G','3':'K'}[pin]
                end=path[-1]
                a.body(ref,'FDS100 '+title+' formed leg',g.emit_path(path,.2),'wire','lead')
                a.body(ref,'FDS100 '+title+' solder fillet',g.cylinder((end[0],-s*.81,end[2]),
                       (end[0],-s*1.19,end[2]),.44,.31),'solder','solder')
                routing.append(dict(station=st,detector='FDS100',pin=pin,path=path,length=sum(math.dist(p,q) for p,q in zip(path,path[1:]))))
            for pin,jacket,bare in lower:
                title='red anode' if pin=='1' else 'black cathode'
                a.body(ref,'FDS1010 '+title+' jacket',g.emit_path(jacket,.35),'red' if pin=='1' else 'black','lead')
                a.body(ref,'FDS1010 '+title+' stripped tail',g.emit_path(bare,.128),'wire','lead')
                ex,ey,ez=bare[-1]
                a.body(ref,'FDS1010 '+title+' solder fillet',g.vertical(ex,ey,-1.99,-1.615,.41,.49),'solder','solder')
                routing.append(dict(station=st,detector='FDS1010',pin=pin,path=jacket+bare,length=sum(math.dist(p,q) for p,q in zip(jacket,jacket[1:]))+math.dist(*bare)-.03))
            for part,label in zip(tapes,('Upper lead exit tape','Lower wire exit tape')):
                a.body(ref,label,part,'tape','tape')
            fast=a.create(f'{st} Station fasteners')
            for joint,(ax,ay,seat,nt) in o.axes(x).items():
                a.body(fast,joint+' M2.5 x 6',h.screw25(s,ax,ay,0,'Z',seat,-1,6),'fastener','screw')
                if joint=='Keeper':
                    ntbody=g.subtract(g.vertical(ax,s*ay,nt,nt+4,2.0),g.vertical(ax,s*ay,nt-.05,nt+4.05,1.26))
                else:
                    ntbody=h.nut25(s,ax,ay,0,'Z',nt)
                a.body(fast,joint+(' heat insert' if joint=='Keeper' else ' captive nut'),ntbody,'fastener','thread')
            status(f'Station {st} complete')
        (WORK/'routes.json').write_text(json.dumps(routing))
        target=WORK/'mechanics.f3d'
        status('Exporting')
        assert a.design.exportManager.execute(a.design.exportManager.createFusionArchiveExportOptions(str(target),a.root))
        status('Complete')
    except BaseException:
        status(traceback.format_exc())
        raise
    finally:
        doc.close(False)
