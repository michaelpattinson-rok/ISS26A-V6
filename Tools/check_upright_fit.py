"""Screen the four hand assembled FDS100 channels against the Fusion mesh on a 0.1 mm grid.

Run with NumPy and a KiCad Python interpreter for the detector print. Rows describe Z, columns X.
Package envelopes share a single occupancy map on each face. This is a capacity
check for the schematic stage. It creates no footprints or tracks.
"""

import argparse
import json
import runpy
from pathlib import Path

import numpy as np


V6 = Path(__file__).resolve().parents[1]
MESH = V6 / "Mechanical/Fit/.work/mesh.json"
DIMENSIONS = runpy.run_path(str(V6 / "Mechanical/Fit/Source/dimensions.py"))
X0, X1, Z0, Z1 = DIMENSIONS["UP"]
PITCH = 0.1
# Offset pixel centers from CAD vertices to avoid grazing a triangle edge.
X = np.arange(X0 - 0.05, X1 + 0.1, PITCH) + 0.001
Z = np.arange(Z0 - 0.05, Z1 + 42.0, PITCH) + 0.003
XX, ZZ = X[None, :], Z[:, None]
PADS = {n: DIMENSIONS["upper_leads"](x, side) for n, x, side, _ in DIMENSIONS["STATIONS"]}


def gap_maps(mesh):
    shape = (2, len(Z), len(X))
    fixed = np.full(shape, np.inf)
    insertion = fixed.copy()
    lid = fixed.copy()
    for body in mesh:
        if body["group"] in ("ink", "pcb"):
            continue
        if body["group"] in ("tower", "bracket") or body["name"].startswith(("Tower foot", "Bracket foot")):
            array = insertion
        elif body["group"] == "lid":
            array = lid
        else:
            array = fixed
        vertices = np.reshape(body["xyz"], (-1, 3))
        for triangle in vertices[np.reshape(body["tri"], (-1, 3))]:
            origin, b, c = triangle[0], triangle[1] - triangle[0], triangle[2] - triangle[0]
            determinant = b[0] * c[2] - b[2] * c[0]
            if abs(determinant) < 1e-9:
                continue
            low, high = triangle.min(axis=0), triangle.max(axis=0)
            x0, x1 = X.searchsorted([low[0], high[0]])
            z0, z1 = Z.searchsorted([low[2], high[2]])
            dx, dz = XX[:, x0:x1] - origin[0], ZZ[z0:z1] - origin[2]
            u = (dx * c[2] - dz * c[0]) / determinant
            v = (b[0] * dz - b[2] * dx) / determinant
            inside = (u >= 0) & (v >= 0) & (u + v <= 1)
            y = origin[1] + u * b[1] + v * c[1]
            for side, sign in enumerate((-1, 1)):
                gap = sign * y - 0.8
                visible = np.where(inside & (gap >= -0.002), gap, np.inf)
                panel = array[side, z0:z1, x0:x1]
                np.minimum(panel, visible, out=panel)
    # The upright is lowered through the fixed towers, followed by the cover.
    insertion = np.minimum.accumulate(insertion[:, ::-1, :], axis=1)[:, ::-1, :]
    lid = np.minimum.accumulate(lid, axis=1)
    return np.minimum.reduce((fixed, insertion, lid))


def keepouts(detector_ink):
    mask = (XX < X0 + 0.25) | (XX > X1 - 0.25) | (ZZ < Z0 + 0.25) | (ZZ > Z1 - 0.25)
    # Reserve the toe, fillet and probe access at the bottom of the carrier.
    left, right = DIMENSIONS["TOE"]
    mask |= (XX > left - 0.5) & (XX < right + 0.5) & (ZZ < 5)
    mask |= (XX > 70) & (XX < 80) & (ZZ > 15) & (ZZ < 23)
    for leads in PADS.values():
        for x, z in leads:
            mask |= (XX - x) ** 2 + (ZZ - z) ** 2 < 1.3 ** 2
    # Project both faces' actual printed bounds from board Y into assembly Z.
    for left, top, right, bottom in detector_ink:
        mask |= (XX >= left) & (XX <= right) & (ZZ >= 70 - bottom) & (ZZ <= 70 - top)
    for x, z in (*DIMENSIONS["UP_SCREWS"], *DIMENSIONS["UPPER_FIXINGS"]):
        mask |= (XX - x) ** 2 + (ZZ - z) ** 2 < 2.8 ** 2
    return mask


def clear_centers(blocked, width, height):
    rx, rz = np.ceil(np.array([width, height]) / (2 * PITCH)).astype(int)
    cols, rows = 2 * rx + 1, 2 * rz + 1
    integral = np.pad(blocked.cumsum(axis=0).cumsum(axis=1), ((1, 0), (1, 0)))
    count = integral[rows:, cols:] + integral[:-rows, :-cols] - integral[:-rows, cols:] - integral[rows:, :-cols]
    clear = np.zeros_like(blocked)
    clear[rz:-rz, rx:-rx] = count == 0
    return clear


# Width, length and height in mm. The bottom box reserves the KiCad courtyard;
# the upper boxes include body tolerance and solder allowance.
AMP = ((4.10, 3.40, .75), (3.25, 2.55, 1.15), (1.95, 3.25, 1.65))
RES = ((3.36, 1.90, .75), (2.15, 1.40, .85))
CAP = ((3.40, 1.96, .75), (2.20, 1.40, 1.15))


def candidates(gaps, mask, layers):
    choices = []
    for face, gap in enumerate(gaps):
        for rotated in (False, True):
            usable = np.ones_like(mask)
            for i, (width, height, thickness) in enumerate(layers):
                blocked = (gap < thickness) | (mask if i == 0 else False)
                w, h = (height, width) if rotated else (width, height)
                usable &= clear_centers(blocked, w, h)
            # Sample package centers at 0.2 mm. A candidate must clear the full
            # 0.1 mm obstacle grid around its perimeter and interior.
            iz, ix = np.where(usable[::2, ::2])
            w, h = layers[0][:2]
            if rotated:
                w, h = h, w
            choices.extend((face, X[x*2], Z[z*2], w, h) for z, x in zip(iz, ix))
    return np.asarray(choices)


def available(choices, occupied, point, radius, require_face=None):
    face, x, z, w, h = choices.T
    dist = np.hypot(x - point[0], z - point[1])
    ok = dist <= radius
    if require_face is not None:
        ok &= face == require_face
    for f, cx, cz, cw, ch in occupied:
        ok &= (face != f) | (np.abs(x-cx) >= (w+cw)/2 + .6) | (np.abs(z-cz) >= (h+ch)/2 + .6)
    return choices[ok], dist[ok]


def place(choices, occupied, point, radius, require_face=None):
    choices, distances = available(choices, occupied, point, radius, require_face)
    if not len(choices):
        return None
    best = choices[distances.argmin()]
    occupied.append(best)
    return best


def estimate_length(dx, dz):
    # Shortest unobstructed path at multiples of 45 degrees. It is a lower bound.
    dx, dz = np.abs(dx), np.abs(dz)
    return np.maximum(dx, dz) + (np.sqrt(2) - 1) * np.minimum(dx, dz)


class NoEnvelope(ValueError):
    """A package could not fit for the trial orientation."""


def input_length(amp, lead):
    # Pad 4 of the DBV is at (1.1375, 0.95). Flip for the face and try both ends.
    px, pz = (1.1375, .95) if amp[0] else (-1.1375, .95)
    if amp[3] < amp[4]:
        px, pz = -pz, px
    return min(estimate_length(amp[1] + sign*px - lead[0], amp[2] + sign*pz - lead[1])
               for sign in (-1, 1))


def trial(pool, first):
    used = [first]
    centers = {}
    lengths = {}
    for n, pads in PADS.items():
        centers[n] = first if n == 1 else place(pool[AMP], used, pads[0], 8)
        if centers[n] is None:
            raise NoEnvelope(f"Station {n}: no nearby amplifier envelope")
        lengths[n] = input_length(centers[n], pads[0])
    for name, kind, limit, same_face in [
        ("feedback capacitor", CAP, 6, True),
        ("feedback resistor", RES, 7, True),
        ("injection capacitor", CAP, 9, True),
        ("amplifier bypass", CAP, 9, False),
        ("output isolation", RES, 15, False),
    ]:
        for n, amp in centers.items():
            if place(pool[kind], used, amp[1:3], limit, amp[0] if same_face else None) is None:
                raise NoEnvelope(f"Station {n}: {name} outside {limit} mm of its amplifier")
    for first_station in (1, 3):
        cathodes = np.array([PADS[first_station][2], PADS[first_station + 1][2]])
        midpoint = cathodes.mean(axis=0)
        for name, kind, limit in (("bias bypass", CAP, 15), ("bias feed", RES, 18)):
            choices = pool[kind]
            for cathode in cathodes:
                choices = choices[np.linalg.norm(choices[:, 1:3] - cathode, axis=1) <= limit]
            if place(choices, used, midpoint, limit) is None:
                raise NoEnvelope(f"Stations {first_station} and {first_station + 1}: no shared {name} envelope")
    # The 0.95 mm maximum NTC body plus solder margin fits the capacitor gauge.
    for amp in centers.values():
        if place(pool[CAP], used, amp[1:3], 12) is not None:
            break
    else:
        raise NoEnvelope("No accessible upright thermistor envelope")
    if len(used) != 29:
        raise ValueError(f"Expected 29 packages, tested {len(used)}")
    return lengths


def main(path, kicad_python=None):
    mesh = json.loads(path.read_text())
    board = next(b for b in mesh if b["name"] == "Sensor daughterboard")
    board_points = np.reshape(board["xyz"], (-1, 3))
    bounds = (board_points[:, 0].min(), board_points[:, 0].max(), board_points[:, 2].min(), board_points[:, 2].max())
    ear_x, ear_end, ear_low, ear_high = DIMENSIONS["EAR"]
    toe_left, toe_right = DIMENSIONS["TOE"]
    outline = ((X0, Z0), (X0, Z1), (X1, Z1), (X1, Z0), (toe_left, 0), (toe_right, 0),
               (ear_end, ear_low), (ear_end, ear_high), (ear_x, ear_low), (ear_x, ear_high))
    section = board_points[:, (0, 2)]
    if (not np.allclose(bounds, (X0, ear_end, 0, Z1), rtol=0, atol=.001)
            or any(np.min(np.linalg.norm(section - point, axis=1)) > .001 for point in outline)):
        raise ValueError("Upright mesh dimensions differ from the source datums")
    gaps = gap_maps(mesh)
    board_reader = runpy.run_path(str(V6 / "Daughterboard/check_layout.py"))
    detector_ink = board_reader["routed_board_data"](kicad_python or board_reader["MAC_KICAD"])["detector_ink"]
    mask = keepouts(detector_ink)
    pool = {kind: candidates(gaps, mask, kind) for kind in (AMP, RES, CAP)}
    # Station 1 is between the upright cable and the near detector. Screen its
    # alternatives before selecting the complete set with the shortest worst input.
    best = None
    failure = "no first amplifier within 8 mm of the anode"
    for first in available(pool[AMP], [], PADS[1][0], 8)[0]:
        try:
            lengths = trial(pool, first)
        except NoEnvelope as exc:
            failure = str(exc)
            continue
        if best is None or max(lengths.values()) < max(best.values()):
            best = lengths
    if best is None:
        raise ValueError(f"No complete envelope set. Last trial: {failure}")
    for n, length in best.items():
        print(f"Station {n}: direct anode to input pad estimate {length:.2f} mm")
    print("29 packages fit the sampled envelopes with 0.6 mm extra between adjacent courtyards.")
    print("Pad path estimates exclude routed detours, solder joints and formed detector leads.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path, nargs="?", default=MESH)
    parser.add_argument("--kicad-python", type=Path, help="KiCad Python interpreter for the routed board")
    args = parser.parse_args()
    main(args.mesh, args.kicad_python)
