"""Generate views in native board coordinates. Only underside presentation is mirrored."""
import sys,json,re,html
from pathlib import Path
from common import *
import resvg_py
import pypdfium2 as pdf
import xml.etree.ElementTree as ET

def image(svg,png,width):
    png.write_bytes(resvg_py.svg_to_bytes(svg_string=svg,dpi=96,width=width,background='#24313a'))

def schematic(board,d):
    name=board.stem
    execute([CLI,'sch','export','svg','-o',d,board],d/'commands.log')
    execute([CLI,'sch','export','pdf','-o',d/'schematic.pdf',board],d/'commands.log')
    pages=pdf.PdfDocument(d/'schematic.pdf')
    for i,page in enumerate(pages):
        page.render(scale=min(3,6000/page.get_width())).to_pil().save(d/f'sheet-{i+1}.png')
    return len(pages)

def regions(name):
    if name=='Daughterboard':
        return {**{f'S{i}-input-feedback': [f'D{i}1',f'U{i}1',f'R{i}03',f'C{i}03',f'C{i}04'] for i in range(1,5)},'joint':['J1'],'calibration':['C104','C204','C304','C404']}
    return {**{f'S{i}-input-feedback':[f'D1{i}',f'U1{i}',f'R{593+i*10}',f'C{593+i*10}'] for i in range(1,5)},
        **{f'S{i}-shaper':[f'U{i}',f'R{20*i-19}',f'C{10*i-9}',f'C{10*i-4}'] for i in range(1,5)},
        **{f'ADC-{i}-input':[f'C{2+5*i}',f'R{3+10*i}',f'R{4+10*i}'] for i in range(8)},
        'ADC-reference':['U6','C50'],'switching-supply':['U42','L1'],'SD':['J4','U44'],'calibration':['R82','R83','U46'],'joint':['J2']}

def crop(src,box,back):
    x,y,r,b=box
    group=src[src.index('<g '):src.rindex('</svg>')]
    if back: group=f'<g transform="translate({x+r} 0) scale(-1 1)">{group}</g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{r-x}mm" height="{b-y}mm" viewBox="{x} {y} {r-x} {b-y}">'+group+'</svg>')

def render(board,d,query=None):
    name=board.stem; log=d/'commands.log'
    execute([KP,HERE/'native.py',board,d/'geometry.json'],log)
    geo=json.loads((d/'geometry.json').read_text()); parts=geo['parts']
    layers={'front':'F.Cu,F.SilkS,Edge.Cuts','underside':'B.Cu,B.SilkS,Edge.Cuts',
            'assembly-front':'F.Fab,F.SilkS,F.Mask,Edge.Cuts','assembly-underside':'B.Fab,B.SilkS,B.Mask,Edge.Cuts'}
    layers.update({k:k+',Edge.Cuts' for k in ('F.Cu','In1.Cu','In2.Cu','B.Cu')})
    if query:
        layers={name:layer for name,layer in layers.items() if name.startswith('assembly-')}
    sources={}
    for tag,layer in layers.items():
        path=d/(tag+'.svg')
        execute([CLI,'pcb','export','svg','--mode-single','--exclude-drawing-sheet','--layers',layer,'-o',path,board],log)
        sources[tag]=path.read_text()
        svg=crop(sources[tag],geo['bounds'],'underside' in tag)
        path.write_text(svg);image(svg,path.with_suffix('.png'),2200)
    catalog_by_name=regions(name)
    selections=catalog_by_name if query is None else {query:catalog_by_name[query]} if query in catalog_by_name else {'selection':query}
    catalog={}
    for tag,refs in selections.items():
        if isinstance(refs,str):
            if refs.startswith('net='):
                net=refs[4:]; positions=[(x,y,x,y) for fp in parts.values() for _,n,x,y in fp['pad_instances'] if n.lstrip('/')==net.lstrip('/')]
            elif refs.startswith('box='):
                bounds=list(map(float,refs[4:].split(',')))
                if len(bounds)!=4 or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]:raise ValueError('Use box=xmin,ymin,xmax,ymax in mm')
                positions=[bounds]
            else: positions=[parts[refs]['bounds']]
        else: positions=[parts[r]['bounds'] for r in refs]
        if not positions: raise ValueError('No match for '+str(refs))
        a,b,c,e=zip(*positions);box=[min(a)-2,min(b)-2,max(c)+2,max(e)+2]
        if tag=='joint':
            box[1]-=9 if name=='Daughterboard' else 2
            box[3]+=3
        catalog[tag]={'selection':refs,'editor_box_mm':box}
        for side in ('front','underside'):
            svg=crop(sources['assembly-'+side],box,side=='underside')
            path=d/(tag+'-'+side+'.svg');path.write_text(svg);image(svg,path.with_suffix('.png'),1100)
    dump(d/'regions.json',{'board':name,'pcb_sha256':digest(board),'views':catalog,'underside':'mirrored around crop center','copper':'saved fills'})
    if query:return
    for tag,options in [('top',[]),('bottom',['--side','bottom']),('oblique',['--rotate','35,0,20'])]:
        execute([CLI,'pcb','render','--width','1400','--height','850',*options,'-o',d/(tag+'-3d.png'),board],log)

if __name__=='__main__':
    p=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)==3:schematic(p.with_suffix('.kicad_sch'),d)
    render(p,d,sys.argv[3] if len(sys.argv)>3 else None)
