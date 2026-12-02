# SCLK-ROUTING-RULE, REVISION 3 (fw v4.15, lane W380, 2026-11-06): Rev 2 adopted  [v4.16 (W383): resistor window 33 .. 39 ohm, see the coupling paragraph]

**Decision (coordinator): the 33 ohm series resistor (existing 33R 1% 0402 line) at the MCU pad + TP8105 deleted + SCLK 12 mA. v4.15 implements it: `R45_SCLK_DRIVE_MA` defaults to 12, 8 is the alternative.**
The hardware rules S1-S5 below (Rev 2, section 4) are now ECO requirements for the main board (W374): S1 resistor pad <= 2 mm from MCU pin 18 with node A <= 3 mm; S2 TP8105 and its stub deleted; S3 longest path behind the resistor <= 65 mm single-path-equivalent; S4 ring check; S5 re-run the tools on the final routing.
**Firmware/hardware coupling:** the 12 mA default is valid only with the resistor fitted. `R45_BOARD_SCLK_RSERIES_OHM` (default 33) states what the board has; the default drive follows it (**v4.16: 33 .. 39 ohm -> 12 mA, else 8 mA**; v4.15 accepted any value >= 33 ohm: 47 / 100 / 1000 ohm compiled with the 12 mA default, W382 B4; 12 mA with a resistor outside 33 .. 39 ohm is a compile error, ctest `v416_sclk_12mA_with_*ohm_is_a_compile_error`; W382 read-back versus the resistor, 12 mA, DF40 10 mm: 33 ohm +4.72 ns, 47 ohm +4.09, 100 ohm +1.86, 150 ohm -0.27), 12 mA on a board without the resistor is a compile error, and the image records `g_hal_build_sclk_cfg` = (drive mA << 16) | ohm (0x000C0021). Ladder-versus-emulator closure: ctest `v415_sclk_series_resistor_rule_rev2_ladder_vs_pio_emulator` (worst read-back scenario reproduced by the PIO-program emulator to 0.01 ns at DF40 3/6/10 mm).

---

# SCLK-ROUTING-RULE, REVISION 2: FADC_SCLK with a 33 ohm series resistor at the MCU pad, TP8105 deleted (fw v4.14 folder, lane W380, 2026-11-06)

Rev 1 (no series resistor, single-node model) is kept below. **Rev 2 replaces its numbers where they differ**: Rev 2 uses a ladder model (below) in which the PIO samples the MCU pad node while the ADS131M08 sees the far end, which Rev 1's single-node model did not have.

## 1. Recommendation (coordinator question: 33 ohm existing line, 8 or 12 mA? 22 ohm?)

**33 ohm series resistor at the MCU pad + SCLK 12 mA** (`R45_SCLK_DRIVE_MA = 12`; ADC_CLK_MCU stays 8 mA behind its own 33 ohm). It is the only combination that passes EVERY worst case on the routed merged board at all three DF40 equivalents (3 / 6 / 10 mm), with the best read-back margin:

| combination, 'routed' topology (J7001 path 40.28 mm, J7002 path 15.84 mm, TP8105 stub deleted) | worst ring at the ADS pins, strong pad, linear / current-limited (V) | read-back margin (ns) | half-width slack (ns) | verdict |
|---|---|---|---|---|
| **12 mA, 33 ohm** DF40 3 / 6 / 10 mm | 0.227 / 0.259 / 0.294 ;  0.092 / 0.093 / 0.096 | **+5.13 / +4.95 / +4.75** | +5.36 / +5.24 / +5.11 | **PASS all** |
| 8 mA, 33 ohm  DF40 3 / 6 / 10 mm | 0.158 / 0.177 / 0.196 ;  0.060 / 0.073 / 0.085 | +4.62 / +4.41 / +4.29 | +4.46 / +4.42 / +4.34 | read-back misses +4.5 by up to 0.2 ns (positive) |
| 8 mA, 22 ohm  DF40 3 / 6 / 10 mm | 0.223 / 0.257 / 0.293 ;  0.068 / 0.092 / 0.115 | +5.00 / +4.79 / +5.00 | +4.55 / +4.59 / +4.47 | PASS all (new BOM line: 22 ohm) |
| 12 mA, 22 ohm | 0.402 / 0.427 / 0.452 linear | +5.79 / +5.09 / +4.89 | | fails linear ring |
| 8 mA, no resistor | **0.619 / 0.658 / 0.697** linear (clipped 0.15-0.19) | +5.55 / +5.45 / +4.61 | +4.73 / +4.61 / +4.46 | fails linear ring |
| 12 mA, no resistor | 1.04-1.10 linear | +6.20 / +6.40 / +6.29 | | fails |

22 ohm at 8 mA is NOT clearly better than 33 ohm at 12 mA (read-back +4.79 vs +4.95 at DF40 6 mm, half-width +4.6 vs +5.2, ring 0.257 vs 0.259), so the existing 33 ohm line is the choice. The cost of the choice: SCLK is the 12 mA pad again (IO sum 54 mA; W375 section 23 accepts 12 mA and 8 mA SCLK for crosstalk, with the series resistor the edge current into the net is lower, not higher). **This differs from v4p14's default (8 mA): a v4p15 folder with `R45_SCLK_DRIVE_MA = 12` default is needed later (the constant exists).**
The existing 33R 1% 0402 line is the BOM line of R8025 (HOST_DRDY on the 18:22 board) and R8101 (ADC_CLK_MCU): the new SCLK resistor is one more PLACEMENT of that line under a new reference designator, not a new line.

## 2. What changed in the model (why Rev 2 numbers differ from Rev 1)

Ladder (lumped, 1 ps RK4; `tools/sclk_series_r_model.py`, output `logs/sclk_series_r_model-rev2.txt`, `sclk_series_r_sens-rev2.txt`, `sclk_series_r_perpin-rev2.txt`): driver (R_out, optional current clip) - 4 nH bond - **node A (MCU pad: 3 pF pad + 1 pF land; the PIO samples GPIO14 HERE)** - Rs - trunk (0.4 nH/mm, 0.12 pF/mm) - junction - two branches (0.4 nH/mm x (main-board branch + DF40 equivalent + mezzanine)) - the two ADS131M pins (5 pF pin + 1 pF DF40 contact + 0.12 pF/mm). Topology 'routed' = the 18:22 board minus the TP8105 stub with an ASSUMED 12 mm common trunk (5 / 20 mm in the sensitivity); topology 'single path x' = both pins at the end of one x mm path (conservative).
- Pad: **strong** (R x 0.7; linear no clip, and current-limited clip = rated/0.7) for over/undershoot; **weak** (datasheet-maximum R, M1 linear and M2 rated-current clip, with the W378 25 mm mezzanine capacitance allowance) for the timing numbers.
- Read-back: the PIO sees node A cross the Schmitt trip (0.35 / 0.5 / 0.65 VDD); IN executes 3 cycles later (+0..1 cycle); each ADS131M08 launches DOUT when ITS pin crosses VIH or 50 %, tp(SCDO) 32 ns, DOUT flight back 6.5 ps/mm. Early margin = sample - DOUT valid, late margin = next DOUT change - sample; 1 ns input-path mismatch, 0.5 ns setup; worst over both chips, both driver models, all trips / references / DOUT-edge allowances. **A series resistor makes the far-end edge slower than node A's edge, which eats the early margin: that is the read-back cost shown above** (at the routed length, DF40 6 mm, 33 ohm costs 1.0 ns at 8 mA: +5.45 -> +4.41, and 1.45 ns at 12 mA: +6.40 -> +4.95).
- Half-width: at each ADS pin, high above VIH (0.8 VDD) and low below VIL (0.2 VDD) in a 40.69 ns half period, weak pad, minus tw(SCH/SCL) = 32 ns.
- Validation: Rev 2 reproduces Rev 1 where they should agree (no resistor, routed: read-back +5.45 vs Rev 1 +5.17 ns; half-width +4.61 vs +4.50 ns). It is MORE pessimistic than Rev 1 for ringing without a resistor (0.658 V vs 0.418 V linear): in the ladder the capacitance is spread along the path, so the far pin sees a smaller C behind the full inductance, and for long nets the PIO's early node-A edge (Rev 1 sampled the same node as the pin) costs read-back margin: **Rev 1's R1 (80 mm) is superseded: without a resistor the single-path read-back limit is 57 mm (8 mA), 85 mm (12 mA)**.

## 3. The per-pin numbers, recommended configuration (12 mA, 33 ohm, DF40 6 mm)

| | linear strong pad: over / under (V) | current-limited strong pad: over / under (V) |
|---|---|---|
| ADS131M pin of the J7001 chip (40.28 mm path) | 0.098 / 0.176 | 0.052 / 0.057 |
| ADS131M pin of the J7002 chip (15.84 mm path) | 0.139 / **0.259** | 0.070 / 0.093 |
| limit | 0.30 / 0.30 | 0.30 / 0.30 |

MCU pad (node A, driver side of the resistor) excursions <= 0.04 V over, <= 0.07 V under. Margin of the linear bound: 0.04 V at DF40 6 mm (0.006 V at DF40 10 mm). Pad-strength break-even (linear, 12 mA / 33 ohm): the 0.30 V limit is reached at R x 0.61 (a pad 64 % stronger than the datasheet bound); 8 mA / 33 ohm: R x 0.41; 8 mA / 22 ohm: R x 0.64. Trunk sensitivity (12 mA / 33 ohm, trunk 5 / 12 / 20 mm): ring 0.278 / 0.259 / 0.220 V, read-back +4.64 / +4.95 / +5.24 ns, half-width +4.93 / +5.24 / +5.63 ns - all pass; the J7002 chip (short branch, close to the junction) is both the worse ring case and the limiting read-back case (early margin; worst scenario: weak pad current-clipped, trip 0.35 VDD, VIH reference, DOUT edge 3 ns; correction of an earlier statement that named the J7001 chip as the timing case).

## 4. The rule (Rev 2, for 12 mA + 33 ohm; hard unless marked)

| # | rule | limit |
|---|---|---|
| **S1** | R_s = the existing 33R 1% 0402 line, one placement, **pad of R_s <= 2 mm from MCU pin 18**, node A (pin + land + stub before R_s) <= 3 mm of copper and nothing else on it | the PIO samples node A: any extra copper there is capacitance the PIO sees and the ADS pins do not |
| **S2** | delete TP8105 and its 35 mm stub; no test point on the SCLK net behind R_s (a 0.5 mm test leg is acceptable) | |
| **S3** | longest main-board path from R_s to a connector pin, single-path-equivalent (all SCLK copper behind R_s counted as in series) | **<= 65 mm** (read-back >= +4.5 ns at 12 mA / 33 ohm: limit 71 / 68 / 65 mm for DF40 3 / 6 / 10 mm); the routed 'two-branch' topology (40.28 / 15.84 mm) passes at +4.75 ns even at DF40 10 mm |
| **S4** | linear-model ring (strong pad) <= 0.30 V | met at the routed length for DF40 <= 10 mm (0.294 V at 10 mm: no spare margin; a longer common trunk helps, a shorter one hurts: trunk 5 mm 0.278 V at DF40 6 mm); no length limit found up to 160 mm for the single path |
| S5 | re-run `tools/sclk_series_r_model.py` and `tools/net_path_length.py` on the final routing | the trunk length (12 mm) is an assumption of this revision |

Maximum single-path length by configuration (read-back >= +4.5 ns is the binding criterion everywhere; ring limits in the 8 mA / 22 and 33 ohm and 12 mA / 33 ohm rows are > 160 mm): 8 mA: no R 57 / 57 / 58 mm, 22 ohm 47 / 48 / 49, **33 ohm 42 / 43 / 44** (DF40 10 / 6 / 3 mm); 12 mA: no R 85-88 (but the linear ring fails at every length), 22 ohm 76 / 78 / 79 (linear ring <= 56 / 68 / 75), **33 ohm 65 / 68 / 71**. At the old 80 mm limit 12 mA / 33 ohm gives +4.22 ns (fails 4.5, positive).

## 5. Caveats (for the verifier)

- Lumped ladder, not a transmission-line solver: the 40 mm trace delay (0.28 ns) is represented by the LC sections, DF40 + mezzanine transit and the DOUT return flight are added explicitly. A field-solver / SPICE check of the final routing is the proper closure; the bench scope check (BENCH-CONFIRM B2.4: both ADS pins, falling edge first, plus the MCU pad node) closes it physically.
- Assumed, not in any datasheet: DF40 pair 3 / 6 / 10 mm equivalent, ADS131M08 pin 5 pF, pad bond 4 nH / 3 pF, common trunk 12 mm, strong-pad factor 0.7 (the sensitivity runs go to 0.35), tp_min = 0.
- 33 ohm 1 % at 12 mA: the resistor dissipates microwatts; the CMOS drivers' VOH/VOL into the ADS131M08 (CMOS input) is unaffected at DC.
- Firmware: this rule needs `R45_SCLK_DRIVE_MA = 12` in the PIO read-back build; the v4p14 default is 8. Do not combine 8 mA with the resistor on the routed board without accepting read-back +4.1 .. +4.6 ns.

---

# REV 1 (superseded where it differs from Rev 2 above): FADC_SCLK net length for the 8 mA pad, no series resistor (fw v4.14, lane W380, 2026-11-06)

Owner-facing routing rule. Numbers from `tools/sclk_netlen_rule.py` (output `logs/sclk_netlen_rule-v4p14.txt`), checked by ctest `v414_sclk_netlen_rule_model_agrees_with_the_pio_emulator` against the cycle-accurate emulator of the PIO read-back (`tests/test_pio_rx.c --margin`). Net lengths measured with `tools/net_path_length.py` (`logs/net_path_length-boards.txt`).

## 1. The rule (main board, net FADC_SCLK = MCU U8003 pin 18 to J7001 pin 12, J7002 pin 12, and TP8105)

Lengths are KiCad copper (segments and arcs, vias 0 mm). The model adds a fixed **6 mm for the mated DF40 pair** (assumption: 4.0 mm stack height plus contact bodies; the Hirose sheet used gives no inductance) and the **half-mezzanine SCLK trace (2.83 mm measured on W376 `half_W376.kicad_pcb`, J7001.24 to U8110.19; allow 3.5 mm)** per half.

| # | rule | limit | status of the model that sets it |
|---|---|---|---|
| **R1** | total SCLK copper on the main board (every branch, stub and test-point leg) AND the longest MCU-pad-to-connector path, each | **<= 80 mm** | HARD. Read-back margin >= +4.5 ns (PIO sampler, pad at the datasheet-MAXIMUM output resistance = the weak corner, tp(SCDO) 32 ns, flight 6.5 ps/mm each way). At 80 mm: +4.50 ns (closed form), +4.52 ns (emulator). At 68.35 mm: +4.80 ns. |
| **R2a** | same lengths, undershoot / overshoot at the ADS131M08 pin <= 0.30 V, **pad 30 % stronger than the datasheet bound, current-limited driver model** | path <= 178 mm | not binding (R1 is tighter) |
| **R2b** | same, **linear (series-RLC) driver model**, pad 30 % stronger | **path <= 12.1 mm** | **cannot be met by any routing: the straight line from the MCU pad to J7001 is 30.15 mm.** At the geometric floor the linear model gives 0.40 V (current-limited 0.13 V); on the merged board as routed 0.42 V (0.14 V). |

**What the owner must do:** route to R1 (<= 80 mm total, aim <= 45 mm), with a single trunk to the two connectors; **remove the 35 mm TP8105 stub** of the 18:22 board (put the test point on the trunk end or on J7002's branch, leg <= 3 mm), because a hanging stub adds C (+4 pF) and a reflection point for nothing; keep the J7001 branch as short as the geometry allows (>= 30.15 mm). R2b is a model limit, not a routing limit: see section 3.

## 2. Where the boards are today (`logs/net_path_length-boards.txt`)

| board file (mtime) | SCLK copper total | MCU pad -> J7002 | MCU pad -> J7001 | MCU pad -> TP8105 |
|---|---|---|---|---|
| W338 `s4_fin` (the W379 basis) | 12.8 mm | (net as measured by W379, J7001 + J7002 + TP) | | |
| **W374 `final/e5_eco_for_W377.kicad_pcb` (Nov 6 18:22), the only routed-complete merged board** | **68.35 mm** | 15.84 mm | **40.28 mm** | 35.13 mm (stub) |
| W377 `final/W377_quadrant.kicad_pcb` (20:46) | 55.99 mm (J7002 branch stripped with the zone) | not routed | 40.28 mm | 35.13 mm |
| W374 `proj/f99e_telescope_B4.kicad_pcb` (21:06), `work/e8_r.kicad_pcb` (22:03) | 32.65 / 31.61 mm (re-routing in progress; J7001 and TP8105 not connected yet) | 15.84 mm | not routed | not routed |

On the 18:22 merged board: R1 passes (68.35 mm total, 40.28 mm path: read-back **+5.17 ns**, SCLK half-width +4.50 ns). R2b fails on the model (0.42 V). Any later board must be re-measured: `tools/net_path_length.py BOARD FADC_SCLK U8003.18 J7001.12 J7002.12 TP8105.1`, then `tools/sclk_netlen_rule.py` (the boards section is a hand-edited table of measured lengths).

## 3. Why R2b cannot be the routing rule, and what the choices are (owner decision; no series resistor is planned)

The linear driver model (a constant 26 ohm = 0.7 x 0.30 V / 8 mA into a 1.8 V step) draws 69 mA at the start of the edge from a pad rated 8 mA: W379 flagged it as the optimistic-edge, pessimistic-ringing envelope. The current-limited model (rated current x 1/0.7 clipped) is the other bracket; the real pad is between them. The datasheet bounds the pad output resistance only from above, so the strength of the real pad is unknown.

| lever | undershoot (linear / current-limited), merged board 40.28 / 68.35 mm | read-back margin | note |
|---|---|---|---|
| as routed, 8 mA, pad 30 % stronger | 0.418 V / 0.140 V | +5.17 ns | linear fails the 0.30 V limit, current-limited passes with 0.16 V |
| the linear model passes while the real pad is no more than 22 % stronger than the datasheet bound (R >= 0.82 x bound) | | | at the geometric floor 25 %; for the J7002 branch alone 37 % |
| 22 ohm series resistor at the MCU pad (one 0402, a part the plan does not have) | 0.038 V / 0.017 V | +4.88 ns | removes the question; costs 0.3 ns |
| 33 ohm | 0.000 V / 0.000 V | +4.73 ns | |
| SCLK at 4 mA | smaller | **+0.96 ns, fails R1's purpose** | not an option |
| bench scope check of undershoot at the ADC pin (BENCH-CONFIRM B2.4) | measures the real pad | | decides whether R2b is real |

Sensitivity of the R2b length limit (8 mA, linear model): pad R x 1.0 -> 68.6 mm, x 0.85 -> 33.4 mm, x 0.7 -> 12.1 mm, x 0.6 -> 2.4 mm; DF40 equivalent 3 / 6 / 10 mm -> 15.9 / 12.1 / 7.0 mm.

## 4. Assumptions behind the numbers (for the verifier)

- L = 4.0 nH (bond) + 0.4 nH/mm x (main-board path + 6 mm DF40 + 2.83 mm mezzanine); C = 3.0 (pad) + 0.5 (TP) + 2 x (5.0 ADS131M pin + 1.0 DF40 contact) + 0.12 pF/mm x (main-board total + 2 mezzanine traces). Undershoot uses the real mezzanine copper (small C: the worse case for ringing), the read-back margin the W378 25 mm allowance (large C: the worse case for edge speed). The anchor is W378/W379's: 12.8 mm net, 25 mm mezzanine -> 23 pF.
- ADS131M08 input capacitance (5 pF per pin) is not in its datasheet. DF40 contact inductance and capacitance are assumed.
- Read-back margin: W379 model (M1 linear / M2 datasheet-floor driver envelopes, Schmitt trip 0.35 / 0.5 / 0.65, DOUT edge 1.5 / 3 ns, VIH and 50 % references, 1 ns SCLK/DOUT path mismatch, tp(SCDO) 32 ns, tp_min 0 ns, capture setup 0.5 ns).
- `tools/sclk_netlen_check.py` (ctest) fails if the closed form and the emulator disagree by more than 0.15 ns at 12.8 / 40.28 / 68.35 / 80 mm (they agree to 0.01-0.04 ns).
