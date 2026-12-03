# Underside seal and station 1 spacing trial

Use the four station plate to try the wire seal at the released 18.30 mm spacing. Use the companion frame and fork to try 17.30 mm at station 1 with the same cap and tallest coupon. The local Fusion archive shows the second configuration assembled, including the formed leads, boards, original hardware and registered host. It is an editable direct solid comparison. The released Rev 3 archive remains the parametric reference. [Trial Fusion archive](Rev%203%20underside%20seal%20and%20station%201%20spacing%20trial.f3d) · [Rev 3 reference and fasteners](../../Rev%203/Fit%20record.md)

| Build on the bench | Parts to fit |
|---|---|
| Released comparison | Use the original frames, wire caps and flange forks at all four stations. |
| Printed seal at 18.30 mm | Replace each frame and lower wire cap with its numbered counterpart. Reuse the original forks. [Four station H2D plate](Print/Four%20station%20seals%20H2D%20PETG.3mf) |
| Printed seal at 17.30 mm | Substitute the short station 1 frame and fork as a pair. Keep stations 2, 3 and 4 at 18.30 mm. [Station 1 H2D plate](Print/Station%201%20spacing%20H2D%20PETG.3mf) |

Each assembled configuration has 29 prints. Use the same twelve M1.4 × 5 mm screws through the boards, twenty M2.5 × 6 mm mechanical screws, sixteen M2.5 nuts and four Ø4.0 × 4.0 mm keeper inserts. Station 4 retains both detectors and the empty coupon position. [Individual print models](Print/) · [Station 1 seal section and lead drawing](Station%201%20fit%20views.svg)

## Measured fit

The lower cap slides between two fixed shelves. The upper shelf overlaps the cap tongue by 1.29 mm and the middle shelf by 1.33 mm. Their nominal vertical gap is 0.20 mm and the gap to each side wall is 0.22 mm. The split bottom jaw follows both original insulated wires. The new relieved sections have a nominal Ø0.98 mm passage around the modeled Ø0.70 mm jackets. The tightest clearances over the complete wired route are **0.048 mm to the fixed frame and 0.085 mm to the cap**. Keep tape on the underside and outer shoulder for retention and secondary light sealing.

At station 1 the lower active face remains at Z 10.10 mm. The 15.50 mm square PP coupon stays on its ledges at Z 13.03 mm with its four 3.00 mm chamfers and 8.3785 mm thickness. The FDS100 header moves down to Z 24.00 mm and the modeled lower surface of the upper glass moves to Z 27.40 mm. Both windows face the lid. These datums compare package geometry. The buried die position and the optical response require independent evidence.

| Short station 1, nominal CAD | Measured result |
|---|---|
| Coupon top to upper metal package | 2.5915 mm |
| Coupon to bare leg surface, A / G / K | 0.5675 / 0.4175 / 0.5675 mm |
| Closest bare leg pair | 0.2990 mm between A and G |
| Each bare leg to the frame and upper cap | 0.120 mm minimum to each |
| Formed leg length through its solder tail, A / G / K | 22.41 / 28.17 / 22.87 mm from 38.1 mm stock |
| Leads in the straight 3.60 mm square active projection | Zero positive intersections |

Fusion reopened 29 prints with 98 registered host solids. The trial matched all 168 retained instrument bodies by name, bounds and volume. Across 78 installed and assembly checks at 890 poses there were zero overlaps above 0.0005 mm³. The checks cover cap travel, the tallest coupon, vertical fork entry, both tower strokes, the shutter, the 20 detector solder approaches and all 18 open interboard fillets. The registered board screen used 1,152 solids and verified 20 detector pad bores and 12 PCB mounts. Moving each sampled surface point of the 18 changed bodies out through the registered guide gave zero hits in 85,682 paths. [Measured evidence and artifact hashes](Evidence.json)

## Underside light

The test aimed rays upward from 221 positions under each exit at three sets of witness points. It included both insulated jackets and omitted the tape. The split lands are solid regions between and outside the wire mouths. The pocket targets sit behind the ceramic wire exits. Counts below are clear rays summed over the four stations.

| Geometry and cap position | Split lands, 18,564 paths | Wire mouths, 26,520 paths | Ceramic lead pockets, 47,736 paths |
|---|---:|---:|---:|
| Released, seated | 0 | 424 | 0 |
| Trial, seated | 0 | 36 | 0 |
| Released, cap displaced outward 0.20 mm | 6,096 | 3,364 | 0 |
| Trial, cap displaced outward 0.20 mm | 0 | 36 | 0 |
| Trial, frame and cap removed | 13,016 | 6,316 | 18,706 |

The 36 remaining paths reach the wire openings. The local pockets were already shaded in the seated reference. The comparison measures direct sight lines through the split. Reflections, printed layer gaps, transmission through PETG or wire insulation, electrical pickup and detector darkness remain physical measurements.

## H2D print and support removal

Both primary projects use black PETG, the 0.4 mm H2D nozzle and **0.16 mm throughout, including the first layer**. Bambu Studio reopened eight single manifold parts on the seal plate and two on the spacing plate. All ten embedded meshes matched the individual Fusion exports within 0.00001 mm per coordinate. The plates estimate 1 h 39 min and 9.94 g for the four station seals, and 40 min and 2.67 g for the station 1 pair. Both require support. [Six sections from the final G-code](H2D%20slice%20sections.svg)

The final variable width wall paths cover the sampled shelves, cap tongues, side walls and shortened fork finger. At 84 sampled solid or opening locations the saved object extrusion agreed with the intended geometry. The final object bead leaves at least 0.423 mm from each bottom jacket axis to plastic across the first four layers. The nominal jacket radius is 0.350 mm. Across 26 sampled layers per frame, the nearest bead to the Ø3.70 mm insert pilot axis ranged from 1.757 to 1.802 mm. The five frame meshes measured Ø3.663 to Ø3.692 mm across the sampled section. In the fork screw bore, eight layers gave 1.332 to 1.345 mm from the axis to the nearest bead. Check the printed pilot, screw and actual insert on the bench.

* Before fitting the wires, break the external tree trunks away from each frame. Support reaches the mouths of both fixed slots. Across the five frames, its conservative inward extent was at most 0.781 mm in the lower slot and 0.244 mm in the upper slot, measured from the end of the side walls. Enter through the open cap end and lift out those pieces. A Ø0.30 mm round pick had straight access along seven sampled lanes per slot. The smallest axis to part bead distance exceeded 0.349 mm. PETG adhesion and lip breakage still require a print.
* Look into both split jacket passages from the bottom. There is support on the **first layer only** in each frame half. Clear it from the open side with the cap off. The sliced cap slots, cap jacket passages, insert pilot and fork screw bore contained no support in the checked regions. Check each passage with sacrificial wire, and inspect both faces of the fork before using hardware.
* Dry slide each cleaned cap to its seat and back out without a wire. Repeat around two dummy jackets without pulling them. If a shelf cracks, the cap needs force, or the jacket snags, record the station and print lot and keep that part out of the wired trial.

## Bench sequence

1. **Prepare the print.** Keep each numbered frame with its cap. Record material, spool, printer, actual jacket diameter and coupon thickness. Clean the parts before installing electronics. Inspect the lips, both wire passages, support contact marks, insert pilot and screw seat under magnification. Cold fit sacrificial jacketed wire and the actual screw. Install a keeper insert in a sacrificial frame first and check seating, distortion and retention.
2. **Inspect all 18 board joints while the holder is open.** Use fabricated practice boards for hot work. Mount the boards with H1 through H8 and lower upright screws M1 and M2. Keep frames, both towers, shutter and upper restraint off. Align pin 1 at the nose. Tack both ends, check squareness and finish the row from the negative Y side. Photograph all 18 fillets straight on and obliquely. Inspect both wetted lands and adjacent gaps. Use the Rev 3 meter table, including the separate visual inspection of the nine common ground joints. Record actual iron and wick access before proceeding. [18 joint inspection sheet](../../Rev%203/Assembly.txt)
3. **Trial the lower exit off the boards.** Seat the FDS1010 window up with straight factory wires. Fit its keeper first, then support the ceramic terminations and form only the insulated portions into their separate guides. Slide the lower cap inward along X around the jackets. It enters toward decreasing X at stations 1 and 2, increasing X at 3 and 4. Inspect the bottom mouth and the full shoulder for seating. Mark each jacket at the shoulder. With a dummy package, gently move the free ends and photograph the marks and roots. Reject pinched insulation, cap lift, solder tail under a jaw or motion at the ceramic. Apply opaque tape over the bottom and outer shoulder and anchor the jackets there.
4. **Compare the two S1 frames on the same tallest coupon.** Start at 18.30 mm with the original fork. At 17.30 mm, seat the upper can by its keyed metal flange and lower the short fork vertically over the seated can. Drive the original M2.5 screw onto the hard stops. Check full nut seating, tip clearance and driver access. Support the flange and each leg outside the glass seal. Keep the first 1.25 mm of each leg straight. Form A, G and K separately to the original D11 pads 1, 2 and 3. The case leg loops around the active area. Dry fit tails before trimming. Feed the coupon in on both ledges, secure its four corners with the rail, then open and refit it. Check the guard to coupon clearance and the A to G gap under magnification. Record both heights from housing datums with a calibrated gauge and the accessible package dimensions. Keep measuring tools off both windows.
5. **Wire and close the cassette.** Use a spare joined board set or representative unsoldered legs for the reversible comparison. A soldered frame must stay supported until its leads have been freed. Feed the lower red wire to pad 1 and black to pad 2. Lock the frames, solder and photograph both faces. Leave upper caps off until detector fillets have been inspected. Rehearse the station 4 anode beside C301 and the station 1 guard beside the opposite frame with the real iron. Then fit the upper caps, lower each shell around both wired frames, lift it off and inspect for imprints, shifted wires and lifted tape. Refit the two shells, shutter and restraint, then try the full guide stroke with real hardware. Record coupon play, hardware seating, bridge deflection and any interference.
6. **Measure light leakage.** Verify a positive lamp response separately on each of the eight detectors before enclosure. With the cassette closed, fix temperature, bias, lamp position and readout settings. Expose one lower exit at a time with the other sites masked. Record covered, illuminated and covered intervals on all eight channels against an independent opaque cover. Compare the released and overlap configurations at 18.30 mm first. For a tape comparison, hold the cap fully seated without shading the illuminated area and check its witness marks before and after. Repeat with the final tape and with the card idle and writing. Then compare the two S1 spacings with the same seal and coupon. Record the signed change, repeatability, smallest resolvable change and capture IDs. Main owns acceptance of the optical result. [Closed cassette light procedure](../../Rev%203/Assembly.txt) · [Station 1 electrical capture conditions](../../../Verification/Electrical/Improvement%20review/Station%201%20bench.md)

## Reproducing the article

Use the two H2D projects linked in the build table. The [earlier slice](../../../Archive/Print%20trials/Four%20station%20seals%20earlier%20slice.3mf) uses 0.10 mm layers and a 0.20 mm first layer. Only the two named 0.16 mm projects and their ten individual parts are in the trial inventory. The later workshop check gives the solder order for stations 1 and 4 and repeat measurements against the saved print meshes. [Workshop check](../Stage%203/README.md)

From this directory, use the local Fusion desktop bridge, Blender and Bambu Studio. The first two commands import and close private local copies. The last command publishes the verified archive and evidence in this directory. The source reads the registered Rev 3 archive and writes its scratch data under `.work`.

```sh
python3 "../../Rev 1/Source/fusion_run.py" Source/build.py
python3 "../../Rev 1/Source/fusion_run.py" Source/check_fit.py
"/Applications/Blender.app/Contents/MacOS/Blender" -b --factory-startup --python-exit-code 1 --python Source/check_ports.py
python3 -B Source/slice_trial.py
python3 -B Source/check_prints.py
python3 -B Source/draw_trial.py
python3 -B Source/record.py
```
