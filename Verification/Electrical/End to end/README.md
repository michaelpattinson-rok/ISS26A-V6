# V6 electrical verification, December 2, 2026

This report preserves the original trigger failure and its matched baseline. The [preorder closeout](Closeout.md) records the corrected capture, final replay and remaining hardware gates.

[Card write paths and component trials](Write%20interference.md) isolates the loaded bias network, AVDD, midpoint, return and input pickup at station 1.

**One acquisition gate failed.** A negative excursion can leave a channel continuously above its frozen trigger baseline. Valid conversions and complete waveforms can continue while later pulses on that channel produce no new crossing. A desktop test of the production capture code reproduces this independently of any circuit model. The board checks passed. Whether an actual detector or card write produces a sufficient excursion remains open. [Rearm result](Evidence/Blind%20capture/rearm.json) · [Both original fixture exports](Evidence/Blind%20capture/rearm-exports.zip)

## Trigger recovery and false counts

At 32 kS/s and the configured 18.75 mV threshold, the control counted all five isolated +45 mV pulses. In an otherwise identical run, CH1 spent 37.5 ms at −60 mV before returning to zero. The return generated a crossing. All four later pulses appeared in independently marked, signed card windows and none generated a CH1 crossing. Both exports reported 8,192 accepted frames with zero gaps. The running baseline ended at −59.45 mV. On a flat zero input the trigger stays asserted because the baseline updates only below threshold. Elapsed capture time can therefore overstate the time during which this channel could count another pulse. [Production trigger](../../../Firmware/Capture/acquisition.cpp) · [Recorder and independent input](challenges.py)

The following runs used the same 25 °C detector model, noise realization, physical injection times and phases. Only the specified waveform or threshold changed. Each dark interval lasted eight seconds. Each independent charge group contained 64 randomized trials. The program delivering conversions received no marker for these blind injections. The 10 mV setting applies only to CH1.

| CH1 condition at 32 kS/s, 16 bit | Dark crossings before / during stimulus | 0.5 fC counted | 4 fC counted | 8 fC counted |
|---|---:|---:|---:|---:|
| Quiet throughout, 18.75 mV | 0 / 0 | 0 | 9 | 64 |
| Quiet throughout, 10 mV | 8 / 9 | 0 | 64 | 64 |
| Repeated modeled write rails, 18.75 mV | 0 / 236 | 0 | 0 | 0 |
| Imposed edge and return pickup alone, 18.75 mV | 0 / 0 | 0 | 9 | 64 |
| Write rails and imposed pickup together, 18.75 mV | 0 / 236 | 0 | 0 | 0 |

The modeled write series generated 29.5 CH1 crossings/s during its eight seconds. CH1 then stayed asserted for the final 149,354 conversions, or 4.67 s. The coupled 24 bit run counted 239 dark crossings and also missed all subsequent 8 fC injections. The quiet 24 bit run counted 64/64 at 8 fC. A zero in 64 trials has a 95% Wilson upper bound of 5.66%. Zero counts in eight seconds give a one sided 95% Poisson upper bound of 1,348/h under a stationary counting assumption. The imposed writes are periodic. Their rate and the quiet bounds do not establish flight rates. [Quiet](Evidence/Blind%20capture/quiet-16.json) · [10 mV](Evidence/Blind%20capture/quiet-10mV.json) · [Rails only](Evidence/Blind%20capture/rails-only.json) · [Pickup only](Evidence/Blind%20capture/pickup-only.json) · [24 bit](Evidence/Blind%20capture/nominal-24.json)

The amplitude sweep scaled the modeled disturbance at the receiver. At 10%, 25%, 50%, 75% and 100% of its amplitude, CH1 produced respectively 0, 0, 1,715, 2,475 and 236 dark crossings during eight seconds. The first four runs later counted all 64 large witnesses. The full amplitude run counted none. The lower count at full amplitude accompanied sustained blindness. An independent noise realization reproduced the quiet 64/64 and coupled 0/64 endpoints. These fractions apply to this waveform and repetition rate. They do not specify a permissible SD current or a universal voltage limit. [Half amplitude](Evidence/Blind%20capture/rails-50pct.json) · [Three quarter amplitude](Evidence/Blind%20capture/rails-75pct.json) · [Independent noise repeat](Evidence/Blind%20capture/combined-repeat.json)

In a separate population, a 40 fC upper injection selected the window independently of rear charge. At the known phase, the signed rear estimates averaged −0.420, +0.074 and +0.542 fC for imposed −0.5, 0 and +0.5 fC. Each group had 64 windows. The respective single event standard deviations were 0.585, 0.603 and 0.514 fC. The fit uses modeled charge transfer, known simulated phase, a fitted constant and the modeled upper feedthrough. This is an optimistic test of estimation in saved windows. Physical calibration, timing uncertainty, particle acceptance and independent lower detection need separate evidence. [Recovered windows and independent schedule](Evidence/Blind%20capture/reference-exports.zip) · [Estimator results](Evidence/Blind%20capture/nominal-16.json)

## Coverage from the landings to retrieved data

| Station | Upright FDS100 / first amplifier / seam | Motherboard FDS1010 / first amplifier | Motherboard shaper and U6 ADC inputs |
|---|---|---|---|
| 1 | D11 / U11 / 1 | D11 / U11 | U1A/B → CH0/1 |
| 2 | D21 / U21 / 3 | D12 / U12 | U2A/B → CH2/3 |
| 3 | D31 / U31 / 5 | D13 / U13 | U3A/B → CH4/5 |
| 4 | D41 / U41 / 7 | D14 / U14 | U4A/B → CH6/7 |

The joined native schematics supply the detector pin pairs, feedback, shared cathodes, VMID, AC coupling, 10/22 µs shapers and differential ADC load. A pulse on each detector was filtered, sampled and quantized. Independent code constructed full ADS131M08 wire frames and CRCs. The actual frame decoder, acquisition, compression, context and card writer produced provider CSV, card BIN and companion IDX files. The normal ground reader decoded the pair and each medium alone. Every one of the 621,568 signed values in the representative run matched the input oracle across 1,214 windows. Each medium independently recovered 1,204 crossings, 10 control IDs and 670,256 accepted frames. Three temperatures came from the provider export. The card supplies waveforms and window identity. The modeled detector mapping also survived a direct check against eight single landing markers. Host J1.17 is KEY. Upright J1.17 and motherboard J2.17 carry common CAL. [Native routes and U6 pin numbers](Evidence/Native/routes.json) · [Board faces and landings](Evidence/Native/Boards.jpg) · [Joined and separate retrieval](Evidence/Blind%20capture/nominal-16.json)

A deliberate exchange of CH0 and CH3 preserved valid frame CRCs and internally consistent exports. The physical landing oracle identified exactly those two channels and found 155,008 incorrect signed values. A separate bad CRC stopped the verified prefix at frame 335,128. All retained sample values matched and the ground reader reported the gap at that ordinal. The original suites also exercised same-frame crossings at different stations, torn files, conflicting copies, boot collisions and uncalibrated candidate pairs. [Swapped channels](Evidence/Blind%20capture/fault-wiring.json) · [CRC fault](Evidence/Blind%20capture/fault-crc.json) · [Ground tests](Evidence/check_recovery.log)

## Circuit, power and timing evidence

| Check | Fresh result | Physical limit |
|---|---|---|
| Native KiCad and CAM | Both boards had zero ERC violations, DRC violations, unconnected items and schematic parity errors. Archived factory artwork connectivity, front joint contacts, assembly faces and deliberate CAM open/short checks passed. | Finished solder joints, individual seam grounds, detector lead geometry and real tool access need inspection. [Native report](Evidence/Native/review/report.json) · [CAM](Evidence/Native/review/CAM.log) · [Joint](Evidence/Native/review/joint.log) |
| Integrated receiver noise | At 32 kS/s, CH1 gave 2.546 mV RMS at 25 °C, 375 pF, 10 nA, and 10.198 mV RMS at the imposed 55 °C, 750 pF, 600 nA corner. The nominal CH1 0.5 fC peak varies from 1.82 to 2.02 mV with sample phase. In the warm 32 kS/s replay, host queue pressure stopped acquisition after 6,718 frames, before the scheduled dark and injection intervals. The reader counted zero eligible trials. | Detector capacitance and leakage are paired assumptions. Unknown low frequency drift, environmental pickup and real provider service latency could change the outcome. [Joined noise](Evidence/Native/simulation/midpoint_noise/results.json) · [Warm pressure](Evidence/Blind%20capture/warm-pressure.json) · [Sensitivity](../Rear%20sensitivity/README.md) |
| Bias, midpoint and switching | The nominal single detector stimulus, shared cathode, shared return and digital edge cases used the actual joined network. An imposed 10 µA shared cathode transient looked like 0.47 to 0.49 fC on the quiet upper neighbor. The fitted R409 filter gave 1.11 to 2.46 mV cathode movement in the separate write comparison. The alternative lowered the excursion and roughly doubled settling time. | Electric coupling, return impedance and load waveforms are imposed. Actual formed leads, supply rejection and common ground impedance need measurement. [Coupling cases](Evidence/Native/simulation/interference/results.json) · [Bias comparison](Evidence/Native/simulation/bias_filter/results.json) |
| Power | At 10.8 V host input, eight modeled 250 mA card requests lasting 0.5 ms produced 186 to 209 mA peak host current and kept AVDD near 3.158 V. All eight 550 mA, 9 ms overloads latched the modeled U40 after 4.00 to 4.04 ms. Cold start, card enable and loaded restart were exercised at 0.15/1.5 Ω and 45/100% effective capacitance. | U40, U42 and both LDOs use behavioral envelopes. Fuse temperature, oscillator startup current, loop stability and actual SD bursts require the instrument. The provider's 4.2 W covers the entire MicroLab. [Power cases and sources](Evidence/Native/simulation/power/results.json) · [Host reference](../../../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md) |
| Overload | The TI OPA365 and OPA2320 models passed standalone checks. Both polarities were tested. A 0.5 fC witness met the amplitude and baseline bands at the first sampled gaps of 25 ms upper and 160 ms lower. Forty-eight additional native captures retrieved signed witnesses after nominal ±250 fC controls and zero-load references at two phases. Paired witness amplitudes were 0.998 to 1.001 times the same-phase reference. | Nearby witness subtraction can cancel a displaced baseline. The late shaper was bounded. The TI shaper did not converge in the upper +500 fC, 75 nA case. Probe the upper output before C70 and measure both baseline and amplitude. [Solver results](Evidence/Native/simulation/recovery/results.json) · [Signed capture comparison](Evidence/Blind%20capture/overload-capture.json) |
| SPI, storage and timing | Both real ISS300 applications linked. The standalone Pico 2 capture library built. At 32 kS/s and 8 MHz, 16/24 bit transfers occupy 20/30 µs of a 31.25 µs period. Native DMA, GP29 ordinal, configuration, status and slot fault tests passed. At 10 events/s the five second writer stall had zero queue refusals. The seven second case reported all 19. The 30 day desktop replay recovered 43,200 events and temperature sets. | Actual DRDY slot margin, translator return delay, oscillator startup, provider delivery, card sync tails and power interruption remain bench gates. A valid CRC cannot establish a fresh conversion. [16 bit link](Evidence/iss300-16.json) · [24 bit link](Evidence/iss300-24.json) · [Pico SDK](Evidence/sdk.json) · [Recorder](Evidence/check_pipeline.log) · [Timing](Evidence/check_timing.log) · [Month replay](Evidence/recovery-month.log) |

## Model and measurement boundaries

The extension solves the eight output noise covariance from every resistor and equivalent amplifier and shot noise source in the joined ngspice deck. Two diagonal spectra and a frequency dependent sum of CH0/CH1 were checked against ngspice. The maximum relative amplitude discrepancy was under 0.00002%. The sampled model folds the sinc³ response, including modulator images to 20 MHz, and adds the assumed ADC noise. Independent seeds drive continuous multichannel Gaussian noise. The trial schedule, charge labels and fractional arrival phases are generated separately. The scorer uses a frozen match center two frames after the independent edge and a radius of three frames. Blank trials measure chance matches. The phase passes from the simulated pulser only to the separate charge fit. [Source and numerical checks](analog.py) · [Noise and charge fingerprints](Evidence/Blind%20capture/model.json) · [Scoring and acquisition](noisy_chain.py)

The write replay uses one simulated 250 mA, 0.5 ms card request repeated at 20 Hz, with four sampling phases. The receiver receives the simulated AVDD and BIAS traces. The additional assumed stimulus couples a 3.3 V edge through 0.30 fF to each station 1 anode and 40 mA through a 20 mΩ local return for 2 µs. The isolated response runs for 200 ms and superposes across successive writes. Its last residual is below 0.014 mV at both temperatures. The noise is stationary and additive, the detector impulses are linear, and GPIO, storage and provider transport are desktop fixtures. The separate nonlinear study checks saturation. No V6 scope or actual card current trace was available. The seven measured UNO/Devboard recordings have different electronics, acquisition settings and gain. [Write trace](Evidence/Native/simulation/power/short_write-0.npz) · [Devboard source index](../../../../Devboard%20E/Data/README.md)

## First station decision

1. Run the exported negative excursion case against any proposed capture change. Require every independent suprathreshold witness to be counted after recovery, or an explicitly delimited channel blind interval in the retrieved data. Check sustained real pulses, a quiet baseline, both polarities, 16/24 bit capture and false retriggers before selecting a rearm policy. Acquisition exposure and channel trigger availability need separate evidence.
2. On the closed Rev 3 station, inject independently tagged, comfortably suprathreshold CH1 witnesses before, throughout and after real card writes. Compare idle and write epochs with the same injection schedule. Keep all eight signed samples around each independent tag. Take current, PGOOD, AVDD at P1.6, SD_3V3 at P1.7, V5 at P1.16, actual cathode bias and a driven analog output. Record every missed crossing along with the saved waveform and recovery time. Use a keyed J1.26 GP29 reference and independent conversion clock. Keep the summing node free of probe capacitance. [Station setup](../Improvement%20review/Station%201%20bench.md)
3. Measure loose detector leakage and capacitance at operating bias, then repeat the dark and blind charge series at stabilized temperatures. Include empty injection trials, isolated positives/negatives, upper tagged lower windows and quiet intervals long enough for the agreed false rate. Record the actual host and card exports at both word widths with simultaneous writes, loss of a medium and independent DRDY accounting. Main and the bench team set the science limits before opening validation data. A measured power or coupling problem can then justify comparing a passive substitution. [Bench scorer](../../../Firmware/bench_efficiency.py) · [Ground recovery](../../../Firmware/Recovery.md)

## Repeat locally

From V6, choose new output directories. The first command runs the original suites, saves a compact native package and prints the corresponding extended run path in `extended.log`. The second command returns status 1 on the verified baseline because of the rearm gate. A traceback or missing `run.json` means the investigation did not finish.

```sh
python3 -B 'Verification/Electrical/End to end/run_checks.py' .tools/electrical/tmp/board-pass
extended="$(tail -n 1 .tools/electrical/tmp/board-pass/extended.log)"
VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 .tools/electrical/venv/bin/python -B \
  'Verification/Electrical/End to end/noisy_chain.py' --extended-run "$extended" \
  --out .tools/electrical/tmp/blind-pass
```

To inspect the failure using the normal ground CLI, unpack the small fixture archive into a fresh project local directory and select the negative excursion. The five marked windows contain the same +45 mV witnesses as the flat control.

```sh
unzip -q 'Verification/Electrical/End to end/Evidence/Blind capture/rearm-exports.zip' \
  -d .tools/electrical/tmp/rearm-input
trial=.tools/electrical/tmp/rearm-input/step-excursion
result=.tools/electrical/tmp/rearm-index
python3 -B Firmware/recover.py index --host "$trial/host.csv" --card "$trial/card" --out "$result"
python3 -B Firmware/recover.py show "$result/evidence.sqlite" events
```

All 118 input files matched the initial snapshot on final inspection. A fresh import of the archived fixture exports checked every signed value in the ten marked windows against the independent wire bytes. [Final evidence audit](Evidence/audit.json)

The checkout was already dirty at `c519e9398a7e66a48bf9c9f9b53a041e0e8f3b44`. KiCad 10.0.8, the project's ngspice tools, Python 3.14.10, NumPy 2.4.2 and Apple clang 21 ran locally. The native checks have separate source manifests and reports. The input snapshot covers production boards, capture, ground code and electrical tooling. The hardware designs and acquisition behavior were preserved. [Source hashes](Evidence/sources.json) · [Suite commands and exit status](Evidence/suites.json) · [Blind run and gates](Evidence/Blind%20capture/run.json) · [Project render index from this pass](../../../.tools/electrical/runs/20261202-152100-review-7b428b/index.html)
