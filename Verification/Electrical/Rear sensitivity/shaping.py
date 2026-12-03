"""Compare the three supported ADC rates and three existing C0G shaper parts."""
import argparse
import csv
import json
import os
from pathlib import Path
import sys
import zipfile

import numpy as np

import compare as rear


# TI ADS131M08 table 7-1, gain 1, HR mode, CLKIN 8.192 MHz. These three
# modes use a single sinc³ decimator with a common 4.096 MHz modulator.
ADC_NOISE_UV = {4000: 5.35, 16000: 10.68, 32000: 21.31}
START_TICK = 128
NPOST = 32
LOWER_CAPS = ("C0_C6", "C0_C16", "C0_C26", "C0_C36")


def transient(engine, circuit, nodes):
    anode, cathode = nodes.diodes[1]
    plus, minus = nodes.adc[1]
    pulse = f"Ihit {cathode} {anode} PULSE(0 {rear.CHARGE_FC * 10}n 31.25u 10n 10n 90n 1)"
    save = " ".join(f"v({node})" for node in (plus, minus, nodes.shaper, anode, cathode))
    engine.run([*circuit, pulse, f".save {save}",
                ".tran .20u 8.04m 0 .20u", ".end"])
    time = engine.vector("time")
    if engine.vector(cathode)[0] <= engine.vector(anode)[0]:
        raise ValueError("These imposed leakage and capacitance values do not sustain reverse bias")
    value = engine.vector(plus) - engine.vector(minus)
    shaper = engine.vector(nodes.shaper)
    longest = rear.MODULATOR_HZ // min(ADC_NOISE_UV)
    grid = np.arange(START_TICK + NPOST * longest) / rear.MODULATOR_HZ
    assert time[-1] >= grid[-1]
    signal = np.interp(grid, time, value - value[0])
    assert np.max(np.abs(signal[:START_TICK])) < 1e-8
    limits = rear.excursion_limit(shaper, 0, 3.16)
    return signal, min(limits)


def pulse_templates(signal, rate):
    osr = rear.MODULATOR_HZ // rate
    box = np.ones(osr) / osr
    filtered = signal
    for _ in range(3):
        filtered = np.convolve(filtered, box)[:len(signal)]
    post = filtered[START_TICK:START_TICK + NPOST * osr].reshape(NPOST, osr)
    return np.vstack([np.zeros_like(post), post])


def sampled_covariance(base_freq, analog_psd, rate, bins):
    """Decimate the native 32 kS/s analog noise, then add this ADC mode's noise."""
    freq = np.linspace(0, rate / 2, bins)
    psd = np.zeros_like(freq)
    for k in range(rear.RATE // rate):
        f = (freq + k * rate + rear.RATE / 2) % rear.RATE - rear.RATE / 2
        # Three length-N moving averages after the 32 kS/s grid produce
        # the same sinc³ response as decimating directly from the modulator.
        power_gain = (np.sinc(f / rate) / np.sinc(f / rear.RATE)) ** 6
        psd += np.interp(abs(f), base_freq, analog_psd) * power_gain
    psd += (ADC_NOISE_UV[rate] * 1e-6) ** 2 / (rate / 2)
    lag = np.arange(64)
    acov = np.trapezoid(psd * np.cos(2 * np.pi * lag[:, None] * freq / rate), freq, axis=1)
    return acov[abs(lag[:, None] - lag)]


def sweep(run, states):
    paths = [run / board / "nets.xml" for board in rear.BOARDS]
    hashes = json.loads((run / "sources.json").read_text())
    for name in rear.BOARDS:
        for src in (rear.ROOT / name).glob("*.kicad_sch"):
            assert rear.sha(src.read_bytes()) == hashes[str(src.relative_to(rear.ROOT))], src
    names = {}
    circuit, adc, diodes, csa, cal = rear.receiver(*paths, node_map=names)
    shaper = next(s.split()[2] for s in circuit if s.startswith("RsU11out "))
    nodes = rear.Nodes(adc, diodes, csa, shaper, names[0, "VMID"], names[0, "AVDD"])
    values = {s.split()[0]: s.split()[-1] for s in circuit}
    assert all(float(values[cap]) == 220e-12 for cap in LOWER_CAPS)
    with zipfile.ZipFile(rear.ARCHIVE) as archive:
        for n, p in zip(rear.BOARDS, paths):
            assert rear.native_contents(p.read_bytes()) == rear.native_contents(archive.read(f"{n}/nets.xml"))
        decks = {t: archive.read(f"midpoint_noise/{t}C-ch1.cir").decode().splitlines() for t in (25, 55)}
    reference = json.loads((rear.HERE / "Results.json").read_text())["cases"]
    engine = rear.Spice()
    for state in states:
        temp, pf, na = state
        rear.verify_noise_template(circuit, decks[temp], nodes, temp)
        for cap_pf in (100, 220, 1000):
            changes = {cap: cap_pf * 1e-12 for cap in LOWER_CAPS}
            signal, rail_fc = transient(engine, rear.state_lines(circuit, diodes, cal, state, changes), nodes)
            freq, density = rear.noise_spectrum(engine, rear.noise_lines(decks[temp], state, changes, "fitted"))
            _, base, total = rear.sample_noise(freq, density, 1, bins=8193)
            analog = total - (ADC_NOISE_UV[rear.RATE] * 1e-6) ** 2 / (rear.RATE / 2)
            assert analog.min() >= 0
            for rate in ADC_NOISE_UV:
                wave = pulse_templates(signal, rate)
                cov = sampled_covariance(base, analog, rate, 2049)
                snr = rear.matched_snr(cov, wave)
                check = rear.matched_snr(sampled_covariance(base, analog, rate, 1025), wave)
                assert np.max(abs(check / snr - 1)) < .002
                peaks = wave.max(axis=0) * 1000
                sigma = rear.CHARGE_FC / snr
                rms = 1000 * np.sqrt(cov[0, 0])
                if cap_pf == 220 and rate == rear.RATE and state in (rear.NOMINAL, rear.WARM):
                    ref = next(v for v in reference if v["candidate"] == "fitted" and
                               (v["temperature_C"], v["detector_pF"], v["leak_nA"]) == state)
                    for measured, recorded in ((rms, ref["total_rms_mV"]),
                                               ([peaks.min(), peaks.max()], ref["peak_phase_mV"]),
                                               ([sigma.min(), sigma.max()], ref["sigma_charge_fC"])):
                        np.testing.assert_allclose(measured, recorded, rtol=.005)
                yield [temp, pf, na, cap_pf, rate, round(rms, 4), round(peaks.min(), 4),
                       round(peaks.max(), 4), round(sigma.min(), 4), round(sigma.max(), 4),
                       round(rail_fc, 1)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="project ee check or simulate directory")
    parser.add_argument("--detector", nargs=3, type=float, action="append",
                        metavar=("TEMP_C", "CAP_PF", "DARK_NA"),
                        help="use measured values at 25 or 55 C in place of the two reference cases")
    args = parser.parse_args()
    states = []
    for temp, pf, na in args.detector or (rear.NOMINAL, rear.WARM):
        if temp not in (25, 55) or not np.isfinite([pf, na]).all() or pf <= 0 or na < 0:
            parser.error("use 25 or 55 C, a finite positive capacitance and finite nonnegative leakage")
        states.append((int(temp), pf, na))
    os.environ["NGSPICE_LIBRARY"] = str(rear.KICAD / "Frameworks/libngspice.0.dylib")
    os.environ["SPICE_SCRIPTS"] = str(rear.RUNTIME / "spice/share/ngspice/scripts")
    os.environ["SPICE_USERINIT_DIR"] = str(rear.RUNTIME / "config/ngspice")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["temperature_C", "capacitance_pF", "leakage_nA", "shaper_pF", "rate_Hz",
                     "RMS_mV", "peak_min_mV", "peak_max_mV", "sigma_min_fC", "sigma_max_fC",
                     "ideal_shaper_limit_fC"])
    writer.writerows(sweep(args.run.resolve(), states))
