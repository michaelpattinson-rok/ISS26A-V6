# V4 Revision D PCB and components record

D1 is the FRONT hand P6KE18A at the unchanged holes. The two hand inductors remain BACK. TP1 and TP13 require access before cradle or host closure; TP9 is FRONT. Buck value text saying 5.5 V is stale; the 64.9 kΩ / 10 kΩ divider gives 5.992 V nominal.

Current electrical status: [Revision D full check](Revision%20D/Full%20Check.md). Saved and refilled DRC, schematic parity, both ERC scopes and saved ground pass. Published CAD and fitted values were unchanged by this check. Earlier C source audits below retain their original scope.

30 October 2026. **Revision D CAD checks complete; hardware and manufacturing qualification open.** Four upper FDS100 and four lower FDS1010 retain fixed 2×2 pairs. Original C and M1 projects are preserved; current D is separate.

Editable [project](Revision%20D/KiCad/V4PCB.kicad_pro), [schematic](Revision%20D/KiCad/V4PCB.kicad_sch), [board](Revision%20D/KiCad/V4PCB.kicad_pcb) and [manifest](Revision%20D/KiCad/V4%20Circuit%20Manifest.json) are independent regular files. Current population is **365 features:301 BACK factory placements/38MPN groups,14 hand,46 test points,four anchors,zeroDNI**. Manifest/native schedules control fitted identities; older component planning CSVs remain historical. Current [review inventories](Revision%20D/Review%20Inventories/) reconcile to D, without supplier rotation or process approval. Purchasing minima and delivered allowances are separate from fitted quantity.

## Selected architecture and geometry targets

One custom bottom board replaces MicroLab DEV1. MicroLab is the only programmable experiment processor. Each detector owns an entire OPA1656 package; its two amplifier sections serve only that photodiode. Each family owns its ADC, reference/bypass network, VMID buffer, eFuse, buck, analog and digital regulators, bias filtering and calibration bus. Only the host, incoming rails and coherent common ground are shared. Reusing an MPN across banks does not share an IC. There are no split-ground gaps or galvanic-isolation claims.

| Station | Condition | Lower / upper labels | Provisional active-area target, board x/y mm |
| --- | --- | --- | --- |
| A | Printed PP | LA / UA | 64, 12.5 |
| B | HDPE sheet | LB / UB | 83, 12.5 |
| C | Empty control | LC / UC | 64, 31.5 |
| D | Printed HDPE | LD / UD | 83, 31.5 |

The assumed reference material path is common opaque entry barrier → FDS100 package → coupon/empty position → FDS1010. This is an orientation assumption, not measured track direction; reverse and oblique tracks are modeled too. Active registration targets are distinct from harness-pad positions, body centers and released mechanical dimensions. The review board retains the original 20-edge shoulder outline within approximately 121×44 mm, four copper layers and a provisional 1.2 mm finished thickness. Current native anchor targets are (49,7), (49,37), (99,7), (99,37) mm. These supersede old 1×4 coordinates, remain physical-fit HOLDs and do not establish rails, tool or body clearance. See the [paired mechanical/transport review](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Paired%20Mechanical%20and%20Transport%20Review.md) and [datum schedule](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Paired%20Mechanical%20Datum%20Schedule.csv).

## Dedicated lower and upper analog channels

| Element per detector | LOWER FDS1010 | UPPER FDS100 |
| --- | --- | --- |
| Cathode bias | Own 10 kΩ/1 µF filtered nominal 5 V feed | Own 10 kΩ/1 µF filtered nominal 5 V feed |
| Anode DC return / coupling | 1 MΩ / 10 nF C0G | 10 MΩ / 10 nF C0G |
| CSA | Dedicated OPA1656, 2×10 MΩ series feedback and 2.2 pF C0G | Dedicated OPA1656, same selected feedback values |
| Shaper | 3.16 kΩ input, 100 kΩ feedback, 220 pF feedback | Same starting values, independently assessed |
| ADC output network | 47 Ω series / 1 nF C0G to common ground | Same selected network |
| Injection | 10 pF from LOWER CALBUS | 2.2 pF from UPPER CALBUS |
| Bank calibration attenuator | 330 kΩ / 1 kΩ | Three existing 10 MΩ resistors in parallel / 1 kΩ, nominal 3.333 MΩ /1 kΩ |

Each amplifier has local supply bypass. The OPA1656 SOIC-8 plan is explicit: 1 CSA output; 2 summing input; 3 bank VMID; 4 GND; 5 bank VMID; 6 shaper inverting input; 7 shaped output; 8 bank 5VA. Native feedback and compensation nets, not a block diagram, define the circuit. Detector landing convention is lower pad 1 ANODE/pad 2 BIAS-CATHODE; upper pad 1 ANODE/pad 2 BIAS-CATHODE/pad 3 CASE-GND. These harness pad numbers are not FDS100 TO-5 lead numbers; the manufacturer's bottom view and case identification remain assembly evidence requirements.

The upper AC branch was selected after comparing return resistance, capacitance/leakage and a DC-coupled alternative; it is not an unexplained copy. Its 10 MΩ return can increase leakage baseline/bias drops, pickup and recovery. FDS100 capacitance/leakage specified at 20 V are not asserted at 5 V. No higher-bias converter is fitted. The lower 10 ms cathode filter is distinct from the ideal lower 10.385 ms and upper 100.522 ms anode scenarios, which use explicitly assumed capacitances. The [analog decision](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Paired%20Analog%20Decision.md), [conditional transfer/noise calculations](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Paired%20Analog%20Scenarios.json) and [startup filter audit](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Startup%20Filter%20Report%20Audit.json) control the numerical assumptions. Finite-loop stability, surface leakage, input/harness capacitance, VMID noise, clipping/recovery and small-charge calibration remain qualification work.

## Separate ADCs and host interface

The requested ADS8584S was assessed, including exact tray ADS8584SIPM/C2861378. The selected cheaper review branch uses **two separate ADS8588SIPMR/C575544**, one exclusively per family. Each bank uses inputs 1–4 and grounds unused inputs 5–8. No spare ADC channel serves the other family. ADS8588S input 3/4 are pins 53/55, whereas ADS8584S uses 57/59; the packages are not silently interchanged.

Each bank reads the first four complete DOUTA words, 64 clocks, then raises CS before the next BUSY falling edge. TI's final design-team-supported [partial-read clarification](https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/632899/ads8588s-initiating-a-new-conversion-when-the-data-read-from-the-last-conversion-is-not-complete) states that the next BUSY falling edge resets the pointer to new channel 1. This is an explicit source-supported fallback with framing qualification HOLD, not a claim that the datasheet's full-channel examples are identical. FRSTDATA is instrument-accessible, not CRC. Both banks use internal reference, nominal ±5 V range and no oversampling initially. See [ADC rationale](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/ADS8588S%20Four%20Useful%20Word%20Alternative.md), [complete package-pin ledger](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/ADS8588S%20Selected%20All%2064%20Package%20Pins.csv) and the [current host plan](MicroLab%20Pin%20and%20Acquisition%20Plan.md).

**Whole-MicroLab power remains HOLD.** The provider's **4.2 W limit is for the entire MicroLab**, including its processor/camera/network/storage and experiment. Each retained44.2kΩ-programmed eFuse branch has a stated145–159mA limit: two high-end limits allow318mA or **3.816 W at12V**, leaving only **0.384 W** for the host and other loads. Thus these hardware limits do not guarantee whole-host compliance during simultaneous startup or faults. The revision-C96.6mA-per-bank downstream sizing scenario at5.992V and assumed75% efficiency implies **128.6mA at12V / about1.5435 W combined**, before host/protected-input overhead or omitted loads. It supersedes revision B's0.79–1.04W scenario; it is not a peak-current measurement or guaranteed efficiency. Do not change the eFuses/ILIM values without coupled startup/load evidence. The separate **284.2mV LP transient operating-margin HOLD** remains. [Source-traced prior current-limit/host allowance audit](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Power%20and%20Runtime%20Claim%20Audit.md).

## Bank-local power, health and shutdown

Each branch is HOST_12V → own TPS26624DRCR eFuse → own TPS62175DQCR buck → LP5912-5.0DRVR/C2761351 → explicit0.1Ω R271/R1271 → bank5VA. Its LP5912-3.3DRVR/C524780 feeds only that bank's private digital rail through explicit0.1Ω R270/R1270. Host-facing logic remains HOST_3V3. No analog IC serves both families.

The64.9kΩ/10kΩ divider sets5.992V. Calculated static input corners5.8421–6.2158V leave only **284.2mV** to the LP's6.5V operating maximum. The independent7V absolute rating is not operating allowance. Ripple/startup/load/line overshoot, actual thermal conditions and whole-MicroLab4.2W allocation remain qualification HOLDs. LP reverse protection has finite leakage; the150µA specified reverse-leakage case and1kΩ bleeder screen do not prove every intermediate ramp or arbitrary fault.

Analog connected output capacitance is7.7µF nominal/9.7405µF positive screen, with all OPA100nF and ADC1µF bypasses retained. Optional OPA bulk and the earlier extra regulator input/bulk capacitors were removed explicitly, not silently omitted. Local2.2µF input caps, distributed output capacitance and explicit ESR require DC-bias/age/temperature/transient validation. Native LP pin plan is1OUT,2NC,3PGunused,4EN,5GND,6IN,7EPGND. The analog EN retains its external10kΩ and internal smart pulldown.

One host ENABLE starts that bank's protected branch. Buck EN follows its protected VIN; Schmitt-conditioned PG/FLT/readiness logic gates analog LDO EN. The old delayed-EN network and both BAT54 clamps are absent. SN74LVC541A bank-powered buffers send controls; separate host-powered return buffers send DOUT/BUSY. Defined defaults, Ioff limits, reset/rearm and invalid ramp intervals remain in the host contract. HEALTH reports readiness logic, not analog regulation or detector health.

The common incoming FRONT hand P6KE18A replaces two parallel common-rail TVS devices; both bank eFuses remain independent. It does not establish arbitrary surge energy, reverse wiring, negative-pulse survival or source coordination. See [common-input TVS decision](../Runtime/Revision%20C%20Completion%202026-10-21/Reports/Common%20Input%20TVS%20Decision.md) and [current LP5 power analysis](../Runtime/Revision%20C%20Completion%202026-10-21/Reports/LP5%20Analog%20Collapse%20Repair%20Final.md). Earlier TLV755/TPS7A20 blocker reports preserve the reason for this change; those parts are not current selections.

## Layout, assembly and current verification status

Factory SMT is on BACK only. Fine-pitch ADC and hidden-pad power parts are factory fitted; detectors, accessible connector, suitable inductors/TVS and remote NTCs are team hand items. Keep the shortest practical low-capacitance summing/feedback paths, tight bypass/reference loops, continuous nearby returns and contained buck/clock routes. Do not add length-matching meanders or weaken clearances to claim completion. Local input plane exclusions need capacitance/stability analysis and cannot interrupt unrelated clock returns.

The PCB, detector bodies and harnesses need independent positive retention and tool access. The architecture uses permanently protected lower wells, indexed removable coupons and a retained removable upper bridge; no full upper FR4/copper plate is assumed across apertures. No mechanical CAD or physical qualification follows from electrical placement. Both detector families stay opaque-protected even unpowered. Initial later work uses inert dummies and an independent characterized light witness with positive controls. No internal LEDs or cooling are fitted. Two region thermistors do not establish eight detector junction temperatures or cooling below ambient.

**Revision D static closure is verified.** The current full check binds zero DRC/ERC violations, zero opens/parity differences, all 277 saved ground pads, component inventories and all 823 exported drill hits to the unchanged D board. One inherited 0.130 mm same net drill to R1002 pad gap remains a fabrication review item. Supplier mask, finish, stack, process and placement rotation acceptance remain open. Older C/B exports are preserved evidence and must not be used as D fabrication data. All local drill outputs remain NOT FOR ORDER.

## Physics, evidence and remaining decisions

The aim is calibrated singles, heights, finite integrals and paired/upper-triggered lower measurements under matched material exposures. Upper/lower areas, package material, separation, angular acceptance, detector mismatch, field variation, drift and thresholds must be included. An upper-only event is not automatically coupon absorption; injection is not particle-efficiency calibration. Do not promise particle identification, deposited energy, astronaut dose, attenuation coefficients or general shielding effectiveness.

V3's illustrative 0.4765 fC/3.38 mV signal versus 5.70–17.09 mV modeled RMS is conditional borrowed evidence, not measured V4 performance. More gain, more ADC bits or adding upper detectors does not fix input SNR. FDS1010 Rev J is optical/electrical evidence; its 0.6 mm drawing dimension is ceramic, not sensitive silicon thickness. Material basis, rates/statistical power, small-charge population, actual host runtime and received interface remain unresolved. The [measurement/acceptance basis](../Runtime/Paired%202x2%20Revision%202026-10-20/Reports/Measurement%20Basis%20and%20Acceptance.md) distinguishes proposed engineering criteria from user-selected science requirements.

V1 FDS v61f/f97E/uncooled129 provides source-only JFET/composite/servo, assembly and mechanical evidence. Its additional processor, larger/two-sided design and later SiPM/lithium direction are not adopted. V3 G and its reconciled/specialist audits provide source-only pin, analog, connector and failure lessons; no historical design is accepted wholesale. The current [cost plan](../07%20Budget%20and%20Procurement/JLCPCB%20Cost%20Plan.md) carries a conditional $1397.4994 with the $100 reserve retained once. Delivered total remains unknown; the earlier C $1398.43 figure is historical. No refreshed quote or delivered budget pass follows from this review. Continue only local review work within current scope; no firmware implementation, physical tests, supplier contact/upload/order or new external action is implied.
