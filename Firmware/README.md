# Acquisition references

The [V6 MicroLab application](MicroLab/V6Acquisition/V6Acquisition.ino) reads all eight ADS131M08 channels using SPI0 DMA. It sends events and three temperatures through MicroLab and writes signed waveform windows to the team card on SPI1 from the other core. The [acquisition guide](Capture/README.md) covers controls, the GP29 bench strobe, record recovery, target builds and tests.

The [MicroLab operations guide](MicroLab/Programming%20and%20Operations%20Guide.md) and [provider sketch](MicroLab/Provider%20Example/Microlab-Template.ino) describe the host. The [V5 host](V5%20Host/) and [V5 ADC](V5%20ADC/) folders preserve earlier implementations. The [archived V6 notes](../Archive/Acquisition.md) record the previous interface.

The [30 day replay](Data%20replay.md) exercises the V6 event and waveform split with known samples and injected storage faults.

## Retrieve the two exports

Run `python3 -B Firmware/recover.py index --host retrieved/MicroLab.csv --card retrieved/V6 --out recovered`. Omit a missing medium. The result contains a source manifest, decoded run summaries and a searchable evidence database. Use the [retrieval guide](Recovery.md) for temperatures, signed waveforms, station grouping and disputed records.

## Charge from one station

Run the fitter with the measured signed rear training charge. This example uses 2 fC, four phase bins and three possible trigger delays.

```sh
.tools/electrical/venv/bin/python -B Firmware/tagged_charge.py trials.csv segment.bin --station 1 --injection-fc 2 --phase-bins 4 --frame-offsets -2 -1 0
```

Use CSV columns `run,event,group,phase`. Train each station at the same gain, temperature and card state as its observations. Record more than 64 independent `train_quiet` windows. Inject the upper and rear detectors separately for `train_upper` and `train_pulse`. Align those windows to the external tag at sample 32 and record the fraction of a sample interval after that edge. Use repeated injections in every bin. The separate templates include the delay through each detector and shaper.

For an observation, give a measured phase or write `upper` to use the FDS100 waveform for timing. Only the upper samples set the timing weights. The rear charge retains its sign, including on weak front tags. Choose allowed whole frame offsets from the calibration. A negative offset means the pulse arrived earlier in the window than in training. Supply an optional `offset_frames` column when an external reference measured that offset. `uniform` averages the signed estimates over all phase bins for an independently timed control. A blank phase is reported as untimed. Missing and conflicting IDs remain in the output. With no phase options the original three column schedule and single template fit still work.

Add a `frame` column when an independent schedule establishes the expected trigger frame. A disagreement with the stored window marks the trial invalid. Keep the blind rear singles, front tagged estimates and time shifted controls as separate results. The [station procedure](../Verification/Electrical/Improvement%20review/Station%201%20bench.md) describes matched exposures.

Score blind singles with `python3 Firmware/bench_efficiency.py live.csv injections.csv triggers.csv --radius 2`. Choose the matching radius before revealing the injection times. Live intervals use run, start, stop (exclusive) and kind (dark or injection). Independent injections use run, frame and charge_fc. Blind triggers use run and frame on the same aligned clock. Run each detector and operating condition separately. The report gives matched and excluded trials by charge, efficiency intervals, and dark triggers per live hour. Independently spaced trials and stable exposure underlie the reported intervals.

## Check acquisition against an independent clock

Run `python3 Firmware/bench_timing.py slots.csv ready.csv reads.csv --word-bits 16 --tolerance-us 0.1 --gaps lost.csv`. Set the rate and reference tolerance to the measured instrument settings. All three exports must use the same time origin. Use a reference derived independently of DRDY, such as a synchronized divider on ADC CLKIN. Place its slot boundary just before the expected DRDY. Record `time_s,card` at each boundary, marking the interval ahead as `idle`, `writing` or `transition` from the write marker. Include a final boundary. Export falling edges as `time_s` and decoded conversions as `start_s,end_s,miso_hex` from ADC chip select and SPI mode 1. The checker counts complete slots, checks the wire CRC and ADC status, and gives the worst observed launch delay and release margin. Compare its gaps with the instrument's event IDs and a changing injection pattern to detect repeated valid frames.

Use [bench_capacity.py](bench_capacity.py) with a single recovered workload, independent conversion count, elapsed time, measured byte growth and usable allocation on both media. [Bench command and required traces](../Verification/Electrical/Improvement%20review/Station%201%20bench.md#record-the-release-decision)
