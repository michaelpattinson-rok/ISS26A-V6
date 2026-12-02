"""Build legible inspection sheets for review on a large screen."""
from pathlib import Path
from PIL import Image, ImageDraw
import sys
from common import BOARDS
run=Path(sys.argv[1])
for name in BOARDS:
    d=run/name
    pics=sorted(p for p in d.glob('*.png') if p.name!='sheet-1.png')
    for i in range(0,len(pics),8):
        page=Image.new('RGB',(1600,4*300),'#f3f4f5');label=ImageDraw.Draw(page)
        for j,p in enumerate(pics[i:i+8]):
            im=Image.open(p).convert('RGB');im.thumbnail((790,265))
            x,y=800*(j%2),300*(j//2);page.paste(im,(x+(800-im.width)//2,y+22));label.text((x+8,y+3),p.stem,fill='#1d3842')
        page.save(run/(name+f'-inspection-{i//8+1}.jpg'),quality=90)
