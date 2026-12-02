from pathlib import Path
from html import escape
from urllib.parse import quote
from common import BOARDS

def write_gallery(run,cmd,results,initial):
    def link(p,label=None):
        rel=str(p.relative_to(run))
        return f'<a href="{quote(rel)}">{escape(label or rel)}</a>'
    body=[f'<h1>V6 electrical {escape(cmd)}</h1>','<p>Saved copper fills. Coordinates are millimetres in the KiCad editor. Underside views look directly at the back. Individual copper layers use the unmirrored editor view.</p>',
          '<nav>'+link(run/'report.md','Check results')+' · '+link(run/'report.json','Run manifest')+' · '+link(run/'sources.json','Source hashes')+'</nav>']
    for board in BOARDS:
        folder=run/board
        if not folder.exists():continue
        sha=initial[board+'/'+board+'.kicad_pcb']
        body.append('<h2>'+board+'</h2><p>PCB '+sha[:16]+'</p>')
        for label,names in [('Schematic',[p.stem for p in sorted(folder.glob('sheet-*.png'))]),('Populated views',['top-3d','bottom-3d','oblique-3d']),('Board and fabrication',['front','underside','assembly-front','assembly-underside','F.Cu','In1.Cu','In2.Cu','B.Cu'])]:
            tiles=[]
            for n in names:
                img=folder/(n+'.png')
                if img.exists():
                    dest=folder/('schematic.pdf' if n.startswith('sheet-') else n+'.svg')
                    tiles.append('<figure>'+link(dest if dest.exists() else img,n)+f'<a href="{quote(str(img.relative_to(run)))}"><img loading="lazy" alt="{n}" src="{quote(str(img.relative_to(run)))}"></a></figure>')
            if tiles:body.extend(['<h3>'+label+'</h3><section>',*tiles,'</section>'])
        if (folder/'parts.html').exists():body.append('<p>'+link(folder/'parts.html','Search components and nets')+'</p>')
        crops=[p for p in sorted(folder.glob('*.svg')) if (p.stem.endswith(('-front','-underside')) and not p.stem.startswith('assembly-'))]
        if crops:body.append('<h3>Inspection regions</h3><ul>'+''.join('<li>'+link(p,p.stem)+'</li>' for p in crops)+'</ul>')
    if (run/'simulation').is_dir():
        body.append('<h2>Receiver simulation</h2><p>'+ ' · '.join(link(run/'simulation'/x,y) for x,y in [('pulse.svg','Signed response'),('ac.svg','AC response'),('sweep.csv','Detector sweep'),('assumptions.json','Model and limits')])+'</p>')
    links=[p for p in sorted(run.rglob('*')) if p.is_file() and 'checkpoint' not in p.relative_to(run).parts and p.name!='index.html']
    body.append('<h2>Files and raw evidence</h2><details><summary>Browse files</summary><ul>'+''.join('<li>'+link(p)+'</li>' for p in links)+'</ul></details>')
    (run/'index.html').write_text('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>V6 electrical review</title><style>body{font:16px/1.5 system-ui;margin:2em auto;padding:0 1em;max-width:78em;color:#19333b}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1em}figure{margin:0}img{width:100%;display:block}a{color:#006258}ul{columns:2}li{break-inside:avoid;overflow-wrap:anywhere}</style>'+''.join(body))
