# V6 work plan

Four FDS100 and FDS1010 pairs share one ADC. MicroLab keeps events and three temperatures. The 256 GB card keeps selected waveforms. The detectors equip one instrument. Reserve the second board pair for dummy loads, rework and component trials. [Signal path](Motherboard/Parts%20and%20interfaces.md) · [Inventory](AlreadyHaveParts.txt) · [Build and science findings](Verification/Results/Build%20and%20science%20review.md)

## PCB freeze decision

Retain the checked board layouts. Factory placement is on the motherboard front and upright back. The 14 hand fitted upright SMT parts stay on the front. Keep the measured input routes, guarded feedback and 18 land seam. The remaining release decisions are supplier acceptance, host fit and first article performance.

## Remaining work

### 1. Define the result before ordering

Measure signed rear charge when the upper diode fires. Set acceptable bias, uncertainty and false counts per live hour before unblinding. Characterize independent rear detection at 0.5 fC. For a material transmission claim, agree on the smallest meaningful difference and identify a calibrated exposure or validated transport model. A particle reference should cover tracks that miss the upper diode. Electrical injection cannot reveal those tracks. [Detector geometry and sensitivity](Verification/Results/Build%20and%20science%20review.md#what-the-detectors-can-measure)

Use the [coupled exposure and blank controls](Interference%20Physics%20Simulations/README.md) to test the analysis. Replace assumed collection depth, shielding and pickup with measurements before interpreting a material difference.

### 2. Verify recovery on the real MicroLab

Replay the matched noisy blank on the actual MicroLab and team card at 32 kS/s and 16 bits. Reconcile count snapshots and waveform losses on both retrieved media, then measure bytes per day including the new snapshots. Check the provider quota before adopting the 30 day mode. [Burst acceptance evidence](Verification/Electrical/End%20to%20end/Burst%20logging.md)

The ground reader recovered the simulated month from the MicroLab CSV and card segments alone. It preserves source locations, signed samples and conflicting records. A pair needs two crossings at the same station, a calibrated interval and evidence covering both sides. Marker only windows and events on different stations passed separate regressions. Older waveforms without trigger evidence retain an unknown cause. [Recovery and commands](Firmware/Recovery.md)

On the host, acquire known crossings and control windows, then restart, move the clock back and interrupt a write on expendable media. Retrieve the untouched provider CSV, all waveform segments and the companion index. Have the reader use only those exports. Score the result against the separate pulser and conversion counts. Check anchor timing, actual delivered bytes, lost records and the last supported frame after interruption. [Capture formats and controls](Firmware/Capture/README.md)

### 3. Prove the connector, joint and cassette fit

Rehearse assembly using the [populated board replicas and PLA cassette](Mechanical/Fit/Board%20replicas/README.md). Record the actual screw fit and access on the workshop sheet.

The [22 mm FR4 nose coupon](Mechanical/Fit/Stage%203/Host%20nose%20coupon.kicad_pcb) reproduces the production outline and all 34 lands over that length. Fit the actual plug in the unpowered MicroLab. Check the absent pin 17, ground 18 and reserved pins 19 through 22. Use a full length card to check guide travel, cap clearance and retention. Try card removal with a mounted J4 sample. If the straight plug fails, trial the provider’s right angle mate.

Compare the 1.80 and 2.30 mm seam lands on isolated coupons. Measure all 18 connections and 153 unlike pairs before and after rework. Solder the open joint first. With dummy detectors, install stations 1 and 4 before 2 and 3 to reach the upper leads from the opposite face. Rehearse later wick access at seam pins 1, 3 and 16. At 18.30 mm, check the actual M1.4 and M2.5 hardware, slot, tallest coupon, formed leads and jackets after reopening. [Fit results](Mechanical/Fit/Stage%203/README.md) · [Workshop sheet](Mechanical/Fit/Stage%203/Workshop%20sheet.md)

### 4. Clear the board order

Confirm provider limits for sustained and burst power, storage, restart and retention. Resolve eight motherboard and two upright sourcing lines. Obtain marked factory plots for the twenty component pad holes requiring fill and copper caps, J4 edge clearance, panel tabs and placement on each assembly face. Agree cleaning, concealed joint inspection and the delivered price. Resolve F1 applicability for an ISS build. The order for five of each board with two populated pairs needs owner approval. [Supplier review](Verification/Factory%20review/Supplier%20review.md) · [Build budget](Motherboard/Build%20budget.txt)

Before boards arrive, measure dark current and capacitance on all four owned FDS1010s at the bias each will see. Record each ID and temperature in the [loose diode sheet](Verification/Electrical/Rear%20sensitivity/Loose%20diodes.csv) and replay the four measured pairs together with `measured_diodes.py`. [Loose detector procedure](Verification/Electrical/Rear%20sensitivity/README.md#measure-the-four-loose-fds1010s)

### 5. Measure one warm, closed station

Inspect all 18 fillets. Check the rails with limited current and dummy loads before fitting the station 1 detectors. Start at 4 kS/s and 16 bits. Compare 16 and 32 kS/s for weak pulses while counting missed conversions. Compare idle, real card writes, dummy current pulses and writer stalls at steady supply. Measure input current, socket VDD, oscillator AVDD, 5 V, BIAS, VMID, leakage and upper amplifier headroom before AC coupling. [Pickup map](Verification/Electrical/Improvement%20review/Station%201%20bench.md#where-to-check-for-pickup)

Inject at individual detector landings since common CAL bypasses the lower coupling capacitor. Record the actual pulse and optional GP29 timing marker together. Randomize zero, upper only and signed rear pulses across sample phase. Keep all eight channels, including misses and negative estimates. Compare simultaneous and time shifted controls, cold and warm leakage, crosstalk and overload recovery. Confirm each exposed diode responds to the lamp. Test each closed seam against an opaque cover at matched temperature, idle and writing. Repeat after retaping. [Station 1 bench procedure](Verification/Electrical/Improvement%20review/Station%201%20bench.md)

### 6. Change the feature the measurement identifies

| Observation | First trial |
| --- | --- |
| Rear error follows BIAS during writes | Compare R409 at 100 Ω, 1 kΩ, then 100 Ω again. Check settling, warm bias and all channels. |
| Rear error follows VMID | Separately compare C53 at 1 µF and 4.7 µF effective. Check startup, ringing and charge uncertainty. |
| Writes trip the supply or depress card VDD | Check card enable timing and the SD regulator under load. Retest startup and uninterrupted capture within the provider allowance. |
| Pickup follows a lead or return | Check cleanliness and support, then trial a shorter path or local shielding. Keep probe stubs off detector inputs. |
| Light enters a wire exit | Compare original and overlapping caps at 18.30 mm in black PETG, with the same tape. Retest seated, displaced and reopened. |
| Pair exposure is too low at 18.30 mm | Trial 17.30 mm at station 1 only. CAD predicts 10.6% more ideal acceptance and 0.42 mm lead clearance to the tallest coupon. Repeat fit, darkness and exposure measurements. |

Use the [write source comparisons](Verification/Electrical/End%20to%20end/Write%20interference.md) to select the first bench trial. Sweep independently tagged witnesses across the measured blind interval after both polarities and real writes while counting conversions. Use the fixture results to select spacings and agree the allowed blind interval and false rate. Preserve the hardware and firmware revision in each run. [Rearm results](Verification/Electrical/End%20to%20end/Closeout.md#trigger-rearm) Retain the fitted gain. If detector noise dominates, report the measured rear threshold and signed charge uncertainty at upper tags. Adopt one change at a time if its benefit exceeds uncertainty and preserves headroom, access and live time. Repeat KiCad, fabrication and assembled fit checks for any revised board interface. [Bias and recovery studies](Verification/Electrical/Transient%20regressions/Results.md) · [Seal and spacing trials](Mechanical/Fit/Underside%20seal%20and%20spacing/README.md)

Use the [closed cassette simulation plan](Verification/Electrical/Cassette%20simulation.md) to connect trace coupling and particle energy deposits to the two recovered exports.

### 7. Qualify all four stations and the 30 day run

Verify all eight landings and dark seals. Calibrate three temperatures. Run every station empty and with the same reference coupon, then blind a coupon swap under matched exposure. Freeze analysis cuts on separate training data. Record detector IDs, coupon dimensions, package spacing, source revision and live time by station and interval. Check whether the effect follows the coupon. [Exposure calculation](Verification/paired_exposure.py)

Compare 16 and 24 bit capture through 32 kS/s at matched gain and rate. Count conversions independently and vary the injected pulses during provider traffic and card writes. Measure timing margin, peak queue occupancy, worst stall and bytes retrieved from each medium. Interrupt expendable runs and recover both exports blind. Select a mode with positive timing and 30 day storage margin. Begin endurance once recorded losses, unknown intervals and usable exposure meet the agreed limits. [MicroLab timing and analysis](Firmware/README.md) · [ADC recovery after a pause](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=40)
