# R11 access and routing trial

**Keep production R11 at (163.0, 107.3) mm.** The separate routed candidate improves one loaded iron path at pin 1. It introduces four conflicts with the recorded initial soldering approaches and adds two through vias to the station 1 lower shaper’s inverting node. The production board has a straight first assembly approach worth rehearsing on the coupon.

For initial soldering, support the upright in the shared lower holder with the towers, optical frames, shutter and upper restraint off. At all 18 nominal contacts, a straight approach at **26° elevation and 0° yaw** cleared the modeled hardware, both PCB cores, adjacent maximum solder fillet allowances and the fitted electronics. The lowest motherboard package margin was **0.640 mm on production** at pin 6 beside R601 and **0.202 mm on the candidate** at pins 2 and 3 beside R11. Rehearse all 18 with the actual tip and a separately held braid, then check wetting of both faces and inspect adjacent joints. [Coupon procedure](../../Mechanical/Fit/Joint%20coupon/README.md)

## Loaded rework

The shutter was removed for these checks. Both towers, installed frames, hardware, sensors, formed leads and nominal neighboring fillets remained in the model. Each row below cleared those objects along the sampled withdrawals. The table gives the limiting motherboard package and signed radial margin in millimetres. A negative value puts the inflated iron inside the corresponding package’s courtyard and height allowance.

| Pin | Elevation, yaw | Production | Routed candidate |
| --- | --- | --- | --- |
| 1 | 16.5°, 0° | +0.00095, R11 | +0.323, R604. R11 itself clears by +0.447 |
| 1 | 16°, 0° | −0.046, R11 | +0.260, R604 |
| 3 | 15°, −12° | −0.545, U11 | −0.545, U11 |
| 16 | 15°, +12° | −0.253, U13 | −0.253, U13 |

The production pin 1 result is below ordinary placement or hand tool tolerance. Test loaded rework at pins 1, 3 and 16 before committing detector leads. If the available tip, wick or viewing angle cannot reach them, test a disassembly sequence with the leads supported. The loaded shutter obstructed every inherited approach.

## All 18 recorded directions

Angles are elevation/yaw in degrees, in the installed cassette frame. Each paired number gives the limiting motherboard package margin in mm for production / candidate. The adjacent column lists contacts with other modeled bodies over the withdrawal samples, with the target joint’s own fillet excluded. The eight staged fillet contacts assume that the neighboring joint has already been built to the full rectangular solder allowance. The straight 26° check above included these same allowances.

| Pin | Initial angle | PCB margin | Initial assembly contact | Loaded angle | PCB margin | Loaded contact with shutter out |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 18/36 | +0.155 / −0.110 | fillet 2 | 16/−12 | +0.020 / +0.359 | frame 1, keeper screw and insert 1 |
| 2 | 19/−8 | +0.247 / −0.181 | clear | 16.5/−8 | +0.010 / −0.323 | frame 1, tower 1 |
| 3 | 19/−20 | +0.307 / −0.163 | fillet 2 | 15.5/−19 | −0.046 / −0.387 | fillet 2, frame 1, keeper screw and insert 1, tower 1 |
| 4 | 18/−28 | +0.143 / −0.179 | fillet 3 | 15.5/19 | −0.052 / −0.052 | fillet 5, tower 1 |
| 5 | 20/8 | +0.178 / +0.178 | clear | 16.5/6 | −0.074 / −0.074 | clear |
| 6 | 20/0 | +0.157 / +0.157 | clear | 16.75/8 | −0.099 / −0.099 | tower 1 |
| 7 | 20/−16 | +0.199 / +0.199 | clear | 17/0 | −0.087 / −0.087 | tower 1 |
| 8 | 20/−16 | +0.199 / +0.199 | clear | 16.5/−10 | −0.115 / −0.115 | tower 1 |
| 9 | 19/−24 | +0.186 / +0.186 | fillet 8 | 15.25/−20 | −0.054 / −0.054 | fillet 8, tower 1 |
| 10 | 19/24 | +0.313 / +0.313 | fillet 11 | 14/20 | −0.395 / −0.395 | fillet 11 |
| 11 | 20/12 | +0.278 / +0.278 | clear | 16.25/13 | −0.140 / −0.140 | tower 1 |
| 12 | 20/12 | +0.272 / +0.272 | clear | 16.75/6 | −0.102 / −0.102 | tower 1 |
| 13 | 20/12 | +0.272 / +0.272 | clear | 16.75/−7 | −0.099 / −0.099 | tower 1 |
| 14 | 20/−12 | +0.272 / +0.272 | clear | 17/0 | −0.076 / −0.076 | tower 1 |
| 15 | 18/28 | +0.177 / +0.177 | fillet 16 | 17/0 | −0.080 / −0.080 | tower 1 |
| 16 | 18/20 | +0.481 / +0.481 | fillet 17 | 15/20 | +0.284 / +0.284 | fillet 17, frame 3, keeper screw and insert 3 |
| 17 | 20/4 | +0.506 / +0.506 | clear | 16.5/4 | +0.064 / +0.064 | clear |
| 18 | 19/−20 | +0.367 / +0.367 | fillet 17 | 16.5/−4 | +0.185 / +0.185 | clear |

The four new negative initial margins all belong to relocated R11. The old loaded direction at pin 2 also changes from +0.010 mm to −0.323 mm, and at pin 3 from −0.046 mm to −0.387 mm. Some loaded tower contacts are grazing. The intersection screen records contact and gives the same classification for grazing and deeper interference. Earlier independent Boolean tests quantified several of the larger frame contacts and the sensitivity to tip radius. [Mechanical comparison](../Engineering%20studies/07%20Mechanical%20fit%20and%20assembly.md#independent-cross-check-with-the-assembly-review) · [Assembly comparison](../Engineering%20studies/08%20Build%20and%20solder%20inspection.md#independent-mechanical-comparison)

## Circuit and routing

The candidate moves the existing 0603 resistor to native KiCad (165.0, 105.3) mm, rotated 180°. The three production segments between its pads and the existing branch points are replaced with nine segments and four through vias. Each via is 0.52 mm overall with a 0.25 mm drill. The two nets keep their schematic function. Dimensions below cover the replaced portion of each route and exclude vertical travel through the vias.

| Net | Production top | Candidate top | Candidate bottom | Added vias | Minimum distance to different net copper, production / candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| U1B inverting node, R11.2 | 0.470 mm | 4.945 mm | 3.476 mm | 2 | 0.692 / 0.210 mm |
| OUT1B, R11.1 | 1.993 mm | 9.801 mm | 2.404 mm | 2 | 0.563 / 0.216 mm |

The new inverting node via is 0.210 mm from an AVDD trace. The OUT1B trace is 0.216 mm from the new inverting node via. The changed copper stays at least 4.027 mm from the station 1 FDS1010 anode or U11 charge amplifier summing net, measured between pads, tracks and vias on common copper layers. Among adjacent footprint courtyards C605 is closest to R11 at 0.330 mm. The extra bottom routing and vias introduce additional parasitic capacitance and coupling paths. Their size and effect on noise or stability have not been measured. KiCad connectivity and clearance checks alone cannot predict the change in waveforms.

## Geometry and source identity

The iron tip is at (62.25 + 1.50 × (pin − 1), −1.15, 0.65) mm. Its five tapered sections use the project’s 50 mm profile plus 0.25 mm radial allowance. Elevation raises the handle. Positive yaw points toward increasing cassette X. We read the two sets of 18 directions from the earlier access record and applied them to the released M2.5 fit. [Tool profile](../../Mechanical/Fit/Source/dimensions.py) · [Recorded angles](../../Mechanical/Rev%201/Evidence/Results.json)

For the package margins, the top courtyards came directly from each native KiCad file. The height allowances follow the mechanical access model, including 1.10 mm at R11 and 1.80 mm at U11 and U13. Only R11 changed between the two sets. At each axial cross section we found the point of each box closest to the axis, and minimized its radial distance minus the local tapered radius across the axial span. The cross section projection clamps each coordinate to its box interval, dividing the minimization at box transitions and taper junctions. This calculation uses a continuous circular section and reports the seated package margin. Copper clearances use KiCad effective shapes for different net tracks, vias and pads on common layers. Zone clearance and connectivity were checked independently by refilled DRC. [Package height model](../../Mechanical/Rev%201/Source/access_mesh.py)

Fusion supplied 107 installed optical and mechanical bodies and 359 installed board, detector and sample bodies from the [released M2.5 archive](../../Mechanical/Rev%202%20M2.5/V6%20Rev%202%20Mechanical%20M2.5.f3d). For the collision checks we used the optical and mechanical export, 29 upright package bodies, the installed sensors, formed leads, detector solder, three samples and the two FR4 cores. Staged checks include the holder and installed lower PCB fasteners. Loaded checks add towers, frames, shutter, remaining hardware, combs, tape, sensors and samples. The archived motherboard package shapes were superseded by the separately evaluated current native courtyards. The target fillet and its copper contact are intentional contact surfaces. Both configurations include every other modeled joint’s fillet allowance.

Blender 5.2.3 checked a closed 96 sided taper for triangle intersections and mesh containment at withdrawals of 0, 0.25, 0.5, 1, 2, 4, 8 and 16 mm. The holder, two towers, four frames and shutter were crosschecked using their registered individual print meshes. The frame print meshes contain the smaller insert pilots. The candidate and production have the same mechanical contact results outside the R11 package. Solder shape, tool handle, wick, hand position, visibility and actual component seating remain physical checks.

| Input or result | SHA-256 |
| --- | --- |
| Released M2.5 Fusion archive | `3c42aa8e14cf4a13ac8a99dae442850c589a32133667a31512ed0f85bc5de9f5` |
| Installed optical and mechanical mesh export | `82916f428b139b99a011f1e51d508b66b2c62590fae3a94e02cfa4aa2affdf24` |
| Installed board and sensor mesh export | `9e49608bfdbde0077636aebb1960bba7ccbe8736e1753255802506dc6999a7db` |
| Production PCB used as input | `8ad4df1ece97c0a449dcc2020d446846fb45f34a0e0ed192259b35c73db18973` |
| Patched PCB before local fill | `f859dd217046f7ea98dc4e703e0797bed642acf1c228efd1ca17bc9b313d6040` |
| Trial patch | `8cdada33280bf990616494e1a0abf333b985c439d2225320839ea2fe147cbc9d` |

## Reproduce the candidate

The table above identifies the original routing comparison. With the current board artwork, the production input SHA256 is `0cbc3d4008049a470b742fa4eb869eb8fd97623fd3e8ca7c784e79bf84e2f1a8` and the patched PCB SHA256 before fill is `6be1ec0565b09159f1e033b4970f16a9725d7f2dac7a89bd69d2d400d329832f`. The same patch applied cleanly and the updated candidate passed refilled DRC and schematic parity.

Copy the V6 project to a disposable directory. From the root of that copy, verify the current input hash and run the commands below. The [trial patch](R11%20rework%20trial.patch) carries the component and trace changes. Refill the zones before inspecting copper or plotting. The production placement file still contains production R11.

```sh
patch -p1 -i 'Verification/Factory review/R11 rework trial.patch'
shasum -a 256 Motherboard/Motherboard.kicad_pcb
kicad-cli pcb drc --refill-zones --save-board --schematic-parity \
  --severity-all --all-track-errors --exit-code-violations \
  -o R11-trial.drc Motherboard/Motherboard.kicad_pcb
```

In the original routing comparison, the patch produced the candidate hash in the table. KiCad 10.0.8 found zero DRC violations, zero unconnected items and zero schematic parity differences on both production and candidate. Both checks also passed in private copies with the normally ignored `track_not_centered_on_via` rule raised to warning. The production AIN0N endpoints meet the existing via center at (208.4026, 98.0774) mm.
