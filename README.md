# ISS26A V6

Four enclosed stations compare polypropylene, Spectrum HDPE and neat HDPE with an empty control. Each station has an FDS100 above the coupon position and an FDS1010 below it. The upright amplifies the upper signals. The motherboard receives them through the 18 soldered contacts, amplifies the lower signals and samples all eight channels together. MicroLab is the acquisition host. The logging design sends events and three temperatures to its own card and compressed waveform windows to the motherboard’s 256 GB card.

| Find | Open |
| --- | --- |
| Motherboard | [Bench notes](Motherboard/README.txt) · [KiCad project](Motherboard/Motherboard.kicad_pro) · [Illustrated guide](Motherboard/About.pdf) · [Schematic](Motherboard/Schematic.pdf) · [Assembly drawing](Motherboard/Assembly.pdf) |
| Upright daughterboard | [Bench notes](Daughterboard/README.txt) · [KiCad project](Daughterboard/Daughterboard.kicad_pro) · [Illustrated guide](Daughterboard/About.pdf) · [Schematic](Daughterboard/Schematic.pdf) · [Assembly drawing](Daughterboard/Assembly.pdf) |
| Rev 3 cassette | [Editable Fusion design](V6%20Rev%203%20Mechanical.f3d) · [Assembly steps](Mechanical/Rev%203/Assembly.txt) · [Illustrated guide](Mechanical/Cassette.pdf) · [Dimensions and fasteners](Mechanical/Rev%203/Fit%20record.md) · [Underside seal and station 1 spacing trials](Mechanical/Fit/Underside%20seal%20and%20spacing/README.md) |
| Fit checks | [Host coupon and workshop trials](Mechanical/Fit/Stage%203/README.md) · [PCB replicas, socket and card gauge, 0.2 mm nozzles](V6%20PCB%27s.3mf) · [Cassette, 0.4 mm nozzles](V6%20Mech.3mf) · [Plate setup](Mechanical/Fit/Board%20replicas/README.md) |
| Parts and purchasing | [Inventory](AlreadyHaveParts.txt) · [Parts and pin assignments](Motherboard/Parts%20and%20interfaces.md) · [Build budget](Motherboard/Build%20budget.txt) · [Factory files](Verification/Factory%20review/README.md) · [Hand BOM](Hand%20BOM.csv) |
| Acquisition and tests | [MicroLab application](Firmware/Capture/README.md) · [Recover the two exports](Firmware/Recovery.md) · [Ground analysis](Firmware/README.md) · [Verification results](Verification/Results/README.md) · [Burst logging results](Verification/Electrical/End%20to%20end/Burst%20logging.md) · [Local tools](Tools/README.md) |
| Particle and interference simulation | [Model, assumptions and commands](Interference%20Physics%20Simulations/README.md) · [Checked runs](Interference%20Physics%20Simulations/Evidence/README.md) |
| Images and editable scenes | [Cool Images](Cool%20Images/README.md) · [Gallery source](Visual%20Rendering/README.md) · [MicroLab assembly scenes](Blender/README.md) |
| Project record | [Current status](Control.md) · [Remaining work](Plan.md) · [Design rationale and historical tables](Everything.md) · [Design rules](Rules.md) · [Earlier source files](Archive/Reference%20sources.md) · [Changelog](Changelog.md) |

To follow a station from detector to converter, click its number in either schematic or open the corresponding saved viewport in KiCad PCB Editor. Upright J1 and motherboard J2 use the same contact numbers. The MicroLab plug has its own numbering.

<img src="Mechanical/Rev%203/Views/Wired%20frames.png" width="520" alt="Rev 3 CAD view of the detector frames and upright daughterboard on the motherboard, with the tower shells removed.">
