"""Exercise the eight assembled receiver paths from two exported KiCad XML netlists.

Use NumPy and ngspice's shared library. Supply the motherboard and upright XML
paths in that order. The amplifier is a linear single pole model. The result
tests circuit topology and nominal response, not overload or measured noise.
"""
import argparse
import ctypes as ct
import math
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np


class VectorInfo(ct.Structure):
    _fields_ = [("name", ct.c_char_p), ("type", ct.c_int), ("flags", ct.c_short),
                ("real", ct.POINTER(ct.c_double)), ("complex", ct.c_void_p), ("length", ct.c_int)]


class Spice:
    def __init__(self):
        default = "/Applications/KiCad/KiCad.app/Contents/Frameworks/libngspice.0.dylib"
        self.lib = ct.CDLL(os.environ.get("NGSPICE_LIBRARY", default))
        self.messages = []
        callback = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
        self.echo = callback(self.receive)
        self.lib.ngGet_Vec_Info.restype = ct.POINTER(VectorInfo)
        self.lib.ngGet_Vec_Info.argtypes = [ct.c_char_p]
        if self.lib.ngSpice_Init(self.echo, None, None, None, None, None, None):
            raise RuntimeError("ngspice initialization failed")

    def receive(self, message, *_):
        text = message.decode(errors="replace")
        if "error" in text.lower() or "aborted" in text.lower() or "timestep too small" in text.lower():
            self.messages.append(text)
        return 0

    def run(self, lines):
        self.messages.clear()
        self.lib.ngSpice_Command(b"destroy all")
        self.lib.ngSpice_Command(b"remcirc")
        self.messages.clear()
        deck = (ct.c_char_p * (len(lines)+1))(*(line.encode() for line in lines), None)
        if self.lib.ngSpice_Circ(deck) or self.lib.ngSpice_Command(b"run") or self.messages:
            raise RuntimeError("ngspice failed: " + " ".join(self.messages))

    def vector(self, name):
        ptr = self.lib.ngGet_Vec_Info(name.encode())
        if not ptr or not ptr.contents.real:
            raise ValueError(f"Missing ngspice result {name}")
        vec = np.ctypeslib.as_array(ptr.contents.real, shape=(ptr.contents.length,)).copy()
        if not np.isfinite(vec).all():
            raise ValueError(f"Nonfinite ngspice result {name}")
        return vec


def value(text):
    number, unit = re.fullmatch(r'([0-9.]+)([pnumkMR]?)', text.split()[0]).groups()
    return float(number) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3,
                            "M": 1e6, "R": 1, "": 1}[unit]


def receiver(mother, daughter, *, node_map=None):
    terminals, elements = [], []
    for source in (mother, daughter):
        tree = ET.parse(source)
        terminals.append({(n.get("ref"), n.get("pin")): net.get("name")
                          for net in tree.findall("./nets/net") for n in net.findall("node")})
        elements.append(tree.findall("./components/comp"))
    aliases = {terminals[1]["J1", str(i)]: terminals[0]["J2", str(i)] for i in range(1, 19)}
    names = {(0, "GND"): "0"}

    def node(board, name):
        if board == 1 and name in aliases:
            board, name = 0, aliases[name]
        return names.setdefault((board, name), f"n{len(names)}")

    def pin(board, ref, n):
        return node(board, terminals[board][ref, str(n)])
    lines = []

    def amp(tag, positive, negative, output, gbw):
        internal = "pole"+tag
        # 100 dB open loop DC gain. One dominant pole, then a 5 ohm output.
        lines.extend([f"G{tag} 0 {internal} {positive} {negative} 1",
                      f"R{tag}pole {internal} 0 100k",
                      f"C{tag}pole {internal} 0 {1/(2*math.pi*gbw):.12g}",
                      f"E{tag} drv{tag} 0 {internal} 0 1",
                      f"R{tag}out drv{tag} {output} 5"])
    for board, parts in enumerate(elements):
        for comp in sorted(parts, key=lambda part: part.get("ref")):
            ref = comp.get("ref")
            if ref in ("R81", "C50", "C51"):  # clock termination and ADC internal reference pins
                continue
            if re.fullmatch(r"[RC]\d+", ref):
                # The motherboard reserves 1..86 for shaping, conversion and bias,
                # and 601..635 for the four local charge amplifiers.
                if board == 0 and not (1 <= int(ref[1:]) <= 86 or 601 <= int(ref[1:]) <= 635):
                    continue
                lines.append(
                    f"{ref[0]}{board}_{ref} {pin(board, ref, 1)} {pin(board, ref, 2)} {value(comp.findtext('value')):.12g}")
            elif comp.findtext("value").startswith("OPA365"):
                amp(f"a{board}{ref}", pin(board, ref, 3), pin(board, ref, 4), pin(board, ref, 1), 50e6)
                lines.append(f"Cinput{board}{ref} {pin(board, ref, 4)} 0 8p")
            elif comp.findtext("value").startswith("OPA2320"):
                for unit, (p, m, o) in enumerate(((3, 2, 1), (5, 6, 7))):
                    amp(f"s{ref}{unit}", pin(board, ref, p), pin(board, ref, m), pin(board, ref, o), 20e6)
    adc = [(node(0, f"AIN{i}P"), node(0, f"AIN{i}N")) for i in range(8)]
    lines.extend(f"Rload{i} {p} {n} 330k" for i, (p, n) in enumerate(adc))
    lines.extend([f"Vrail {node(0, 'AVDD')} 0 3.16", f"Vbias {node(0, 'BIAS')} 0 5"])
    diodes = []
    drives = []
    for i in range(8):
        board = 1-i % 2
        ref = f"D{10*(i//2+1)+1}" if board else f"D{11+i//2}"
        diodes.append((pin(board, ref, 1), pin(board, ref, 3 if board else 2)))
        drives.append(pin(board, ref.replace('D', 'U'), 1))
    cal = node(0, "CAL_CTL")
    if node_map is not None:
        node_map.update(names)
    return lines, adc, diodes, drives, cal


def simulate(engine, network, target, charge=.5, upper_pf=24, lower_pf=375, upper_na=1, lower_na=10, step_us=.12, aggressor=None):
    base, adc, diodes, drives, cal = network
    lines = ["V6 joined receiver", ".options reltol=1e-5 abstol=1e-13 vntol=1e-9 chgtol=1e-16"] + base
    for i, (anode, cathode) in enumerate(diodes):
        cap, leak = (lower_pf, lower_na) if i % 2 else (upper_pf, upper_na)
        lines.extend([f"Cd{i} {cathode} {anode} {cap}p", f"Id{i} {cathode} {anode} {leak}n"])
        if target == i:
            lines.append(f"Ihit {cathode} {anode} PULSE(0 {charge*10}n 30u 10n 10n 90n 10m)")
    if aggressor is not None:
        channel, coupling_ff, burst = aggressor
        # A bounded hypothetical electric coupling path; no field extraction.
        source = ("PULSE(0 3.3 30u 4n 4n 56n 120n 64)" if burst else
                  "PULSE(0 3.3 30u 4n 4n 2m 5m)")
        lines.extend([f"Vedge edge 0 {source}",
                      f"Cedge edge {diodes[channel][0]} {coupling_ff}f"])
    lines.append(f"Vcommand {cal} 0 "+("PULSE(0 3.16 30u 10n 10n 2m 5m)" if target == "CAL" else "0"))
    engine.run(lines+[f".tran {step_us}u 400u 0 {step_us}u", ".end"])
    t = engine.vector("time")
    assert t[-1] >= .0003999
    osr = 128
    dt = 1/(32e3*osr)
    grid = np.arange(0, t[-1], dt)
    box = np.ones(osr)/osr
    sinc = np.convolve(np.convolve(box, box), box)
    peaks = []
    baselines = []
    signed = []
    for p, n in adc:
        v = engine.vector(p)-engine.vector(n)
        baselines.append(v[0])
        v = np.interp(grid, t, v-v[0])
        v = np.convolve(v, sinc)[:len(grid)]*1000
        # Exclude incomplete last frames rather than pad them with artificial data.
        frames = v[:(len(v)//osr)*osr].reshape(-1, osr)
        maxima = np.max(np.abs(frames), axis=0)
        peaks.append((maxima.min(), maxima.max()))
        signed.append(v[np.argmax(np.abs(v))])
    if isinstance(target, int) and signed[target]*charge <= 0:
        raise AssertionError(f"Wrong differential pulse polarity at channel {target}")
    return np.array(peaks), np.array(baselines), np.array([engine.vector(n)[0] for n in drives])


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("motherboard", type=Path)
    ap.add_argument("upright", type=Path)
    args = ap.parse_args()
    engine = Spice()
    net = receiver(args.motherboard, args.upright)
    for i in range(8):
        peaks, baseline, op = simulate(engine, net, i)
        assert np.argmax(peaks[:, 1]) == i and peaks[i, 0] > 1 and max(abs(baseline)) < .01
        quiet = np.delete(peaks[:, 1], i).max()
        print(
            f"CH{i} at 0.5 fC: {peaks[i, 0]:.4f} to {peaks[i, 1]:.4f} mV; largest quiet peak {quiet:.6f} mV; first stage DC {op[i]:.4f} V")
    peaks, _, _ = simulate(engine, net, "CAL")
    assert min(peaks[:, 0]) > 10
    print("Common calibration step, eight peaks (mV):", np.round(peaks[:, 1], 3))
    for i, C in ((0, 48), (1, 750)):
        peaks, _, _ = simulate(engine, net, i, upper_pf=C if i == 0 else 24, lower_pf=C if i == 1 else 375)
        print(f"CH{i}, doubled detector capacitance: {peaks[i, 0]:.4f} to {peaks[i, 1]:.4f} mV")
    for na in (0, 20, 80):
        _, base, op = simulate(engine, net, 0, upper_na=na, lower_na=600)
        print(
            f"Upper leakage {na} nA, lower 600 nA: upper first stage {op[0]:.4f} V; upper ADC DC {base[0]*1000:.4f} mV")
    for i in (0, 1):
        a, _, _ = simulate(engine, net, i)
        b, _, _ = simulate(engine, net, i, charge=5)
        ratio = b[i, 1]/a[i, 1]
        assert 9.9 < ratio < 10.1
        print(f"CH{i} 5 fC / 0.5 fC peak ratio {ratio:.5f}")
        negative, _, _ = simulate(engine, net, i, charge=-.5)
        refined, _, _ = simulate(engine, net, i, step_us=.06)
        difference = 100*abs(refined[i, 1]/a[i, 1]-1)
        assert abs(negative[i, 1]/a[i, 1]-1) < .01 and difference < 1
        print(f"CH{i} opposite polarity verified; halved time step changes peak {difference:.4f}%")
        for burst in (False, True):
            stress, _, _ = simulate(engine, net, None, aggressor=(i, .15, burst))
            label = "64 cycles at 8.333 MHz" if burst else "one persistent edge"
            print(f"CH{i} hypothetical 0.15 fF from 3.3 V, {label}: "
                  f"{stress[i, 0]:.4f} to {stress[i, 1]:.4f} mV")


if __name__ == "__main__":
    main()
