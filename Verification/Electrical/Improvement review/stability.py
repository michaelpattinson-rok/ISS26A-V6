"""Screen ideal CSA loop return ratio. Results apply only to the stated small signal circuit."""
import csv
import sys
from pathlib import Path

import numpy as np


def crossover(detector_pf, lower, feedback_pf, extra_pf):
    frequency = np.geomspace(10, 1e9, 20001)
    s = 2j * np.pi * frequency
    # Cathode and noninverting input are AC ground in this isolated stage.
    ydet = s * detector_pf * 1e-12
    if lower:
        ydet += 1 / 3e6
        ydet = 1 / (1 / ydet + 1 / (s * 10e-9))
    yin = ydet + s * (6 + extra_pf) * 1e-12
    yf = 1 / 20e6 + s * feedback_pf * 1e-12
    loop = (50e6 / (1j * frequency)) * yf / (yf + yin)
    i = np.flatnonzero(np.diff(np.abs(loop) >= 1))[0]
    ratio = np.abs(loop[i:i+2])
    alpha = np.log(ratio[0]) / np.log(ratio[0] / ratio[1])
    fc = np.exp(np.log(frequency[i]) * (1-alpha) + np.log(frequency[i+1]) * alpha)
    phase = np.angle(loop[i:i+2], deg=True)
    return fc, 180 + phase[0] * (1-alpha) + phase[1] * alpha


with Path(sys.argv[1]).open("x", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["family","detector_pF","feedback_pF","extra_input_pF","loop_crossover_Hz","ideal_phase_margin_deg"])
    for lower, capacitances in [(False,(24,48)),(True,(375,750))]:
        for detector in capacitances:
            for feedback in (1.95,2.2,2.45):
                for extra in (0,5,15):
                    fc, pm = crossover(detector,lower,feedback,extra)
                    writer.writerow(["lower" if lower else "upper",detector,feedback,extra,round(fc,1),round(pm,2)])
