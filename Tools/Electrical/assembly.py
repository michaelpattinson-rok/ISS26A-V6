"""Create a searchable offline component locator and the draft assembly files."""
import csv
import html
import json
import shutil
import sys
from pathlib import Path

from common import HERE, KP, execute

pcb, output = map(Path, sys.argv[1:3])
board = pcb.stem
execute([KP, HERE / 'native.py', pcb, output / 'geometry.json'], output / 'assembly.log')
geometry = json.loads((output / 'geometry.json').read_text())
draft = output / 'draft'
draft.mkdir(exist_ok=True)
for source in pcb.parent.glob('Factory *.csv'):
    if source.name != 'Factory cost.csv':
        shutil.copy2(source, draft / source.name)

with (pcb.parent.parent / 'Hand BOM.csv').open(newline='') as source:
    with (draft / 'Hand BOM.csv').open('w', newline='') as dest:
        reader = csv.DictReader(source)
        writer = csv.DictWriter(dest, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(row for row in reader if row['Board'] == board)

rows = []
outlines = []
for ref, part in sorted(geometry['parts'].items()):
    x, y, right, bottom = part['bounds']
    side = part['side']
    escaped = html.escape(ref, quote=True)
    nets = ', '.join(sorted({p[0] for p in part['pads'].values() if p[0]}))
    cells = ''.join('<td>'+html.escape(value)+'</td>' for value in (part['value'], side, nets))
    rows.append(f'<tr><th><button data-ref="{escaped}">{escaped}</button></th>{cells}</tr>')
    outlines.append(f'<rect data-ref="{escaped}" class="{side}" x="{x}" y="{y}" width="{right-x}" height="{bottom-y}"><title>{escaped}</title></rect>')

xmin, ymin, xmax, ymax = geometry['bounds']
page = (HERE / 'parts.html').read_text()
for token, value in {'@BOARD@':board, '@BOUNDS@':f'{xmin-1} {ymin-1} {xmax-xmin+2} {ymax-ymin+2}',
                     '@PARTS@':''.join(outlines),'@ROWS@':''.join(rows)}.items():
    page = page.replace(token, value)
(output / 'parts.html').write_text(page)
