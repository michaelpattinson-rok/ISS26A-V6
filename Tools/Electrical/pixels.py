from pathlib import Path
import sys
from PIL import Image, ImageChops,ImageOps
from common import dump
a,b,out=map(Path,sys.argv[1:4]);stats={}
for src in sorted(a.glob('*.png')):
    x=Image.open(src).convert('RGB');y=Image.open(b/src.name).convert('RGB')
    if x.size!=y.size:stats[src.name]={'dimensions_changed':[x.size,y.size]};continue
    diff=ImageChops.difference(x,y);box=diff.getbbox()
    stats[src.name]={'changed_bounds_px':box}
    if box:
        diff.crop(box).save(out/('difference-'+src.name))
dump(out/'visual-differences.json',stats)
