# V6 electrical transient results

Run `20261201-174737-simulate-a79c48` on both saved schematics. The original receiver, noise and sweep checks passed, as did all four extended studies. All 61 production input hashes matched the starting snapshot. [Signed traces, decks and machine readable results](Traces.zip) · [Models and repeat commands](../../../Tools/Electrical/regression/README.md)

The evidence archive contains both KiCad netlists, the simulation drivers, input fingerprints, generated decks, signed traces, spectra and JSON measurements. Its SHA256 is `03bc7146ae93c599c948e36a34f843935d21898c04767798f8a959f4b39034a2`.

## Power at the 12 V input

| Event | Peak mA across corners | Minimum AVDD across corners, V |
| --- | ---: | ---: |
| cold | 135 to 229 | 0 |
| card enable | 86.6 to 137 | 3.16 |
| write | 186 to 415 | 0 to 3.16 |
| loaded restart | 135 to 241 | 0 to 1.09 |

The 250 mA, 0.5 ms writes peaked at 186 to 209 mA on the 12 V input and kept the breaker on in all eight corners. The 550 mA, 9 ms overloads peaked at 358 to 415 mA, tripped after 4.00 to 4.04 ms and held until the commanded reset. The 4 ms timer is a model input. Cold and restart minima include disabled intervals.

## Witness recovery at station 1

| ADC | Leakage, nA | Overload, fC | Shaper through 1.45 ms | First sampled gap staying within both bands, µs |
| ---: | ---: | ---: | --- | ---: |
| 0 | 1 | 250 | TI | 25000 |
| 0 | 1 | -250 | TI | 25000 |
| 0 | 75 | 500 | bounded | 25000 |
| 0 | 75 | -500 | TI | 25000 |
| 1 | 10 | 250 | TI | 160000 |
| 1 | 10 | -250 | TI | 160000 |
| 1 | 600 | 500 | TI | 160000 |
| 1 | 600 | -500 | TI | 160000 |

Bands are ±5% amplitude at every arrival phase and a baseline displacement below 5% of the nominal minimum peak. The 25 and 160 ms observations use the TI first stage and bounded shaper. The listed gaps give the tested observation times. The exact crossing time is unresolved. At 1.45 ms after a nominal upper +250 fC overload, the 0.5 fC witness was within 1% of its nominal amplitude while the baseline was still displaced by 18.9 mV. At 75 nA and +500 fC, the upper first stage fell to 6.7 mV before its blocking capacitor. The TI shaper did not converge for this corner. Its bounded replacement completed the comparison.

## Pickup at the nominal detector corner

| Injection | Channel | Equivalent signed fC across arrival phases |
| --- | ---: | ---: |
| 3.3 V edge through 0.05 fF | 0 | 0.165 to 0.165 |
| 3.3 V edge through 0.30 fF | 0 | 0.989 to 0.991 |
| 10 µA pulse into shared K12 | 2 | 0.471 to 0.487 |
| 40 mA pulse through 3 mΩ at C101 | 2 | 0.105 to 0.163 |
| Rail replay during 250 mA write | 1 | -75.2 to -67.8 |

The example write moved modeled BIAS by 20.0 mV peak to peak. The idealized AVDD branch barely moved. The signed equivalent charge is the response of the linear receiver to these assumed rails. Measure BIAS and a synchronized quiet waveform during real card writes before assigning this pickup to hardware.

Replacing upright R103 with 2 MΩ in the simulated circuit changed its preamplifier slope from −20 to −2 mV/nA. The feedback gate rejected the fault.

## Shared midpoint noise

| ADC | Temperature, °C | Joined RMS, mV | U5A contribution, mV | Analytical RMS, mV |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 25 | 0.867 | 0.090 | 0.863 |
| 1 | 25 | 2.546 | 0.853 | 2.404 |
| 0 | 55 | 2.166 | 0.153 | not compared |
| 1 | 55 | 10.201 | 1.630 | not compared |


The power study uses synthetic card and host loads. The seven quiet receiver channels, phase calibration and shared reference calculations use assumed lead and return impedance. Physical card pulses, protection thresholds, recovery bands and blind injection efficiency require instrument measurements. [Station 1 bench sequence](../Improvement%20review/Station%201%20bench.md)

## Detector bias during a short card write

The extended suite now compares the fitted R409 with the 1 kΩ part used at R415. Both netlists give one common 10 µF capacitor and six 10 kΩ, 1 µF cathode branches. Run `20261201-231802-simulate-05db45` passed the receiver, power, bias, recovery, interference and noise checks. Both populations saw the same simulated buck output during a 250 mA, 0.5 ms write.

| Effective filter capacitance | Cathode dip at 100 Ω | Cathode dip at 1 kΩ | Time to settle to 1%, fitted / trial |
| --- | ---: | ---: | ---: |
| Nominal | 1.111 mV | 0.458 mV | 50.1 / 103.4 ms |
| 45% of nominal | 2.456 mV | 1.018 mV | 22.5 / 46.5 ms |

Settling describes an applied supply step. The calculation holds detector leakage steady and excludes coupling through the midpoint, ground, inputs and enclosure. The fitted 100 Ω remains the reference. For the spare trial, R415’s 0603WAF1001T5E fits R409’s existing 0603 lands. The [bias replay](../../../Tools/Electrical/regression/bias_filter.py) also accepts a measured 5 V trace.
