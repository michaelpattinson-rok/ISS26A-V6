"""Render the saved Blender scenes onto the gallery's neutral background."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parents[1]
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'
OPTICAL = '08 Station one optical section'
# Blender's --python-expr receives fixed code. View names and paths are passed as data.
RENDER = """
import bpy, os
from pathlib import Path
out = Path(os.environ['V6_RENDER_TEMP'])
requested = os.environ['V6_RENDER_VIEW']
scenes = [bpy.data.scenes[requested]] if requested else list(bpy.data.scenes)
for scene in scenes:
    assert scene.camera and Path(scene.name).name == scene.name
    scene.render.resolution_percentage = int(os.environ['V6_RENDER_SCALE'])
    scene.render.filepath = str(out / (scene.name + '.png'))
    bpy.ops.render.render(write_still=True, scene=scene.name)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--view', default='', help='Exact Blender scene name, or the optical section title')
    parser.add_argument('--scale', type=int, choices=range(1,101), metavar='1..100', default=100)
    parser.add_argument('--output', type=Path, default=HERE/'Renders')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.view != OPTICAL:
        with tempfile.TemporaryDirectory(dir=args.output) as tmp:
            subprocess.run([BLENDER, '-b', '--disable-autoexec', str(HERE/'V6 Gallery.blend'),
                            '--python-exit-code','1','--python-expr',RENDER], check=True,
                           env={**os.environ,'V6_RENDER_TEMP':str(Path(tmp).resolve()),
                                'V6_RENDER_VIEW':args.view,'V6_RENDER_SCALE':str(args.scale)})
            for src in Path(tmp).glob('*.png'):
                with Image.open(src) as rgba:
                    rgb = Image.new('RGB',rgba.size,(239,242,241))
                    rgb.paste(rgba,mask=rgba.getchannel('A'))
                    rgb.save(args.output/src.name)
    if args.view in ('',OPTICAL):
        source=HERE.parent/'Mechanical/Rev 3/Views/Station 1 optical section.png'
        dest=args.output/(OPTICAL+'.png')
        if args.scale==100:
            shutil.copyfile(source,dest)
        else:
            with Image.open(source) as image:
                image.resize(tuple(max(1,n*args.scale//100) for n in image.size),Image.Resampling.LANCZOS).save(dest)


if __name__=='__main__':
    main()
