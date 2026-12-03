# One detector pair on the bench

Use station 1, FDS100 on ADC 0 and FDS1010 on ADC 1. Cast the remaining channels as witnesses. Keep a second clean pair for comparison. Use this sheet once per build and retain the raw data with its settings.

### Assemble

1. Solder and rework the [practice pair](../Joint%20coupon/README.md). Check all 18 end to end and all 153 distinct adjacent or nonadjacent pin pairs for isolation on this isolated coupon. Record resistance with the lead resistance removed. On the instrument the nine even contacts intentionally share ground.
2. Print the three STL files here in black PETG in their supplied orientations. The separate bench hood covers the assembled host or upright fixture under test. After the cable baffle there is a nominal 161.2 × 83.2 mm rectangle on the tray. Rest the electronics on their insulating fixture. Route the cable around the end of the internal fence, seat the inverted hood over the tray and tape the cord slots and seam. Measure darkness against a second opaque enclosure. Replace a leaking cover before measuring noise.
3. Rehearse on scrap leads. On the forming gauge the three grooves are on 2.00 mm centers for the FDS100 tails. The two grooves at the indexed end are on 2.54 mm centers for the FDS1010 tails. The 2.10 mm post gives a nominal 1.40 mm centerline bend with a 0.70 mm jacket. Check the printed pitch, post diameter and actual wire jacket with calipers. The bend is a CAD assumption. Support the free wire on both sides of a bend. Form outside the package seal, release the tails through the open top and trial the real board holes without force. Confirm the upper tab and A/G/K against the underside drawing, and the lower red anode against pad 1. The gauge sets tail spacing. Set three dimensional reach and trim with the detector seated window up in its own Rev 3 frame. [Current lead routes and cap sequence](../../Rev%203/Fit%20record.md#assembly)
4. Check the upper board on the [18 contact fixture](../Bench%20fixture.md) before joining the full assembly. Verify current limited startup, warm first stage headroom before the blocking capacitor, both lower lead connections and the three temperature readings. For acquisition, install the completed card in MicroLab, log its configuration and place the closed assembly under the hood.

The three supplied meshes each passed closed solid checks. On the H2D, the sliced PETG plate contained extrusion for all three parts, 619 layers, no support extrusion and an estimated 11 h 58 min. Print tolerances and optical opacity still need measurement.

While each window is accessible, record a repeatable, unsaturated response to a weak light transition. Keep the detector ID, channel, lamp setting, readout settings and capture ID. Use this positive control when comparing the closed cassette with an independent opaque cover. The Rev 3 bench sequence covers the lower wire exits, shutter, adjacent chambers and both towers. [Closed station inspection](../../Rev%203/Assembly.txt)

### Inject and measure

Use a removable, shielded injection capacitor at the existing detector terminal in a sacrificial or accessible assembly. Keep common CAL quiet. Inject one station at a time, remove the fixture and clean before recording the final dark baseline. Use a calibrated step source, measure the attenuated step at the source end, and characterize the effective injection capacitance including the fixture stray on a dummy of the same geometry. With 1.00 pF effective capacitance a 0.500 mV step injects nominally 0.500 fC. Record capacitance, step, uncertainty, polarity and evidence for the charge calibration. Finite input voltage affects transferred charge. Cross check at a larger charge with a calibrated charge amplifier. Compare dark RMS before and after attaching the fixture. Do not use a scope probe at a summing node.

Trigger the source independently of the ADC and save its time reference. Separate the rising and falling steps by more than the measured recovery time. Sweep both polarities and 0, 0.25, 0.5, 1 and 5 fC across sample phases. Fix the trigger threshold and coincidence window using a separate training interval. Count emission times, threshold crossings in the matching windows and accidental matches in shifted windows. Save signed waveforms even when no trigger fires. Repeat with card idle, sustained writes and timed write bursts at comparable sensor temperature. Run a disconnected source control and exercise common CAL separately.

| Run record | Enter measured values |
| --- | --- |
| Build, detector serials, station, date, operator | |
| Bias, upper output, three temperatures, warmup and supply current | |
| ADC gain, sample rate, SPI clock, filter, firmware ID, card and lot | |
| Injection capacitor and uncertainty, step and uncertainty, charge, timing | |
| SD condition, trigger threshold, window, source count, matched / shifted count | |
| Channel signed peak and RMS, efficiency and 95% binomial interval | |
| Dark live seconds, dark triggers and rate per hour, neighbor coincidences | |
| CRC errors, missing frames, writing timestamps, clipping and recovery | |
| Raw capture path, light level, fit, lead or tape observations | |

Aim for at least 1,000 independently timed injections per decision point. Report matched / injected and the accidental fraction separately. For zero dark triggers in T live hours the one sided 95% Poisson upper rate is about 3/T per hour. Start with one hour per SD state and extend to resolve the experiment's false rate. Compare the fitted thresholds against the measured efficiency curves. Bench measurements, detector lot, physical opacity and actual EMI are pending.
