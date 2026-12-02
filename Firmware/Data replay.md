# Thirty days of detector data

Run `python3 Firmware/replay.py` from V6. It creates two disposable files inside Firmware, reopens them for recovery and removes them on exit. The replay uses decimal capacities of 2 GB on MicroLab and 256 GB on the motherboard. The usable MicroLab quota is still a provider question.

### What survived

Over 30 virtual days the replay wrote and retrieved **43,200 events, 43,200 temperature sets and 43,200 waveform windows**. Each window carries 64 consecutive frames of all eight signed 24 bit channels, starting 32 frames before its trigger. The trigger time is the run UTC anchor plus the 64 bit frame index divided by 32,000. Recovery compared every sample, trigger frame, event ID and selected channel amplitude with the source. The provider file used 5,622,269 bytes and the waveform file used 34,764,472 bytes. The run exercised the full time span at one event per minute and the 2 ms windows around those events. It skipped conversion processing during the intervening quiet time.

Events use a run ID and event counter. Up to three events share a provider row with a packet sequence and CRC32. Separate rows hold the UTC anchor, temperatures, gaps and final count. Each waveform record has its own run, event ID, trigger frame, length and CRC32. This replay uses byte shuffled lossless DEFLATE with an uncompressed fallback. Every 17th synthetic window has high entropy. The mean stored record was 804.73 bytes and the maximum was 1,563. Compression on real dark data and the cost of running a codec on MicroLab remain open.

| Fault exercised | Recovery result |
| --- | --- |
| Missing DRDY index and a flipped bit in a 240 bit ADC frame | Found the first faulty conversion using an independent index or CCITT output CRC. Both windows were omitted and identified. |
| Interrupted host row and a silently dropped provider row | Two missing host IDs and two packet sequence gaps. The matching waveform IDs survived. |
| Interrupted waveform and separate CRC corruption | Both records rejected. Later intact records recovered after scanning to the next valid header. |
| Restart with repeated event numbers, missing final window, and separate abrupt power loss | Run IDs kept events distinct. Final count identified the lost last window. When both final counts were absent the replay identified an open tail. Its exact length is unknowable from those files. |
| Both cards nearly full | With 2,100 and 3,800 bytes initially free, 76 of 100 host events and 96 waveforms were missing. Reserved space let both final counts survive. |
| Waveform writer stalled for 0.1, 1 and 5 seconds at 10 events/s | A 32 KiB queue reached 770, 7,615 and 32,731 bytes. Ten windows were omitted in the five second stall. All 130 host event IDs survived, and each omitted window had a gap record. |

### Capacity and timing

At ten events/s for 30 days, batching three per row at a conservative 160 stored bytes per row uses **1.389 GB** for events, minute temperatures and run boundaries. A 20% reserve on the 2 GB host leaves another 211 MB for gaps, housekeeping and filesystem costs. This assumes the writer batches at that rate. Sending every event in its own 160 byte row would exceed 4.14 GB. The projected waveform total is **20.86 GB** for this synthetic mix and **40.52 GB** with raw fallback on every window. Both fit within 204.8 GB after a 20% card reserve. Continuous raw samples would occupy 1.99 TB. Event rate, real noise and the actual storage allocation determine flight capacity.

At 32 kS/s, one 240 bit frame arrives every 31.25 µs. The pinned provider build uses a 48 MHz peripheral clock. Divide by six for an 8 MHz transfer lasting 30.00 µs, leaving **1.25 µs** for select timing, launch jitter and gaps. The earlier 50 MHz peripheral assumption gives 2.45 µs. A 50 MHz core has about 1,563 cycles per conversion for all concurrent work. A 64 KiB DMA ring with ten 32 bit slots per frame covers 51.2 ms. A 100 ms pause in capture processing needs 128,000 bytes, and a five second pause needs 6.4 MB. The writer stall test keeps capture processing active and assumes one queued record can retire per 5 ms once the writer resumes. At ten events/s, five seconds of worst case windows alone need 78,150 bytes before queue management. Budget capture and writer buffers separately against the **linked** provider build. [Timing and pins](../Motherboard/Parts%20and%20interfaces.md#microlab) · [Provider queue audit](V5%20Host/MICROLAB-RULES-AUDIT-REAL-API-20261104.md) · [ADC framing and CRC, §8.3.12](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

### What needs a MicroLab

Measure DRDY to final clock, output CRC errors, dropped conversions, CPU and ring high water under simultaneous writes, temperature reads and provider service. Time compression and SDXC writes on the team’s Amazon Basics 256 GB card, including long stalls and nearly full media. Log 12 V input current, SD and ADC rails and trip recovery during startup and bursts. Interrupt power during real writes, restart with a persistent unique run ID, and compare retrieved provider rows against independent event and frame counts. Test flagging the final unknown exposure when both media lose power. The replay checks recovered byte streams. Filesystem ordering, stable run IDs across power loss, SD sector behavior, provider retention and durable acknowledgements need this hardware test.
