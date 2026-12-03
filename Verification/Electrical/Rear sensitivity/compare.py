"""Compare V6 station 1 rear receiver options using the project Electrical Python."""
import argparse
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import NamedTuple
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNTIME = ROOT / ".tools/electrical"
KICAD = RUNTIME / "mount/KiCad/KiCad.app/Contents"
CLI = KICAD / "MacOS/kicad-cli"
ARCHIVE = HERE.parent / "Transient regressions/Traces.zip"
MODEL_MANIFEST = ROOT / "Tools/Electrical/regression/models.json"
sys.path.insert(0, str(ROOT / "Tools"))
from check_receiver_spice import Spice, receiver
from loop_gain import margin, return_ratio, vendor_deck, verify_method

RATE = 32_000
OSR = 128
MODULATOR_HZ = RATE * OSR
BOX = np.ones(OSR) / OSR
SINC3 = np.convolve(np.convolve(BOX, BOX), BOX)
ADC_RMS = {1: 21.31e-6, 2: 15.26e-6}  # TI table 7-1, shorted input at OSR 128.
CHARGE_FC = 0.5
BOARDS = ("Motherboard", "Daughterboard")
NOMINAL = (25, 375, 10)  # degrees C, rear detector pF, imposed reverse leakage nA
WARM = (55, 750, 600)
CHANGES = {
    "fitted": {},
    "return_1M": {"R0_R602": 1e6},
    "return_4M7": {"R0_R602": 4.7e6},
    "return_10M": {"R0_R602": 10e6},
    "ideal_quiet_return": {},
    "mid_R100": {"R0_R86": 100},
    "mid_C4u7": {"C0_C53": 4.7e-6},
    "mute_U5A_voltage": {},
    "shaper_R1k60": {"R0_R11": 1600},
    "feedback_C1p5": {"C0_C603": 1.5e-12},
    "PGA2": {},
}
MODELS = {"a0U11": "OPA365", "sU11": "OPAx320", "sU50": "OPAx320", "sU51": "OPAx320"}
LOOPS = {"a0U11": "U11 CSA", "sU11": "U1B shaper", "sU50": "U5A midpoint"}


class Nodes(NamedTuple):
    adc: list
    diodes: list
    csa: list
    shaper: str
    midpoint: str
    rail: str


def sha(data):
    return hashlib.sha256(data).hexdigest()


def native_contents(data):
    tree = ET.fromstring(data)
    parts = {c.get("ref"): (c.findtext("value"), c.findtext("footprint"), c.find("sheetpath").get("names"))
             for c in tree.findall("components/comp")}
    pins = {(p.get("ref"), p.get("pin")): net.get("name")
            for net in tree.findall("nets/net") for p in net.findall("node")}
    return parts, pins


def export_sources(tmp, archive):
    paths, hashes = [], {}
    for board in BOARDS:
        dest = tmp / board
        dest.mkdir()
        for src in sorted((ROOT / board).iterdir()):
            if src.suffix not in {".kicad_sch", ".kicad_pro", ".kicad_sym"} and src.name != "sym-lib-table":
                continue
            copy = dest / src.name
            shutil.copyfile(src, copy)
            hashes[str(src.relative_to(ROOT))] = sha(copy.read_bytes())
        netlist = dest / "nets.xml"
        cmd = [CLI, "sch", "export", "netlist", "--format", "kicadxml", "-o", netlist, dest / f"{board}.kicad_sch"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(f"{board} netlist export failed: {result.stderr or result.stdout}")
        archived = archive.read(f"{board}/nets.xml")
        assert native_contents(netlist.read_bytes()) == native_contents(archived), (
            board, "Component values, footprints, sheets or pin nets diverge from the joined noise reference.")
        paths.append(netlist)
    return paths, hashes


def alter(lines, changes):
    """Replace just the last field on each named SPICE element, exactly once."""
    found, out = [], []
    for line in lines:
        fields = line.split()
        if fields and fields[0] in changes:
            key = fields[0]
            fields[-1] = format(changes[key], ".13g")
            line = " ".join(fields)
            found.append(key)
        out.append(line)
    assert sorted(found) == sorted(changes), (found, changes)
    return out


def sample_noise(frequencies, density, gain, bins=1025):
    """Fold a one-sided analog density through the modulator sinc3 and decimation."""
    baseband = np.linspace(0, RATE / 2, bins)
    total = np.zeros_like(baseband)
    last_alias = math.ceil(frequencies[-1] / RATE)
    for k in range(-last_alias, last_alias + 1):
        image = abs(baseband + k * RATE)
        valid = image <= frequencies[-1]
        frequency = image[valid]
        folded = (frequency + MODULATOR_HZ / 2) % MODULATOR_HZ - MODULATOR_HZ / 2
        response = (np.sinc(folded / RATE) / np.sinc(folded / MODULATOR_HZ)) ** 3
        total[valid] += (np.interp(frequency, frequencies, density) * response) ** 2
    total += ADC_RMS[gain] ** 2 / (RATE / 2)
    lag = np.arange(64)
    cosines = np.cos(2 * np.pi * lag[:, None] * baseband / RATE)
    autocovariance = np.trapezoid(total * cosines, baseband, axis=1)
    return autocovariance[abs(lag[:, None] - lag)], baseband, total


def matched_snr(covariance, templates):
    """Whiten all arrival phases and fit an unknown constant in each 64-sample record."""
    chol = np.linalg.cholesky(covariance)
    white = np.linalg.solve(chol, templates)
    offset = np.linalg.solve(chol, np.ones(64))
    white -= np.outer(offset, offset @ white) / (offset @ offset)
    return np.sqrt((white ** 2).sum(axis=0))


def excursion_limit(wave, low, high):
    """Charge magnitudes in positive, negative order at the first ideal boundary."""
    dc = wave[0]
    assert low < dc < high, (low, dc, high)
    bounds = []
    for sign in (1, -1):
        delta = sign * (wave - dc)
        upper = (high - dc) / max(delta.max(), 1e-30)
        lower = (dc - low) / max(-delta.min(), 1e-30)
        bounds.append(CHARGE_FC * min(upper, lower))
    return bounds


def waveform(engine, lines, nodes, gain, midpoint=False):
    anode, cathode = nodes.diodes[1]
    if midpoint:
        injection = f"Istep 0 {nodes.midpoint} PULSE(0 100u 31.25u 10n 10n 2u 1)"
    else:
        # Two 10 ns ramps plus a 90 ns plateau give 100 ns effective area.
        injection = f"Ihit {cathode} {anode} PULSE(0 {CHARGE_FC * 10}n 31.25u 10n 10n 90n 1)"
    engine.run([*lines, injection, ".tran .20u 1040u 0 .20u", ".end"])
    t = engine.vector("time")
    assert t[-1] > 0.00103999
    vp, vn = (engine.vector(n) for n in nodes.adc[1])
    differential = vp - vn
    grid = np.arange(33 * OSR) / MODULATOR_HZ
    filtered = np.convolve(np.interp(grid, t, differential) - differential[0], SINC3)[:len(grid)]
    # The deterministic response is zero prior to the injection. All 64
    # samples carry their full noise covariance in the estimator.
    templates = np.vstack([np.zeros((32, OSR)), filtered[OSR:].reshape(32, OSR)])
    if midpoint:
        return templates, {}, {}

    first = engine.vector(nodes.csa[1])
    shaper = engine.vector(nodes.shaper)
    headroom = {
        "reverse_bias_V": float(engine.vector(cathode)[0] - engine.vector(anode)[0]),
        "first_stage_DC_V": float(first[0]),
        "shaper_DC_V": float(shaper[0]),
        "limit_positive_negative_fC": {
            "CSA": excursion_limit(first, 0, 3.16),
            "shaper": excursion_limit(shaper, 0, 3.16),
            "ADC_input": excursion_limit(differential, -1.2 / gain, 1.2 / gain),
        },
    }
    analog = {"time_s": t, "CSA_V": first, "shaper_V": shaper, "ADC_input_V": differential}
    return templates, headroom, analog


def state_lines(base, diodes, cal, state, changes):
    temp, pf, na = state
    lines = ["V6 rear detector", ".options reltol=1e-5 abstol=1e-13 vntol=1e-9 chgtol=1e-16",
             f".temp {temp}", *alter(base, changes), f"Vcommand {cal} 0 0"]
    for i, (anode, cathode) in enumerate(diodes):
        capacitance, leak = (pf, na) if i % 2 else ((24, 1) if temp == 25 else (48, 20))
        lines += [f"Cd{i} {cathode} {anode} {capacitance}p", f"Id{i} {cathode} {anode} {leak}n"]
    return lines


def noise_lines(template, state, changes, name):
    temp, pf, na = state
    # The sealed deck models shot noise with independent 1 kOhm white sources.
    changes = changes.copy()
    white = math.sqrt(4 * 1.380649e-23 * (temp + 273.15) * 1000)
    for i in (1, 3, 5, 7):
        changes.update({f"Cd{i}": pf * 1e-12, f"Id{i}": na * 1e-9,
                        f"Gshot{i}": math.sqrt(2 * 1.602176634e-19 * na * 1e-9) / white})
    if name == "mute_U5A_voltage":
        changes["EvolsU50"] = 0
    lines = alter(template, changes)
    if name == "ideal_quiet_return":
        # Only R602's own thermal noise is suppressed. Its resistance and
        # external shot noise source are part of the unchanged signal circuit.
        index, = (i for i, line in enumerate(lines) if line.startswith("R0_R602 "))
        lines[index] += " noisy=0"
    return lines


def noise_spectrum(engine, lines):
    engine.run(lines)
    if engine.lib.ngSpice_Command(b"setplot noise1"):
        raise RuntimeError("Missing ngspice noise spectrum")
    return engine.vector("frequency"), engine.vector("onoise_spectrum")


def verify_resistor_noise(engine):
    # Two equal 3 MOhm resistors form a divider. Removing one noise
    # source leaves exactly half of the output noise power.
    values = []
    for setting in ("", " noisy=0"):
        deck = ["Resistor noise switch at 25 C", ".temp 25", "Vtest in 0 DC 0 AC 1",
                "Ra in out 3meg" + setting, "Rb out 0 3meg", ".noise V(out) Vtest dec 5 10 10k", ".end"]
        _, density = noise_spectrum(engine, deck)
        assert np.allclose(density, density[0], rtol=1e-6, atol=0)
        values.append(float(density[0]))
    reference = math.sqrt(4 * 1.380649e-23 * 298.15 * 1.5e6)
    assert math.isclose(values[0], reference, rel_tol=5e-5)
    assert math.isclose((values[1] / values[0]) ** 2, 0.5, rel_tol=1e-6)
    return {"divider_full_V_per_sqrtHz": values[0], "one_muted_V_per_sqrtHz": values[1],
            "analytic_full_V_per_sqrtHz": reference}


def verify_noise_template(base, template, nodes, temp):
    by_name = {line.split()[0]: line.split() for line in template if line.strip()}
    assert float(by_name[".temp"][1]) == temp
    for line in base:
        fields = line.split()
        if fields[0].startswith("G"):
            # The noise deck inserts a voltage source in each amplifier input.
            port = by_name["Evol" + fields[0][1:]]
            assert port[2] == fields[3]
            fields[3] = port[1]
        assert by_name[fields[0]] == fields, (line, by_name.get(fields[0]))
    pos, neg = nodes.adc[1]
    assert by_name[".noise"][1] == f"V({pos},{neg})"
    for ch, (anode, cathode) in enumerate(nodes.diodes):
        assert by_name[f"Cd{ch}"][1:3] == [cathode, anode]


def sensitivity_case(engine, name, state, base, cal, nodes, template, signals):
    temp, pf, na = state
    changes = CHANGES[name]
    gain = 2 if name == "PGA2" else 1
    bias = 5 - (changes.get("R0_R602", 3e6) + 10000) * na * 1e-9
    row = {"candidate": name, "temperature_C": temp, "detector_pF": pf, "leak_nA": na,
           "PGA": gain, "constant_current_reverse_bias_V": bias}
    if bias <= 0:
        return row | {"status": "outside reverse-bias model"}

    key = f"{name}_{temp}C_{pf}pF_{na}nA"
    lines = state_lines(base, nodes.diodes, cal, state, changes)
    trace, headroom, analog = waveform(engine, lines, nodes, gain)
    assert abs(headroom["reverse_bias_V"] - bias) < 0.0001
    peaks = trace.max(axis=0)
    assert peaks.min() > 0

    frequencies, density = noise_spectrum(engine, noise_lines(template, state, changes, name))
    cov, baseband, psd = sample_noise(frequencies, density, gain)
    snr = matched_snr(cov, trace)
    rms = math.sqrt(cov[0, 0])
    row.update(status="simulated", **headroom, peak_phase_mV=[1000 * peaks.min(), 1000 * peaks.max()],
               total_rms_mV=1000 * rms, known_time_SNR=[snr.min(), snr.max()],
               sigma_charge_fC=[CHARGE_FC / snr.max(), CHARGE_FC / snr.min()],
               peak_codes=[p * gain * 2**23 / 1.2 for p in (peaks.min(), peaks.max())])

    if state == NOMINAL and name in ("fitted", "mid_R100", "mid_C4u7"):
        injection, _, _ = waveform(engine, lines, nodes, gain, midpoint=True)
        signed = injection[np.argmax(abs(injection), axis=0), np.arange(OSR)]
        pickup = signed * CHARGE_FC / peaks
        row["VMID_100uA_2us_equivalent_fC"] = [pickup.min(), pickup.max()]
        tau = changes.get("R0_R86", 33) * changes.get("C0_C53", 1e-6)
        row["ideal_isolation_RC_settle_1pct_us"] = 1e6 * tau * math.log(100)
        signals[key + "_VMID_injection_V"] = injection

    if state == NOMINAL and name in ("fitted", "feedback_C1p5", "shaper_R1k60", "PGA2"):
        signals.update({key + "_" + channel: value for channel, value in analog.items()})
    if name == "fitted" and state == NOMINAL:
        refined = sample_noise(frequencies, density, gain, bins=2049)[0]
        rel = abs(matched_snr(refined, trace) / snr - 1).max()
        assert rel < 0.002 and abs(math.sqrt(refined[0, 0]) / rms - 1) < 0.002
        row["doubled_baseband_grid_max_SNR_fraction_delta"] = rel
    signals[key + "_template_V"] = trace
    signals[key + "_output_PSD_V2_per_Hz"] = psd
    signals["baseband_Hz"] = baseband
    return row


def prepare_models():
    hashes = {}
    for model, (url, archive, archive_sha, member, lib_sha) in json.loads(MODEL_MANIFEST.read_text()).items():
        package = RUNTIME / "models" / archive
        if not package.is_file():
            raise FileNotFoundError(f"{package.name} is required from the extended suite model cache: {url}")
        assert sha(package.read_bytes()) == archive_sha, archive
        with zipfile.ZipFile(package) as zipped:
            lib = zipped.read(member)
        assert sha(lib) == lib_sha, model
        Path(model + ".lib").write_bytes(lib)
        hashes[model] = lib_sha
    for plugin in ("analog.cm", "xtradev.cm"):
        shutil.copyfile(KICAD / "PlugIns/sim/ngspice" / plugin, plugin)
        hashes[plugin] = sha(Path(plugin).read_bytes())
    return hashes


def loaded_loop(name, state, extra_pf, target, base, cal, nodes, signals, coupled=False):
    # The primary sweep inserts the TI macro into the loaded loop under test.
    # The coupled check additionally substitutes U11, U1B and U5A/B together.
    lines = state_lines(base, nodes.diodes, cal, state, CHANGES[name])
    lines.append(".options itl1=500 itl2=500 method=gear maxord=2")
    dc_start = {"port", "join"}
    for tag, model in MODELS.items():
        if tag != target and not coupled:
            continue
        elements = {s.split()[0]: s.split() for s in lines if s.strip()}
        plus, minus = elements["G" + tag][3:5]
        output = elements["R" + tag + "out"][2]
        dc_start.update((plus, minus, output))
        remove = {"G" + tag, "R" + tag + "pole", "C" + tag + "pole", "E" + tag,
                  "R" + tag + "out", "Cinput" + tag[1:]}
        lines = [s for s in lines if s.split()[0] not in remove]
        if tag == target:
            load, output = output, "port"
        lines.append(f"X{tag} {plus} {minus} {nodes.rail} 0 {output} {model}")
    lines += [".include OPA365.lib", ".include OPAx320.lib"]
    # These initial guesses are released before the operating point solve.
    lines.append(".nodeset " + " ".join(f"v({n})=1.58" for n in sorted(dc_start)))
    if extra_pf:
        lines.append(f"Clead {nodes.diodes[1][0]} 0 {extra_pf}p")

    record = dict(candidate=name, loop=LOOPS[target], temperature_C=state[0], detector_pF=state[1],
                  extra_landing_pF=extra_pf, leak_nA=state[2],
                  macro_scope="four amplifiers" if coupled else "target amplifier")
    test_nodes = {"supply": nodes.rail, "midpoint": nodes.midpoint, "amplifier_output": load,
                  "anode": nodes.diodes[1][0], "cathode": nodes.diodes[1][1]}
    op = vendor_deck([*lines, "Va join port 0", f"Vb join {load} 0", "Itest 0 join 0"],
                     list(test_nodes.values()), operating_point=True)
    dc = dict(zip(test_nodes, op.tolist(), strict=True))
    record["operating_point_V"] = dc
    expected_anode = state[2] * 1e-9 * CHANGES[name].get("R0_R602", 3e6)
    expected_cathode = 5 - state[2] * 1e-9 * 10000
    valid = (abs(dc["supply"] - 3.16) < 0.001 and abs(dc["midpoint"] - 1.58) < 0.02
             and abs(dc["amplifier_output"] - 1.58) < 0.05 and abs(dc["anode"] - expected_anode) < 0.001
             and abs(dc["cathode"] - expected_cathode) < 0.001)
    if not valid:
        if coupled and state == WARM:
            return record | {"status": "rejected operating point"}
        raise ValueError(f"{name} {state} {target} DC outside operating region: {dc}")
    try:
        freq, ratio = return_ratio(lines, load)
    except (RuntimeError, AssertionError) as exc:
        raise RuntimeError(f"{name} {state} {target}: {exc}") from exc
    key = f"loop_{name}_{state[0]}C_{extra_pf}pF_{target}" + ("_four_macros" if coupled else "")
    signals[key] = ratio
    signals["loop_frequency_Hz"] = freq
    return record | {"status": "simulated", "crossings": margin(freq, ratio)}


def check_baseline(rows):
    nominal = {r["candidate"]: r for r in rows if (r["temperature_C"], r["detector_pF"], r["leak_nA"]) == NOMINAL}
    fitted = nominal["fitted"]
    # Independent archived transient, noise integral and matched statistic.
    assert abs(fitted["total_rms_mV"] - 2.546) < 0.015
    assert np.allclose(fitted["peak_phase_mV"], [1.8140, 2.0163], rtol=0.003)
    assert np.allclose(fitted["known_time_SNR"], [0.864, 0.935], rtol=0.035)
    assert nominal["return_10M"]["known_time_SNR"][0] > fitted["known_time_SNR"][0] > nominal["return_1M"]["known_time_SNR"][0]
    assert nominal["mid_C4u7"]["total_rms_mV"] > nominal["mute_U5A_voltage"]["total_rms_mV"]
    assert np.allclose(nominal["PGA2"]["peak_codes"], np.array(fitted["peak_codes"]) * 2, rtol=1e-8)
    assert np.allclose(nominal["PGA2"]["known_time_SNR"], fitted["known_time_SNR"], rtol=0.002)


def servo_bound(rows, signals):
    """Compare exactly matched circuits and report the removable share of output variance."""
    indexed = {(r["candidate"], r["temperature_C"], r["detector_pF"], r["leak_nA"]): r for r in rows}
    bounds = []
    for (name, temp, pf, na), quiet in indexed.items():
        if name != "ideal_quiet_return":
            continue
        fitted = indexed["fitted", temp, pf, na]
        suffix = f"_{temp}C_{pf}pF_{na}nA_template_V"
        assert np.array_equal(signals["fitted" + suffix], signals[name + suffix])
        assert abs(fitted["reverse_bias_V"] - quiet["reverse_bias_V"]) < 1e-8
        variance = fitted["total_rms_mV"] ** 2
        removed = variance - quiet["total_rms_mV"] ** 2
        assert 0 < removed < variance
        bounds.append({"temperature_C": temp, "detector_pF": pf, "leak_nA": na,
                       "R602_noise_mV_RMS": math.sqrt(removed), "R602_fraction_output_variance": removed / variance})
    at_25 = [b["R602_noise_mV_RMS"] for b in bounds if b["temperature_C"] == 25]
    assert np.allclose(at_25, at_25[0], rtol=1e-5)  # Fixed C and T isolate the leakage sweep.
    return bounds


def screen(tmp):
    with zipfile.ZipFile(ARCHIVE) as archive:
        paths, hashes = export_sources(tmp, archive)
        names = {}
        base, adc, diodes, csa, cal = receiver(*paths, node_map=names)
        shaper = next(line.split()[2] for line in base if line.startswith("RsU11out "))
        nodes = Nodes(adc, diodes, csa, shaper, names[0, "VMID"], names[0, "AVDD"])
        templates = {}
        for temp in (25, 55):
            key = f"midpoint_noise/{temp}C-ch1.cir"
            raw = archive.read(key)
            hashes[key] = sha(raw)
            templates[temp] = raw.decode().splitlines()
            verify_noise_template(base, templates[temp], nodes, temp)
    expected = {s.split()[0]: float(s.split()[-1]) for s in base if s.startswith(("R0_R", "C0_C"))}
    for part, rating in {"R0_R602": 3e6, "R0_R601": 1e4, "R0_R603": 20e6, "R0_R604": 33,
                         "R0_R11": 3160, "R0_R12": 1e5, "C0_C603": 2.2e-12, "C0_C6": 220e-12,
                         "C0_C602": 1e-8, "R0_R86": 33, "C0_C53": 1e-6}.items():
        assert expected[part] == rating, (part, expected[part])

    engine = Spice()
    noise_switch_control = verify_resistor_noise(engine)
    rows, signals = [], {}
    for candidate in CHANGES:
        states = [NOMINAL, WARM]
        if candidate in ("fitted", "ideal_quiet_return"):
            states += [(25, 375, 0), (25, 375, 100), (25, 375, 600)]
        if candidate == "fitted":
            states += [(25, 750, 10), (55, 750, 10)]
        for state in states:
            rows.append(sensitivity_case(engine, candidate, state, base, cal, nodes, templates[state[0]], signals))
    check_baseline(rows)
    return_noise = servo_bound(rows, signals)

    model_hashes = prepare_models()
    method_error = verify_method()
    loops = []
    targets = {"fitted": ("a0U11", "sU11", "sU50"), "feedback_C1p5": ("a0U11",),
               "shaper_R1k60": ("a0U11", "sU11"), "mid_R100": ("sU50",), "mid_C4u7": ("sU50",),
               "return_1M": ("a0U11",), "return_4M7": ("a0U11",), "return_10M": ("a0U11",)}
    for candidate, checks in targets.items():
        for state, lead in [(NOMINAL, 0), (WARM, 15)]:
            if candidate == "return_10M" and state == WARM:
                continue  # Outside reverse bias in the sensitivity table.
            for target in checks:
                loops.append(loaded_loop(candidate, state, lead, target, base, cal, nodes, signals))
    for state, lead in [(NOMINAL, 0), (WARM, 15)]:
        loops.append(loaded_loop("fitted", state, lead, "a0U11", base, cal, nodes, signals, coupled=True))

    for path in (Path(__file__).resolve(), HERE / "loop_gain.py", ROOT / "Tools/check_receiver_spice.py", MODEL_MANIFEST):
        hashes[str(path.relative_to(ROOT))] = sha(path.read_bytes())
    for relative, digest in hashes.items():
        if Path(relative).parts[0] in BOARDS:
            assert sha((ROOT / relative).read_bytes()) == digest, f"{relative} changed during the run"
    report = {
        "inputs_sha256": hashes, "model_sha256": model_hashes,
        "solver_sha256": sha(Path(os.environ["NGSPICE_LIBRARY"]).read_bytes()), "kicad_cli_sha256": sha(CLI.read_bytes()),
        "kicad_version": subprocess.check_output([CLI, "version"], text=True).strip(),
        "numpy_version": np.__version__, "samples_per_second": RATE, "OSR": OSR, "injected_fC": CHARGE_FC,
        "known_time_window": "32 pre + 32 post, one free DC offset, signed template at each of 128 phases",
        "output_noise": "joined analog .noise 1 Hz to 20 MHz through sinc3, plus flat PSD for typical shorted ADC RMS",
        "method_check_max_relative_error": method_error, "resistor_noise_control": noise_switch_control,
        "quiet_return_bound": return_noise, "cases": rows, "loaded_loop_checks": loops,
    }
    return report, signals


def assert_same(expected, actual, path="result"):
    if isinstance(expected, dict):
        assert expected.keys() == actual.keys(), path
        for key, value in expected.items():
            assert_same(value, actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert len(expected) == len(actual), path
        for i, (old, new) in enumerate(zip(expected, actual)):
            assert_same(old, new, f"{path}[{i}]")
    elif isinstance(expected, (float, int)):
        assert math.isclose(expected, actual, rel_tol=2e-5, abs_tol=2e-9), (path, expected, actual)
    else:
        assert expected == actual, (path, expected, actual)


def record_or_verify(report, signals, write):
    output, arrays = HERE / "Results.json", HERE / "Signals.npz"
    # The directory lock coordinates readers and writers without adding a lockfile.
    fd = os.open(HERE, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        if write:
            np.savez_compressed("signals.npz", **signals)
            report["signals_sha256"] = sha(Path("signals.npz").read_bytes())
            Path("results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
            os.replace("signals.npz", arrays)
            os.replace("results.json", output)
        else:
            expected = json.loads(output.read_text())
            assert expected.pop("signals_sha256") == sha(arrays.read_bytes()), "Results.json and Signals.npz differ"
            assert_same(expected, report)
            with np.load(arrays, allow_pickle=False) as saved:
                assert set(saved.files) == set(signals)
                for key, value in signals.items():
                    assert np.allclose(saved[key], value, rtol=2e-5, atol=1e-20), key
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh the two recorded outputs after checks pass")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory(prefix=".working-", dir=HERE) as scratch:
        tmp = Path(scratch)
        try:
            os.chdir(tmp)
            for var in ("TMPDIR", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
                        "KICAD_CONFIG_HOME", "KICAD_DOCUMENTS_HOME", "SPICE_USERINIT_DIR"):
                folder = tmp / var
                folder.mkdir()
                os.environ[var] = str(folder)
            os.environ["NGSPICE_LIBRARY"] = str(KICAD / "Frameworks/libngspice.0.dylib")
            os.environ["SPICE_SCRIPTS"] = str(RUNTIME / "spice/share/ngspice/scripts")
            for var, folder in [("KICAD10_SYMBOL_DIR", "symbols"), ("KICAD10_FOOTPRINT_DIR", "footprints"),
                                ("KICAD10_3DMODEL_DIR", "3dmodels")]:
                os.environ[var] = str(KICAD / "SharedSupport" / folder)
            report, signals = screen(tmp)
            record_or_verify(report, signals, args.write)
        finally:
            os.chdir(cwd)
    valid = sum(row["status"] == "simulated" for row in report["cases"])
    solved = sum(row["status"] == "simulated" for row in report["loaded_loop_checks"])
    print(f"{valid}/{len(report['cases'])} sensitivity cases within reverse bias. "
          f"{solved}/{len(report['loaded_loop_checks'])} loop operating points accepted. "
          f"{len(signals)} arrays. " + ("Saved." if args.write else "Matched recorded results."))


if __name__ == "__main__":
    main()
