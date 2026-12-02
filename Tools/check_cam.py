"""Recover connectivity from plotted KiCad X2 copper and Excellon through drills.

Run with the local NumPy and Pillow runtime. Gerbonara interprets the Gerbers.
Sharp rasterizes them. The schematic supplies the expected terminal groups.
The source boards are copied before plotting.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
LAYERS = ("F_Cu", "In1_Cu", "In2_Cu", "B_Cu")
BOARDS = ("Motherboard", "Daughterboard")
KI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
RUNTIME = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node"
WHEEL_HASH = "6dfb7d6be49f081654fcc271161458aaeadbe19f9db23e57042eb3032570326b"


def load_gerber_reader(work):
    try:
        from gerbonara import GerberFile
    except ModuleNotFoundError as err:
        if err.name != "gerbonara":
            raise
        archive = ROOT.parent / "Docker/R45 V5 Verification/kicad-10.0.8-linux-arm64.tar"
        wheel = work / "gerbonara.whl"
        with tarfile.open(archive) as image:
            layers = json.load(image.extractfile("manifest.json"))[0]["Layers"]
            for name in layers:
                if image.getmember(name).size > 4_000_000:
                    continue
                with tarfile.open(fileobj=image.extractfile(name), mode="r|*") as layer:
                    for member in layer:
                        if member.name == "opt/gerbonara.whl" and member.isfile():
                            data = layer.extractfile(member).read()
                            if hashlib.sha256(data).hexdigest() != WHEEL_HASH:
                                raise ValueError("Unexpected Gerbonara wheel digest")
                            wheel.write_bytes(data)
                if wheel.exists():
                    break
        sys.path.insert(0, str(wheel))
        from gerbonara import GerberFile
    return GerberFile


def read_drills(directory):
    holes = []
    for plated, suffix in ((True, "PTH"), (False, "NPTH")):
        lines = next(directory.glob(f"*-{suffix}.drl")).read_text().splitlines()
        assert "METRIC" in lines and "G90" in lines
        diameters = {}
        for line in lines:
            if match := re.fullmatch(r"T(\d+)C([.\d]+)", line):
                diameters[match[1]] = float(match[2])
            elif match := re.fullmatch(r"T(\d+)", line):
                diameter = diameters[match[1]]
            elif line.startswith("X"):
                ends = re.findall(r"X([-.\d]+)Y([-.\d]+)", line)
                assert len(ends) == 1 or (len(ends) == 2 and "G85" in line and not plated)
                a, b = ends[0], ends[-1]
                holes.append((plated, float(a[0]), -float(a[1]), float(b[0]), -float(b[1]), diameter))
    return holes


class Groups:
    def __init__(self):
        self.parent = [0]

    def new(self):
        index = len(self.parent)
        self.parent.append(index)
        return index

    def root(self, index):
        while self.parent[index] != index:
            self.parent[index] = self.parent[self.parent[index]]
            index = self.parent[index]
        return index

    def join(self, a, b):
        a, b = self.root(a), self.root(b)
        self.parent[max(a, b)] = min(a, b)


def scan_layer(copper, groups, probes):
    """Union horizontal runs by edge contact, sampling only at declared coordinates."""
    previous = []
    hits = defaultdict(set)
    for y, row in enumerate(copper):
        diff = np.diff(row, prepend=np.int8(0), append=np.int8(0))
        runs = []
        i = 0
        for left, right in zip(np.flatnonzero(diff == 1), np.flatnonzero(diff == -1)):
            while i < len(previous) and previous[i][1] <= left:
                i += 1
            j = i
            group = 0
            while j < len(previous) and previous[j][0] < right:
                other = previous[j][2]
                if group:
                    groups.join(group, other)
                else:
                    group = other
                j += 1
            runs.append((left, right, group or groups.new()))
        for x, terminal in probes.get(y, ()):
            for left, right, group in runs:
                if left <= x < right:
                    hits[terminal].add(group)
                    break
        previous = runs
    return hits


def check_images(images, scale, origin, holes, lands, expected, shift=(0, 0)):
    def pixel(x, y):
        return math.floor((x-origin[0])*scale), math.floor((y-origin[1])*scale)

    groups = Groups()
    found = defaultdict(set)
    barrels = {(round(x, 3), round(y, 3)): i for i, (plated, x, y, _, _, _) in enumerate(holes) if plated}
    for layer, artwork in images.items():
        im = artwork.copy()
        artist = ImageDraw.Draw(im)
        probes = defaultdict(list)
        for i, (plated, x, y, xx, yy, diameter) in enumerate(holes):
            x, y, xx, yy = x+shift[0], y+shift[1], xx+shift[0], yy+shift[1]
            a, b = pixel(x, y)
            aa, bb = pixel(xx, yy)
            r = diameter*scale/2
            for u, v in ((a, b), (aa, bb)):
                artist.ellipse((u-r, v-r, u+r, v+r), fill=255)
            if (a, b) != (aa, bb):
                artist.line((a, b, aa, bb), fill=255, width=round(2*r))
            if plated:
                for theta in np.arange(32)*math.tau/32:
                    rx, ry = pixel(x+(diameter/2+.043)*math.cos(theta),
                                   y+(diameter/2+.043)*math.sin(theta))
                    probes[ry].append((rx, ("barrel", i)))
        for i, (ref, pin, x, y, face) in enumerate(lands):
            if layer == face and (round(x, 3), round(y, 3)) not in barrels:
                rx, ry = pixel(x, y)
                probes[ry].append((rx, ("land", i)))
        for key, values in scan_layer((np.asarray(im) < 128).astype(np.int8), groups, probes).items():
            found[key].update(values)

    for i, hole in enumerate(holes):
        if hole[0]:
            hits = list(found["barrel", i])
            if not hits:
                raise ValueError(f"Barrel at {hole[1:3]} misses copper")
            for group in hits[1:]:
                groups.join(hits[0], group)
    by_net, by_island = defaultdict(set), defaultdict(set)
    for i, (ref, pin, x, y, _) in enumerate(lands):
        barrel = barrels.get((round(x, 3), round(y, 3)))
        key = ("barrel", barrel) if barrel is not None else ("land", i)
        islands = {groups.root(group) for group in found[key]}
        if len(islands) != 1:
            raise ValueError(f"{ref}.{pin} at {x},{y} touches {len(islands)} islands")
        island = next(iter(islands))
        net = expected[ref, pin]
        by_net[net].add(island)
        by_island[island].add(net)
    opens = {net for net, islands in by_net.items() if len(islands) > 1}
    shorts = {frozenset(nets) for nets in by_island.values() if len(nets) > 1}
    return opens, shorts


def rasterize(work, artifacts, bounds, scale):
    node = os.environ.get("CAM_NODE", str(RUNTIME / "bin/node"))
    env = dict(os.environ)
    env.setdefault("NODE_PATH", str(RUNTIME / "node_modules"))
    js = """
const fs = require('fs'), sharp = require('sharp');
(async () => {
  const [dir, width, height, ...layers] = process.argv.slice(1);
  for (const layer of layers) {
    let src = fs.readFileSync(dir+'/'+layer+'.svg','utf8');
    src = src.replace(/width="[^"]*mm"/,'width="'+width+'"')
             .replace(/height="[^"]*mm"/,'height="'+height+'"');
    await sharp(Buffer.from(src)).flatten({background:'#fff'}).greyscale().png()
      .toFile(dir+'/'+layer+'.png');
  }
})().catch(e => {console.error(e); process.exitCode=1});
"""
    (x0, y0), (x1, y1) = bounds
    width, height = (x1-x0)*scale, (y1-y0)*scale
    for name, layer in artifacts.items():
        (work/(name+".svg")).write_text(str(layer.to_svg(force_bounds=bounds)))
    if os.environ.get("EE_CAM_RENDERER") == "resvg":
        import resvg_py
        for layer in artifacts:
            src = (work/(layer+".svg")).read_text()
            src = re.sub(r'width="[^"]*mm"', f'width="{width}"', src, count=1)
            src = re.sub(r'height="[^"]*mm"', f'height="{height}"', src, count=1)
            png = resvg_py.svg_to_bytes(svg_string=src, dpi=96, background="white")
            (work/(layer+".png")).write_bytes(png)
    else:
        subprocess.run([node, "-e", js, str(work), str(width), str(height), *artifacts], env=env, check=True)
    images = {}
    for layer in artifacts:
        with Image.open(work/(layer+".png")) as image:
            assert image.size == (width, height)
            images[layer] = image.convert("L")
    return images


def check_thermal_stencil(directory, reader, bounds, origin, holes, lands):
    """Locate thermal drills by their front copper pin flashes and compare with paste."""
    paste = {"F_Paste": reader.open(directory / "Motherboard-F_Paste.gbr")}
    owners = {(round(x, 3), round(y, 3)): ref for ref, _, x, y, face in lands
              if ref in {"U40", "U43", "U44"} and face == "F_Cu"}
    from gerbonara.graphic_primitives import ArcPoly, Circle, Rectangle

    def distance(shape, x, y):
        if not shape.polarity_dark:
            raise ValueError("Clear thermal paste primitives require boolean subtraction")
        if isinstance(shape, Circle):
            return max(0, math.hypot(x - shape.x, y - shape.y) - shape.r)
        if isinstance(shape, Rectangle):
            assert abs(math.sin(2 * shape.rotation)) < 1e-8
        elif isinstance(shape, ArcPoly):
            xs, ys = zip(*shape.outline)
            assert not any(shape.arc_centers) and len(set(xs)) == len(set(ys)) == 2
            assert len(set(shape.outline)) == 4
            assert all(a[0] == b[0] or a[1] == b[1] for a, b in zip(shape.outline, shape.outline[1:]))
        else:
            raise ValueError(f"Unsupported paste primitive {type(shape).__name__}")
        (x0, y0), (x1, y1) = shape.bounding_box()
        return math.hypot(max(x0 - x, x - x1, 0), max(y0 - y, y - y1, 0))

    shapes = defaultdict(list)
    for item in paste["F_Paste"].objects:
        owner = item.attrs.get(".C", ("",))[0]
        if owner in owners.values():
            shapes[owner].extend(item.to_primitives())
    vector_counts = defaultdict(lambda: [0, 0, 0])
    for plated, x, y, _, _, diameter in holes:
        owner = owners.get((round(x, 3), round(y, 3)))
        if plated and owner:
            gap = min(distance(shape, x, -y) for shape in shapes[owner])
            vector_counts[owner][0] += 1
            vector_counts[owner][1] += int(gap == 0)
            vector_counts[owner][2] += int(gap < diameter / 2)
    for owner, (total, centers, disks) in sorted(vector_counts.items()):
        print(f"{owner} vector geometry: {total} thermal drills, {centers} centers and "
              f"{disks} drill disks overlap the package paste apertures.")
    for scale in (40, 60):
        image = np.asarray(rasterize(directory, paste, bounds, scale)["F_Paste"])
        counts = defaultdict(lambda: [0, 0, 0])
        for plated, x, y, _, _, diameter in holes:
            owner = owners.get((round(x, 3), round(y, 3)))
            if not plated or owner is None:
                continue
            counts[owner][0] += 1
            cx, cy = (x - origin[0]) * scale, (y - origin[1]) * scale
            counts[owner][1] += int(image[math.floor(cy), math.floor(cx)] < 128)
            radius = diameter * scale / 2
            x0, x1 = math.floor(cx - radius), math.ceil(cx + radius)
            y0, y1 = math.floor(cy - radius), math.ceil(cy + radius)
            yy, xx = np.mgrid[y0:y1, x0:x1]
            disk = (xx + 0.5 - cx)**2 + (yy + 0.5 - cy)**2 <= radius**2
            counts[owner][2] += int(np.any(image[y0:y1, x0:x1][disk] < 128))
        if {owner: counts[owner][0] for owner in counts} != {"U40": 12, "U43": 4, "U44": 4}:
            raise ValueError("Thermal drill inventory differs from the three package drawings")
        for owner, (total, centers, disks) in sorted(counts.items()):
            print(f"{owner} at {scale} px/mm: {total} thermal drills, "
                  f"{centers} centers and {disks} drill disks overlap top paste.")


def verify_factory_archive(name, directory):
    """Check every packaged layer and drill against a fresh plot in its CPL datum."""
    archive_path = ROOT / "Verification/Factory review" / (name + " fabrication.zip")
    layers = (*LAYERS, "Edge_Cuts", "F_Mask", "B_Mask", "F_Paste", "B_Paste",
              "F_Silkscreen", "B_Silkscreen")
    members = {f"{name}-{layer}.gbr" for layer in layers}
    members.update((f"{name}-PTH.drl", f"{name}-NPTH.drl"))

    def artwork(data):
        # KiCad timestamps both the file attribute and the human-readable comment.
        stamps = (b"%TF.CreationDate,", b"G04 Created by KiCad (PCBNEW ",
                  b"; DRILL file KiCad ", b"; #@! TF.CreationDate,")
        return [line for line in data.splitlines() if not line.startswith(stamps)]

    with zipfile.ZipFile(archive_path) as archive:
        if sorted(archive.namelist()) != sorted(members):
            raise ValueError(f"{archive_path.name} has an unexpected fabrication file list")
        for member in sorted(members):
            packaged = archive.read(member)
            path = directory / member
            if artwork(packaged) != artwork(path.read_bytes()):
                raise ValueError(f"Packaged {member} differs from the current PCB plot")
            path.write_bytes(packaged)  # Use the archive itself for connectivity reconstruction.
    print(f"{name}: all 13 packaged fabrication files match the native plots in the CPL datum.")


def run_board(name, work, reader, stress, factory_archives=False):
    from gerbonara.graphic_objects import Flash
    directory = work / name
    shutil.copytree(ROOT/name, directory, ignore=shutil.ignore_patterns("*.pdf", "*.svg", "*.kicad_prl"))
    pcb = directory/(name+".kicad_pcb")
    cli = os.environ.get("KICAD_CLI", KI)

    def export(args):
        subprocess.run([cli, *args], check=True, stdout=subprocess.DEVNULL)
    layers = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu", "Edge.Cuts", "F.Paste"]
    gerber_args, drill_args = [], []
    if factory_archives:
        layers.extend(["F.Mask", "B.Mask", "B.Paste", "F.SilkS", "B.SilkS"])
        gerber_args = ["--use-drill-file-origin", "--check-zones"]
        drill_args = ["--drill-origin", "plot"]
    export(["pcb", "export", "gerbers", "--precision", "6", "--no-protel-ext", "--layers",
            ",".join(layers), *gerber_args, "-o", directory, pcb])
    export(["pcb", "export", "drill", "--excellon-separate-th", "--excellon-units", "mm",
            *drill_args, "-o", directory, pcb])
    if factory_archives:
        verify_factory_archive(name, directory)
    export(["sch", "export", "netlist", "--format", "kicadxml", "-o",
           directory/"nets.xml", pcb.with_suffix(".kicad_sch")])
    tree = ET.parse(directory/"nets.xml")
    expected = {(nd.get("ref"), nd.get("pin")): net.get("name") for net in tree.findall("./nets/net")
                for nd in net.findall("node")}

    def read(layer):
        return reader.open(directory/f"{name}-{layer}.gbr")
    (x0, y0), (x1, y1) = read("Edge_Cuts").bounding_box()
    bounds = ((math.floor(x0), math.floor(y0)), (math.ceil(x1), math.ceil(y1)))
    if factory_archives:
        for face in ("F", "B"):
            layers = {key: read(f"{face}_{key}") for key in ("Silkscreen", "Mask")}
            plots = rasterize(directory, layers, bounds, 80)
            legend = np.asarray(plots["Silkscreen"]) < 128
            openings = np.asarray(plots["Mask"]) < 128
            if not legend.any() or not openings.any() or np.any(legend & openings):
                raise ValueError(f"{name} {face}: missing legend or mask, or ink over a mask opening")
        print(f"{name}: both packaged legends clear all mask openings at 80 px/mm.")
    origin = bounds[0][0], -bounds[1][1]
    holes = read_drills(directory)
    layers = {l: read(l) for l in LAYERS}
    lands = []
    for face in ("F_Cu", "B_Cu"):
        for obj in layers[face].objects:
            if isinstance(obj, Flash) and ".P" in obj.attrs:
                ref, pin = obj.attrs[".P"][:2]
                lands.append((ref, pin, obj.x, -obj.y, face))
    assert {(ref, pin) for ref, pin, *_ in lands} == set(expected), "Terminal inventory mismatch"
    for scale in (40, 60):
        images = rasterize(directory, layers, bounds, scale)
        flags = check_images(images, scale, origin, holes, lands, expected)
        assert not any(flags), (name, scale, flags)
        print(f"{name}: {scale} px/mm, {len(expected)} terminals, {len(set(expected.values()))} nets, "
              f"{len(holes)} drills. All terminal groups match.")
    if name == "Motherboard":
        check_thermal_stencil(directory, reader, bounds, origin, holes, lands)
    if stress:
        for delta in (-1, 1):
            stressed = {}
            for layer, image in images.items():
                copper = np.asarray(image) < 128
                out = copper.copy()
                for dx in range(-3, 4):
                    for dy in range(-3, 4):
                        if dx*dx+dy*dy <= 9:
                            moved = np.roll(copper, (dy, dx), (0, 1))
                            if delta < 0:
                                out &= moved
                            else:
                                out |= moved
                stressed[layer] = Image.fromarray(np.where(out, 0, 255).astype("uint8"))
            for shift in [(0, 0), (.05, .05), (-.05, .05), (-.05, -.05), (.05, -.05)]:
                flags = check_images(stressed, scale, origin, holes, lands, expected, shift)
                assert not any(flags), (name, delta, shift, flags)
            print(f"{name}: copper offset {delta*.05:+.2f} mm passed at five drill positions.")
    if name == "Daughterboard":
        pin = next((x, y) for r, p, x, y, l in lands if (r, p, l) == ("J1", "1", "F_Cu"))

        def at(dx, dy):
            return (round((pin[0]+dx-origin[0])*scale), round((pin[1]+dy-origin[1])*scale))
        for defect in ("open", "short"):
            im = images["F_Cu"].copy()
            pen = ImageDraw.Draw(im)
            if defect == "open":
                pen.rectangle([at(-.62, -1.28), at(.62, 1.28)], outline=255, width=4)
            else:
                pen.line([at(0, 0), at(1.5, 0)], fill=0, width=10)
            opens, shorts = check_images(dict(images, F_Cu=im), scale, origin, holes, lands, expected)
            sig = expected["J1", "1"]
            assert (opens, shorts) == (({sig}, set()) if defect == "open" else
                                       (set(), {frozenset((sig, expected["J1", "2"]))})), defect
            print(f"Detected injected {defect} at upright J1.1.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stress", action="store_true",
                    help="Add copper growth, erosion and drill registration offsets.")
    ap.add_argument("--factory-archives", action="store_true",
                    help="Verify the packaged fabrication files and reconstruct their copper.")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT/"Tools", prefix=".cam-") as temp:
        work = Path(temp)
        reader = load_gerber_reader(work)
        for board in BOARDS:
            run_board(board, work, reader, args.stress, args.factory_archives)
