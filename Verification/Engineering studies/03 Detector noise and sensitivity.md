# V6 detector noise and sensitivity

**Verdict.** The current netlist reproduces the expected linear pulse response on all eight channels. At 0.5 fC and illustrative nominal leakage, the known arrival SNR is about 3.2 to 3.8 upper and 0.86 to 0.94 lower once shared midpoint buffer noise is included. The upper amplifier loses sensitivity near its lower rail as leakage rises. Shared midpoint noise and supply steps can also bias the lower measurement on upper triggers. The 0.5 fC point is a calibration target. Establish each singles cut and the coincident lower baseline on dark hardware with calibrated injection and SD activity.

**Evidence scope.** Verification session 03 ran from 16:28 to 16:58 Pacific on November 30, 2026. All tests used private copies and fresh netlist exports. The figures below are calculations or electrical models. This session took no hardware measurements and made no design changes.

## Netlist and receiver transients

KiCad 10.0.8 exported both copied schematics at 16:29 Pacific. The motherboard connectivity checker passed for the four upper coupling paths, four lower amplifiers, all eight shapers, ADC inputs, midpoint drivers, CAL, rails and clock. The joined test uses all 18 joint positions, the two shared upper cathode filters and the four lower individual filters.

| Fresh ngspice test, 0.5 fC unless marked | FDS100, CH0/2/4/6 | FDS1010, CH1/3/5/7 |
| --- | ---: | ---: |
| Nominal sampled peak across 128 phases | 2.0574 to 2.3993 mV | 1.8140 to 2.0163 mV |
| Twice detector capacitance, CH0 or CH1 | 2.0588 to 2.4000 mV at 48 pF | 1.7560 to 1.9542 mV at 750 pF |
| Maximum other channel peak across each family | 0.000058 mV | 0.000007 mV |
| Common CAL step, best phase | 33.316 mV | 29.083 mV |
| 5 fC / 0.5 fC sampled peak ratio | 10.00081 | 9.99900 |
| Refined transient step, 0.12 to 0.06 µs | 0.0001% peak change | 0.0010% peak change |

Opposite polarity pulses passed the simulator's sign and magnitude checks. The quiet channel row measures coupling through the modeled topology and numerical residual. It omits physical capacitive pickup, common return impedance, amplifier package coupling and ADC crosstalk.

## Independent pulse and noise calculation

The analytic pulse check starts with an impulse on the 2.2 pF feedback capacitor. After the nominal 44 µs feedback decay and the shaper, the positive differential pulse before the ADC pole is proportional to `τf/(τf−τs) × [exp(−t/τf)−exp(−t/τs)]`. The scale is `(Q/Cf) × (100 kΩ/3.193 kΩ) × ADC divider gain`. The check then applies the blocking pole, ADC pole and three causal 128 point running means at 4.096 MHz, counting all 128 output phases. It assumes infinite amplifier gain and approximates the lower anode transmission by `10 nF/(10 nF+Cj)` above its return pole.

A second calculation solved complex Kirchhoff equations for eight nodes with independent noise ports. It used 100 dB DC gain, 50 and 20 MHz single pole amplifier gain bandwidths, 5 Ω modeled output impedances and the differential ADC load. It folded the one sided noise through the 32 kS/s output and integrated the resulting spectrum. A direct 64 sample covariance solve fitted both a pulse and a constant baseline using 32 pretrigger samples. The 64 ms pulse calculation avoided periodic wrap from the millisecond blocking poles. Doubling the quadrature grid and adding the first two modulator image bands changed nominal lower RMS from 2.39754 to 2.39761 mV and changed the SNR by less than 0.00001.

| Nominal 0.5 fC prediction | Upper, 24 pF and 1 nA | Lower, 375 pF and 10 nA |
| --- | ---: | ---: |
| Analytic sampled peak | 2.062 to 2.405 mV | 1.811 to 2.013 mV |
| Independent nodal sampled peak | 2.056 to 2.399 mV | 1.812 to 2.015 mV |
| Project noise model RMS | 0.863 mV | 2.404 mV |
| Independent nodal RMS / extended RMS | 0.8622 / 0.8627 mV | 2.3975 / 2.3977 mV |
| Project known arrival SNR | 3.29 to 3.86 | 0.95 to 1.03 |
| Independent 64 frame known arrival SNR | 3.26 to 3.83 | 0.94 to 1.02 |

Both calculations use nominal detector shot noise `sqrt(2 q I)`, passives at 25 °C and white OPA365 noise. The lower 3 MΩ return contributes 1.71 mV RMS in the nodal calculation. The extended column adds nominal shaper, divider and ADC contributions. The ADC term uses the typical shorted input 21.31 µV RMS at gain one and 32 kS/s, treated as white at the output for this check. Flicker, resistor excess noise, ADC reference or common return interference, input protection leakage and actual dark behavior remain outside the estimate. [OPA365 data sheet](https://www.ti.com/lit/ds/symlink/opa365.pdf) · [OPA2320 data sheet](https://www.ti.com/lit/ds/symlink/opa2320.pdf) · [ADS131M08 data sheet, §§7.1 and 8.3.7](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

### Shared midpoint noise

A separate ngspice `.noise` run on the full joined network used the fitted passives, independent white op amp voltage and current ports, detector shot noise and the same sampled bandwidth. At nominal current it gave 0.867 mV upper and 2.546 mV lower. When only the U5A voltage noise source was set to zero, it gave 0.862 and 2.399 mV. The omitted shared source contributes 0.090 mV upper and 0.853 mV lower in quadrature. The final shapers contribute only about 0.013 and 0.011 mV of voltage noise at the ADC in this model. Replacing the first stage white sources with the TI OPA365 macro in the `.noise` deck gave 0.868 and 2.688 mV at nominal current. That alternative includes the macro's own noise behavior and gives a sense of model uncertainty. Doubling the log sweep from 180 to 360 points per decade changed nominal total RMS by less than 0.00003 mV.

The independent nodal calculation reproduced the U5A contribution by moving both amplifier references and ADC_MID together, with U5A's 7 nV/√Hz through R86 and C53. The diode and CAL capacitance connect to other references, so common VMID motion drives input current and leaves a differential signal. Modeling the OPA365's 6 pF differential input capacitance between the two input pins gives 0.074 and 0.839 mV from U5A and total 0.866 and 2.540 mV. The nominal 64 frame SNR becomes 3.23 to 3.77 upper and 0.864 to 0.935 lower. At the warm 48 pF/20 nA upper and 750 pF/600 nA lower points, totals are about 2.17 and 10.20 mV and SNRs are 1.31 to 1.55 and 0.235 to 0.267. The modeled lower to lower zero lag sample correlation is about 0.109 at the nominal point if all other channel noise is independent. Actual low frequency noise, shared rail or return coupling and channel covariance need measurement. [Motherboard schematic](../../Motherboard/Motherboard.kicad_sch) · [OPA2320 data sheet](https://www.ti.com/lit/ds/symlink/opa2320.pdf)

### Capacitance, shaping and phase

The FDS100 data give 24 pF typical and 1 nA typical or 20 nA maximum at 20 V and 25 °C. V6 applies about 3.42 V nominal. The FDS1010 data give 375 pF typical and 600 nA maximum at 5 V and 25 °C. V6 approaches 3 V at the 600 nA allowance. The temperatures, capacitances and leakages below are imposed combinations for sensitivity screening. The data sheets provide no joint distribution across bias and temperature for these installed parts. Measure all eight parts at their actual bias. [FDS100 Rev M](../../Mechanical/Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf) · [FDS1010 Rev J](../../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf)

| Independent stress at 0.5 fC | Peak across arrival phases (mV) | RMS (mV) | Known arrival SNR |
| --- | ---: | ---: | ---: |
| Upper 48 pF, 1 nA, 25 °C, 10 µs | 2.057 to 2.399 | 0.872 | 3.13 to 3.60 |
| Upper 48 pF, 20 nA, 45 °C, 10 µs | 2.057 to 2.399 | 2.157 | 1.32 to 1.56 |
| Upper 96 pF, 60 nA, 55 °C, 9.4 to 10.6 µs | 2.052 to 2.418 | 3.575 to 3.595 | 0.79 to 0.94 |
| Lower 750 pF, 10 nA, 25 °C, 22 µs | 1.756 to 1.954 | 2.680 | 0.75 to 0.78 |
| Lower 750 pF, 600 nA, 55 °C, 22 µs | 1.756 to 1.954 | 10.074 | 0.24 to 0.27 |
| Lower 1 nF, 900 nA, 60 °C, 22 µs | 1.720 to 1.915 | 12.036 | 0.20 to 0.22 |

The fresh ngspice sweep at lower 750 pF and 20.7 to 23.3 µs gave 1.735 to 1.986 mV over phase and shaper extremes. At 375 pF and 10 nA the lower 10, 22 and 47 µs shapers all gave approximately 0.94 to 1.02 known arrival SNR. Their sampled peak spans were 2.012 to 2.341, 1.812 to 2.015 and 1.442 to 1.528 mV. The nominal worst phase peak is 14% below the upper best phase and 10% below the lower best phase. An imposed 50 µs charge deposition at equal total charge reduced the best phase peak to 2.121 mV upper and 1.848 mV lower, about 12% and 8% below the short pulse results. The 50 µs pulse probes collection or injection shape sensitivity. It is longer than the data sheet photodiode rise times measured under different bias and loading.

Varying the 2.2 pF feedback capacitor from 1.95 to 2.45 pF altered the modeled peak across phase and tolerance to 1.959 to 2.557 mV upper (48 pF), and 1.727 to 2.138 mV lower (375 pF). It barely changed the ideal matched filter SNR when the template and covariance followed the change. A fixed ADC count cut would inherit the amplitude change. With the former 1 MΩ and hypothetical 10 MΩ returns, nominal lower SNR was 0.70 to 0.78 and 1.12 to 1.20. At 600 nA the hypothetical 10 MΩ would develop 6 V across the return. The 3 MΩ configuration remains the one to test.

### Warm bias, headroom and recovery

- **Upper first stage.** The linear deck gave 1.180, 0.380, 0.080 and −0.020 V before the blocking capacitor at 20, 60, 75 and 80 nA. Nominal DC headroom follows `VMID−Rf×I`; a ±5% feedback resistor at nominal VMID moves the ideal zero crossing to about 75 to 83 nA. The independent TI OPA365 macro substitution at 55 °C gave 29.96 mV first stage DC at the imposed 77.5 nA. At 80 nA it clamped at 6.87 mV and the 0.5 fC output collapsed from about 2.4 mV to below 0.00063 mV, while the upper ADC baseline stayed near its linear value. The amplifier model confirms the failure mode. Installed leakage, actual onset and warm reserve must be measured. [TI OPA365 and simulation model](https://www.ti.com/product/OPA365)
- **Lower reverse bias.** The separate return gives `VB−I×(Rreturn+Rbias)`. The nonlinear first stage substitution still gave 3.194, 2.291 and 1.388 V at the imposed 600, 900 and 1,200 nA. At 4.84 V with 3.03 MΩ and 10.1 kΩ, the linear deck gave 3.01594 V at 600 nA and the algebra gives about 605 nA at the design allowance of 3 V. A 10 MΩ meter in parallel with the return changes it to 2.308 MΩ and would raise the observed reverse bias about 0.415 V at a fixed 600 nA. For a 1% loading target use a guarded input above 300 MΩ, with input current characterized. A 1 GΩ load costs about 0.3%.
- **Sampled recovery.** For a nominal isolated 0.5 fC pulse, the last sample phase excursion above 1% of peak fell at 3.291 ms upper and 0.307 ms lower. The upper undershoot was about 2.4% of peak. At one output frame (31.25 µs) spacing, the first pulse left +65% upper and +74% lower at the second ideal peak time. At 125 µs the residue was +5.7% and +11.0%. The 64 sample record spans 2 ms total, so it captures the main peaks with 32 pretrigger frames and misses part of the long upper tail. Measure overlap and extend the acquisition or recovery veto in the bench run.
- **Leakage transients.** An imposed 1 µs rise of 0.05 nA yielded 19.56 mV upper and 19.84 mV lower in the linear deck. A 1 nA step gave 391 and 397 mV. Relative 1% settling took 15.0 ms upper and 143.8 ms lower. The lower recovery follows the approximately 31 ms anode return and coupling time constant. A 5 nA sudden step drove both linear shaper outputs above the 3.16 V rail. Thermal changes normally act over longer times. These steps screen abrupt illumination or electrical leakage changes and motivate a measured warmup and overload veto. The modeled linear settling times apply to in-range events.
- **Large pulses.** A 150 fC input demanded 2.95 V upper shaper peak and 2.61 V lower from a 1.58 V midpoint. The linear response would first cross an ideal 3.16 V upper rail around 173 fC upper and 230 fC lower at the nominal bias and pulse shape. Check actual shaper swing and usable headroom for both polarities, especially the warm upper first stage, and verify the next valid pulse after clipping. The unmodified TI OPA2320 model failed to parse its switch elements in the installed ngspice, even with KiCad's code models loaded. A scratch adapter preserved switch endpoints and substituted smooth log resistance interpolation. In the adapted simulation at 185 fC, the upper shaper stopped near 3.136 V and its best phase output was 861 mV versus 887 mV with the linear shaper. The lower was still close to linear at 225 fC. The adapted run timed out on the 250 fC case, so this experiment gives a clipping screen and no nonlinear recovery bound. [TI OPA2320 model](https://www.ti.com/product/OPA2320)

## Pickup and crosstalk limits

A persistent 3.3 V edge coupled by 0.15 fF delivers 0.495 fC. The raw worst phase pulse mimics the injected target. An illustrative coherent pickup budget of 0.10 fC, one fifth of the target, corresponds to 0.030 fF to a 3.3 V persistent edge. At that coupling the modeled best phase ADC peaks were 0.475 mV upper and 0.399 mV lower. For a charge or coincidence claim apply the limit to the fitted victim charge and uncertainty through the real trigger pipeline. The model uses a hypothetical capacitor at each anode. The physical coupling needs measurement with the actual formed leads, shields and return paths.

| Worst phase peak from 0.15 fF, 3.3 V aggressor | Upper | Lower |
| --- | ---: | ---: |
| One persistent 4 ns edge | 2.375 mV | 1.996 mV |
| 64 cycles at 8.333 MHz, about 50% duty | 0.248 mV | 0.190 mV |
| 240 cycles at 8.000 MHz, 2,048 ADC grid phases | 0.854 mV | 0.667 mV |
| 240 cycles at 8.333 MHz, 2,048 ADC grid phases | 0.829 mV | 0.646 mV |
| 240 cycles at 4.096 MHz, 2,048 ADC grid phases | 1.093 mV | 0.899 mV |

Balanced edges cancel in part. One quiet clock burst test does not bound persistent transitions, chip selects, duty changes, supply steps or ground transients. The denser test swept 16 modulator offsets and all 128 decimation offsets. At 8.192, 12.5 and 25 MHz the modeled best phase upper peaks were 0.743, 0.593 and 0.309 mV and lower 0.580, 0.458 and 0.237 mV for the particular 240 cycle waveforms. Track duty and burst envelope in bench stimuli. The 8.000 MHz case reflects the expected released MicroLab clock and divider. Verify the physical SCLK. [ADC and MicroLab timing audit](05%20ADC%20and%20MicroLab%20timing.md) The converter's −120 dB crosstalk specification uses 50 or 60 Hz and does not cover this assembly. [ADS131M08 data sheet, §6.7](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

Upper CH0 and CH2 share the same 10 kΩ/1 µF cathode filter. At 24 pF and 1 µF the modeled CH0 to CH2 peak ratio was about 24 ppm, consistent with `Cj/Cbypass` while bypass impedance dominates. At 96 pF and effective bypass of 0.1 µF it was 933 ppm, and the 0.01 µF severe bypass case gave 0.74%. An unshared witness remained below 0.04 ppm for these cases. The model resolves a change in that path, but the effective bypass at bias and the assembled crosstalk remain open. A separate 10 fF from a driven first stage output into the adjacent detector input yielded about 1.02 to 1.32 mV at 100 fC input in the driven channel, far more than the same capacitance directly between two low swing input nodes. A victim limit of 0.10 fC with a 100 fC source is 0.1% on fitted charge. Use a victim limit set by the minimum signal claim and the strongest qualified aggressor rather than ascribing the simulated ppm to the board.

Negative controls included zero input and zero aggressor (3.64 nV maximum numerical excursion), an effectively open C70 (13 pV sampled peak for a 5 fC CH0 pulse) and a near open shared cathode bypass (0.66% CH0 to CH2 ratio at 24 pF). They confirm both the main signal and the tested pair coupling are sensitive to the intended circuit path. Results near the numerical floor are excluded from hardware estimates.

### Bias and reference disturbances

The native R409/C407 filter adds 100 Ω and 10 µF between V5 and BIAS. The stock transient fixture idealizes BIAS itself. A separate check injected 1 mV perturbations both at BIAS and through the native 100 Ω and 10 µF. An independent first slope check gives `I ≈ Cj × ΔVB/(10 kΩ × 1 µF)` or 37.5 pA for the nominal lower and 2.4 pA for the nominal upper. The lower plateau scale at the ADC is about 15 mV before the modeled transient and finite window response, consistent with the 14.56 mV peak.

| 1 mV imposed pulse, nominal capacitances | Upper / lower ADC peak (mV) | Largest absolute fitted lower charge (fC) |
| --- | ---: | ---: |
| BIAS, 30 µs | 0.330 / 4.399 | 1.07 |
| BIAS, 300 µs | 0.925 / 14.56 | 1.90 |
| V5 through R409/C407, 30 µs | 0.0247 / 0.380 | 0.0424 |
| V5 through R409/C407, 300 µs | 0.222 / 3.499 | 0.345 |
| V5 through R409/C407, 15 ms | 0.592 / 10.54 | 0.326 |
| AVDD, 15 ms, ideal source at the rail | 5.805 / 74.25 | 5.46 |

Fitted charge used signed 64 frame detector templates and a fitted constant, over eight template phases and four sampled alignments. For the imposed 300 µs shapes, a 0.10 fC lower budget would translate to about 53 µV at BIAS or 290 µV at V5 in this linear model. At 750 pF lower capacitance, 0.3 µF effective local bypass and 3 µF effective bulk capacitance, a 15 ms pulse upstream gave about 6.06 fC fitted lower. The AVDD stimulus tests common reference motion with ideal rails and linear amplifiers. It omits regulator/source impedance, actual PSRR and return inductance. These are disturbance transfer screens. Scope V5, BIAS, VMID and AVDD against local analog ground on the actual closed instrument while logging triggered waveforms. Capture source amplitudes, rise and fall time, burst duration and shared coincidences before assigning a system limit.

A separate window check included the shared U5A covariance and the same nominal 1 mV, 300 µs stimuli. Adding a fitted linear slope to a 64 sample baseline changed the largest lower fits from 2.18 to 2.18 fC at BIAS and from 0.393 to 0.374 fC at V5. A constant baseline fit over 128 samples reduced the direct BIAS response to 0.217 fC in that check, while its V5 response remained 0.387 fC. Both filters retained nominal lower SNR near 0.9. Window length and baseline fitting alone left disturbance response above the illustrative 0.10 fC budget.

## Charge injection uncertainty

Nominal common CAL is `3.16 V × 100 Ω/(100 kΩ+100 Ω) = 3.157 mV` and 6.945 fC per 2.2 pF capacitor. At 3.16 V command and with 1% resistor corners plus 1.95 to 2.45 pF, it spans 6.03 to 7.89 fC before driver, stray or calibration error. The upper pulse comes within 0.04% of the normalized detector pulse in the model. The lower CAL capacitor is downstream of the 10 nF, giving 3.85% more output than detector side injection at equal charge and nominal capacitance. That difference rises with detector capacitance. Common CAL can check wiring, polarity, timing and gain stability. It cannot establish a 0.5 fC absolute threshold, isolate one channel, or duplicate the lower detector current division. The example capacitance interval is the part tolerance for the upper capacitor and the nominal tolerance of the fitted lower value. Check actual capacitance if using either as a reference. [Upper C0G part data](https://yageogroup.com/download/specsheet/C0805C229C5GACTU)

For an external capacitor, record `Q = Ceff × (ΔVsource−ΔVanode)` with the actual step, shielding, fixture and loading. A nominal 1.00 pF and 0.500 mV give 0.500 fC, about 3,121 electron charges. A ±0.10 pF fixture bound and ±0.010 mV step bound widen this to 0.441 to 0.561 fC. Under independent rectangular uncertainty assumptions this is about 0.029 fC standard uncertainty before pickup or calibration transfer. The netlist transients produced approximately 0.882 and 1.122 times the nominal peak at the same corners. At nominal fast rise the modeled capacitive fixture agreed within 0.04% with direct diode injection. A deliberately added 50 or 100 fF from the source to the unpulsed neighbor produced about 0.10 to 0.24 mV at nominal step. This could be mistaken for 5% or 10% receiver crosstalk. Use a dummy or blank fixture and a disconnected source control. Keep the source return short and monitor the attenuated step at its source side. Cross check effective charge at larger amplitude with a calibrated charge amplifier before stepping down. Keep the step fast relative to the shaper and space opposite edges by measured recovery. A 50 µs rise reduced peak by 12% upper and 8% lower at fixed nominal charge.

## What the trigger numbers mean

The signed matched amplitude normalized by the fixed-template dark standard deviation has unit Gaussian noise only under the white-source, stationary linear model. For one such score each 31.25 µs, the expected number of above threshold scores per channel per hour is `32,000 × 3,600 × normal_tail(cut)`. At 5σ this is 33.0 per hour, at 5.5σ it is 2.19 and at 6σ it is 0.114. An eight template phase search gives upper bounds on the corresponding score counts of 264, 17.5 and 0.909 per hour. Clustering, polarity, other templates, pickup, coincidence rules and dead time all change the final event rate.

A reproducible colored Gaussian trial used the modeled covariance and eight evenly spaced templates. Across 1,048.5 synthetic seconds per family, a 5σ fixed template counted 7 upper and 10 lower scores. Maximizing over phase counted 29 and 39, or 28 and 31 events after grouping score exceedances separated by at most eight frames. These trials illustrate the search and clustering effects. Sparse 6σ counts and model assumptions preclude a rare event qualification.

For an illustrative fixed 5σ cut at known time, exact Gaussian efficiency averaged across phase is about 7.7% upper and 0.0029% lower at 0.5 fC and nominal noise. At 2.5 fC it is about 46% lower. At a fixed 6σ cut, requiring 95% efficiency means the expected score must be at least 7.645σ. Using the worst nominal phase gives illustrative charge scales of 1.17 fC upper and 4.07 fC lower. With the warm 48 pF and 20 nA upper and 750 pF and 600 nA lower cases those scales are 2.90 and 15.83 fC. Including the U5A contribution changes the modeled 0.5 fC nominal efficiencies to 7.1% upper and 0.0021% lower, and to 31% lower at 2.5 fC. The corresponding 6σ/95% charge scales are 1.18 and 4.42 fC nominal, and 2.92 and 16.29 fC warm. These depend on known timing, correct templates, no rate or calibration penalty, and linear operation. A station threshold needs an observed efficiency and false trigger rate at the same operating point.

Shared noise can bias a signed lower waveform selected by an upper threshold. The modeled zero lag matched score correlation is 0.045 to 0.047 across paired nominal phases. Conditional on a noise only 5σ upper trigger, the lower fit has a mean of about +0.13 fC from that source alone. Under the warm stress it is +0.23 to +0.24 fC because lower charge noise increases despite less correlation. Shifting the lower window eight frames reduced the modeled absolute bias below 0.004 fC in both cases. Distant time shifts measure accidental matches and can miss zero lag electronics bias. These numbers describe the specified Gaussian noise model and upper noise selection, with no assumed particle signal or prediction for the mixture of true upper events and triggers in flight.

## Sensitivity and false trigger bench design

1. **Qualify the assembled dark state.** Start with a populated pair and witness channels, then repeat on all four stations with the actual cassette, formed leads, solder joint, host and card. Compare the taped cassette against an opaque reference, and test controlled flex or vibration against the quiet baseline. Measure cathode, actual reverse bias and first stage DC before upper C70 through C73 while room and warm temperatures settle. For the lower return use a guarded high impedance reading. Measure sensor capacitance at the same bias on a characterized fixture. Log rail/current, temperatures, filter, gain, polarity, ADC phase registers, CRC and live frames. [Existing pair bench sheet](../../Mechanical/Fit/Detector%20bench/Bench%20sheet.md)
2. **Use one independently timed injection.** Keep CAL quiet and record its own test separately. Randomize pulse arrival against DRDY, label rising/falling edges and save pretrigger and posttrigger waveforms including missed injections. Include 0, 0.25, 0.5, 1, 2.5, 5 fC, levels around the fitted 50% and 95% crossing, and larger pulses up to the intended usable range. Record at least 1,000 charge tags per decision point, distributed across the sample period. Near 95% efficiency that has approximately ±1.4 percentage points of 95% binomial precision overall. Increase repeats for a phase specific claim. Include frequency varied and long gaps, incomplete frames, recovery after overload, and widely spaced pulses to isolate gain. Count scheduled tags, valid live tags, clipped responses, and recovered tags separately.
3. **Measure directional pickup.** On each injection record all eight channels, using the partner on the shared cathode filter, an upper on the other filter, its paired lower channel and an unpaired lower as witnesses. Repeat with independent cathode filtering on a comparison fixture and then with the pulser shielded and disconnected. Vary source charge up to declared linear limits and report the victim template amplitude with its sign and confidence bound. Correlate spontaneous events with CAL and card lines, BIAS and local ground, light/flex stimuli and regulator conditions. For a two sided 95% half width of 0.1 fC around a zero victim mean, nominal matched lower noise of about 0.58 fC needs about 130 independent shots. The modeled warm charge noise of about 2.13 fC needs about 1,750. Use actual variance and count independent clusters if the shots share pickup. Use sustained SD writes and programmed bursts in addition to idle. Warm tests should be matched in temperature across card states.
4. **Freeze and validate the trigger.** Train baseline removal, templates, sign, phase search, threshold, recovery veto and coincidence gate on one data interval. Use independent validation and random no-pulse tags. Define a match window from hardware tag latency and measured jitter before looking at validation. Estimate chance matches from offset tags and randomized or delayed coincidence windows. Count common timed excursions separately, including SD or BIAS transients. Keep a binomial interval for recovered independent pulses and a rate interval against verified live time for dark singles and coincidences. Report unexplained burst clusters separately, with their durations and conditions.
5. **Collect enough dark exposure to support the claim.** At zero events the one sided 95% stationary Poisson upper limit is `−ln(0.05)/T = 2.996/T` per live hour. Three clean hours support at most about 1/h for one channel and one state. A simultaneous claim across eight channels at 1/h needs about 5.08 clean hours per condition for a conservative Bonferroni bound, more when claiming across conditions. For 0.1/h use about 30 clean hours for one channel. Use exact Poisson intervals when counts are present and retain time stratified rates for nonstationary activity. Recount known gaps, lost or duplicated frames, recovery vetoes and acquisition stalls in livetime. Freeze thresholds before this run. The replay's sustained 10/s example is a storage workload assumption and provides no false trigger allowance. [30 day data replay](../../Firmware/Data%20replay.md)
6. **Preserve the weak lower measurement.** Retain signed lower scores and raw windows on upper triggers, uniform time windows independent of both detectors, and separately labeled lower singles. Track charge scale, temperature, matched template and phase, configuration and valid time and preserve missed and saturated cases. Measure lower charge conditional on aligned upper noise triggers in a dark control with a capacitance matched electrical dummy or a validated equivalent. Use random and shifted windows alongside this zero lag control. Record an independent upper trigger source and a CAL quiet run to check the signed lower estimator. Quantify residual bias against the charge difference the coupon comparison must resolve. Electrical injection measures sensitivity to charge arriving at the front end. Particle response, light rejection and the coupon measurement require hardware.

## Original sources and run identity

SHA-256 fingerprints are for the files present at the start of the check.

| Original source | SHA-256 |
| --- | --- |
| [Motherboard schematic](../../Motherboard/Motherboard.kicad_sch) | `84483756c48a700dd670cabb52156844faafbff7a8f19d448fc54745a7fd9787` |
| [Upright schematic](../../Daughterboard/Daughterboard.kicad_sch) | `7dee7010f1c9d67e92fe99b852e7f0daad00d7aabf217c94b2d8c5a3866674eb` |
| [Motherboard layout](../../Motherboard/Motherboard.kicad_pcb) | `931c4a99ce249761e82ca779796b69e47bb5e0ee371f6a3b9e3461040999160a` |
| [Upright layout](../../Daughterboard/Daughterboard.kicad_pcb) | `019ab4263d2c60a71953d2bca7ffc7ddcb25107ff5277bcb8837370803f75533` |
| [Analog model notes](../../Motherboard/Analog.txt) | `6ccb3ae68306d316408cfca7a53be57d504691d86913409010eb353ba5396c78` |
| [Netlist receiver assertions](../../Tools/check_analog.py) | `4ad386a49f52add5bd145ff2698b4e069a75452d96a8e532866c9fa88224ece7` |
| [Joined receiver transient](../../Tools/check_receiver_spice.py) | `3e0bd08fa55a8ce049e5cbde199e922c71cf955316f2e3829f0ff5a9cadb2be4` |
| [Receiver noise model](../../Tools/receiver_noise.py) | `92060c67e39baea65898c46acfc0d5a178a25982bf14430d71f8f6d32d9d8607` |

The fresh motherboard and daughterboard XML hashes were `9671fa96c73db1fb4247cda45e6ca7e3f8c3e851216b1f886e9a8a87b9cbdf6d` and `ed39a9919bcf95564d5ad685c728a895a356a567c2d99b4689fec197334108ce`. KiCad embeds the export path and date, so repeated byte hashes depend on run metadata. A second export matched both XML trees after removing only `design/source` and `design/date`. The resulting XML serialization hashes were `820e27af0c6d2110f18055bcf5c268f344f3ce3b49eecefb820b2b3b71cf78d7` for the motherboard and `ac20b66932b9d4bd82ec6b3058e47b8b8c391d9a3e9db998803fc952a6719c60` for the upright.

## Reproduction

The primary runs used KiCad/Eeschema 10.0.8, KiCad's ngspice 45.2 shared library, bundled Python 3.12.14 and NumPy 2.3.5. The library SHA-256 was `250054ecb62f93c869e976d428f84acc34dd4daabfe42b875c702f3077ef6be3`. The standard Python on PATH and KiCad's Python lacked NumPy; the already installed Codex runtime supplied it. There was no standalone ngspice executable. Fontconfig reported a configuration warning while both XML exports succeeded. ngspice could not find `spinit` and ran the stock model; the vendor shaper switch compatibility issue is recorded above.

From the V6 root, run these commands with the shell's current directory set to the physical V6 path. The temporary directory stays under V6. The commands mirror the paths and arguments used for this report, with a new disposable directory name each time.

```sh
umask 077
scratch=$(mktemp -d "$PWD/Verification/.detector03.XXXXXXXX")
mkdir -p "$scratch/Tools" "$scratch/runtime"
cp Motherboard/Motherboard.kicad_sch Daughterboard/Daughterboard.kicad_sch "$scratch/"
cp Tools/check_analog.py Tools/check_receiver_spice.py Tools/receiver_noise.py "$scratch/Tools/"
cd "$scratch"
cli=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
py="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3.12"
export XDG_CONFIG_HOME="$PWD/runtime" KICAD_CONFIG_HOME="$PWD/runtime"
export PYTHONPATH="$PWD/Tools" VECLIB_MAXIMUM_THREADS=1
"$cli" version
"$py" -B -c 'import sys,numpy; print(sys.version); print(numpy.__version__)'
timeout 30 "$cli" sch export netlist --format kicadxml -o mother.xml Motherboard.kicad_sch
timeout 30 "$cli" sch export netlist --format kicadxml -o daughter.xml Daughterboard.kicad_sch
shasum -a 256 *.kicad_sch Tools/*.py *.xml
"$py" -B Tools/check_analog.py mother.xml
timeout 150 "$py" -B Tools/check_receiver_spice.py mother.xml daughter.xml
timeout 120 "$py" -B Tools/receiver_noise.py --compare
timeout 60 "$py" -B Tools/receiver_noise.py --lower-pf 750 --lower-na 0 10 100 600 900 --compare
timeout 60 "$py" -B Tools/receiver_noise.py --lower-pf 1000 --lower-na 10 900 1200
```

A second execution from the report's embedded drivers reproduced the stock transient and noise outputs, independent nodal and covariance outputs, seeded trigger results, joined noise, corner, fixture and supply results. The 8.000 MHz case was added and completed on the original scratch export after that repeat. The supplemental scripts are embedded in the collapsed sections. Copy each fenced body into its named file in the scratch directory, or extract all of them at once. The deterministic noise trials use seed 6031126. Optional TI model runs use two archive members only, without extracting executable files or writing into the simulator installation.

```sh
"$py" -B - <<'PY'
import ast
import re
from pathlib import Path

report = Path("../Engineering studies/03 Detector noise and sensitivity.md")
pattern = r"<summary><code>([a-z][a-z0-9_]*\.py)</code></summary>\n\n```python\n(.*?)```\n"
drivers = re.findall(pattern, report.read_text(), flags=re.S)
assert len(drivers) == 12
for name, source in drivers:
    ast.parse(source, filename=name)
    with Path(name).open("x") as out:
        out.write(source)
PY
timeout 240 "$py" -B -u spice_corners.py
timeout 240 "$py" -B -u spice_followup.py
timeout 240 "$py" -B -u independent.py
timeout 220 "$py" -B -u trigger_mc.py
timeout 180 "$py" -B -u bias_pickup.py
timeout 180 "$py" -B -u midpoint.py
timeout 120 "$py" -B -u coincidence_covariance.py
timeout 120 "$py" -B -u baseline_nuisance.py
```

For the vendor substitution and joined noise runs, add these inputs. The retrieved OPA365 model member SHA-256 was `cc95b072dc92d3730f2d8c292a6657273d5007ceaaa62f7f504d2256ac722fc8` (member header revision B). The OPAx320 TINA member SHA-256 was `a3ecb23eb81d73b9d03cc4d44ef0e06ffdaadc995301bad1cb4882ba8a0f3b8c` (22 July 2021). [TI OPA365 model listing](https://www.ti.com/product/OPA365) · [TI OPA2320 model listing](https://www.ti.com/product/OPA2320)

```sh
mkdir -p models
curl -fsSL --connect-timeout 6 --max-time 15 https://www.ti.com/lit/zip/sboc133a -o models/sboc133a.zip
curl -fsSL --connect-timeout 6 --max-time 15 https://www.ti.com/lit/zip/sbom438f -o models/sbom438f.zip
unzip -p models/sboc133a.zip 'OPA365-PSpiceFiles/SCHEMATIC1/TransientAnalysis/OPA365.lib' > models/opa365_pspice.lib
unzip -p models/sbom438f.zip 'OPAx320.LIB' > models/opa320_tina.lib
shasum -a 256 models/*.lib
timeout 180 "$py" -B -u vendor_corners.py first
timeout 180 "$py" -B -u spice_noise.py
timeout 180 "$py" -B -u noise_paths.py
# Compatibility controls. The unmodified shaper failed parsing.
timeout 180 "$py" -B -u vendor_corners.py one
"$py" -B substitute_switches.py
"$py" -B - <<'PY'
from pathlib import Path
driver = Path("vendor_corners.py").read_text()
Path("vendor_adapted.py").write_text(driver.replace("opa320_tina.lib", "opa320_adapted.lib"))
PY
# The adapted run produced the cases through 225 fC before its 180 s limit.
timeout 180 "$py" -B -u vendor_adapted.py one
```

<details>
<summary><code>spice_corners.py</code></summary>

```python
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import numpy as np
from check_receiver_spice import Spice, receiver, simulate

engine = Spice()
network = receiver(Path('mother.xml'), Path('daughter.xml'))
base, adc, diodes, drives, cal = network
out_shaper = []
for p, _ in adc:
    for line in base:
        fields = line.split()
        if fields[0].startswith('R0_') and fields[-1]=='1000' and p in fields[1:3]:
            out_shaper.append(next(n for n in fields[1:3] if n != p))
            break
assert len(out_shaper) == 8
osr = 128
dt = 1/(32e3*osr)
box = np.ones(osr)/osr
sinc = np.convolve(np.convolve(box, box), box)

def edit(parts, replacements):
    replaced = set()
    result = []
    for line in parts:
        name, *words = line.split()
        if name in replacements:
            val = replacements[name]
            replaced.add(name)
            if val is not None:
                result.append(' '.join((name, *words[:-1], str(val))))
        else:
            result.append(line)
    assert replaced == set(replacements), set(replacements)-replaced
    return result

def transient(hits=(), leak=None, cap=None, extra=(), changes=None, stop=400, step=.12, duration=.1):
    leak = [1,10]*4 if leak is None else leak
    cap = [24,375]*4 if cap is None else cap
    lines = ["V6 new corner on freshly exported receiver",
             ".options reltol=1e-5 abstol=1e-13 vntol=1e-9 chgtol=1e-16"]
    lines += edit(base, changes or {})
    for i, (a,k) in enumerate(diodes):
        lines.extend([f"Cd{i} {k} {a} {cap[i]}p", f"Id{i} {k} {a} {leak[i]}n"])
    for j, (i,q,t) in enumerate(hits):
        a,k = diodes[i]
        rise = min(.01, duration/10)
        plateau = duration-rise
        lines.append(f"Ihit{j} {k} {a} PULSE(0 {q/duration}n {t}u {rise}u {rise}u {plateau}u 50m)")
    lines += [f"Vcommand {cal} 0 0", *extra, f".tran {step}u {stop}u 0 {step}u", ".end"]
    engine.run(lines)
    time = engine.vector("time")
    assert time[-1] >= stop*1e-6-1e-10
    grid = np.arange(0, time[-1], dt)
    d = np.array([engine.vector(p)-engine.vector(n) for p,n in adc])
    y = np.array([np.convolve(np.interp(grid,time,z-z[0]),sinc)[:len(grid)]*1000 for z in d])
    frame_count = len(grid)//osr
    pc = abs(y[:,:frame_count*osr].reshape(8,frame_count,osr)).max(axis=1)
    first = np.array([engine.vector(drive) for drive in drives])
    shape = np.array([engine.vector(node) for node in out_shaper])
    pairs = np.array([[engine.vector(k)[0],engine.vector(a)[0]] for a,k in diodes])
    return pc, d[:,0], first, shape, pairs, grid, y

def lim(x,i):
    return '/'.join(f'{v:.5g}' for v in (x[i].min(),x[i].max()))

def show(result,i,label=''):
    pc, baseline, first, shape, pairs, _, _ = result
    print(label, "sample(mV)", lim(pc,i), "first(DC/min V)", f"{first[i,0]:.6f}/{first[i].min():.6f}",
          "shaper(lo/hi V)", f"{shape[i].min():.6f}/{shape[i].max():.6f}",
          "diff base(mV)", f"{baseline[i]*1000:.5f}", "bias(V)", f"{pairs[i,0]-pairs[i,1]:.6f}", flush=True)

if __name__ == "__main__":
    for upper_current, lower_current in ((0,0),(20,10),(40,100),(60,600),(75,600),(77.5,600),(80,900),(100,1200)):
        leak = [upper_current,lower_current,1,10,1,10,1,10]
        result=transient([(0,5,30),(1,5,30)], leak=leak)
        show(result,0,f'upper {upper_current:g} nA')
        show(result,1,f'lower {lower_current:g} nA')
    show(transient([(1,.5,30)],leak=[1,600,1,10,1,10,1,10],
                   changes={'Vbias':4.84,'R0_R602':3030000,'R0_R601':10100}),1,'lower bias low, high resistances')
    for i,name,taus,cvalues in ((0,'C0_C1',(4.7,9.4,10,10.6,22),(24,48,96)),
                                (1,'C0_C6',(10,20.7,22,23.3,47),(375,750,1000))):
        for t,c in ((taus[1],cvalues[1]),(taus[2],cvalues[0]),(taus[3],cvalues[1]),
                    (taus[0],cvalues[2]),(taus[4],cvalues[2])):
            cap=[24,375]*4
            cap[i]=c
            show(transient([(i,.5,30)],cap=cap,changes={name:t*1e-11}),i,f'CH{i} tau={t} us Cj={c} pF')
        for dur in (.1,1,10,25,50):
            show(transient([(i,.5,30)],duration=dur),i,f'CH{i} charge collection {dur} us')
        for lag in (31.25,62.5,125,250,1000):
            _,_,_,_,_,g,y=transient([(i,.5,30)],stop=max(400,lag+200))
            pg=abs(y[i]).max()
            # Compare the residue at the same time as the following arrival, shifted for filter latency.
            first_peak_time=g[np.argmax(y[i])]
            residual=np.interp(first_peak_time+lag*1e-6,g,y[i])
            print(f'CH{i} prior pulse residual at next peak for {lag:g} us separation: {residual/pg:.5g}')
        _,_,_,_,_,g,y=transient([(i,.5,30)],stop=2200,step=.24)
        pg=abs(y[i]).max(); peak=np.argmax(y[i])
        last=np.flatnonzero(abs(y[i])>.01*pg)[-1]
        print(f'CH{i} isolated pulse last >1% of absolute peak: {(g[last]-30e-6)*1e6:.2f} us after hit; min {np.min(y[i,peak:])/pg:.5g}; at 1ms {np.interp(.00103,g,y[i])/pg:.5g}')
        for q in (0.5,5,100,150,250):
            show(transient([(i,q,30)]),i,f'CH{i} large charge {q:g} fC')
        for c in (.015,.03,.15,.3,1):
            a,_=diodes[i]
            for edge in ('up','down'):
                step_value='0 3.3' if edge=='up' else '3.3 0'
                p,*_=transient(extra=[f"Vedge edge 0 PULSE({step_value} 30u 4n 4n 2m 5m)",
                                      f"Cedge edge {a} {c}f"])
                print(f'CH{i} {c:g} fF {edge} edge {lim(p,i)} mV peak')
        a,_=diodes[i]
        for count,width,per in ((1,56,120),(4,56,120),(16,56,120),(64,56,120),(240,56,120),(240,19,80),(240,59,80),(240,56,120.05)):
            p,*_=transient(extra=[f"Vedge edge 0 PULSE(0 3.3 30u 4n 4n {width}n {per}n {count})",
                                  f"Cedge edge {a} .15f"],step=.06)
            print(f'CH{i} .15 fF {count} cycles width {width}ns period {per:g}ns {lim(p,i)} mV peak')

    for c in (1,10,100,1000):
        for source,victim in ((0,2),(0,1),(1,3)):
            a,_=diodes[source]
            b,_=diodes[victim]
            p,*_=transient([(source,5,30)],extra=[f'Ccross {a} {b} {c}f'])
            print(f'{c:g} fF input cross CH{source}->CH{victim} ratio {p[victim].max()/p[source].max():.8g}, victim {p[victim].max():.8g} mV')
    for cv in (1,.3,.1,.01):
        for cdiode in (24,96):
            p,*_=transient([(0,5,30)],cap=[cdiode,375]*4,changes={'C1_C101':cv*1e-6})
            print(f'cathode C={cv:g} uF, diode C={cdiode:g} pF CH0->2 {p[2].max()/p[0].max():.8g}, CH0->4 {p[4].max()/p[0].max():.8g}')
    # Numeric detection floor and positive controls.
    p,*_=transient()
    print('zero charge and no aggressor max (mV)',p.max())
    p,*_=transient([(0,5,30)],changes={'C1_C101':1e-15})
    print('essentially disconnected shared cathode bypass ratio',p[2].max()/p[0].max())
    p,*_=transient([(0,5,30)],changes={'C0_C70':1e-18})
    print('essentially open CH0 coupling mV',p[0].max())
    for i in (0,1):
        a,k=diodes[i]
        for delta in (1,5,10):
            p,base2,first,shape,pairs,g,y=transient(extra=[f"Ileakstep {k} {a} PULSE(0 {delta}n 30u 1u 1u 25m 60m)"],stop=20000,step=2)
            peak=abs(y[i]).max()
            last=np.flatnonzero(abs(y[i])>.01*peak)[-1]
            shift=first[i,-1]-first[i,0]
            print(f'CH{i} {delta} nA leakage step: {peak:.6g} mV differential; first stage final shift {shift:.6g} V; last >1% {(g[last]-30e-6)*1e3:.5g} ms')
```

</details>

<details>
<summary><code>spice_followup.py</code></summary>

```python
import math
import numpy as np
from spice_corners import base,diodes,drives,cal,adc,transient,lim,engine,sinc,dt
from check_receiver_spice import simulate
from spice_corners import network

def print_delay(result,i,arrive,threshold):
    pc,b,first,shape,pairs,g,y=result
    last=np.flatnonzero(abs(y[i])>threshold*abs(y[i]).max())[-1]
    print(f'CH{i} response: {lim(pc,i)} mV min/max, last {threshold:g} at {(g[last]-arrive)*1e3:.5g} ms')
    
for i in (0,1):
    a,k=diodes[i]
    shot=transient([(i,.5,30)],stop=12000,step=.3)
    print_delay(shot,i,30e-6,.01)
    # Opposite polarity baseline settling after changing the bias current.
    for inc in (.05,1,5):
        res=transient(extra=[f"Ileakstep {k} {a} PULSE(0 {inc}n 30u 1u 1u 220m 400m)"],
                      stop=180000,step=5)
        pc,_,first,shape,pairs,g,y=res
        print_delay(res,i,30e-6,.01)
        print('DC shift',first[i,-1]-first[i,0],'linear shaper extremes',shape[i].min(),shape[i].max())
    target=transient([(i,.5,30)])
    actual=max(target[0][i])
    mid = next(line.split()[1] if line.split()[2]==a else line.split()[2]
               for line in base if line.startswith("C0_C602 ")) if i==1 else a
    for c_ff,step_uv,feedthrough in ((1000,500,0),(900,490,0),(1100,510,0),(1000,500,50),
                                     (1000,500,100),(2200,227.2727,0)):
        lines=[f"Vinject src 0 PULSE(0 {step_uv*1e-6} 30u 5n 5n 2m 5m)",
               f"Cfixture src {a} {c_ff}f"]
        if feedthrough:
            lines.append(f"Cfixture_other src {diodes[2+i][0]} {feedthrough}f")
        res=transient(extra=lines)
        other=res[0][2+i].max()
        before=engine.vector(a)[0]
        ix=np.argmin(abs(engine.vector('time')-30.01e-6))
        delta=engine.vector(a)[ix]-before
        print(f'CH{i} {c_ff}f {step_uv}uV {feedthrough}f to neighbor,'
              f' peak/direct={res[0][i].max()/actual:.7g}, quiet={other:.7g} mV,'
              f' detector dV at 10ns={delta*1e6:.6g}uV')
    if i:
        res=transient(extra=[f"Vinject src 0 PULSE(0 0.0005 30u 5n 5n 2m 5m)",
                             f"Cfixture src {mid} 1p"])
        print('CH1 direct summing injection / diode injection',res[0][i].max()/actual)
    for rise in (.005,1,10,50):
        res=transient(extra=[f"Vinject src 0 PULSE(0 .0005 30u {rise}u {rise}u 2m 5m)",
                             f"Cfixture src {a} 1p"])
        print(f'CH{i} injection rise {rise:g}us',lim(res[0],i),'relative',max(res[0][i])/actual)

nom = np.array([max(transient([(i,.5,30)])[0][i]) for i in range(2)])
cal_p=simulate(engine,network,"CAL")[0][:2,1]
qcal=2.2*3.16*100/(100e3+100)*1000
print('cal charge fC',qcal,'ratio normalized to detector injection',cal_p/(nom*(qcal/.5)))
for shift in (.001,.01,.1):
    for cv in (1,.3,.1):
        res=transient(extra=[],changes={'Vbias':f'PULSE(5 {5+shift:.12g} 30u 50n 50n 20m 40m)',
                                        'C1_C101':cv*1e-6,'C0_C601':cv*1e-6},
                      stop=16000,step=.75)
        print(f'BIAS upstream step {shift} V local {cv} uF peaks CH0/1',res[0][:2].max(axis=1))

# Hypothetical driven node coupling is much stronger than input-to-input coupling.
for cap in (1,10,100):
    for i,j in ((0,1),(1,0),(0,2),(1,3)):
        res=transient([(i,100,30)],extra=[f"Cxt_drive {drives[i]} {diodes[j][0]} {cap}f"])
        print(f'CH{i} first output to CH{j} detector, {cap} fF, 100 fC source: {max(res[0][j]):.7g} mV')

# Submodulator sampling phase is independent from the 128 decimation offsets.
for i in (0,1):
    a,_=diodes[i]
    for f,width,periods in ((8.192,50,240),(4.096,110,240),(8.333333,56,240),(8.0,58.5,240),(12.5,36,240),(25,16,240)):
        per=1000/f
        transient(extra=[f"Vedge edge 0 PULSE(0 3.3 30u 4n 4n {width}n {per:.10f}n {periods})",
                         f"Cedge edge {a} .15f"],stop=400,step=.02)
        time=engine.vector("time")
        a_adc,b_adc=adc[i]
        analog=engine.vector(a_adc)-engine.vector(b_adc)
        peaks=[]
        for offset in np.arange(16)*dt/16:
            t=np.arange(offset,time[-1],dt)
            y=np.convolve(np.interp(t,time,analog-analog[0]),sinc)[:len(t)]*1000
            peak=abs(y[:len(y)//128*128].reshape(-1,128)).max(axis=0)
            peaks.extend(peak)
        print(f'CH{i} f={f}MHz at {periods} cycles across 2048 phases {min(peaks):.7g} to {max(peaks):.7g} mV')
```

</details>

<details>
<summary><code>independent.py</code></summary>

```python
"""Receiver cross-check using complex nodal equations and finite-window covariance."""
from collections import namedtuple
import math
import numpy as np

Q=0.5e-15
RATE=32_000
OSR=128
FM=RATE*OSR
K=1.380649e-23
E=1.602176634e-19
RUN=namedtuple('RUN','name upper cj tau leak temperature rr cf cc')
def config(name,upper,cj,tau,leak,temperature=25,rr=3,cf=2.2,cc=None):
    return RUN(name,upper,cj*1e-12,tau*1e-6,leak*1e-9,temperature+273.15,rr*1e6,cf*1e-12,
               (1e-6 if upper else 10e-9) if cc is None else cc)

def network(freq,c,midpoint=False,follow_diff_input=False):
    # Nodes: detector, summing, first output, after the upper block,
    # shaper summing, shaper output, ADC positive, ADC negative.
    D,S,A,B,M,H,P,N=range(8)
    n=len(freq)
    ground=-1
    j=2j*np.pi*freq
    mat=np.zeros((n,8,8),complex)
    rhs=np.zeros((n,8,13 if midpoint else 12),complex)
    thermal=4*K*c.temperature

    def branch(a,b,y):
        mat[:,a,a]+=y
        if b!=ground:
            mat[:,b,b]+=y
            mat[:,a,b]-=y
            mat[:,b,a]-=y

    def inject(col,a,b,level):
        rhs[:,a,col]+=level
        if b!=ground:
            rhs[:,b,col]-=level

    def resistor(a,b,r,col=None):
        branch(a,b,1/r)
        if col is not None:
            inject(col,a,b,math.sqrt(thermal/r))

    def amp(summing,output,gbw,col,en):
        # Finite 100 dB DC gain and 5 ohm modeled output resistance.
        g=1e5/(1+1j*freq/(gbw/1e5))
        branch(output,ground,1/5)
        mat[:,output,summing]+=g/5
        inject(col,output,ground,en*g/5)
        return g

    if c.upper:
        branch(D,ground,1)
        branch(S,ground,j*c.cj)
        branch(A,B,j*c.cc)
        resistor(B,M,3193,6)
        signal=S
    else:
        branch(B,ground,1)
        resistor(D,ground,c.rr,2)
        branch(D,ground,j*c.cj)
        branch(D,S,j*c.cc)
        resistor(A,M,3193,6)
        signal=D
    branch(S,ground,j*10.2e-12)
    resistor(S,A,20e6,1)
    branch(S,A,j*c.cf)
    ga=amp(S,A,50e6,4,4.5e-9)
    inject(0,signal,ground,1)
    inject(3,S,ground,4e-15)
    inject(5,signal,ground,math.sqrt(2*E*c.leak))
    resistor(M,H,100e3,7)
    branch(M,H,j*c.tau/100e3)
    gh=amp(M,H,20e6,8,7e-9)
    inject(9,M,ground,.6e-15)
    resistor(H,P,1e3,10)
    resistor(P,ground,2e3,11)
    resistor(N,ground,1e3)
    resistor(N,ground,2e3)
    branch(P,N,1/330e3+j*1e-9)
    if midpoint:
        unity=gh/(1+gh)
        mid_filter=unity/(1+j*1e-6*(33+5/(1+gh)))
        rhs[:,A,12]=ga/5
        rhs[:,H,12]=gh/5
        rhs[:,N,12]=unity/1000
        if follow_diff_input:
            rhs[:,S,12]=j*6e-12
    z=np.linalg.solve(mat,rhs)
    v=z[:,P,:]-z[:,N,:]
    # Reuse the same matrix for the equivalent independent 667 ohm negative divider.
    rn=np.zeros((n,8,1),complex)
    rn[:,N,0]=math.sqrt(thermal/(2000/3))
    zn=np.linalg.solve(mat,rn)
    psd=abs(v[:,1:12])**2
    extra=psd[:,5:].sum(axis=1)+abs(zn[:,P,0]-zn[:,N,0])**2
    result=(v[:,0],psd[:,:5],extra)
    if midpoint:
        return (*result, v[:,12]*mid_filter)
    return result

def response(f,c,phase=False):
    transfer,base,extra=network(f,c)
    # Stated sinc3 magnitude comes from a finite geometric sum at the modulator clock.
    fr=(f+FM/2)%FM-FM/2
    ds=(np.sinc(fr/RATE)/np.sinc(fr/FM))**3
    if phase:
        d=3*(OSR-1)/(2*FM)
        ds=ds*np.exp(-2j*np.pi*fr*d)
    return transfer*ds,base*abs(ds[:,None])**2,extra*abs(ds)**2

def waveform(c,n=262144):
    f=np.fft.rfftfreq(n,1/FM)
    result=[]
    for ix in range(0,len(f),8192):
        h,_,_=response(f[ix:ix+8192],c,True)
        result.append(h)
    t=np.fft.irfft(np.concatenate(result))*FM*Q
    assert np.max(abs(t[-64:]))<.015*np.max(t),c
    return t

def analytic_peak(c):
    # Infinite amplifier gain. Two exponential impulse response, then exact
    # integration of first-order ADC and blocking poles under ZOH.
    dt=1/FM
    t=np.arange(16384)*dt
    decay=20e6*c.cf
    x=(Q/c.cf)*(100e3/3193)*decay/(decay-c.tau)*(np.exp(-t/decay)-np.exp(-t/c.tau))
    d=(1/(2*(2000/3))+1/330e3)**-1
    acc=0
    low=0
    alpha=-math.expm1(-dt/(d*1e-9))
    tau_block=3193*c.cc if c.upper else c.rr*(c.cc+c.cj)
    beta=-math.expm1(-dt/tau_block)
    z=np.empty(len(t))
    for i,v in enumerate(x):
        low+=beta*(v-low)
        acc+=alpha*(v-low-acc)
        z[i]=acc
    z*= (2/3)*d/(2*(2000/3))
    if not c.upper:
        z*=c.cc/(c.cc+c.cj)
    for _ in range(3):
        cs=np.cumsum(np.r_[np.zeros(OSR),z])
        z=(cs[OSR:len(z)+OSR]-cs[:len(z)])/OSR
    peaks=z.reshape(-1,OSR).max(axis=0)
    return peaks.min(),peaks.max()

def fold(c, grids=2049, limit=64, mod_aliases=0):
    f=np.linspace(0,RATE/2,grids)
    total=np.zeros((grids,5))
    expanded=np.zeros(grids)
    for k in range(-limit,limit+1):
        rf=f+k*RATE
        valid=abs(rf)<=FM/2
        if not valid.any():
            continue
        for m in range(-mod_aliases,mod_aliases+1):
            _,p,extra=response(rf[valid]+m*FM,c)
            total[valid]+=p
            expanded[valid]+=extra
    return f,total,expanded

def known_snr(f,psd,trace,frames=64):
    lag=np.arange(frames)
    cov_lag=np.trapezoid(psd*np.cos(2*np.pi*f*lag[:,None]/RATE),f,axis=1)
    cov=cov_lag[abs(lag[:,None]-lag[None,:])]
    # Triggered window has 32 frames on either side and a fitted DC nuisance.
    pre=frames//2
    H=np.concatenate([np.zeros((pre,OSR)),trace.reshape(-1,OSR)[:frames-pre]])
    W=np.linalg.cholesky(cov)
    B=np.linalg.solve(W,np.ones(frames))
    a=np.linalg.solve(W,H)
    a-=np.outer(B,B@a)/(B@B)
    return np.sqrt((a*a).sum(axis=0)),cov_lag

def show(c,quick=False):
    trace=waveform(c)
    f,psd,extra=fold(c,2049,16 if quick else 64)
    sig=trace.reshape(-1,OSR).max(axis=0)
    base_psd=psd.sum(axis=1)
    extended=base_psd+extra+(21.31e-6)**2/(RATE/2)
    snr,_=known_snr(f,base_psd,trace)
    snr_x,_=known_snr(f,extended,trace)
    noise=np.sqrt(np.trapezoid(psd,f,axis=0))*1e3
    sigma=np.linalg.norm(noise)
    sigma_x=np.sqrt(np.trapezoid(extended,f))*1e3
    print(c.name,
          'analytical',*(f'{p*1e3:.4f}' for p in analytic_peak(c)),
          'nodal peaks',*(f'{p*1e3:.4f}' for p in (sig.min(),sig.max())),
          'rms',f'{sigma:.4f}/{sigma_x:.4f}',
          'terms',*(f'{x:.4f}' for x in noise),
          'snr',*(f'{x:.4f}' for x in (snr.min(),snr.max(),snr_x.min(),snr_x.max())),
          flush=True)
    return trace,f,base_psd,extended

if __name__=='__main__':
    cases=[
        config('upper cool Z',True,24,10,0),
        config('upper cool nominal',True,24,10,1),
        config('upper 3.42V cap screen',True,48,10,1),
        config('upper doubled C warm',True,48,10,20,45),
        config('upper warm low shape',True,96,9.4,60,55),
        config('upper warm high shape',True,96,10.6,60,55),
        config('upper X7R 30%',True,24,10,1,cc=.3e-6),
        config('upper fast A/B',True,48,4.7,10),
        config('upper slow A/B',True,48,22,10),
        config('lower cool Z',False,375,22,0),
        config('lower cool nominal',False,375,22,10),
        config('lower low cap',False,250,22,10),
        config('lower high cap',False,750,22,10),
        config('lower hot bias cap',False,750,22,600,55),
        config('lower cap current stress',False,1000,22,900,60),
        config('lower low shape and cap',False,375,20.7,10),
        config('lower high shape and cap',False,750,23.3,10),
        config('lower fast A/B',False,375,10,10),
        config('lower slow A/B',False,375,47,10),
        config('lower 1M A/B',False,375,22,10,rr=1),
        config('lower 10M A/B',False,375,22,10,rr=10),
        config('upper low feedback C',True,48,10,1,cf=1.95),
        config('upper high feedback C',True,48,10,1,cf=2.45),
        config('lower low feedback C',False,375,22,10,cf=1.95),
        config('lower high feedback C',False,375,22,10,cf=2.45),
    ]
    for c in cases:
        tr,f,p,px=show(c,quick=True)
        if c.name.endswith('cool nominal'):
            for bins,aliases,mod in ((1025,8,0),(2049,64,0),(4097,64,1)):
                b,a,x=fold(c,bins,aliases,mod)
                series=a.sum(axis=1)
                sr,_=known_snr(b,series,tr)
                rms=np.sqrt(np.trapezoid(series,b))*1e3
                print('convergence',c.name,bins,aliases,mod,rms,sr.min(),sr.max(),flush=True)
            for count in (16,32,64,128):
                sr,_=known_snr(f,p,tr,count)
                print('window',c.name,count,sr.min(),sr.max(),flush=True)
```

</details>

<details>
<summary><code>trigger_mc.py</code></summary>

```python
import math
from statistics import NormalDist
import numpy as np
from independent import config,waveform,fold,known_snr,RATE,OSR

RNG=np.random.default_rng(6031126)
W=64
SIGMAS=np.array([3,4,5,5.5,6])
STATES=(config('FDS100',True,24,10,1),config('FDS1010',False,375,22,10))

def tail(z):
    return .5*math.erfc(z/math.sqrt(2))

print('threshold, Gaussian survival, one per frame expected per hour, eight templates union bound')
for z in (3,4,5,5.5,6,6.5,7):
    p=tail(z)
    print(z,p,3600*RATE*p,3600*RATE*p*8)
print('0.5 fC equivalent electrons',.5e-15/1.602176634e-19)
print('CAL divider nominal mV',3.16*100/(100000+100)*1000)
print('CAL extreme charge fC, assuming 3.16 nominal source and 1% resistors:',
      1.95*3.16*99/(101000+99)*1000,2.45*3.16*101/(99000+101)*1000)
print('external 1 pF/0.5 mV corners:',.90*.490,1.10*.510,
      'standard uncertainty example if tolerance rectangular:',.5*math.hypot(.10,.02)/math.sqrt(3))
print('upper/lower examples no-hit trials 95% 1/hour and 0.1/hour:',-math.log(.05),-math.log(.05)*10)
print('eight simultaneous 95% Bonferroni live hours at 1/hour:',-math.log(.05/8))
print('6 sigma worst-phase illustrative 95%-charge values:',
      {k: .5*(6+NormalDist().inv_cdf(.95))/v for k,v in
       {'upper nominal':3.259,'upper warm':1.318,'lower nominal':.9401,'lower warm':.2415}.items()})

for c in STATES:
    tr=waveform(c)
    f,p,extra=fold(c,2049,16)
    p=p.sum(axis=1)
    snr,lags=known_snr(f,p,tr,W)
    ix=abs(np.arange(W)[:,None]-np.arange(W)[None,:])
    cov=lags[ix]
    L=np.linalg.cholesky(cov)
    pulse=np.vstack([np.zeros((W//2,OSR)),tr.reshape(-1,OSR)[:W//2]])
    flat=np.ones(W)
    wdc=np.linalg.solve(L,flat)
    X=np.linalg.solve(L,pulse)
    X-=np.outer(wdc,wdc@X)/(wdc@wdc)
    unit=X/np.sqrt((X*X).sum(axis=0))
    assert np.max(abs(np.linalg.norm(X,axis=0)-snr))<1e-11
    # Fixed bank offset 8, then every 16 out of 128 subphases.
    ids=np.arange(8,OSR,16)
    bank=unit[:,ids]
    coeff=np.linalg.solve(L.T,bank)
    observed_var=np.diag(coeff.T@cov@coeff)
    meanloss=np.max((unit.T@bank),axis=1)
    print(c.name,'bank var',observed_var,'min phase match',meanloss.min())
    fake_dc=13e-3
    print('fitted constant 13mV score residual',max(abs(fake_dc*flat@coeff)))
    N=2**20
    F=np.fft.rfftfreq(N,1/RATE)
    factor=np.sqrt(np.interp(F,f,p)*RATE/2)
    weights=np.fft.rfft(np.pad(coeff[::-1],((0,N-W),(0,0))),axis=0)
    n=32
    fixed=np.zeros(len(SIGMAS),dtype=int)
    multi=fixed.copy()
    clusters=fixed.copy()
    count=0
    var=0
    for _ in range(n):
        output=np.fft.irfft(np.fft.rfft(RNG.normal(size=N))*factor)
        bank_output=np.fft.irfft(np.fft.rfft(output)[:,None]*weights,axis=0)[W-1:]
        fixed += (bank_output[:,3,None]>SIGMAS).sum(axis=0)
        var+=np.sum(bank_output[:,3]**2)
        best=bank_output.max(axis=1)
        count+=len(best)
        for i,z in enumerate(SIGMAS):
            hit=np.flatnonzero(best>z)
            multi[i]+=len(hit)
            if len(hit):
                clusters[i]+=1+(np.diff(hit)>8).sum()
    print(c.name,'synthetic duration seconds',count/RATE,'fixed score RMS',math.sqrt(var/count),
          'fixed samples',fixed,'phase bank samples',multi,'bank 8-frame clusters',clusters,
          'per threshold',SIGMAS,flush=True)

    nsim=50_000
    phase=RNG.integers(0,OSR,size=nsim)
    whitened=RNG.normal(size=(nsim,W))
    # Known timing Gaussian check, using an independent draw of signed noise.
    known_noise=(whitened*unit[:,phase].T).sum(axis=1)
    bank_noise=whitened@bank
    bank_signal=X[:,phase].T@bank
    for q in (0,.5,1,2.5,4):
        qscale=q/.5
        pred=np.mean([tail(5-qscale*v) for v in snr])
        obs=np.mean(known_noise+qscale*snr[phase]>5)
        bank_obs=np.mean(np.max(bank_noise+qscale*bank_signal,axis=1)>5)
        print(c.name,'charge',q,'known phase normal exact / seeded',pred,obs,
              'bank at known frame seeded',bank_obs,flush=True)
```

</details>

<details>
<summary><code>bias_pickup.py</code></summary>

```python
"""Ideal supply injection at BIAS versus through the fitted 100 ohm/10 uF."""
from xml.etree import ElementTree as ET
import numpy as np
import spice_corners as s
from independent import config,waveform,fold,known_snr,OSR

tree=ET.parse('mother.xml')
values={c.get('ref'):c.findtext('value').split()[0] for c in tree.findall('./components/comp')}
assert values['R409']=='100R' and values['C407']=='10u', values
bias=next(x.split()[1] for x in s.base if x.startswith('Vbias '))
rate=32_000
length=64
phases=np.arange(8,128,16)
end=28000
coeff=[]
for c in (config('upper',True,24,10,1),config('lower',False,375,22,10),config('lower doub C',False,750,22,10)):
    w=waveform(c)
    f,p,x=fold(c,2049,16)
    _,lag=known_snr(f,p.sum(axis=1),w,length)
    ix=abs(np.arange(length)[:,None]-np.arange(length)[None,:])
    inv=np.linalg.inv(lag[ix])
    v=np.r_[np.zeros((length//2,OSR)),w.reshape(-1,OSR)[:length//2]][:,phases]
    const=inv.sum(axis=1)
    h=inv@v-np.outer(const,const@v)/const.sum()
    coeff.append(.5*h/np.sum(h*v,axis=0))

def strength(series,weights):
    results=[]
    for phase in (0,32,64,96):
        sampled=series[phase::128]*1e-3
        scores=np.lib.stride_tricks.sliding_window_view(sampled,length)@weights
        results.extend((scores.min(),scores.max()))
    return min(results),max(results)

def show(label,r,lower_weights=1):
    p,_,_,_,_,_,wave=r
    print(label,"output peak mV",*(f'{v:.6g}' for v in p[:2].max(axis=1)),
          "upper fit extents fC",*(f'{v:.6g}' for v in strength(wave[0],coeff[0])),
          "lower fit extents fC",*(f'{v:.6g}' for v in strength(wave[1],coeff[lower_weights])),flush=True)

def sampled_response(kind,width,local=1,bulk=10,cj=375,amplitude=.001):
    cap=[24,cj]*4
    settle='.2u'
    step=f'PULSE(5 {5+amplitude} 1500u {settle} {settle} {width}u 80m)'
    common={'C1_C101':local*1e-6,'C0_C601':local*1e-6}
    if kind=='BIAS direct':
        return s.transient(cap=cap,changes=dict(common,Vbias=step),stop=end,step=.75)
    extras=[f'Vs5 upstream 0 {step}',f'R409copy upstream {bias} {values["R409"].rstrip("R")}',
            f'C407copy {bias} 0 {bulk}u']
    return s.transient(cap=cap,extra=extras,changes=dict(common,Vbias=None),stop=end,step=.75)

for kind in ('BIAS direct','upstream V5'):
    for width in (1,30,300,3000,15000):
        show(f'{kind} 1 mV width {width} us',sampled_response(kind,width))
    for local,bulk,cj in ((1,10,750),(.3,10,375),(1,3,375),(.3,3,750)):
        show(f'{kind} 1 mV 15ms Cj={cj}p local={local}u bulk={bulk}u',
             sampled_response(kind,15000,local,bulk,cj),1+(cj==750))
for settings,label in (({},'nominal divider'),
                       ({'R0_R3':990,'R0_R4':1010,'R0_R5':2020,'R0_R6':1980,
                         'R0_R13':990,'R0_R14':1010,'R0_R15':2020,'R0_R16':1980},'opposed 1% divider corners')):
    m=dict(settings,Vrail='PULSE(3.16 3.161 1500u .2u .2u 15000u 80m)')
    show(f'AVDD 1mV step {label}',s.transient(changes=m,stop=end,step=.75))
```

</details>

<details>
<summary><code>midpoint.py</code></summary>

```python
import numpy as np
from independent import config,waveform,known_snr,network,RATE,FM,K

def shared_noise(cu,cl,follow=False):
    f=np.linspace(0,RATE/2,2049)
    p=np.zeros((len(f),2))
    extra=np.zeros_like(p)
    share=np.zeros_like(p)
    cross=np.zeros(len(f),complex)
    en=7e-9
    for k in range(-16,17):
        fs=f+k*RATE
        digit=(np.sinc(fs/RATE)/np.sinc(fs/FM))**6
        c_source=[]
        for i,c in enumerate((cu,cl)):
            h,v,e,z=network(fs,c,True,follow)
            p[:,i]+=v.sum(axis=1)*digit
            extra[:,i]+=e*digit
            # U5A voltage noise follows the 33 ohm/1 uF output isolation pole.
            q=en*z
            share[:,i]+=abs(q)**2*digit
            c_source.append(q)
        cross+=c_source[0]*c_source[1].conj()*digit
    full=p+extra+share+(21.31e-6)**2/(RATE/2)
    rms=np.sqrt(np.trapezoid(full,f,axis=0))
    srms=np.sqrt(np.trapezoid(share,f,axis=0))
    same=(srms/rms)**2
    across=np.trapezoid(cross.real,f)/(rms[0]*rms[1])
    filters=[known_snr(f,full[:,i],waveform(c))[0] for i,c in enumerate((cu,cl))]
    print(cu.name,cl.name,'differential input follows VMID',follow,
          'shared mV',srms*1000,'full mV',rms*1000,
          'modeled same-family rho',same,'upper-to-lower rho',across,
          'known arrival SNR',[(f.min(),f.max()) for f in filters],flush=True)
    return f,full,cross,filters

if __name__=="__main__":
    upper=config('upper nominal',True,24,10,1)
    lower=config('lower nominal',False,375,22,10)
    shared_noise(upper,lower)
    shared_noise(upper,lower,True)
    shared_noise(config('upper warm',True,48,10,20,55),config('lower warm',False,750,22,600,55),True)
    shared_noise(upper,config('lower 10 us',False,375,10,10))
    shared_noise(upper,config('lower 47 us',False,375,47,10))
```

</details>

<details>
<summary><code>coincidence_covariance.py</code></summary>

```python
from math import erfc,exp,pi,sqrt
from statistics import NormalDist
import numpy as np
from independent import config,waveform,known_snr,RATE,OSR
from midpoint import shared_noise

W=64
frames=np.arange(W)
lags=np.abs(frames[:,None]-frames[None,:])

def run(cu,cl):
    f,psd,cross,snrs=shared_noise(cu,cl,True)
    left=[]
    for i,c in enumerate((cu,cl)):
        t=waveform(c)
        _,covlag=known_snr(f,psd[:,i],t)
        cov=covlag[lags]
        inverse=np.linalg.inv(cov)
        impulse=np.vstack((np.zeros((W//2,OSR)),t.reshape(-1,OSR)[:W//2]))
        yd=inverse@np.ones(W)
        y=inverse@impulse-np.outer(yd,yd@impulse)/yd.sum()
        normalized=y/np.sqrt(np.sum(y*impulse,axis=0))
        assert np.max(abs(np.diag(normalized.T@cov@normalized)-1))<1e-10
        left.append(normalized)
        snr=snrs[i]
        for q in (.5,2.5):
            pred=np.mean([.5*erfc((5-x*q/.5)/sqrt(2)) for x in snr])
            print(c.name,'known phase 5 sigma efficiency',q,pred)
        threshold=.5*(6+NormalDist().inv_cdf(.95))/min(snr)
        print(c.name,'worst 95% charge at 6 sigma',threshold)
    nominal_5_sigma_mean=exp(-.5*5**2)/sqrt(2*pi)/(.5*erfc(5/sqrt(2)))
    for delay in (0,1,2,4,8,16,32):
        offset=np.arange(-W+1,W)+delay
        covariance_lag=np.trapezoid((cross*np.exp(2j*pi*offset[:,None]*f/RATE)).real,f,axis=1)
        crosscov=covariance_lag[frames[:,None]-frames[None,:]+W-1]
        normalized=left[0].T@crosscov@left[1]
        same_phase=np.diag(normalized)
        lower_charge=.5/snrs[1]
        conditional=same_phase*lower_charge*nominal_5_sigma_mean
        print(cu.name,cl.name,'lower shift frames',delay,'score rho paired phases',same_phase.min(),same_phase.max(),
              'conditional lower fC under 5sigma noise only upper selection',conditional.min(),conditional.max())

run(config('upper nominal',True,24,10,1),config('lower nominal',False,375,22,10))
run(config('upper warm',True,48,10,20,55),config('lower warm',False,750,22,600,55))
```

</details>

<details>
<summary><code>baseline_nuisance.py</code></summary>

```python
import numpy as np
import spice_corners as s
from independent import config,waveform,known_snr,OSR
from midpoint import shared_noise

cu=config('upper',True,24,10,1)
cl=config('lower',False,375,22,10)
f,psd,_,_=shared_noise(cu,cl,True)
bias=next(x.split()[1] for x in s.base if x.startswith('Vbias '))
cases=(
    ('BIAS 1mV 300us',s.transient(changes={'Vbias':'PULSE(5 5.001 1500u .2u .2u 300u 80m)'},stop=12000,step=.75)[-1]),
    ('V5 1mV 300us',s.transient(changes={'Vbias':None},
        extra=['V5 upstream 0 PULSE(5 5.001 1500u .2u .2u 300u 80m)',f'Rcopy upstream {bias} 100',f'Ccopy {bias} 0 10u'],
        stop=12000,step=.75)[-1]),
)

for ch,c in enumerate((cu,cl)):
    pulse=waveform(c).reshape(-1,OSR)
    for frames in (32,64,128):
        half=frames//2
        _,lag=known_snr(f,psd[:,ch],pulse.ravel(),frames)
        ix=abs(np.arange(frames)[:,None]-np.arange(frames)[None,:])
        W=np.linalg.cholesky(lag[ix])
        template=np.vstack((np.zeros((half,OSR)),pulse[:half]))
        t=np.linspace(-1,1,frames)
        X=np.linalg.solve(W,template)
        for deg in (0,1,2):
            terms=np.column_stack([t**i for i in range(deg+1)])
            basis=np.linalg.qr(np.linalg.solve(W,terms))[0]
            Xd=X-basis@(basis.T@X)
            norm=np.sum(Xd*Xd,axis=0)
            coeff=.5*np.linalg.solve(W.T,Xd)/norm
            assert np.max(abs(terms.T@coeff))<1e-8
            assert np.max(abs((coeff*template).sum(axis=0)-.5))<1e-12
            hits=[]
            for name,y in cases:
                window=np.lib.stride_tricks.sliding_window_view(y[ch,::OSR]*1e-3,frames)
                hits.append((name,max(abs((window@coeff[:,8::16]).ravel()))))
            print(c.name,frames,'baseline degree',deg,'SNR range',np.sqrt(norm.min()),np.sqrt(norm.max()),
                  'max fitted fC',hits,flush=True)
```

</details>

<details>
<summary><code>vendor_corners.py</code></summary>

```python
import re
import sys
from pathlib import Path
import numpy as np
import spice_corners as c

source=c.base[:]
rail=next(line.split()[1] for line in source if line.startswith("Vrail "))
includes=(
    '.include models/opa365_pspice.lib',
    '.include models/opa320_tina.lib',
)
mode=sys.argv[1] if len(sys.argv)>1 else 'all'
for cm in ('analog','table','spice2poly'):
    directory="/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/ngspice"
    result=c.engine.lib.ngSpice_Command(f"codemodel {directory}/{cm}.cm".encode())
    assert result==0,(cm,result)
c.engine.lib.ngSpice_Command(b'set ngbehavior=ps')
active=re.compile(r'G(a[01]U\d+|sU\d+[01]) 0 pole\S+ \S+ \S+ 1')
for line in source:
    m=active.fullmatch(line)
    if not m:
        continue
    tag=m[1]
    model="OPA365" if tag.startswith("a") else "OPAx320"
    if mode=='first' and tag not in ('a1U11','a0U11'):
        continue
    if mode=='one' and tag not in ('a1U11','a0U11','sU10','sU11'):
        continue
    g,_,__,vplus,vminus,___=line.split()
    out=next(r.split()[2] for r in source if r.startswith(f'R{tag}out '))
    removed={g,f'R{tag}pole',f'C{tag}pole',f'E{tag}',f'R{tag}out'}
    if tag.startswith('a'):
        removed.add('Cinput'+tag[1:])
    c.base=[r for r in c.base if r.split()[0] not in removed]
    c.base.append(f'X{tag} {vplus} {vminus} {rail} 0 {out} {model}')
c.base.extend(includes if mode!="first" else includes[:1])
print('Macro mode',mode,'instances',len([line for line in c.base if line.startswith('X')]),flush=True)
for temperature,i,j in ((25,1,10),(55,20,600),(55,60,600),(55,75,600),(55,77.5,600),(55,80,900),(55,100,1200)):
    leak=[i,j,1,10,1,10,1,10]
    r=c.transient([(0,.5,50),(1,.5,100)],leak=leak,extra=[f'.temp {temperature}'],stop=400)
    c.show(r,0,f'vendor {temperature:g} C upper {i:g} nA')
    c.show(r,1,f'vendor {temperature:g} C lower {j:g} nA')
for hit in (.5,5,50,100,150,185,225,250,400,1000):
    r=c.transient([(0,hit,30),(1,hit,40)],stop=400)
    c.show(r,0,f'vendor upper {hit:g} fC')
    c.show(r,1,f'vendor lower {hit:g} fC')
for i in (0,1):
    a,k=c.diodes[i]
    for d in (.05,1,5):
        r=c.transient(extra=[f'Ileakchange {k} {a} PULSE(0 {d}n 30u 1u 1u 200m 300m)'],stop=6000,step=2)
        c.show(r,i,f'vendor leak rising CH{i} {d:g} nA')
```

</details>

<details>
<summary><code>spice_noise.py</code></summary>

```python
"""Full joined network .noise integration with independent white noise ports."""
import math
import re
from pathlib import Path
import numpy as np
from check_receiver_spice import Spice,receiver

K=1.380649e-23
E=1.602176634e-19
OSR=128
RATE=32000
FM=RATE*OSR
source,adc,diodes,drives,cal=receiver(Path('mother.xml'),Path('daughter.xml'))
rail=next(v.split()[1] for v in source if v.startswith("Vrail "))
gains=re.compile(r'G(a[01]U\d+|sU\d+[01]) 0 pole\S+ \S+ \S+ 1')
spice=Spice()
whiteR=1000

def deck(temp,upper_c,lower_c,upper_n,lower_n,mode):
    lines=['independent .noise from current V6 XML','.options reltol=1e-5 abstol=1e-13 vntol=1e-9',f'.temp {temp}']
    passives=[]
    additions=[]
    removed=set()
    white=math.sqrt(4*K*(temp+273.15)*whiteR)
    if mode!='thermal':
        for line in source:
            match=gains.fullmatch(line)
            if not match:
                continue
            tag=match[1]
            g,zero,pole,vplus,vminus,gm=line.split()
            first=tag.startswith('a')
            if first and mode=='vendor':
                out=next(r.split()[2] for r in source if r.startswith(f'R{tag}out '))
                removed.update((g,f'R{tag}pole',f'C{tag}pole',f'E{tag}',f'R{tag}out','Cinput'+tag[1:]))
                additions.append(f'X{tag} {vplus} {vminus} {rail} 0 {out} OPA365')
                continue
            enc,inc=(4.5e-9,4e-15) if first else (7e-9,.6e-15)
            removed.add(g)
            additions.extend((f'Renv{tag} env{tag} 0 {whiteR}',f'Rini{tag} ini{tag} 0 {whiteR}',
                              f'Evol{tag} plu{tag} {vplus} env{tag} 0 {enc/white:.9g}',
                              f'Gcur{tag} 0 {vminus} ini{tag} 0 {inc/white:.9g}',
                              f'{g} {zero} {pole} plu{tag} {vminus} {gm}'))
    for line in source:
        if line.split()[0] not in removed:
            passives.append(line)
    if mode=='vendor':
        additions.append('.include models/opa365_pspice.lib')
    lines+=passives+additions
    lines.append(f'Vcommand {cal} 0 DC 0 AC 1')
    for i,(a,k) in enumerate(diodes):
        cj=lower_c if i%2 else upper_c
        dark=lower_n if i%2 else upper_n
        lines.extend((f'Cd{i} {k} {a} {cj}p',f'Id{i} {k} {a} {dark}n'))
        if mode!='thermal' and dark:
            shot=math.sqrt(2*E*dark*1e-9)
            lines.extend((f'Rshot{i} sh{i} 0 {whiteR}',f'Gshot{i} {k} {a} sh{i} 0 {shot/white:.9g}'))
    return lines

def one(prefix,i,points):
    p,n=adc[i]
    spice.run(prefix+[f'.noise V({p},{n}) Vcommand dec {points} 1 20meg','.end'])
    # A fresh run produces noise1 (spectral densities) and noise2 (totals).
    assert spice.lib.ngSpice_Command(b'setplot noise1')==0
    f=spice.vector('frequency')
    v=spice.vector('onoise_spectrum')
    d=(f+FM/2)%FM-FM/2
    sinc=(np.sinc(d/RATE)/np.sinc(d/FM))**3
    q=v*v*abs(sinc)**2
    rms=math.sqrt(np.trapezoid(q,f))
    low=math.sqrt(np.trapezoid(q[f<=100],f[f<=100]))
    return rms*1000,low*1000

if __name__=="__main__":
    for mode,T,cU,cL,IU,IL in (('thermal',25,24,375,1,10),('full',25,24,375,1,10),
                               ('full',25,24,375,0,0),('full',55,48,750,20,600),
                               ('vendor',25,24,375,1,10),('vendor',55,48,750,20,600)):
        lines=deck(T,cU,cL,IU,IL,mode)
        for pts in (180,360):
            result=[one(lines,i,pts) for i in (0,1)]
            print(mode,T,cU,cL,IU,IL,pts,'upper/lower (rms mV, <100Hz mV)',result,flush=True)
```

</details>

<details>
<summary><code>noise_paths.py</code></summary>

```python
import math
from spice_noise import deck,one

nominal=deck(25,24,375,1,10,'full')
nominal_total=[one(nominal,i,360)[0] for i in (0,1)]

def without(names):
    spare=set(names)
    modified=[]
    for line in nominal:
        ref,*values=line.split()
        if ref in names:
            # The same series source with unity path remaining and zero noise gain.
            spare.remove(ref)
            line=' '.join((ref,*values[:-1],'0'))
        modified.append(line)
    assert not spare,spare
    return modified

for tags in (('EvolsU50',),('EvolsU51',),('EvolsU50','EvolsU51'),
             ('Evola1U11',),('Evola0U11',),('EvolsU10',),('EvolsU11',)):
    results=[one(without(tags),i,360)[0] for i in (0,1)]
    rms=[math.sqrt(max(0,whole**2-value**2)) for whole,value in zip(nominal_total,results)]
    print(tags,'total without source',results,'quadrature attributable RMS mV',rms,flush=True)
```

</details>

<details>
<summary><code>substitute_switches.py</code></summary>

```python
import re
from pathlib import Path

original=Path("models/opa320_tina.lib").read_text()
text=[]
models={}
count=0
# PSpice control endpoints copied from the five model lines. Use a clamped
# smooth log-resistance interpolation. Keep this an explicitly adapted deck.
parts=original.splitlines(keepends=True)
for line in parts:
    if match:=re.match(r'\s*\.MODEL\s+(\S+)\s+VSWITCH\s*\(?([^)]*)',line,re.I):
        model=match[1].lower()
        values=dict(re.findall(r'(RON|ROFF|VON|VOFF)\s*=\s*(\S+)',match[2].strip(),re.I))
        assert len(values)==4, (model,values)
        if model in models:
            assert models[model]==values
        models[model]=values
assert len(models)==4,models
for line in parts:
    if re.match(r'\s*\.MODEL\s+\S+\s+VSWITCH',line,re.I):
        continue
    if match:=re.fullmatch(r'(S\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s*',line,re.I):
        tag, a, b, p, n, ref=match.groups()
        values=models[ref.lower()]
        ron,roff,von,voff=(values[k] for k in ('RON','ROFF','VON','VOFF'))
        von=von.lower().removesuffix('v')
        voff=voff.lower().removesuffix('v')
        # No code model is needed in this adapter.
        text.append(f'B{tag} {a} {b} I = {{V({a},{b})/VSWRES(V({p},{n}),{ron},{roff},{von},{voff})}}\n')
        count+=1
    else:
        text.append(line)
assert count==9,count
defs=['* Scratch vendor model compatibility adapter\n',
      '.func VSWUNIT(v, a, b) {min(1, max(0, (v-a)/(b-a)))}\n',
      '.func VSWEASE(t) {t*t*(3-2*t)}\n',
      '.func VSWRES(v, r, Roff, on, off) {Roff * exp(ln(r/Roff)*VSWEASE(VSWUNIT(v,off,on)))}\n']
Path('models/opa320_adapted.lib').write_text(''.join(defs+text))
```

</details>

