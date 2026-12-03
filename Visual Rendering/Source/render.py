"""Render editable V6 gallery cameras with Metal Cycles."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

from gallery_export import ASSEMBLY, flatten

HERE = Path(__file__).resolve().parents[1]
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--view', help='Exact Blender scene name')
    parser.add_argument('--scale', type=int, choices=range(1,101), metavar='1..100', default=100)
    parser.add_argument('--output', type=Path, default=HERE/'Renders')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output) as raw:
        command = [BLENDER, '-b', str(HERE/'V6 Gallery.blend'), '--disable-autoexec',
                   '--python-exit-code', '1', '-P', str(HERE/'Source/cycles_camera.py'),
                   '--', raw, '--scale', str(args.scale)]
        if args.view:
            command.extend(('--view', args.view))
        subprocess.run(command, check=True)
        for src in Path(raw).glob('*.png'):
            destination = args.output/src.name
            with Image.open(src) as rgba:
                frame = flatten(rgba)
            if src.stem == ASSEMBLY[-1]:
                frame = frame.convert('RGBA')
            frame.save(src, format='PNG')
            src.replace(destination)


if __name__ == '__main__':
    main()
