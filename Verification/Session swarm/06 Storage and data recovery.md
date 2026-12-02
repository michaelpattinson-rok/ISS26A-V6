# 06 Storage and data recovery

**Verdict.** The 30 virtual day replay recovered all 43,200 nominal events, temperature sets and waveform windows. Independent tests found that the merged result can hide a missing end marker on either medium, and a malformed record with a valid CRC can stop recovery before later intact windows. The 10/s byte budget fits the assumed capacities with triple batching and bounded raw records. Actual MicroLab quota, capture timing and recovery after a physical power loss remain release checks.

Verification ran November 30, 2026 Pacific time.

## Fresh baseline

The configured V6 entry resolves to the ISS V6 directory. Commands below run from V6 unless marked as running inside the private copy. The original replay and reference files were read only. The copy contained the original `Firmware/replay.py`, with the same SHA-256, and ran on arm64 macOS 27.2.1 with CPython 3.14.10 and zlib runtime 1.2.12.

```sh
scratch=$(mktemp -d Verification/.storage06.XXXXXXXX)
mkdir "$scratch/Firmware"
cp Firmware/replay.py "$scratch/Firmware/replay.py"
cd "$scratch"
/usr/bin/time -l python3 -B Firmware/replay.py
```

The timed command ran inside a Python subprocess with a 120 s timeout. It completed in 7.32 s wall time, using 7.19 s user and 0.08 s system. Maximum resident set on the Mac was 80,084,992 B. Its elapsed time measures local synthetic generation, writes and verification together. It provides no board throughput or RAM measurement.

| Fresh test | Result |
| --- | --- |
| 30 virtual days at one event per minute | 43,200 events, 43,200 temperature sets and 43,200 windows recovered. All 22,118,400 signed sample values, event IDs, sample times and reference peaks checked. |
| Provider log | 5,622,269 actual file bytes. |
| Waveform log | 34,764,472 actual file bytes, 804.73 B mean record, 1,563 B maximum, 2,541 raw fallback records. |
| Five second writer stall at 10 events/s | Recovered 130 host events and 120 waveforms. All ten missing waveform IDs had host gap records. Record byte queue peaked at 32,731 B. The 0.1 and 1 s stalls peaked at 770 and 7,615 B. |
| Simulated near full media | From 100 offered events, recovered 24 host event IDs and 4 waveform IDs. Both end markers were accepted. |
| Built in fault epochs | The harness checked missing DRDY and bad frame CRC, partial and dropped provider rows, torn and bad CRC waveform records, restart IDs, a missing last waveform and an open run. |

The nominal replay generates 2,764,800 window frames across a 30 day virtual span of 82,944,000,000 conversion periods. The main 30 day loop writes selected synthesized samples directly, bypassing the ADC frame parser, and flushes singles at its one per minute cadence. The fault harness exercises the ADC model on specific windows. [Replay source](../../Firmware/replay.py) · [Baseline specification](../../Firmware/Data%20replay.md)

## Source fingerprints

These are the SHA-256 values recorded at intake.

| Input | SHA-256 |
| --- | --- |
| [Replay source](../../Firmware/replay.py) | `bc5dcf59fe4fc440d18609801fe4b53fab5789017208b8b117601a257a6c266c` |
| [Baseline specification](../../Firmware/Data%20replay.md) | `4d51c228048b2afa37c5b3cb41019e5fae79b668968b8b491037518b0f443a27` |
| [Firmware index](../../Firmware/README.md) | `1f0ab62422a157feb8ea61507723a1aecaddbe189458191f86d9a45d164a7b8f` |
| [Provider operations notes](../../Firmware/MicroLab/Programming%20and%20Operations%20Guide.md) | `47cf2496a9c471a0b8a2356ad9e03a962085b044516b3eaa63b7bdb7b525944a` |
| [Archived V5 provider API audit](../../Firmware/V5%20Host/MICROLAB-RULES-AUDIT-REAL-API-20261104.md) | `23f5e849e931152e60c736b0dc8fc3e49955ed65bc8a7b1d69bf8679050dee4d` |
| [V6 pin and timing notes](../../Motherboard/Parts%20and%20interfaces.md) | `ca92d593a16779e0fd542735a142f858ef0c185e36f9414807a8509ee076f21f` |
| [Inventory](../../AlreadyHaveParts.txt) | `9339ace8b11d272ec56a6fb97e264c3e521461272654fbb8277fdc1344203c55` |
| [Provider electrical reference](../../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md) | `a170e4bd34e1cc9076f7b64ba1f7fab7a169f01b9d3babc981097041f6f2e2f5` |

The inventory was edited concurrently. The final read still listed one Amazon Basics 256 GB microSD card. Its then current SHA-256 was `0f096d58a1f9b934cb17531c42bf6d0cd7333346f14776648e64d8d7e55dc969`. The other seven fingerprints matched at the time of the review.

## Independent byte stream and recovery checks

I generated fixtures separately from the replay writer with Python's little endian `struct`, `binascii.crc32` and explicitly chosen signed 24 bit rail and near zero values. The tests used the original `scan_card` and `recover` from the private copy. A separate strict reader checked the complete nominal logs without using those functions. It found 86,402 sequential host rows, 40,659 compressed windows and 2,541 raw windows. It independently checked header and row CRCs, all marker fields, the 64 bit trigger frame, signed peak and channel agreement, timestamps, and all 43,200 temperatures. The replay itself also compared all decoded bytes with the generator.

| Private replay output | SHA-256 |
| --- | --- |
| Nominal host file | `c9b427b3cb4185bc284972412683853a32f5f71aed9b38c1f675067a98052a57` |
| Nominal waveform file | `61f42ef90437c62c46953105869549633a8405fac8b8bea3ddecae61d2ce32b2` |
| Concatenated decoded waveform bytes | `14aafb3bea65a33d59e9083375eaddf343828911742b93058d1ce2501f817e6d` |

The independently inspected built in fault fixture recovered **22 of 24 host events, 19 of 24 windows, two temperature sets and two explicit ADC gaps**. On run 11, waves 3, 4, 7, 8 and 12 were absent. Host event IDs 5 and 6 were absent, while their windows survived. Host packet sequences 8 and 9 were absent. One host row and two card candidates were rejected. The separate abrupt stop for run 21 recovered one host event and zero waveforms, with no surviving end marker. In the stall run the ten missing IDs were 102 through 111 on run 5.

| Independent fixture | Observed result |
| --- | --- |
| Every byte cut in a 72 B compressed and a 1,563 B raw waveform, with and without an intact suffix | 3,274 cases. Each nonempty incomplete record was rejected. With a suffix, both surrounding records survived. An exact cut at the start omitted the record with zero bad blocks. Its ID was missing from the card but present on the host and within the closed count. |
| All 60 cut offsets in a 59 B provider row, once with an inserted separator and once with direct append | With a separator, 57 cuts rejected the torn row and preserved the next row. The empty cut was silent and the complete packet with missing LF was accepted once LF was supplied. With direct append, 45 cuts lost both the torn row and the next valid row. Thirteen nonempty cuts merged digits into the next row's outer timestamp and preserved its inner event with zero bad rows. An intact packet missing the final LF at EOF was also accepted. |
| Nine separate one bit changes to the card magic, kind, run, ID, frame, two length bits, CRC, or body | Each rejected one candidate and recovered both surrounding IDs. The two length flips changed 1,536 B to 1,537 and 34,304 B. Eight junk offsets around 64 KiB scan boundaries recovered the valid suffix. One junk region with three false magic tags yielded four bad candidates. The reject counter is a candidate count. |
| Malformed card records with valid CRCs | Invalid START size, short RAW, invalid DEFLATE, a compressed stream with trailing bytes or excess expansion, and a valid ID absent from the oracle each aborted `recover` while `scan_card` could reach the intact next window. An END record with a 10 B body was accepted silently because that body is ignored. |
| Duplicated identities and conflicts | A duplicate waveform with a reused run/event ID aborted recovery. Provider sequence 2 reused by a different valid row after a complete sequence yielded six physical rows, five unique packet IDs, zero rejection and no sequence hole. A group with a valid CRC `[new 2, duplicate 1, new 3]` rejected the row after retaining ID 2. Duplicate temperature and gap keys silently kept the last value. Two conflicting host end counts were hidden when the last matched the card and aborted recovery when that order was reversed. A valid waveform ID 4 with a closed count of 3 was accepted with a permissive oracle. |
| Run markers and clean tail loss | Removing one complete START or END on either medium still yielded three host events and three waveforms with zero bad rows or blocks. Per-medium marker absence disappeared in the merged result. All 28 card END cut offsets preserved the host END in the merged result. Both STARTs missing left a run with records and no UTC anchor. Removing both ENDs exposed an open epoch while a common lost tail left no missing IDs in the surviving common prefix. |
| Counter rollover | Exact trigger frames 4,294,967,295, 4,294,967,296, 4,294,967,297 and 82,943,999,968 all round tripped. Run, event, provider sequence and END count use unsigned 32 bit fields. The maximum value encoded. Five max plus one encoder calls threw `struct.error`. A real reboot needs a unique persistent run identity. |

The two outer provider timestamp columns can change while the event still passes its inner CRC check. `read_host` discards those columns, and the inner sample frame stayed correct in the test. The run anchor and sample index carry the science time in the modeled format. A retrieved transport timestamp should have an explicit trust status.

The current `recover(host,card,oracle)` is a replay assertion harness. It needs the original samples and expected frame as an input, and its return value gives merged marker dictionaries and observed IDs. The individual scenario assertions determine loss from those fields. Independent ground recovery needs to preserve per-media provenance, validate a complete row before updating indexes, treat duplicates idempotently, report semantic failures with byte offsets and keep scanning. An accepted packet and a recovered waveform also need separate accounting. [Scanner and recovery](../../Firmware/replay.py#L82) · [Provider reader](../../Firmware/replay.py#L219)

### Negative controls and write admission

- A fixed seed combined 768 independent trials with 32 offered IDs each. Across 24,576 offered IDs per medium, recovery returned exactly the 19,450 intact host events and 17,439 intact waveforms. There were 3,032 whole host omissions and 2,094 rejected host rows. There were 3,036 whole card omissions, 2,157 single bit changes and 1,944 truncations. The scanner reported 4,079 bad candidates for 4,101 injected corrupt or torn records. Adjacent damage can merge into a single scan interval. There were 76 open epochs after both ENDs were removed. The little endian summary digest over trial number, host and card counts, and rejection counts was `617324e87f64df067b74fe07da223ff0b02adbb9b8136f80a3bc4b81d9567b56`.
- A complete single bit sweep of the 72 B and 1,563 B waveform fixtures tested 13,080 flips. Every flip removed exactly the middle record and left both surrounding records readable. Independently replacing every base64 character in a one event row with each of its other 63 alphabet values rejected all 2,520 changed rows.
- A 224,311 B card fixture with a clean junk region took 225,909 logical read bytes in an instrumented memory stream. Replacing the junk with 8,192 invalid magic candidates took 461,402,534 logical read bytes. Valid length candidates with bad CRCs took 473,985,446. All variants recovered the two surrounding windows. This measures requests to the reader, so operating system caching can change physical I/O. Candidate density can amplify recovery work on heavily damaged media.
- Two accepted host appends (118 B) and two accepted card appends (3,126 B) each left the file visible as 0 B until `Medium.restart()` closed the buffered file. The baseline calls close or restart before recovery. Those calls flush buffers even in the simulated abrupt stop.
- A 110 B group of three host events was refused with 109 B available after the START and reserve. The first two enqueue calls had returned true, the third returned false and all three pending events were discarded. Recovery returned zero events, a missing packet sequence 2, no gap row and END count 3. At 110 B or 111 B free the same group returned all three events.
- Forcing the first queued waveform retirement to return false or raise `EIO` aborted the built in stall scenario. The files held START, zero events, zero waveforms, zero gaps and no END. The normal simulated stall assumes every retirement succeeds and keeps advancing the host.
- An independent bitwise CCITT check matched the known check value `0x29B1` and detected a flip of every protected bit in a 30 B modeled converter frame. The eight CRC word padding bits are outside the comparison. The replay's missing index and protected bit tests reported trigger minus seven at five positions spanning start, 32 bit frame rollover and month end. Its ADC status word and incoming DRDY indices are generated locally.
- Across 8,612 placements of a zeroed sector, the card scanner recovered every byte-identical window. One 512 B region could cut up to three nearby records. Copying an older whole sector over a newer one produced valid waveform IDs 1, 1, 3 with matching CRCs, and ordinary recovery stopped on the duplicate. A stale sector can still contain records with valid CRCs.
- In 40 desktop child process kills, five per write stage, I stopped the writer after its ready signal, before normal close. Both event buffers disappeared if only the START markers had been synced. Syncing only the host through END returned two host events and zero windows. Syncing only the card through END returned zero host events and two windows. Both cases looked closed in the merged result. Syncing both returned both records on each side. After syncing a torn raw record, terminating the child, and appending the next complete window, the scanner recovered IDs 1 and 3 and returned one bad candidate. The OS stayed running throughout these tests.

### Recovery using retrieved bytes alone

A separate disposable reader parsed the provider CSV envelope and card bytes without calling the replay's recovery code or receiving expected sample data. It independently checked record bounds and CRC, decoded each waveform, compared peaks and trigger frames where the media overlapped, and retained offsets and per-medium START and END metadata. It reproduced the counts in the nominal and built in fault fixtures. The reader recovered the intact suffix after a raw record with a bad body size, retained a valid duplicated waveform once with a diagnostic, and preserved new records from a provider batch containing one identical duplicate. It identified an absent card END and an epoch with both START and END pairs absent. In the latter fixture the original merged open-run check found no open run despite recovering three events and waves. These desktop checks establish that the current bytes support more specific diagnostics. Its input was the local byte fixtures.

### Same tail removed from both media

On the Mac I ran `python3 -B tail_bounds.py` twice in fresh directories using the original writer on private files and a separate byte reader. The reader checked the provider envelope, CRC32, packet sequence and binary record sizes directly. Its only inputs were the two retrieved streams. It had no reference waveforms, expected event list or expected stop time.

Run 91 started at synthetic UTC **2027-01-15 08:00:00** with 32 kS/s, 64 frames per window and 32 pretrigger frames. The common prefix held events 1 through 3 at trigger frames 32, 32,032 and 64,032, their three waveforms, and a temperature row at frame 80,000. I generated two complete source histories ending at frame 160,000 and 288,000, then truncated each after 224 host bytes and 4,732 card bytes to remove the same segment from both media, including both ENDs. In the source histories this discarded two and five events, respectively. The extra trigger frames were 96,032 and 128,032 in the first history, and 96,032 through 224,032 in steps of 32,000 in the second. I checked the truncated pair before appending anything, then appended a new run 92 with UTC anchor 08:00:12, one event at frame 32, and END at frame 32,000 to both copies.

| Observable | What the ground reader recovered |
| --- | --- |
| Surviving records | Run 91 START on both media, host sequences 1, 2 and 3 with no interior sequence gap, three host events and three card windows. Both old ENDs were absent. The truncated pair had no successor until run 92 was appended. |
| Nominal UTC of retained ADC data | Last trigger at 08:00:02.001000. The last stored window spans frames 64,000 through 64,063 and its exclusive edge is 08:00:02.002000. The three disjoint windows contain 192 distinct frame positions, or 6 ms of stored samples at the declared rate. |
| Timing bound on the old run | The latest surviving old-run timestamp was the temperature at 08:00:02.500000. It provides an observation of the old run's timeline. ADC sample evidence reaches the earlier window edge. With ordered, trustworthy UTC anchors from a single device and nonoverlapping runs, 08:00:12 is a ceiling on the old run's end. Without the successor record or independently verified UTC ordering, the old prefix supplies no useful upper end bound. |
| Unknowns | The exact end time, missing event count, last live conversion, total live time, dead time and continuity between retained windows remain unknown. The nominal UTC calculations require a valid anchor and sample clock. Even a surviving END would give a frame watermark and produced event count, with ADC live time still requiring independent continuity and dead time accounting. |

The final shortened host and card streams were byte identical between the two source histories. Their SHA-256 values were `daf7e58ce13163a4cc6e4f57b55d9c99d70a369a9695408056dedae210a7701e` and `769f9cb0e7cb1ee538f15be49b6f42b81eb7b1c38d324bb02fe42976b296729e`, respectively. The same retrieved bytes matched a 5 s run with two missing events and a 9 s run with five. Ground can label this **open tail, length unknown**, even when the retained IDs agree across both media.

### Partial event batch at shutdown and restart

I offered five run 91 events at the one second cadence. The first group of three went to the host, all five windows went to the card, and the remaining two events were still in the writer's pending list. A normal `Writer.end(5,160000)` flushed the two pending events before the END. The independent reader recovered IDs 1 through 5 on each medium and host packet sequences 1 through 4.

For the abrupt case, a child signaled that it had two pending events after a file flush and `fsync` on both media. I terminated the child with `SIGKILL` before calling `end`, then appended the new run 92. The reader recovered host IDs 1 through 3 and card IDs 1 through 5 from run 91. Card IDs **4 and 5** identified the missing host records even though the only old host packet sequences, 1 and 2, were consecutive. The pending events never received a packet sequence. Both old ENDs were absent. Retaining the matching card records is what made those two missing host IDs observable. The child kill exercised a desktop process boundary with the host OS still running.

## Capacity, throughput and queue audit

| Storage level | Actual evidence | Modeled bound |
| --- | --- | --- |
| MicroLab event and temperature service | 5,622,269 B in the nominal Mac file. A separate batched 10 minute run produced 2,012 rows and 224,328 B, with 6,000 events in 2,000 groups of three. | 2,000,000,000 B assumed total. At ten events/s and one temperature set/minute, 8,683,202 rows use 1,001,239,492 B at predicted local encoding lengths or 1,389,312,320 B charged at 160 B per row. The retained experiment allowance and billed bytes remain unknown. |
| Motherboard microSD | 34,764,472 B in the nominal Mac file. A separate fixed seed test recovered all 16,384 uniformly random windows byte for byte. Each fell back to a 1,563 B raw record, giving a 25,608,192 B file of windows without markers. | The inventory identifies an Amazon Basics 256 GB card. The actual card and its free space were unmeasured. At 10 windows/s the 30 day estimate is 20,858,641,200 B for the synthetic mix, or 40,512,960,070 B for all raw including one pair of markers. At 50 raw windows/s the corresponding total is 202,564,800,070 B, leaving only 2.235 GB of a 204.8 GB data allowance before filesystem and segment overhead. At 51/s the allowance is exceeded. |
| Unselected continuous samples | The month replay visits 2,764,800 of 82,944,000,000 conversion periods. | 768,000 B/s or 1,990,656,000,000 B in 30 days for eight packed channels. ADC framing yields 960,000 wire B/s and ten padded 32 bit words per frame yield 1,280,000 capture B/s. |

The local host encoding prediction counts exact decimal timestamp widths at a 100 ms event interval with three records per row. Event payloads with one, two and three events took 42, 66 and 90 suffix bytes including the tag and comma. At 160 charged bytes, two events per row would need 2,080,512,320 B and singles 4,154,112,320 B. With three and the assumed 20% reserve, 210,687,680 B remains. It buys 1,316,798 more rows or about **0.508 additional rows/s**. A single gap or housekeeping row each second pushes the model to 1,804,032,320 B. One gap row per waveform dropped continuously at 10/s would take the total to 5,536,512,320 B. An interval count with reason and first and last affected IDs preserves accounting for sustained losses within the row budget. The capacity ceiling before extra rows is about 11.52 events/s batched in threes. The archived V5 source audit reports a 20 row queue, flushes about once a second and admission without durable ACK. The archive identifies MicroLabLibrary 1.0.0 at commit 52a036f7 and ISS300 core 1.0.0. The deployed versions remain to be confirmed. [Baseline storage model](../../Firmware/Data%20replay.md#capacity-and-timing) · [Inventory](../../AlreadyHaveParts.txt) · [Provider API review](../../Firmware/V5%20Host/MICROLAB-RULES-AUDIT-REAL-API-20261104.md)

A separate 30 virtual day serialization check ran the native event batcher at 10/s for every scheduled event, with one temperature per minute. It fed 25,920,000 events and 25,920,000 waveform records to byte-counting SHA-256 sinks. Each window used a member of a seeded palette of 256 high entropy vectors that went raw through the codec. This exercise used the raw encoder for the full stream. It processed 1,001,239,492 host bytes and 40,512,960,070 waveform bytes with 106 independent spot checks of card framing and CRC across the stream. It took 44.06 s wall with 28,573,696 B peak RSS on the Mac. The sinks discarded payload after hashing, and the byte totals agree with the exact encoding arithmetic. Full physical storage volume and board throughput remain unmeasured.

| 10/s in-memory serialization | SHA-256 |
| --- | --- |
| 8,683,202 host rows | `4c88e64a97790d7ded2fe9d7b2d0f5c652b0b9b9cad321d0dfd277cca7674e0f` |
| 25,920,002 card records | `fea3c0bdc3aae24be0cc33ed4b3a29726a30abaad4d3ffacf999ddb1e092be72` |

The separate provider admission model used the archived 20 row queue and an ideal one second flush cadence. In 45 s at 10 events/s batched in threes, the baseline retrieved all 450 events. A five second service pause alone reached the full 20 row queue at resume and retained all 450. Adding one gap row for each window during the pause lost 50 rows at admission, including rows with 39 of the 450 events. A five second 50/s burst with a gap per window and no flush pause lost 232 rows at admission and 174 of 650 events. Dropping one flush after all 153 rows had been admitted left zero write refusals and 12 missing event IDs. These cases model specific scheduling and no retry. A flight policy needs a bounded priority for event counts and loss summaries through both admission and retrieval.

For the 16,384 random windows the local Python codec and framing loop took 0.513 s, about 30.42 µs median and 40.92 µs p99 per window on this Mac. Even all raw records paid for the DEFLATE attempt. Codec cost on the 50 MHz firmware remains unmeasured.

| Independent all raw queue, 32 KiB, producer first on a timing tie | Offered | Retired by 15 s | Dropped | Pending |
| --- | ---: | ---: | ---: | ---: |
| 10/s, 1 s pause, 5 ms service after | 150 | 150 | 0 | 0 |
| 10/s, 2 s pause, 5 ms service after | 150 | 149 | 1 | 0 |
| 10/s, 5 s pause, 5 ms service after | 150 | 119 | 31 | 0 |
| 20/s, 5 s pause, 5 ms service after | 300 | 219 | 81 | 0 |
| 50/s, 5 s pause, 5 ms service after | 750 | 519 | 231 | 0 |
| 10/s, 5 s pause, 100 ms service | 150 | 100 | 31 | 19 |
| 10/s, 5 s pause, 120 ms service | 150 | 84 | 46 | 20 |

The independent millisecond model schedules the pause at 1,000 ms and puts arrivals into the queue before the consumer on ties, matching the baseline scheduling choice. The cap holds 20 entire raw records or 31,260 B. A five second stall at 10/s accumulates 78,150 B for 50 arrivals. Retaining an arrival on the resume boundary as well takes **79,713 B**. Add queue metadata, an in-flight window and codec workspace. At a steady 120 ms per retirement and no pause, over 60 s it retired 500 of 600 windows, dropped 80 and left 20 pending. The five millisecond service assumption is 200 records/s or 312,600 B/s for raw records. With 100 ms service, the writer only matches the 15,630 B/s average input, leaving zero spare throughput to clear queued arrivals.

At 32 kS/s a 65,536 B capture ring holds 1,638 complete 40 B frames or 51.1875 ms. A 20 ms pause while DMA continues consumes 25,600 B of the ring. Full 100 ms and five second capture pauses require 128,000 B and 6,400,000 B respectively. The waveform queue only covers a stall after capture, indexing and waveform generation stay active. The earlier 2.45 µs timing margin assumes an 8.333 MHz ADC SCLK. The separate ISS300 1.4.0 release audit found a 48 MHz SPI peripheral clock and expects the stock ADC SCLK at 8 MHz. That shifts 240 bits in 30 µs, leaving 1.25 µs at 32 kS/s pending linked firmware and scope confirmation. Test independent DRDY and transfer counts even with a DMA ring, since DMA buffering only helps once a transfer launches. A 65,536 B capture ring plus 79,713 B of raw waveform slots already uses 145,249 B before DMA descriptors, pretrigger history, filesystem cache, codec, provider buffers, stacks and telemetry retries. At 50 MHz one core has 1,562.5 cycles per conversion for processing and concurrent work. The RAM proof is a linked map and measured high water on MicroLab. [V6 clock and pin budget](../../Motherboard/Parts%20and%20interfaces.md#microlab) · [ISS300 release timing audit](05%20ADC%20and%20MicroLab%20timing.md) · [Host memory and provider boundaries](../../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md)

The desktop ground reader also keeps per ID indexes in memory. In separate processes, replay recovery of 5,400, 10,800, 21,600 and 43,200 matching IDs from the nominal prefix used 28.3, 34.2, 43.8 and 63.4 MB peak RSS. Core recovery took 0.387, 0.773, 1.546 and 2.995 s. The full 25.92 million event readback was outside this memory check. Ground recovery at that scale needs bounded indexing.

### Three minute paced desktop check

A separate producer and consumer used the native replay writer and actual Mac files, flushing and calling `os.fsync` approximately once a second. The producer offered 2,000 events in 179.91 s. It ran at 10/s with the baseline mix for 60 s, then switched to raw entropy, with one five second burst at 50/s. I paused only the consumer at 70 to 75 s (10/s) and 150 to 155 s (50/s). Recovery returned all 2,000 host events, three temperature sets and 1,740 waves checked byte for byte, with an explicit gap for each of 260 absent windows. The two pauses omitted 30 and 230 windows. In the first run the consumer got a turn on both resume boundaries. A fresh repeat returned all 2,000 host events, 1,739 waves and 261 explicit gaps. At the 50/s resume boundary, one more arrival was dropped before the consumer could retire a record. Peak queue bytes matched. The queue reached 31,260 B. The real files were 89,645 B and 2,264,699 B. This sampled regular-file flush plus sync p99 of 0.859 ms for the host and 2.540 ms for the wave store, with 34,684,928 B Mac peak RSS. The measured latencies are from regular Mac files. Physical card and provider timings remain open.

## Hardware endurance acceptance

The following are proposed V6 release checks. Use the linked V6 release candidate, routed assembly, provider core and library, actual MicroLab, and the inventoried 256 GB card. Record build identifiers, linked RAM map, board and card identifiers, filesystem and format, storage actually available to the experiment, provider retention and exact retrieval procedure. The V5 source documents provider behavior and uses GP13 for sensor reset. On V6 GP13 selects the card. Use the current V6 pin map on the bench. [V6 pins](../../Motherboard/Parts%20and%20interfaces.md#microlab) · [V5 host source](../../Firmware/V5%20Host/R45Host/src/R45Host.cpp) · [Provider operations](../../Firmware/MicroLab/Programming%20and%20Operations%20Guide.md)

| Stage | Measurement and pass condition |
| --- | --- |
| Bring up | Confirm separate ADC and card ownership in the linked build. Verify target ADC register readback, measure the actual SCLK and DRDY to final clock, and show positive timing margin in every tested phase while the card writes and the provider services telemetry. Use an independent DRDY count plus the firmware's transfer, valid frame, CRC and overrun counters. Every deliberate interruption must account for the exact missing conversion interval, or explicitly mark it unknown. Outside injected failures, expect zero CRC errors, lost conversions and unintended resets in the defined run. |
| Concurrent load and queues | Use a timed external injection schedule with separately numbered triggers and bursts. Include quiet detector data, dark data with card writes, and a worst case entropy run with valid 24 bit samples. Exercise 0.1, 1, 2, 5 and 10 s card pauses and a service rate below the producer. Capture queue high water, codec cycles, DMA occupancy, card busy and sync latency, provider queue admission and download counts during the same interval. With a five second lossless queue objective at 10/s, demonstrate at least 51 usable raw slots plus separate in-flight buffers, or show the approved loss policy and an exact per-interval ledger. Waveform stalling, full media or card removal must allow continued host logging while power and the provider path are available. |
| Capacity and media | Record actual bytes after filesystem and app overhead, and prove tested retention and retrieval for the intended no-download interval. At the 10/s planning envelope with the 20% reserve, keep written bytes at or below 80% of the verified usable allowance on each medium. Measure hosts with housekeeping and losses included. Confirm the driver can mount the actual card and filesystem. The SD Association specifies exFAT for SDXC. Exercise files near planned segment and card capacity limits. A single raw stream at 10/s reaches 4 GiB in about 3.18 days. Test offsets above 4 GiB if the chosen segment size permits them. Verify each segment can be written, closed, reopened and downloaded, including late card regions and the final filesystem close. [SD Association capacity classes](https://www.sdcard.org/developers/sd-standard-overview/capacity-sd-sdhc-sdxc-sduc/) |
| Reset and durability | Use controlled cuts with independent trigger/frame reference at start, after admission but before sync, at header/body and host row boundaries, during filesystem maintenance, at segment transitions and during each side's END. Exercise the SD-only power path and the shared acquisition cut independently on an approved bench fixture. Include near full media and resets around a counter boundary. After each reboot require unique run identity, an explicit per-medium last committed frame/ID and recovery of all complete committed records through the defined durable boundary. Later valid records must remain accessible. Report exact lost intervals from surviving checkpoints or external truth and mark the unknown tail when both sides lose their final evidence. |
| Endurance and data audit | After short bench runs pass, run for **30 real days** at the approved flight profiles, with periodic temperatures and simultaneous real provider traffic. Use 32 kS/s and the 10 events/s planning case where applicable, yielding 82,944,000,000 conversion periods and 25,920,000 offered events once dwell time at that rate is complete. Record rail conditions, resets, environmental range and all storage faults. Retrieve both media independently. Drive ground recovery using only the retrieved bytes, then reconcile against the independent trigger and exposure ledger. Pass with every loss classified, no silent ID or checksum mismatch, and all promised nominal events, scheduled baselines, temperatures and windows present. Publish physical per-medium bytes, latency distribution and peak RAM from that device. |

Recovery evidence should retain separate per-medium markers and packet counts, produced and committed frame watermarks, duplicate and corrupt records, per-reason dropped window ranges, and the stable identity of each boot. Verify that retry, file recovery and missing tail status survive reboot. The release decision depends on these measured values and the confirmed MicroLab allowance.

## Commands and reproduction

The source replay and helpers ran inside the private copy. The commands below show each script's argument vector. The longer scripts ran under a subprocess timeout of 60 to 300 s according to expected runtime. The default replay, independent cuts, durability controls, queue stress and independent decoder also passed together in a fresh confirmation directory. The nominal stream hashes and randomized summary digest reproduced. The private scripts and recordings were cleaned up. The self-contained excerpt below reproduces the main parser failures against a fresh private copy.

| Command | Test inputs |
| --- | --- |
| `/usr/bin/time -l python3 -B Firmware/replay.py` | Unmodified default replay, near full models, queue pauses and fault epochs 11, 12 and 21. |
| `python3 -B independent.py`, then `python3 -B independent.py cut_matrix corruption identity_cases rollovers` | A preserved rerun of the default data, signed rail fixtures, low entropy 72 B records and 1,563 B raw records. Run 71 for faults and run 76 for full-width trigger frames. Flips at card byte offsets 0, 4, 5, 9, 13, 21, 22, 23 and 27. |
| `python3 -B bit_sweep.py` | All 13,080 waveform bit flips and 2,520 alternate base64 character substitutions for a one event row. |
| `python3 -B durability.py` | Near full batch boundary, injected write refusal and I/O error, seed `0x06_20261130` for 768 independent trials, and independent bitwise ADC CRC. |
| `python3 -B stress.py` | Seed `0x1563_4320` for the 16,384 full entropy windows, seed `444` for encoded length samples, 32 KiB record cap and independent millisecond service model. |
| `/usr/bin/time -l python3 -B paced.py` | Run 82 with random seed `0x82da`, Two 180 s runs in separate directories, 32 KiB cap, desktop consumer pauses at milliseconds 70,000 through 74,999 and 150,000 through 154,999. |
| `/usr/bin/time -l python3 -B stream_month.py` | Run 83, seed `20261130`, 256 deterministic entropy vectors cycled over the 10/s schedule, assumed 80% capacity limits and hash sinks. |
| `python3 -B tail_bounds.py` | Run 91 shared boundary truncation on both media, run 92 restart anchor, and clean shutdown versus a killed process holding two pending events. |
| `python3 -B process_cut.py` and `python3 -B sector_provider.py` | Private child stop at eight write stages, one zeroed 512 B sector at every alignment, stale sector replacement, and a synthetic 20 row provider admission queue. |
| `python3 -B blind_audit.py` and `python3 -B repro.py` | Independent parsing of retrieved byte fixtures, and focused reproductions with three run 71 events. |
| `/usr/bin/time -l python3 -B recovery_memory.py N` | Separate processes over nominal prefixes with `N` of 5,400, 10,800, 21,600 and 43,200. |

Run the following in the private copy created under Fresh baseline. It generates its own three event fixture.

```sh
python3 -B - <<'PY'
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from Firmware import replay as r

run, rate, stop = 71, 32_000, 128_000
raw = bytes(1536)
anchor = r.START.pack(r.UTC_US, rate, 64, 32, 255)
hs = r.row(b"S", run, 1, anchor)
hz = r.row(b"Z", run, 5, r.END.pack(3, stop))
cs = r.block(3, run, 0, 0, anchor)
cz = r.block(4, run, 3, stop)
h = [r.row(b"E", run, i+1, r.EVENT.pack(i, i*rate, 0, 1, 0)) for i in (1, 2, 3)]
c = [r.block(2, run, i, i*rate, raw) for i in (1, 2, 3)]

with TemporaryDirectory(dir=Path.cwd()) as temp:
    hp, cp = [SimpleNamespace(path=Path(temp)/name) for name in ("host", "card")]

    def observe(host, card):
        hp.path.write_bytes(host)
        cp.path.write_bytes(card)
        return r.recover(hp, cp, lambda run, eid: (eid*rate, raw))

    normal_host = hs + b"".join(h) + hz
    normal_card = cs + b"".join(c) + cz
    assert len(observe(normal_host, normal_card).wave_ids) == 3

    groups = Counter()
    for n in range(len(h[1])+1):
        state = observe(hs + h[0] + h[1][:n] + h[2] + hz, normal_card)
        groups[(len(state.events), state.bad_rows)] += 1
    assert groups == {(2, 0): 14, (1, 1): 45, (3, 0): 1}
    print("direct provider append", dict(groups))

    state = observe(normal_host, normal_card[:-len(cz)])
    assert len(state.wave_ids) == 3 and state.ends == {run: (3, stop)}
    assert state.bad_blocks == 0
    print("missing card END, aggregate END", state.ends)

    state = observe(b"".join(h), b"".join(c))
    assert len(state.events) == len(state.wave_ids) == 3
    assert not state.starts and not state.ends
    print("both marker pairs missing, merged open-run rule sees", set(state.starts)-set(state.ends))

    malformed = r.block(2, run, 2, 2*rate, b"!")
    try:
        observe(normal_host, cs + c[0] + malformed + c[2] + cz)
    except ValueError as exc:
        print("valid CRC with a malformed RAW body aborts recovery", str(exc))
        assert [entry[2] for entry in r.scan_card(cp.path) if entry[0] == 2] == [1, 2, 3]
    else:
        raise AssertionError("malformed RAW body was accepted")
PY
```

The producer-first queue result is reproducible with 1,563 B per window, a 32,768 B FIFO, and arrivals at every 100 ms tick. Suppress service from millisecond 1,000 through 5,999. Admit or drop each arrival before processing the service tick. At 6,000 ms a 21st pending window would need 32,823 B. The 31 omitted IDs at 10/s are 31 through 61, and the surviving queue drains by 6,095 ms with one retirement every five milliseconds. The capacity calculations use decimal media bytes, 2,592,000 seconds and 160 charged bytes per provider row.
