# Station 1 rear detector sensitivity

Keep the fitted 3 MΩ return, 2.2 pF feedback, shaper gain and ADC gain 1 for the first article. At 375 pF and 10 nA, a 0.5 fC pulse produces 1.815 to 2.016 mV on motherboard ADC channel 1. The joined model gives 2.546 mV RMS noise and **0.536 to 0.581 fC uncertainty on one charge estimate**, even with the arrival time and phase supplied. The first bench decision is whether the installed FDS1010 can do better or worse in its closed cassette. Independent lower triggering needs a measured efficiency curve and false counts per live hour. [Closed station procedure](../Improvement%20review/Station%201%20bench.md)

## Changes compared at the same detector

Each row changes one item from the fitted circuit. The nominal case is 25 °C, 375 pF and 10 nA. SNR spans all 128 arrival phases. The last column is the magnitude of an isolated positive charge at the first *ideal* shaper rail or ADC differential limit, extrapolated from the linear waveform. Negative polarity gives the same rounded values. Actual clipping, output swing and recovery need a load test.

| Motherboard option | ADC noise, mV RMS | 0.5 fC known time SNR | First limit, fC |
| --- | ---: | ---: | ---: |
| Fitted | 2.546 | 0.861 to 0.932 | 230 |
| R602 return 1 MΩ | 3.505 | 0.663 to 0.734 | 231 |
| R602 return 4.7 MΩ | 2.330 | 0.926 to 0.996 | 230 |
| R602 return 10 MΩ | 2.108 | 1.006 to 1.074 | 230 |
| R86 midpoint isolator 100 Ω | 2.440 | 0.921 to 0.998 | 230 |
| C53 midpoint capacitor 4.7 µF effective | 2.419 | 0.931 to 1.008 | 230 |
| R11 shaper input 1.60 kΩ | 4.968 | 0.861 to 0.933 | 118 |
| C603 feedback 1.5 pF | 2.879 | 0.861 to 0.933 | 183 |
| U6 PGA gain 2 | 2.546 | 0.861 to 0.932 | 132 |

**Return and leakage.** At 600 nA and a stiff 5 V BIAS rail, the 10 kΩ cathode resistor and a 1, 3 or 4.7 MΩ return leave 4.394, 3.194 or 2.174 V across the detector. A 10 MΩ return would require a 6.006 V drop. The calculation rejects this point because a fixed reverse current is no longer physically consistent. With the fitted return at fixed 375 pF and 25 °C, increasing leakage from 10 to 100 to 600 nA takes minimum SNR from 0.861 to 0.521 to 0.251. At 55 °C, 750 pF and 600 nA together, it falls to 0.235 to 0.267, with 1.88 to 2.13 fC charge uncertainty. These are imposed conditions. Measure each detector's leakage and capacitance at its actual bias and temperature. The manufacturer's 600 nA maximum is specified at 5 V and 25 °C. [FDS1010 specifications](../../../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf)

**Slow bias servo bound.** An ideal noiseless return keeps R602's 3 MΩ impedance, the fitted bias, detector capacitance and leakage. Only R602's thermal noise is removed. The signed pulse is identical at every phase. At 10 nA this removes 45% of output noise power. The fitted charge uncertainty of 0.536 to 0.581 fC falls to **0.427 to 0.453 fC**. At the warm 600 nA corner it removes 2.9% of noise power, improving the two SNR endpoints by just 1.2% and 1.3%.

| Imposed detector conditions | Fitted SNR | Ideal noiseless return SNR |
| --- | ---: | ---: |
| 25 °C, 375 pF, 10 nA | 0.861 to 0.932 | 1.104 to 1.170 |
| 25 °C, 375 pF, 100 nA | 0.521 to 0.588 | 0.554 to 0.623 |
| 55 °C, 750 pF, 600 nA | 0.235 to 0.267 | 0.238 to 0.270 |

At 25 °C the return contributes 74 fA/√Hz of current noise. Detector shot noise remains at 57 fA/√Hz for 10 nA and 438 fA/√Hz for 600 nA. A real servo adds current noise, voltage noise coupled through detector and stray capacitance, and low frequency drift. Its loop would need to sink the warm leakage and correct slow drift without following a 22 µs pulse. Measure its settling after startup and overload and its stability across the actual detector capacitance range. Restoring detector bias could change both capacitance and leakage. Measure that separate effect on a dark fixture before considering a circuit change.

**Shared midpoint.** Silencing only U5A's modeled input voltage noise reduces nominal RMS to 2.399 mV. The quadrature contribution is 0.853 mV. Increasing C53 from 1 to 4.7 µF approaches that floor. A separate assumed +100 µA, 2 µs current pulse into VMID produced a CH1 response equivalent in signed peak to −44.1 to −31.1 fC fitted, −14.5 to −12.9 fC with 4.7 µF, and −63.4 to −53.0 fC with R86 at 100 Ω. This is a comparison stimulus. The corresponding isolated RC times to 1% are 152, 714 and 461 µs. If dark covariance and scoped references implicate VMID, C53 is the more promising spare board trial. Verify effective capacitance, startup, load release and the other seven ADC channels.

**Gain and stability.** R11 raises nominal peak to 3.535 to 3.930 mV and passes nearly twice the noise. PGA gain 2 doubles the code swing without a material improvement in charge uncertainty. In the loaded TI model, reducing C603 to 1.5 pF moves U11's nominal unity crossing from 305 to 208 kHz. At 750 pF with an additional assumed 15 pF from landing to ground, fitted and 1.5 pF crossings are 146 and 100 kHz, with 88.6° and 87.0° phase margins. Fitted U1B and U5A give 77.2° and 84.7° at nominal. U5A gives 80.6° with R86 at 100 Ω and 84.7° with the larger C53. Lead inductance, actual capacitors, board coupling and package variation can change these results. Check pulse ringing and baseline return with the formed leads. Earlier overload runs found the first sampled rear gap meeting both witness bands at 160 ms using a bounded shaper for the long tail. Establish the usable interval on hardware. [Overload study](../Transient%20regressions/Results.md)

## Sampling rate and rear shaping

Station 1 was simulated with the fitted 220 pF shaper and two other 0402 C0G values already on the motherboard. All four rear shapers used the same value in each run. A 0.5 fC pulse entered at the detector. The fit used 32 samples on either side of a known arrival with a free baseline. At 4 kS/s the 64 samples span 16 ms, at 16 kS/s they span 4 ms and at 32 kS/s they span 2 ms.

| Fitted 220 pF, ADC rate | Nominal noise, mV RMS | Nominal charge uncertainty, fC | Warm stress charge uncertainty, fC |
| --- | ---: | ---: | ---: |
| 4 kS/s | 1.28 | 1.03 to 1.28 | 4.59 to 5.74 |
| 16 kS/s | 2.19 | 0.63 to 0.71 | 2.44 to 2.88 |
| 32 kS/s | 2.55 | 0.54 to 0.58 | 1.88 to 2.13 |

At 32 kS/s, 1 nF reduced nominal RMS noise to 1.69 mV and almost halved the pulse peak. The resulting charge uncertainty was 0.54 to 0.58 fC. The 100 pF option gave 0.53 to 0.58 fC. Keep 220 pF and gain 1. Use 4 kS/s to commission the host and prioritize 32 kS/s for weak pulse measurements if the real MicroLab sustains capture during writes. The figures assume known arrival phase, typical ADC noise and quiet supplies. An independent trigger also has to find the pulse among noise excursions. [All 18 cases](Shaping%20and%20rate.csv) · [ADC noise](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=18) · [ADC decimation filters](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=24)

Try 16 bit frames first at 32 kS/s. At gain 1 a code spans 36.6 µV across the 2.4 V range. The modeled nominal peak spans about 50 to 55 such codes. Compare against 24 bit capture with the same injected charges and count conversions independently during card writes. [Capture modes](../../../Firmware/Capture/README.md)

## Measure the four loose FDS1010s

1. Give each diode an ID. Use a clean, dark, shielded fixture at a recorded, stable temperature. Measure empty fixture leakage and perform open and short compensation for the capacitance measurement. Keep the leads intact.
2. With a guarded electrometer or source measure unit, measure settled dark current at several reverse biases through 5 V. For the fitted circuit, find where the measured current meets `Vdiode = VBIAS − I × (3 MΩ + 10 kΩ)`. At an ideal 5 V BIAS this gives 4.97 V at 10 nA and 3.19 V at 600 nA. Measure capacitance at the resulting bias with a bias capable LCR meter. Record AC amplitude, frequency, fixture floor and uncertainty. Repeat each diode near the expected operating temperature. Thorlabs specifies 375 pF typical and 600 nA maximum at 5 V and 25 °C. [FDS1010 specification](../../../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf)
3. Use each diode's measured capacitance and leakage together in the model. At 25 °C, shot noise from about 17 nA of dark current equals the thermal current noise of the 3 MΩ return. This crossover compares those two sources only. Record which diode goes into each station so differences between sensors can be followed when comparing coupons. Closed station noise, pickup and detection efficiency still need a populated board.

## Reproduce

Run from V6 with the existing Electrical environment and its cached TI models.

```sh
.tools/electrical/venv/bin/python -B 'Verification/Electrical/Rear sensitivity/compare.py'
```

The command exports both current schematics from private copies and checks component values, footprints and pin membership against the sealed netlists. It verifies the full joined noise deck against those exports, model hashes, the nominal response, signed signals, noise spectra and complex loop responses. It removes the staged copies on exit. Use `--write` to refresh recorded evidence after reconciling an intentional change. [Results, input fingerprints and operating points](Results.json) · [Signed traces and spectra](Signals.npz) · [Model sources and hashes](../../../Tools/Electrical/regression/models.json)

The source is injected from motherboard D11 cathode to anode before C602. The matched estimator fits charge and a constant baseline in 32 samples before and 32 after the tag. The model folds joined resistor, amplifier and shot noise through sinc³ decimation at 32 kS/s. It treats the ADC's typical shorted input noise as flat in the sampled band, using 21.31 µV RMS at gain 1 and 15.26 µV at gain 2. Drift, optical leakage, actual pickup and dead time require independent dark recordings. [Receiver reference](../../../Motherboard/Analog.txt) · [TI ADS131M08 noise table](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=18)

For the rate comparison, run `./Tools/Electrical/ee check` and pass its run directory to `shaping.py` using the same Python. The script checks the exported schematics and reports CSV on stdout. To use a loose detector measurement, add `--detector TEMP_C CAP_PF DARK_NA`. The sealed noise decks support 25 and 55 °C. Each run assigns that condition to all four lower channels and reports station 1. Use temperature matched measurements when replaying actual devices. [Shaping and rate driver](shaping.py)

Of 30 sensitivity conditions, 29 sustained modeled reverse bias. Of 23 loaded loop checks, 22 had valid operating points. Each TI deck runs in its own ngspice process. The main sweep uses the TI model in the selected loop and finite bandwidth models in the surrounding loops. Substituting TI models for U11, U1B and both halves of U5 together reproduced the nominal U11 crossing. At the warm corner that combined solve returned 2.65 mV on VMID and 12.8 mV at the anode where the imposed current requires 1.80 V. Its margin was rejected. The two injection method reproduced the analytic loaded one pole control to within 2 × 10⁻¹³ relative error. The independent equal resistor divider control lost half its noise power when one resistor was silenced, within 1 part per million. [Loop method](loop_gain.py) · [Comparison driver](compare.py)

Copy [Loose diodes.csv](Loose%20diodes.csv) into the measurement run. Enter a physical ID and installed station for each device. Log positive reverse current and signed empty fixture current in the same polarity. Enter compensated capacitance, meter settings, uncertainties and raw measurement record. Use the same operating point for current and capacitance. Enter the assumed or measured common BIAS at C407 in `feed_V` and the measured cathode minus anode potential in `diode_V`. Identify any assumed supply in the raw record. The bias uncertainty should include feed, meter and return resistance tolerances. Keep the ID at the same station across temperatures. Submit a complete group of four at either modeled temperature, within 1 °C. Keep the actual temperature in the record.

Run `.tools/electrical/venv/bin/python -B 'Verification/Electrical/Rear sensitivity/measured_diodes.py' EXTENDED MEASUREMENTS.csv > device-results.json`. The driver checks the bias operating point, places each measured capacitance and corrected shot noise on its own channel, then reports joined RMS noise and known time charge uncertainty through the fitted 220 pF shaper. The model uses the named 25 or 55 °C noise corner and nominal upper devices. Report instrument uncertainty alongside the central estimates.
