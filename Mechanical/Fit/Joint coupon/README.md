# Joint practice pair

### Compare the two base pads

The [original base](Base%20coupon.kicad_pcb) has 1.80 mm long joint lands. The [2.30 mm base](Base%20coupon%202.30%20mm.kicad_pcb) adds 0.50 mm at the exposed iron side and holds the upright edge of each pad fixed. Both use 0.90 mm wide front lands at 1.50 mm pitch. The longer base carries its length on the silkscreen. Use the same [upright coupon design](Upright%20coupon.kicad_pcb) and bracket for both trials.

Use matched coupons, finish, thickness, tip, solder, flux and wick. On each version record bridges, wetting and visible pad lift, then wick and remake pins 1, 9 and 18. Measure all 18 paths and isolation between all 153 different contact pairs before and after rework. On both coupons, try the modeled straight approach from the exposed side with the handle 26° above the motherboard and zero sideways yaw. Photograph the tip and braid at the solder toe. Repeat access at pins 1, 3 and 16 in the populated sacrificial cassette with the shutter off, where component and frame clearance differs from the bare coupon. [Modeled approaches and limits](../../../Verification/Factory%20review/R11%20rework%20trial.md) The production base uses the original length.

Both practice bases have four Ø1.60 mm nonplated holes and the upright coupon has two. Fit the [M1.4 central bracket](../../Rev%202%20M1.4/Print/Central%20bracket%20M1.4.3mf) with six M1.4 × 5 mm screws and matching hex nuts. Load the four base nuts from the top and the two upright nuts from behind. Check the actual screw head and nut sizes using the [fit record](../../Rev%202%20M1.4/Fit%20record.md). Order the coupons at the instrument's 1.6 mm thickness, four layers, finish and solder mask. Retain the upright's local edge rule alongside its board file. Every numbered path is isolated from the other 17. The even contacts have individual inner copper strips so a continuity test can find bridges between positions that are common ground on the instrument.

1. Check the bare parts with a meter. Each numbered test land should reach its own joint pad and be isolated from the other positions.
2. Align pin 1 at the same end, screw the base and upright to the bracket and solder the 18 fillets on the numbered face. Record the iron tip, solder, flux and any pad lifting, wicking or bridging. Inspect under magnification and clean the board.
3. Measure corresponding terminals end to end, subtracting meter lead resistance. Check isolation between every pair of different positions. Wick and remake joints at the two ends and the middle, then repeat the electrical and visual checks.

Use the populated cassette to confirm reach around real components, upper screws and detector leads. The coupons reproduce the joint and lower mount geometry. Absolute joint temperature, light sealing and vibration endurance need measurements on the instrument.
