# V6 changelog

Dates use local project time. Counts in earlier entries describe the board or cassette reviewed on that date.

## December 1, 2026

**Local Codex skills.** Git ignores the local skills folders. The electrical tools guide documents the checks available from a checkout.

**Assembly and purchasing.** The factory assembly list now includes the motherboard’s Molex 0472192001 MicroSD socket and Bourns inductor. The socket has eight recessed contacts and four shell tabs. All twelve paste openings and the top placement match its footprint.

The factory fits 223 parts on the motherboard top and 15 on the upright back. Solder the upright’s 14 front parts before fitting its detectors. The factory and hand lists account for all 262 electronic parts in one pair. [Assembly register](Verification/Results/Assembly%20register.csv) · [Budget and spares](Motherboard/Build%20budget.txt)

**Drawings and receiver checks.** Each board gained an illustrated guide, an assembly locator and station links in its schematic PDF. All 80 internal links and four links between boards were exercised. The receiver simulation reproduced the signed waveform and lower detector sweeps. Independent detection at 0.5 fC still needs a bench measurement. [Board guides](README.md) · [Station 1 procedure](Verification/Electrical/Improvement%20review/Station%201%20bench.md)

**Storage.** On the desktop, a torn record could hide the next intact event. Rejecting an invalid batch could leave a partial event. [Recovery tests](Verification/Session%20swarm/06%20Storage%20and%20data%20recovery.md)

**Fit prints.** The cassette review covered rigidity, mount access and assembly order. The combined print project was split to give the PCB replicas and cassette their own nozzle and layer settings. The three PCB plates use 0.2 mm nozzles, Snug supports, shorter rear packages and a keyed reader insert. The four black PLA cassette plates use 0.4 mm nozzles at 0.16 mm layers. All seven plates reopened and resliced. Their saved toolpaths matched the recorded checksums. [Plate setup](Mechanical/Fit/Board%20replicas/README.md) · [Checksums](Verification/Results/File%20checks.json)

**Project record.** The V5 count was reconstructed as one R45 mainboard, two halves and four carrier pairs. They account for 909 factory placements, including 712 resistors and capacitors. The V6 pair has 238 factory placements, including 208 resistors and capacitors. The gallery separates factory and hand fitted views and retains its editable Blender scene. The manufacturing, mechanical, acquisition and inspection reviews are indexed by their current files. [Design history](Everything.md#earlier-designs-and-recordings) · [Gallery](Cool%20Images/README.md) · [Editable sources](Visual%20Rendering/README.md)

**Sources and verification.** The project index links the boards, cassette, print files, purchasing and tests. The inventory is plain text. The reference check matched 224 hashes, including 162 V5 originals in the wider ISS workspace. The register also identifies the detector drawings, V4 studies and verifier sources. [References](Archive/Reference%20sources.md)

Native and CAM checks reproduced 780 terminals and 26 factory files. Receiver sweeps, the signed trace and acquisition replay reproduced their saved results. The seven print toolpaths and 42 Rev 3 artifact hashes matched. [Test results](Verification/Results/README.md)

**Repository preparation.** The first review resolved all 31 links in the then current project index and reproduced the acquisition replay from a separate copy. Of 61 electrical inputs, 60 matched their saved hashes. Only the motherboard’s layer display presets differed.

The short cassette assembly sequence, December electrical check summaries and production PETG plate list are now available directly from a checkout. The 313 MiB electrical development archive and alternate CAD exports remain in local recovery storage. [Assembly steps](Mechanical/Rev%203/Assembly.txt) · [Test results](Verification/Results/README.md) · [Print selection](Mechanical/Rev%203/Source/slice3.py)

## November 30, 2026

**Detectors and geometry.** The review traced all three FDS100 leads from the upper can to the upright. Placing each upper detector over its coupon preserves paired trajectories and provides an arrival time for analyzing the lower waveform. The enclosed empty station gives a material control. A lateral offset changes the selected tracks. Earlier Rev 2 lead lengths belong to its original window orientation. The Rev 3 fit record gives the revised formed lengths. Guarded input copper is about 4.5 to 4.6 mm. Warm leakage, pickup and the practical threshold remain bench measurements. [Detector rationale](Everything.md#why-the-two-v6-boards-meet-at-the-first-amplifier-output) · [Noise study](Verification/Session%20swarm/03%20Detector%20noise%20and%20sensitivity.md)

The earlier lot estimate for removing the upright was $91 delivered, or $99 to $118 with a lower only shaper redesign. The loss would be the upper timestamp and paired waveform at every station. At the 16.644 mm spacing assumed in the earlier geometry, lateral offsets of 2, 4 and 6 mm reduced the calculated pair rate to 97.8%, 91.5% and 82.1% of the centered value. Those relative rates describe geometric acceptance under the study assumptions.

**Circuit and assembly.** The reviewed lower inputs used 3 MΩ returns. Station views and navigable schematics trace each detector through the numbered joint to its ADC input. Factory plots and actual size locators distinguish the hand solder sites, existing service terminals, detector polarity, quadrant marks and connector numbers. A routed R11 trial gained 0.322 mm on the loaded pin 1 approach but intersected four earlier iron approaches. The production design kept R11 in place. Review of the recessed MicroSD contacts led to the factory assembly change on December 1. [Markings](Verification/Factory%20review/Physical%20markings.md) · [R11 trial](Verification/Factory%20review/R11%20rework%20trial.md)

**Mechanical.** Board mounts changed to M1.4. The later Rev 2 cassette and fixtures adopted M2.5 hardware for joints outside the boards. Rev 3 gave each station a wired frame with a flange fork, ceramic keeper, coupon rail and two lead caps. Joining the frame and bridge reduced the installed print count from the proposed 33 to 29. Both detector windows face the lid. Two external tower walls carry material names and matching quadrant squares. Fusion version 5 was saved, reopened and matched to the root archive, including 29 printed components, 553 assembly occurrences and four editable parameters. Physical light sealing and loaded access remain open. [Rev 2 fixtures](Mechanical/Rev%202%20M2.5/Fit%20record.md) · [Rev 3 geometry and fit](Mechanical/Rev%203/Fit%20record.md)

**Verification.** Eight reviews covered both boards, the cassette and host. Copper and artwork checks reconstructed 780 connections, detected deliberate opens and shorts, and compared drills, paste and connector orientation. The power study covered 540 steady loads and 3,888 cold starts.

ADC and storage checks covered timing, fresh data after restart, missing records and interrupted writes. Assembly checks covered five drilled boards and coupons, both fixtures, iron access and placement errors. Each report retains its original part counts and test conditions. [Eight reports](Verification/Session%20swarm/) · [First article findings](Verification/Electrical/Improvement%20review/Findings.md)

**Tools and records.** The local KiCad 10.0.8 and ngspice 46 workflow gained isolated editing, circuit checks, assembly lookup and offline views. Deliberate route opens failed native checks on each board. The accepted examples and raw results remain available. The handbook traced the design to V3, V4, V5 and the Devboard recordings, keeping the pad and print tables in the appendices. [Electrical tools](Tools/Electrical/README.md) · [Dated electrical review](Verification/Electrical/README.md) · [Handbook](Everything.md)

## November 29, 2026

**Board routing.** The first complete four layer pair put the four FDS100 inputs on the upright and all four lower receivers on the motherboard. The upper anode paths measured 4.495, 4.610, 4.495 and 4.610 mm. Relocating eight feedback and output resistors increased modeled package clearance from 0.05 to at least 1.90 mm. The lower anodes used 2.05 mm of top copper to each coupling capacitor and 2.45 mm from it to the summing pin. Reordering the ADC filter capacitors shortened all sixteen pin connections to 2.04 through 3.45 mm. Native DRC and schematic parity passed. This revision had 218 motherboard factory placements and an earlier service legend. [Motherboard layout](Motherboard/Layout.txt) · [Upright checks](Daughterboard/check_layout.py)

**Host fit and interconnect.** The host reference combined four enclosure parts and 94 module bodies. The provider experiment template omits contact 17 while the socket solid shows 34 mouths. The wire trial corrected the JST row orientation and passed the seated clearance screen, with 0.171 mm between wires and only 0.02 mm bend radius reserve. Contacts 15, 17 and 18 could not supply a 20 mm plug lift with the upright fixed. The design moved to eighteen front solder fillets with adjacent returns, a central toe, upper support and a removable shutter. A revised tower recess increased centered solder envelope clearance at C103 to 0.50 mm. [Earlier harness study](Archive/Previous%20harness%20fit.py) · [Direct joint and assembly](Mechanical/README.md) · [Host reference](Mechanical/MicroLab/MicroLab%20Host.f3d)


### December 1, 2026 · Mechanical · Printability review

Checked the current four plate V6 Mech project. All 29 cassette prints have black PLA slices. The twin towers slice without support. The remaining plates use support. Physical fit and support removal remain open.
