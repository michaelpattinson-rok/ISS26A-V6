# V4 Revision D MicroLab pin and acquisition contract

30 October 2026. The current D design retains the 21 October logical map and uses **four FDS1010 LOWER channels and four FDS100 UPPER channels in four registered 2×2 stations**. This record supersedes the former single-bank/1×4 logical plan; the [checkpoint](../Runtime/Paired%202x2%20Revision%202026-10-20/Checkpoint/) preserves that history. Current D electrical closure is documented in the [full check](Revision%20D/Full%20Check.md); target acquisition remains unverified. This is an interface and acquisition specification; **no target firmware has been implemented or demonstrated**. Original MicroLab positions below are connector contacts, not processor package pins.

## Complete original-number host map

Direction is relative to the MicroLab experiment processor. ENABLE goes to that bank's protection/readiness logic. Other output controls pass through its bank-powered buffer. DOUT and BUSY return through that bank's separate host-powered buffer. ADC inputs/modes/DVDD are powered from its own bank 3V3, not HOST_3V3.

| Position | Host function | Assignment | Direction/default |
| ---: | --- | --- | --- |
| 1 | GP1 | LOWER_CONVST | Output, LOW before arm |
| 2 | GP0 | LOWER_SCLK | Output/PIO, LOW before arm |
| 3 | GP3 | LOWER_DOUT | Input/PIO |
| 4 | GP2 | LOWER_CS_N | Output/PIO, HIGH inactive |
| 5 | GP5 | LOWER_RESET | Output, HIGH asserted before enable; stable-rail reset required |
| 6 | GP4 | LOWER_BUSY | Input/PIO |
| 7 | GP7 | LOWER_ENABLE | Output, LOW default-off |
| 8 | GP6 | LOWER_CAL | Output, LOW except identified calibration |
| 9 | GP9 | UPPER_CONVST | Output, LOW before arm |
| 10 | GP8 | UPPER_SCLK | Output/PIO, LOW before arm |
| 11 | GP11 | UPPER_DOUT | Input/PIO; not ordinary SPI1 RX |
| 12 | GP10 | UPPER_CS_N | Output/PIO, HIGH inactive |
| 13 | GP13 | UPPER_RESET | Output, HIGH asserted before enable; stable-rail reset required |
| 14 | GP12 | UPPER_BUSY | Input/PIO |
| 15 | GP15 | UPPER_ENABLE | Output, LOW default-off |
| 16 | GP14 | UPPER_CAL | Output, LOW except identified calibration |
| 17 | Key | Complete male metal contact physically absent | No renumbering or retained pin stub |
| 18 | GND | Common coherent ground | Retained |
| 19 | Reserved SWDIO | Unconnected | No experiment use |
| 20 | Reserved USB DN | Unconnected | No experiment use |
| 21 | Reserved SWCLK | Unconnected | No experiment use |
| 22 | Reserved USB DP | Unconnected | No experiment use |
| 23 | GP26 | LOWER_BANK_HEALTH, native net L_READY | Digital input |
| 24 | GP27 | UPPER_BANK_HEALTH, native net U_READY | Digital input |
| 25 | GP28 / ADC2 | Lower detector-region thermistor, L_TEMP | Analog input |
| 26 | GP29 / ADC3 | Upper detector-region thermistor, U_TEMP | Analog input |
| 27 | HOST_3V3 | Host-domain digital supply/excitation | Common incoming rail |
| 28 | HOST_3V3 | Host-domain digital supply/excitation | Retained |
| 29 | GND | Common coherent ground | Retained |
| 30 | HOST_3V3 | Host-domain digital supply/excitation | Retained |
| 31 | GND | Common coherent ground | Retained |
| 32 | HOST_12V | Two independent protected input branches | Common incoming rail |
| 33 | HOST_12V | Same incoming rail | Retained |
| 34 | HOST_12V | Same incoming rail | Retained |

There are 34 original positions and 33 retained male conductors. Contact 18 and all numbering after missing 17 remain unchanged. Original socket/mating-plug views are mirrored. The provisional 87758-3416 edge-land construction, positive key, seating/wipe/stop, shoulders/rails and 1.2 mm review thickness remain received-fit HOLDs; this net table is not physical mating proof. The current hand-specified/source-crosschecked [34-position C host map](../Runtime/Revision%20C%20Completion%202026-10-21/Reports/Complete34PositionHostMapC.csv) and [detector landing/lead map](../Runtime/Revision%20C%20Completion%202026-10-21/Reports/DetectorLandingLeadMapC.csv) have34 and20 rows, respectively. Their audit carries the exact native/manifest snapshot and must be rebound after final freeze. The earlier [paired host map](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Paired%20Host%20Original%20Position%20Map.csv) preserves the unchanged assignment history. The former `MicroLab 34 Position Plan.csv` is historical revision-A material; these original-number assignments remain unchanged in revision C.

GP26/27 are now digital health inputs and GP29 is the upper thermistor. This deliberately removes the prior automatic 5VA/protected 12V rail-monitor and dedicated thermistor-reference assignments. Accessible input/analog/bias testpoints remain, but HEALTH is not a voltage measurement. Both thermistors have separate excitation/filter networks. `ADC ratio = (Vexc/Vref) × Rntc/(Rfixed+Rntc)` is ratiometric only if actual excitation/reference behavior supports it. Calibrate ADC transfer, both networks, self-heating and region-to-junction differences before claiming temperature accuracy.

## Separate ADC and detector wiring

Each bank owns an ADS8588SIPMR using internal reference, nominal ±5 V range, no initial oversampling and DOUTA only. ADS8584SIPM was explicitly assessed but is not fitted in this cheaper fallback. Its input 3/4 pin table differs; do not substitute it without native net changes and a new audit.

| Station | Condition | LOWER harness | UPPER harness | Each selected ADS8588S signal/return |
| --- | --- | --- | --- | --- |
| A | Printed PP | J11, LA | J21, UA | AIN1P pin49 /AIN1GND pin50 |
| B | HDPE sheet | J12, LB | J22, UB | AIN2P pin51 /AIN2GND pin52 |
| C | Empty control | J13, LC | J23, UC | AIN3P pin53 /AIN3GND pin54 |
| D | Printed HDPE | J14, LD | J24, UD | AIN4P pin55 /AIN4GND pin56 |

Lower detector landing pad 1 is ANODE and pad 2 BIAS/CATHODE. Upper pad 1 is ANODE, pad 2 BIAS/CATHODE and pad 3 CASE/GND. These are PCB harness numbers, not manufacturer TO-5 lead numbers. Independent anodes, CSA/feedback and bank calibration buses are mandatory. On each ADC, CONVSTA pin9/CONVSTB pin10 are tied within that bank; RESET pin11, SCLK pin12, CS pin13, BUSY pin14, FRSTDATA pin15 diagnostic and DOUTA pin24 remain distinct. Unused ADC input pairs 5–8 are grounded. The [full 64-pin ledger](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/ADS8588S%20Selected%20All%2064%20Package%20Pins.csv) and [complete native/source pin table](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Independent%20Complete%20Net%20Pin%20Table.csv) govern all supplies, grounds, reference, mode and unused pins; the short table is not a complete package audit.

After that frame's BUSY falling edge, read four complete DOUTA words/64 clocks, raise CS and finish before the next BUSY falling edge. The next BUSY falling edge resets the word pointer to channel 1, per the final TI design-team-supported [partial-read clarification](https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/632899/ads8588s-initiating-a-new-conversion-when-the-data-read-from-the-last-conversion-is-not-complete). Instrument FRSTDATA/channel-order qualification remains HOLD; FRSTDATA is not CRC. Do not quietly resume reading the discarded words or straddle conversion boundaries.

## Static host and timing feasibility

Inspected provider sources select RP2350A at 50 MHz, 512 KiB SRAM and 2 MiB flash; a 4 MiB linker declaration conflicts with boards.txt and needs received-host resolution. Pinned MicroLab library is `52a036f7cf72dc2f3862f81eed1dd43190096297`; board snapshot is `a1277666dfb80b9b7c7fad4063ce7d89ba495358`. These identities are source evidence, not a target build or refreshed upstream HEAD. Provider UART1/Serial2 uses internal GP20/21 at 500 kbaud; those processor GPIOs are distinct from reserved connector contacts 20/21. `beginDebugSerial()` uses GP0/1 and conflicts with the lower capture pins. Default SPI/Wire/Serial mappings cannot be assumed safe.

The proposed synchronized cadence is 100,000 paired frames/s. Four 16-bit words per bank mean **16 useful bytes per paired frame,1.6 MB/s** before padding. Each 64-clock read at 12.5 MHz takes 5.12 µs;3.9 µs conversion plus illustrative guards gives 9.13 µs of a 10 µs epoch. This is bus arithmetic, not a proven PIO program. 25 MHz violates the ADC's 50 ns minimum SCLK period. Buffer propagation, pad/synchronizer delay, exact sample phase, clock tolerance and framing need a complete target timing proof.

| Resource | Proposed allocation / required proof |
| --- | --- |
| PIO | Two bank state machines sharing one read program in a common block; verify 32-instruction ownership and whether a third coordination SM is required. No hardware-SPI pin assumption. |
| Synchronization | Restart/divider synchronization and one shared arm barrier, fixed common CONVST epochs, one 64-bit paired-frame identity. Proposed skew≤one 20 ns PIO tick and measured pad acceptance ≤100 ns are engineering targets, not results. |
| BUSY/framing faults | Bound both banks in the epoch. Late/missing BUSY, FIFO loss or divergence closes paired validity and coherently stops/rearms both, rather than stretching one loop. |
| DMA | At least four reserved channels for two capture chains; actual HAL/IRQ ownership may require more. Joined FIFO 8 words is only four bank frames, about 40 µs. |
| CPU | 500 total cycles/paired frame at 50 MHz for eight channels plus provider services. Proposed extraction ≤400 cycles average leaves 100; no target measurement establishes it. |
| SRAM | 128 KiB raw ring gives 81.92 ms; illustrative total 416 KiB leaves 96 KiB of 512 KiB. Real structures, stacks, library allocation and linked map must fit. |
| Services/storage | 500 kbaud payload limit ≈50 kB/s cannot export 1.6 MB/s raw. 30-day raw volume ≈4.1472 TB. Event/window reduction, bounded queues and retrieved reconciliation are mandatory. |

The [full host contract](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Paired%20Host%20Acquisition%20Contract.md) records ownership, concurrency, clocks and source hashes. Pin availability alone does not prove PIO/DMA/SRAM/CPU or provider-service feasibility.

## Observables, exposure and bounded storage

Retain eight independent singles, calibrated signed heights and defined finite-window integrals, plus upper-triggered lower waveforms even without lower threshold crossing. Counts are distinct from clean/invalid measurements. Track clipping, pileup, pretrigger eligibility, recovery, live/dead/raw-lost exposure, threshold/calibration/configuration/time identities and every rejection/admission/delivery state. Common faults and channel-local invalidity have separate consequences.

The candidate forced-lower waveform retains 32 signed 16-bit samples at frames n−8…n+23, with baseline from 64 eligible samples n−80…n−17. Store the exact baseline sum so reconstruction is reproducible. Its signed amplitude uses a fixed calibrated sample, linear template coefficient or signed integral; **never a maximum-of-noise estimator**. Each upper trigger also gets an explicit forced-lower signed height/integral summary without incrementing the lower singles count. Versioned window/delay calibration must account for distinct upper/lower shapes and threshold walk. Coincidence windows and approximately 2W·Rupper·Rlower accidental rates require actual rates, dead-time/correlation checks and time-shift controls. No event direction or coupon absorption claim follows from a raw upper-only event.

For a numerical transport-engineering example, distribute the proposed4 upper/s and8 lower/s uniformly across the four stations:1 upper/s and2 lower/s per station. At a ±50µs window, `2×50e−6×1×2 = 0.0002` accidentals/s per station, or17.28/day per station and69.12/day over four stations. A ±10µs window gives3.456/day per station and13.824/day total. These are independent, stationary Poisson arithmetic examples, not mission-rate or coincidence-efficiency forecasts. Actual station rates, exposure/dead time, clustering, drift and common faults require measured corrections and time-shift controls; reducing the window can also reject true events if calibrated channel delay, collection and shaping uncertainty are not resolved.


The proposed bounded formats are 92-byte records: up to three 24-byte measurement summaries plus 16-byte header/4-byteCRC, or one 32-sample lower waveform plus 24-byte identity/baseline header/4-byteCRC. Base64 is 124 characters; one-character topic plus comma gives 126, satisfying the inspected strict suffix length <128. The library has 20 topic slots and 20 cached rows; UART throughput is not durable storage throughput. At 4 upper +8 lower singles/s, four forced-lower summaries make 16 processed summaries: 6 batch rows +4 waveform rows +4 metadata rows=**14 rows/s**. With 12 data credits/s, `U + ceil((2U+L)/3) ≤12`; these are engineering scenarios, not mission rates. At 14 rows/s and 180 bytes/CSV row, 30 days is 6.53184 GB before overhead/quota uncertainty. Bursts, actual record sizes and sustainable retrieval remain HOLD.

`write()==true` is local admission. The inspected `flush()` clears after UART transmission without durable-SD acknowledgement; records remain unknown-delivery until retrieved reconciliation. Preserve produced, invalid, raw-lost, queue-rejected, library-admitted, unknown and retrieved totals. Avoid V3's consumptive `received(RUN)&&received(CFG)&&received(SEQ)` pattern: the later implementation needs an independently accumulated, sequence/session-associated coherent command snapshot, including stale/duplicate/reordered/reset cases.

**Whole-MicroLab power remains HOLD.** The provider's **4.2 W limit is for the entire MicroLab**, including its processor/camera/network/storage and experiment. Each retained44.2kΩ-programmed eFuse branch has a stated145–159mA limit: two high-end limits allow318mA or **3.816 W at12V**, leaving only **0.384 W** for the host and other loads. Thus these hardware limits do not guarantee whole-host compliance during simultaneous startup or faults. The revision-C96.6mA-per-bank downstream sizing scenario at5.992V and assumed75% efficiency implies **128.6mA at12V / about1.5435 W combined**, before host/protected-input overhead or omitted loads. It supersedes revision B's0.79–1.04W scenario; it is not a peak-current measurement or guaranteed efficiency. Do not change the eFuses/ILIM values without coupled startup/load evidence. The separate **284.2mV LP transient operating-margin HOLD** remains. [Source-traced prior current-limit/host allowance audit](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Power%20and%20Runtime%20Claim%20Audit.md).

## Power and admission contract

The actual native raw control defaults are R160/R1160 CONVST to GND, R161/R1161 SCLK to GND, R162/R1162 CS_N to HOST_3V3, R163/R1163 RESET to HOST_3V3 and R164/R1164 CAL to GND. With valid HOST_3V3, valid bank logic supply, host GPIOs high impedance and both 541 output enables grounded, the buffer therefore drives CS_N and RESET HIGH and CONVST/SCLK/CAL LOW. The ADC-side CS/RESET pull-ups provide passive defaults while the buffer is off; they are not the source of the powered raw-input defaults. No private bank supply is pulled onto a raw host GPIO. Before ENABLE rises, the later target firmware must explicitly preset CS_N and RESET HIGH and the other controls LOW, then wait for valid supplies and at least 50 ms of internal-reference recovery before issuing the stable-rail RESET pulse (HIGH ≥50 ns, then ≥25 µs from RESET falling to CONVST). Ramps, host reset, lost readiness and missing pretrigger history remain invalid exposure. This contract is not implemented firmware or a guarantee of glitch-free intermediate-voltage behavior.

Each ENABLE defaults LOW. Own eFuse/protected buck starts first; direct EN follows protected VIN; local Schmitt PG/FLT AND gates the analog LDO; bank digital 3V3 follows its own 5VA. HEALTH reports ENABLE AND buckPG AND eFuse nonfault only. Hold RESET before enabling and issue the stable-rail reset after settled supplies/reference. ADS8588S internal-reference recovery requires at least 50 ms before RESET, ≥50 ns RESET high and ≥25 µs from RESET falling to CONVST. A proposed 20-second baseline-qualification interval is not an RC-derived, thermal or particle-response requirement. Actual cathode filters are 10 kΩ/1 µF (10 ms); the conditional anode scenarios are 10.385 ms lower and 100.522 ms upper. Missing pretrigger history and any readiness fault close exposure/restart synchronization.

Zero-supply Ioff buffers, explicit defaults and local bank discharge bound specific conditions; they do not prove arbitrary intermediate-voltage behavior. The inherited digital TLV755/BAT54 and analog TPS7A20 collapse defects are replaced by private LP5912-3.3/LP5912-5.0 regulators and explicit0.1Ω output ESR. The64.9k/10k buck divider programs5.992V; only284.2mV static high-side operating allowance remains. Final waveforms, effective caps/ESR, reverse leakage/backfeed, reset and actual host load remain qualification HOLDs. HEALTH remains logical readiness, not measured analog regulation. [Current power analysis](../Runtime/Revision%20C%20Completion%202026-10-21/Reports/LP5%20Analog%20Collapse%20Repair%20Final.md).

No target firmware, physical tests, received fit, darkness/thermal/noise/particle response, sustainable target runtime, process acceptance or flight qualification is claimed. Current D native results are linked above. Its CAD pass and the intended default state contract do not establish physical acquisition or sustainable runtime.
