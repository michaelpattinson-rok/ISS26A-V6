# Which write disturbance reaches station 1?

These counts use the original trigger. The [preorder closeout](Closeout.md#write-and-particle-controls) repeats the 54 runs with the revised trigger and reports the shorter warm accepted intervals.

Keep the fitted 100 Ω R409, 1 µF C53, gain and 220 pF rear shaper for the first instrument. Trial R409 first if real card writes disturb the cathode bias. The modeled improvement at room temperature came with slower settling and a warm case that stopped accepting conversions.

| 25 °C, all write sources | CH1 false crossings per live second | Signed mean error, fC | RMS charge error, fC | Accepted frames |
| --- | ---: | ---: | ---: | ---: |
| Fitted | 341.25 | +0.166 | 3.214 | 128,000 |
| R409 at 1 kΩ | 0 | +0.020 | 0.806 | 128,000 |
| C53 at 4.7 µF effective | 307.50 | +0.167 | 3.212 | 128,000 |
| Fitted, quiet control | 0 | +0.002 | 0.723 | 128,000 |

**Bias explains most room temperature crossings in this circuit model.** Driving only the 5 V feed through R409, C407 and the six loaded detector branches produced 341 CH1 crossings/s. Driving only AVDD, the assumed shared return, or the direct input coupling produced zero in four seconds each. Holding VMID at its operating voltage during AVDD replay also gave zero. A separate 100 µA, 2 µs VMID current pulse produced 20/s fitted and 0.5/s with the larger C53. Its amplitude on the instrument is unknown. The modeled AVDD write waveform is very quiet and the linear op amp has limited supply rejection modeling. Scope the real rails before drawing a layout conclusion.

**Headroom and settling.** The fitted combined disturbance left 1.571 V to the nearer ideal rear CSA rail at 25 °C and 1.564 V at 55 °C. A warm fitted diode had about 3.18 V reverse bias. The final 1% supply ramp step settled within 1% of the cathode excursion in 50 ms fitted or 103 ms with 1 kΩ. VMID settled in 4.64 ms fitted and 4.78 ms with 4.7 µF. These are powered, linear settling results. The separate cold start, loaded restart and overload simulations exercise the behavioral power stage. Measure actual startup, phase margin, clipping and rearm. [Power and protection](../Transient%20regressions/Results.md)

**Warm behavior changes the decision.** The quiet fitted 55 °C corner accepted 3,180 of 128,000 offered frames. With writes, the fitted board accepted all frames but its rear charge error rose to 6.90 fC RMS. The 1 kΩ case accepted just 865 frames, lost 127,135, and saw one write in live time. Rates from such short prefixes cannot rank warm populations. In the fitted combined warm run, CH1 stayed asserted for up to 1,592 frames (49.75 ms) and ended asserted for 1,510 frames. New crossings can be suppressed while conversions continue. Test known suprathreshold witnesses before, during and after writes. [Station 1 procedure](../Improvement%20review/Station%201%20bench.md)

## Reproduce

From V6, run `.tools/electrical/venv/bin/python -B 'Verification/Electrical/End to end/write_paths.py' EXTENDED NEW_OUTPUT` after `./Tools/Electrical/ee simulate --extended`. The driver checks the board and schematic hashes. It replays one recorded **simulated** 250 mA card load using separate sources for AVDD, the 5 V bias feed, 40 mA through a 20 mΩ return and a 3.3 V edge coupled through 0.30 fF. The two component trials change one fitted value at a time. The earlier particle study drove an imposed BIAS waveform. Here R409 and C407 drive the six cathode branches explicitly. The two studies also start writes at different times.

Each of the 48 recorder cases offers four seconds at 32 kS/s, 16 bit words, the same noise seed and a 20 Hz schedule starting near the beginning of capture. Six additional cases test final supply settling. Each recovered prefix is checked against the fixture count. All 29,213 stored windows matched the dark input sample by sample. The signed fit is an independent offline test of that same live interval: it overlays −0.5, 0 and +0.5 fC at known phases, quantizes, and fits charge plus baseline by ordinary least squares across 64 samples. It includes every eligible tag. It does not estimate trigger efficiency or account for an unknown physical pulse shape. The CSV reports trial counts, false crossings, retained time, headroom and longest trigger assertion. One seed and four seconds cannot bound rare failures. [Results by source, temperature and population](Evidence/Write%20paths.csv)
