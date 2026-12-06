# Burst logging

The old recorder stopped at frame 344,090 with 221 rows pending in the review’s 640,000 frame replay. The new recorder processed all 640,000 valid conversions in every uninterrupted case. A full provider queue reduces individual event detail. Acquisition still stops on a genuine ADC integrity fault.

## Recovered results

The input was the original four second simulated zero particle blank, repeated five times without resetting the trigger. All seven blank runs recovered 1,615 crossings on channels 0 through 7 in counts of 0, 385, 0, 395, 0, 420, 0 and 415. Including 20 external markers and one timed control gave 1,636 waveform requests. These are electronic threshold crossings in a noise simulation.

| Mode | Saved windows | Refused windows | Individual provider event rows omitted |
| --- | ---: | ---: | ---: |
| Unrestricted | 1,636 | 0 | 0 |
| Provider cache limited | 1,636 | 0 | 284 |
| Card stalled 5 s | 1,270 | 366 | 0 |
| Card stalled 7 s | 1,119 | 517 | 0 |
| Provider limited and card stalled 5 s | 1,270 | 366 | 797 |
| Provider limited and card stalled 7 s | 1,119 | 517 | 879 |
| Provider drain paused 10 s and card stalled 7 s | 1,119 | 517 | 1,020 |

All waveform refusals in this blank belonged to rear triggers. A separate run added 200 known upper pulses. All 200 counted, 50 per upper channel. Under the combined seven second stall it saved 1,250 of 1,836 requested windows. The 586 refusals comprised 521 rear, 59 upper and six externally marked requests. Priority buys time. A finite queue still fills.

The independent scorer regenerated the threshold and timing ledger from the input ADC samples. It compared counts on each medium, window IDs, trigger frames and every signed sample of each retrieved waveform. It checked individual loss IDs when available and reconciled their complement against the cumulative queue refusal totals. The interrupted write trial cut service at a short card write after frame 320,005 without flushing either medium. Both exports retained complete count snapshots through frame 288,000. The reader recovered 808 waveforms and reported the final interval as unknown.

## Reproduce

Run the following from V6 with the pinned provider library available. The destination must be new.

```sh
.tools/electrical/venv/bin/python -B 'Verification/Electrical/End to end/burst_replay.py' .tools/burst-repeat
```

The fixture uses the production trigger, window encoder, writer and recovery code with the ISS300 library’s 20 row cache. The driver drains that cache once per simulated second and pauses card service starting three seconds into the run. This models admission and stalls. Actual UART delivery, card latency, CPU scheduling, ADC launch timing and power are hardware measurements. The closing drain assumes the provider recovers. The interrupted case makes no such assumption. [Input and recovered totals](Evidence/Burst/results.json) · [Provider CSVs and card files](Evidence/Burst/Exports.zip)

## Real MicroLab

Before ordering, replay the input at 32 kS/s and 16 bits on the actual host with the team card on SPI1. Measure provider drain, card stalls, CPU and queue peaks, and retrieved bytes per day. Retrieve both media after congestion and an interrupted expendable run. The real provider storage quota and durable delivery remain open. After assembly, compare independently counted conversions and landing injections against the recovered counts and windows on one warm station while the actual card writes.
