# V6 MicroLab acquisition

The [V6 application](../MicroLab/V6Acquisition/V6Acquisition.ino) runs the ADS131M08 reader and provider telemetry on core 0. The [waveform writer](../MicroLab/V6Acquisition/WaveCard.cpp) runs from the ISS300 core's separate `setup1` and `loop1` entry points. Only core 1 mounts, writes or powers down the team card. MicroLab supplies its own storage path over the coprocessor UART on GP20 and GP21.

## Logging through bursts

Every accepted conversion updates the trigger state, even when the provider refuses rows. Core 0 records eight cumulative crossing counts separately from waveform IDs. After 220 queued provider rows, individual event and gap detail can be omitted. One checksummed snapshot per second and at closure records the exclusive frame, counts, requested windows, refusals and the extent of suppressed detail. A blocked provider keeps the latest snapshot and finishes any partially sent one. The card also receives count snapshots through capture closure. The host final snapshot includes later writer loss reports. During an extended outage the pending temperature queue keeps the latest triplet once its reserved capacity is reached.

The last eight waveform slots are reserved for upper triggers, external markers and independent quiet controls. A lower crossing still counts when its window is refused. The classified request and queue refusal totals assign each ID once, in marker, timed, upper, lower priority order. Use both exports to identify missing waveform IDs and uncertain writes. [Burst cases and independent counts](../../Verification/Electrical/End%20to%20end/Burst%20logging.md)

## Run controls

| Provider input | Meaning |
| --- | --- |
| `v6_stop` | Set to 1 to stop acquisition, account for outstanding windows and close both streams. Set to 0 to start a new run. |
| `v6_bits`, `v6_rate` | Select 16 or 24 bits and 4,000, 16,000 or 32,000 samples/s. The standard build starts at 16 bits and 32,000 samples/s. Use 4,000 for first bring up. |
| `v6_thr0` through `v6_thr7` | Positive excursion from each channel's moving baseline, in signed 24 bit code units. Zero disables that channel's trigger. The initial 131,072 counts are a commissioning setting. Measure the threshold and sign for each detector. |
| `v6_strobe` | Set to 1 for an externally tagged bench run. The default is 0. |
| `v6_mark` | With the strobe off, changing this token requests a window at the next observed DRDY after foreground receipt. Network and provider delays are variable. |

Set configuration while stopped. Word length, rate, thresholds and marker source take effect together on the next run. Each threshold crossing retains one event for its channel. Flags identify upper, lower, independently timed and marked windows, including overlapping causes. Both modes preserve signed samples for all eight channels. In 16 bit mode the low eight bits of each normalized code are zero. Stations 1 through 4 use channel pairs 0/1, 2/3, 4/5 and 6/7, upper first. Each complete window spans trigger minus 32 through trigger plus 31. The event's signed code is the selected channel at the trigger frame. The first quiet window is offset within the first minute, then the timer chooses independent intervals of 30 to 90 seconds.

A channel asserts at its configured threshold and releases at half threshold. It freezes the baseline for 1 ms of continuous assertion, then follows with an approximately 4 ms time constant until release. A constant elevated input produces a single crossing. A later rise on that settled plateau can count relative to the new baseline. The falling edge can temporarily raise the effective threshold relative to the restored input as the original 256 sample baseline filter settles. Neither event layout nor waveform encoding changed. Retain the firmware hash and measure the effective blind interval with independent tags. [Rearm measurements and signed fixture exports](../../Verification/Electrical/End%20to%20end/Closeout.md#trigger-rearm)

## Startup, time and storage

Both enables start low, both selects high and CAL low. GP8 turns on after a valid configuration, including when provider UTC is unavailable. GP15 must stay high for 100 ms. Core 0 releases GP7, verifies ADC identity, MODE, CLOCK, gain, configuration and all eight channel mux settings, and checks output CRC. Core 1 then attempts an exclusive run reservation on the team card. If it is still pending after two seconds, provider acquisition proceeds. The card worker waits for the matching reservation before writing. A late collision closes the provisional run and preserves the existing files. The ADC reader claims two DMA channels, arms the GPIO and DMA interrupts, pulses SYNC and discards eight startup conversions. The first verified sample becomes frame zero. The legacy start carries the estimated UTC at frame zero, or zero before provider wall time is available. Fractional sample phase needs an independent instrument. [Board pin table](../../Motherboard/Parts%20and%20interfaces.md#microlab) · [ADS131M08 synchronization and framing](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

Core 0 gives event and temperature rows priority when the card stalls. It retries provider refusals with the same packet sequence, batches up to three adjacent events and spaces accepted rows by at least two milliseconds for distinct provider timestamps. Once per minute it samples NEAR, FAR and UP in that order. Values use hundredths of a degree Celsius, a nominal 10 kΩ divider and a 3570 K beta. An open, shorted or out of range reading is recorded as −32768. Calibrate the three installed thermistors. MicroLab 1.0.0 confirms queue admission. Its UART flush provides no receipt for durable coprocessor storage. Verify the retrieved file. [Thermistor data](https://www.vishay.com/docs/33034/gpnsmdgp.pdf) · [Provider library](https://github.com/MarkSkinner92/MicroLabLibrary)

Core 1 uses SdFat on SPI1, clock GP10, transmit GP11, receive GP12, select GP13 and power GP14. It writes checksummed records to `V6/<8 hex run digits>/<6 hex segment digits>.BIN` and rotates at 32 MiB. A slot retires after file sync. After an uncertain write the writer verifies the card CID and compares the bytes from the last confirmed offset, then completes the matching prefix. A changed CID or conflicting suffix closes the run. Absent media allows host acquisition to continue. After stop the writer retries transient errors for five seconds, measured between returning driver calls, then accounts for each outstanding ID. A permanently blocked driver can still delay shutdown.

Each boot samples a 128 bit nonce through the RP2350 SDK. Each acquisition attempt gets its own ordinal within that boot. The legacy 32 bit alias starts from a checksum of the nonce and advances past occupied card directories. The full identity is independent of RTC and card availability. Configuration and clock anchors repeat on both media about once a minute. Each anchor associates the latest DRDY ordinal with its interrupt time, provider UTC when available, the processed prefix and the event count. Provider clock steps and incomplete final intervals remain visible on retrieval.

| Record | Interpretation |
| --- | --- |
| `S E T G Z` | Existing provider format and sequence CRC. G reason 1 marks missing conversion history, 2 rejected ADC data, 3 a full waveform queue, 4 an unwritten record and 5 uncertain persistence. ID zero marks the first unverified conversion in an interrupted run. Z carries the exclusive verified frame count. |
| `ISW6` | Existing start, waveform and end format. Waveforms use byte shuffled DEFLATE when smaller and raw signed samples otherwise. Recover by run and event ID across all segments. |
| `CONTEXT.IDX`, `V6ctx` | Checksummed V6IX v1 configuration and clock records on both media. Each confirmed waveform can also have a card entry identifying its trigger and canonical signed data. |
| `V6config`, `V6status`, `V6fault`, `V6startup` | Mode, thresholds, marker source, observed DRDY and DMA counts, queue peaks, refused windows, card errors and stalls, and the first bad live wire frame. A stall is a writer poll taking at least 100 ms. The report carries count, longest poll and cumulative stall milliseconds. Periodic status is best effort. Final status and configuration retry on refusal. |

Pass the combined provider CSV and all card segments to the [ground reader](../Recovery.md). It also accepts either medium alone. The legacy [topic splitter](provider_export.py) remains available for tools that consume science rows only.

## Externally tagged bench windows

Use a keyed breakout at **motherboard host J1 contact 26, GP29**. In the native design the contact is the only pad on this net. Use a common logic ground and a 0 to 3.3 V push pull strobe. Drive it only while the host is powered. The pin is an input with internal pulls disabled in bench mode. Ordinary acquisition leaves it unused. Hold the source low before starting. [Host connector](../../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md) · [RP2350 GPIO](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html#hardware_gpio)

1. Stop, set `v6_strobe=1`, select the rate and start. Confirm `mark=GP29` in the retrieved configuration. Allow eight discarded conversions and 32 valid frames before the first trial. Leave 31 frames after the last trial. In this mode only GP29 sets the external marker flag.
2. Use separate synchronized pulser outputs for the marker and the calibrated charge step. Hold both the high and low marker levels for at least two conversion periods each. At 32 kS/s that is **62.5 µs per level**. At 16 and 4 kS/s it is 125 and 500 µs respectively. Put the marker transition between DRDY edges with measured margin, then vary the injection delay independently to cover the desired phases.
3. The DRDY handler samples GP29 on interrupt service and stores the first sampled rise with that DMA slot. A held high produces one mark. Later foreground processing uses the stored ordinal. A narrow pulse can disappear between samples. A transition close to the sampling instant can move by one frame. Keep an independent list of emitted trials, including zero charge controls.
4. On the same scope timebase capture GP29, the actual injection witness, GP6 DRDY, ADC select and clock. Establish the conversion grid from CLKIN or a synchronized divider. Measure input to DRDY phase, interrupt service margin and detector plus digital filter delay at the chosen rate. Reconcile emitted trials with distinct marked frame ordinals, observed/accepted/warm strobe counters, G rows and the recovered eight channel windows. Classify missing or ambiguous trials explicitly. Repeat with the card idle and writing. [Station 1 procedure](../../Verification/Electrical/Improvement%20review/Station%201%20bench.md) · [Timing analysis](../README.md#check-acquisition-against-an-independent-clock)

## Build and checks

Run from V6. The build command compiles locally. It also checks the image's initialized word length, application origin and both linked worker entry points, and writes a source and image hash report beside each ELF in `.tools/microlab/iss300-16` or `iss300-24`.

```sh
python3 -B Firmware/Capture/build_provider.py --bits 16
python3 -B Firmware/Capture/build_provider.py --bits 24
python3 -B Firmware/Capture/tests/check_setup.py
python3 -B Firmware/Capture/tests/check_frames.py
python3 -B Firmware/Capture/tests/check_pipeline.py
python3 -B Firmware/Capture/tests/check_recovery.py
```

For a standalone SDK library build, set `PICO_SDK_PATH` and `PICO_TOOLCHAIN_PATH` to local installations. Run `cmake -S Firmware/Capture -B .tools/microlab/pico-sdk -G Ninja -DPICO_BOARD=pico2 -DPICO_NO_PICOTOOL=1 -DFETCHCONTENT_FULLY_DISCONNECTED=ON`, then `cmake --build .tools/microlab/pico-sdk --target v6_capture`. Add `--clean` to either provider build command above to repeat a full application build.

On this Apple silicon Mac the build uses Arduino CLI 1.6.0 from Arduino IDE, the installed Pico SDK picotool 2.3.1 and Arm GCC 14.3.0. The provider board is `ISS300:rp2040:microlab_rp2350`, Cortex M33 at 50 MHz, with SdFat 2.3.1. For another checkout place the three pinned archives in `.tools/microlab` as `core.zip`, `library.zip` and `pqt-gcc.tar.gz` respectively. The script checks SHA256, extracts into that directory and reuses existing local Arduino package metadata and builtin tools. [ISS300 core 1.4.0](https://github.com/MarkSkinner92/arduino-microlab/releases/download/1.4.0/microlab-1.4.0.zip) · [MicroLab library 1.0.0](https://github.com/MarkSkinner92/MicroLabLibrary/releases/download/v1.0.0/MicroLab.zip) · [Pinned compiler](https://github.com/earlephilhower/pico-quick-toolchain/releases/download/4.1.0/aarch64-apple-darwin20.4.arm-none-eabi-1aec55e.250530.tar.gz)

Both updated target defaults linked. Each application image occupies 131,064 bytes. The linked vector table, initialized data and BSS total 297,728 bytes. The provider also allocates an 8 KiB core 1 stack at startup. Measure actual stack and heap margins under both card and provider load. The standalone CMake target also built with Pico SDK 2.3.1 for Pico 2. The native tests ran the sketch, DMA handlers and card worker with controlled peripherals. They checked 512 signed frames, every single bit flip in one frame of each width, six ADC configurations, independent quiet windows, provider pressure, card removal, CID conflict, short writes, interrupted sync and reset boundaries. Tags survived eight unread slots and four ring traversals. The independent decoder compared every retained signed sample. The separate desktop replay recovered 43,200 event, temperature and window sets across 30 virtual days. Physical endurance is still open.

| Simulated writer stall at 10 triggers/s | Complete windows saved | Queue refusals | Other missing windows |
| --- | ---: | ---: | --- |
| 5 seconds, either width | 82 | 0 | One last trigger had incomplete posttrigger data at stop. |
| 7 seconds, either width | 83 | 19, all identified | One last trigger straddled the injected ADC fault. |

The 4,096 frame ring covers 128 ms at 32 kS/s and the waveform FIFO holds 51 windows. Bench acceptance requires independent slot counts, a changing injection pattern, measured SPI clock and worst launch/release margin through simultaneous provider and SD activity. At 8 MHz the 16 and 24 bit transfers use 20 and 30 µs of a 31.25 µs period. Compare yield and signed charge at matched settings. Verify rail minima, temperature calibration, actual retrieved provider rows, card sync tails and recovery on reset or power interruption. Use the resulting live time, missed windows, compression and trigger rate for the [30 day budget](../Data%20replay.md).
