"""Assemble the published gallery and its 4K copies from native camera PNGs."""

import argparse
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from gallery_layout import CONNECTOR_CANVAS, CONNECTOR_PANELS, HALF_EDGE, LONG_EDGE, scaled_size

MATTE = (239, 242, 241)
PAPER = (248, 248, 244)
INK = (28, 53, 47)
FONT = '/System/Library/Fonts/HelveticaNeue.ttc'
ASSEMBLY = (
    '01 Boards in the lower holder',
    '02 The eighteen mating lands',
    '03 Soldered joint',
    '04 Station one exploded',
    '05 Four wired stations',
    '06 Cassette closed',
    '07 Tower closures exploded',
    '08 Station one optical section',
)
BOARDS = ('Motherboard', 'Daughterboard')
ROOT_FACE_SIZES = {'Motherboard': (2354, 990), 'Daughterboard': (2036, 1336)}
TRANSPARENT_FACE_SIZES = {'Motherboard': (2520, 1020), 'Daughterboard': (1560, 1200)}
TOP_DOWN_SIZES = {'Motherboard': (4994, 1228), 'Daughterboard': (4168, 1590)}


def camera_specs():
    """Yield the output path, camera name, optional custom framing and alpha mode."""
    for board in BOARDS:
        for face in ('front', 'back'):
            factory = f'{board} {face} - Factory'
            alternate = f'{board} {face} 2'
            for state, phase in (('Factory', 'before'), ('Hand soldered', 'after')):
                camera = f'{board} {face} - {state}'
                yield f'Boards/{camera}.png', camera, None, False
                yield (f'Hand assembly/{board} {face} {phase}.png', camera,
                       TRANSPARENT_FACE_SIZES[board], True)
            yield f'{board} {face}.png', factory if board == 'Motherboard' else alternate, ROOT_FACE_SIZES[board], False
            yield f'{alternate}.png', alternate, None, False
        for suffix in ('perspective', 'perspective 2'):
            name = f'{board} {suffix}'
            yield f'{name}.png', name, None, False
    for name in ASSEMBLY:
        yield f'Rev 3 assembly/{name}.png', name, None, name == ASSEMBLY[-1]
    for name in ('Solder joint', 'Cassette assembled', 'Cassette cutaway', 'Cassette exploded'):
        yield f'{name}.png', name, None, True


def flatten(image, background=MATTE):
    rgb = Image.new('RGB', image.size, background)
    rgb.paste(image, mask=image.getchannel('A'))
    return rgb


def contain(image, size):
    scale = min(size[0]/image.width, size[1]/image.height, 1)
    if scale == 1:
        return image
    return image.resize(tuple(round(n * scale) for n in image.size), Image.Resampling.LANCZOS)


def reframe(image, size):
    shift = tuple((target - source) // 2 for target, source in zip(size, image.size))
    bounds = image.getchannel('A').getbbox()
    if bounds is None:
        raise ValueError('The camera rendered an empty frame.')
    left, top, right, bottom = bounds
    if min(left + shift[0], top + shift[1],
           size[0] - right - shift[0], size[1] - bottom - shift[1]) < 0:
        image = contain(image, size)
        shift = tuple((target - source) // 2 for target, source in zip(size, image.size))
    canvas = Image.new('RGBA', size)
    canvas.paste(image, shift)
    return canvas


def from_camera(masters, name, *, size=None):
    path = masters / (name + '.png')
    with Image.open(path) as image:
        if image.mode != 'RGBA' or not image.getchannel('A').getbbox():
            raise ValueError(f'Expected a populated RGBA camera frame at {path}')
        resolution = image.size if size else max(image.size)
        if resolution != (size or LONG_EDGE):
            raise ValueError(f'Unexpected camera resolution {image.size} at {path}')
        return image.copy()


def write_pair(output, relative, image):
    if max(image.size) != LONG_EDGE:
        raise ValueError(f'{relative} has the wrong long edge.')
    small = image.resize(scaled_size(image.size, LONG_EDGE, HALF_EDGE), Image.Resampling.LANCZOS)
    for root, frame in ((output, image), (output/'4K', small)):
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix('.partial.png')
        frame.save(temporary, format='PNG', compress_level=6)
        temporary.replace(destination)


def comparison(masters, board, size, *, front_only=False):
    width, height = scaled_size(size, max(size))
    canvas = Image.new('RGB', (width, height), PAPER)
    draw = ImageDraw.Draw(canvas)
    margin = round(width*.028)
    gap = round(width*.024)
    panel_width = (width - margin*2 - gap)//2
    title_size = round(width*(.012 if front_only else .025))
    label_size = round(title_size*.65)
    title_font = ImageFont.truetype(FONT, title_size, index=1)
    label_font = ImageFont.truetype(FONT, label_size, index=1)
    draw.text((margin, round(height*.027)), f'V6 {board.lower()}',
              fill=INK, font=title_font, anchor='lt')
    faces = ('front',) if front_only else ('front', 'back')
    start = round(height*(.099 if front_only else .106))
    row_height = (height - start - round(height*.05))//len(faces)
    for row, face in enumerate(faces):
        for col, (state, label) in enumerate((('Factory', 'Factory assembled'),
                                               ('Hand soldered', 'After hand soldering'))):
            x = margin + col*(panel_width+gap)
            y = start + row*row_height
            text = label if front_only else f'{face.title()} / {label}'
            draw.text((x, y), text, fill=INK, font=label_font, anchor='lt')
            top = y + round(label_size*1.45)
            panel_height = row_height - round(label_size*2.1)
            frame = from_camera(masters, f'{board} {face} - {state}')
            frame = contain(frame, (panel_width, panel_height))
            canvas.paste(frame, (x+(panel_width-frame.width)//2, top+(panel_height-frame.height)//2),
                         frame.getchannel('A'))
    return canvas


def connector_sheet(masters):
    reference = max(CONNECTOR_CANVAS)
    canvas = Image.new('RGB', scaled_size(CONNECTOR_CANVAS, reference), PAPER)
    draw = ImageDraw.Draw(canvas)

    def at(x, y):
        return scaled_size((x, y), reference)

    title = ImageFont.truetype(FONT, at(49, 0)[0], index=1)
    caption = ImageFont.truetype(FONT, at(29, 0)[0], index=1)
    draw.text(at(44, 28), 'V6 connector markings', fill=INK, font=title, anchor='lt')
    draw.line([at(44, 102), at(1816, 102)], fill=(186, 199, 191), width=at(2, 0)[0])
    for key, label, (x, y, width, height), *_ in CONNECTOR_PANELS:
        rgba = from_camera(masters, key, size=at(width, height))
        draw.text(at(x, y-51), label, fill=INK, font=caption, anchor='lt')
        canvas.paste(rgba, at(x, y), rgba.getchannel('A'))
    return canvas


def export(masters, output):
    counts = Counter()
    for relative, camera, framing, alpha in camera_specs():
        frame = from_camera(masters, camera)
        if framing:
            frame = reframe(frame, scaled_size(framing, max(framing)))
        if not alpha:
            frame = flatten(frame)
        elif not relative.startswith('Hand assembly/'):
            frame = flatten(frame).convert('RGBA')
        write_pair(output, relative, frame)
        counts[frame.mode] += 1
    for board in BOARDS:
        write_pair(output, f'Hand assembly/{board} comparison.png',
                   comparison(masters, board, (1800, 1000)))
        write_pair(output, f'{board} top down hand assembly.png',
                   comparison(masters, board, TOP_DOWN_SIZES[board], front_only=True))
        counts['RGB'] += 2
    write_pair(output, 'Connector markings.png', connector_sheet(masters))
    counts['RGB'] += 1
    print(f'Wrote {sum(counts.values())} masters and matching 4K copies. Modes: {dict(counts)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('masters', type=Path, help='Native RGBA frames from cycles_camera.py')
    parser.add_argument('output', type=Path, help='Directory for the staged gallery')
    args = parser.parse_args()
    export(args.masters, args.output)
