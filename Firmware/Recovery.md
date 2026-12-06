# Recover a V6 run

The run summary reports the latest complete cumulative count snapshot for each medium, its exclusive frame and its capture or writer closure stage. For a consistent closed run, `crossings` uses the final cumulative count. `detailed_crossings` counts individually recovered crossings. Never add the two. A snapshot from an interrupted run certifies only its own prefix. A missing window, a missing individual host row and an ADC gap represent different losses. Older recordings keep their detail based interpretation. [Burst logging evidence](../Verification/Electrical/End%20to%20end/Burst%20logging.md)

Use the original MicroLab CSV and the entire retrieved card directory. Either input is sufficient to recover the evidence it contains. The reader uses the Python standard library. It opens the exports read only and creates a new output directory.

```sh
python3 -B Firmware/recover.py index --host retrieved/MicroLab.csv --card retrieved/V6 --out recovered
python3 -B Firmware/recover.py show recovered/evidence.sqlite temperatures
python3 -B Firmware/recover.py show recovered/evidence.sqlite stations
```

Omit the missing medium. Repeat either input option for multiple exports. A card directory includes all nested `.BIN` segments and `.IDX` companions. Put the output outside every input directory. A failed build can be retried under the same name. An existing result is preserved.

`summary.json` lists the source paths, sizes, SHA256 fingerprints, run identities, exposure and qualifications. Use a run identity from that summary for the commands below. The SQLite index keeps candidates, source byte offsets and provider batch positions on disk. Original waveform samples stay in the source files. Keep them available at their indexed paths.

```sh
python3 -B Firmware/recover.py show recovered/evidence.sqlite events --run "$run" --event 3
python3 -B Firmware/recover.py show recovered/evidence.sqlite event-evidence --run "$run" --event 3
python3 -B Firmware/recover.py extract recovered/evidence.sqlite --run "$run" --event 3
```

The last command rechecks the original block CRC and decoded SHA256, then prints 64 rows of eight signed samples. Row 32 on the zero based sample grid is the trigger. If two waveforms reuse an ID, inspect `show ... waveforms --run "$run" --event 3` and select a specific `--sha256` and `--frame` to extract a candidate.

## Reading the result

| Table for `show` | Interpretation |
| --- | --- |
| `events` and `event-evidence` | One reconciled ID per run, or every candidate host and companion observation with its source. The signed code is the crossing sample. The channel mask selects that event. The cause flags describe the whole conversion frame. |
| `stations` | Each resolved pair appears once. Other rows retain their individual upper or lower event ID. Station 1 uses CH0 and CH1. Stations 2, 3 and 4 use CH2/3, CH4/5 and CH6/7. |
| `temperatures` | NEAR, FAR and UP in hundredths of a degree Celsius. The raw value −32768 means missing. Temperatures are available from the host export. Conflicting values are displayed separately. |
| `boundaries`, `anchors`, `time-issues` | Candidate start rates, footer counts, frame, processed prefix, event watermark, monotonic time, provider UTC, local read uncertainty and detected clock steps. Blank UTC means unavailable. |
| `gaps` and `missing` | An ID of zero in a G record identifies the first unverified acquisition frame. A positive ID concerns that window. Missing ranges give inclusive first and last IDs for each supplied population. |
| `conflicts`, `provenance`, `issues`, `notes` | Disputed keys, original file and byte offsets, unreadable spans and plain provider diagnostics. A damaged candidate may also lie in a reported unreadable span. Packet sequence conflicts and all original transport timestamps are in the SQLite `packet_conflicts` and `packets` tables. |

A timed or marker only record uses CH0 as a storage representative and contributes zero crossings. CH0 and CH3 on the same frame are an upper single at station 1 and a lower single at station 2. Flags may also identify timed or marked windows overlapping real crossings. Older waveforms with neither a usable host event nor a companion keep an unknown cause. The waveform alone still supports signed sample retrieval.

By default, same frame upper and lower crossings at one station appear as independent, uncalibrated candidates. To report pairs, supply the measured symmetric radius in frames, the calibration identifier and its sample rate. An explicitly calibrated zero radius is supported. For example, use a measured two frame radius at 4 kS/s as follows.

```sh
python3 -B Firmware/recover.py index --host retrieved/MicroLab.csv --card retrieved/V6 --out calibrated \
  --pair-frames 2 --pair-rate 4000 --calibration "$calibration_id"
```

A pair needs one reciprocal candidate, complete search intervals around both crossings and consistent run evidence. Pileup, missing IDs near a candidate and incomplete boundaries remain visible. With mixed rates, supply the calibration rate. An observed single describes a recorded electronic crossing. Particle acceptance and trigger efficiency require independent measurements.

A consistent footer gives the accepted conversion count. Dividing by a consistent nominal sample rate gives counted seconds within that run. A missing waveform can coexist with complete acquisition. Without a usable footer, the final exposure stays unknown. The highest supported exclusive frame is a lower bound. Search coverage for coincidences also needs evidence of the event sequence. Seeing posttrigger samples alone does not establish that every intervening crossing was exported. Time between runs, clock accuracy and missed physical conversions require independent evidence.

The authoritative identity for new recordings is the 128 bit boot nonce plus the acquisition number. Legacy records carry a 32 bit alias. If two boot identities claim one alias, unbound rows appear under `ambiguous.<alias>`. In that summary, `crossings`, `control_only`, `marked_ids` and `timed_ids` are all `null`. Summing each column across runs counts the qualified observations once.

Host event and waveform counts still describe the retrieved evidence. Use `show ... events` for each unassigned ID and its flags, and `show ... provenance` for its source locations. Matching duplicates retain every location. CRC valid disagreements retain the candidate values. Source ordering cannot select a winner.

## What the capture adds

Each run directory can contain `CONTEXT.IDX` alongside unchanged `ISW6` waveform segments. Every V6IX v1 record starts with the little endian header `<4sBBB16sIII>` containing magic, version, type, body length, boot nonce, acquisition number, alias and configuration CRC32. A final little endian CRC32 covers the header and body. The CRC identifies accidental corruption. Configuration IDs are checksums within the run.

| Type | Little endian body | Contents |
| --- | --- | --- |
| C | `<BBIIQ8i>` | Word bits, mode flags, sample rate, SPI rate, first usable DRDY ordinal and eight signed thresholds. Mode bit 0 selects GP29. Bit 1 reports a watchdog reboot indication. Other reset causes remain unspecified. |
| A | `<QQQQII>` | Latest DRDY frame, exclusive processed prefix, boot timer at that interrupt in µs, provider UTC estimate at that instant in µs, local read bound in µs and number of IDs produced. Zero UTC means unavailable. |
| W | `<IQBBBI>` | Event ID, trigger frame, representative channel mask, all crossing channels, cause flags and CRC32 of the canonical uncompressed ISW6 record for this run, ID and frame. |

At start and about once a minute, both media receive C and A. The host encodes the same bytes in unpadded base64url under `V6ctx`. The clock read bound covers millisecond quantization and the software read interval. External clock error, interrupt service delay and the ADC filter delay need a scope reference. The card writer batches companion bytes after confirming waveform writes. A power cut can leave valid waveforms beyond the last valid companion. Health records count dropped host context, unconfirmed card context and card context errors. An absent host export leaves its temperatures and gap reports unavailable.

## Reproduce the checks

```sh
python3 -B Firmware/Capture/tests/check_recovery.py
python3 -B Firmware/Capture/tests/check_recovery.py --month
python3 -B Firmware/Capture/tests/check_pipeline.py
```

The month check supplies only exports to the recovery CLI. Its scorer checks 43,200 events, windows and temperature sets across 30 virtual days. On this Mac the input occupied 40.39 MB. The on disk index occupied 48.54 MB. The ten triggers/s planning case is 25.92 million IDs. Budget working disk separately from both exports for the index and SQLite sorting space. The full rate month and physical storage endurance still need testing.

The native capture fixture passed the application startup, acquisition and actual card writer with controlled peripherals. A 150 frame run produced two crossings at different stations, one marked control and one timed control. Three waveforms were complete. The last control had insufficient posttrigger history and retained its host loss record. A forced partial companion write was completed after a matching prefix check. Separate fixtures exercised two simulated boots, absent RTC and card, provider rollback, shuffled conflicting packets and incomplete coincidence intervals. For hardware acceptance, retrieve both media after a deliberate power interruption, compare the accepted prefix with an independent conversion counter and check the UTC anchors against a common time reference.
