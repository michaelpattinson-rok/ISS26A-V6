ISS26A V6  /  MOTHERBOARD
Detector conditioning, simultaneous conversion and MicroLab interface

About.pdf       Board orientation and illustrated signal paths
Schematic.pdf   Select a station in the index to trace its circuit
Assembly.pdf    Part locations, soldering and inspection

FIND A SIGNAL
Open Motherboard.kicad_pro. In Schematic Editor, find the lower detector
reference or the upper OUT signal below. In PCB Editor, select the saved
FDS1010 station viewport to see the landing and its first amplifier.
Station names use the view from the end opposite MicroLab.

Station       Upper signal at J2      Lower landing and amplifier   U6 ADC
1 Upper left   J2.1  OUT1A             D11 → U11                     0 / 1
2 Upper right  J2.3  OUT2A             D12 → U12                     2 / 3
3 Lower left   J2.5  OUT3A             D13 → U13                     4 / 5
4 Lower right  J2.7  OUT4A             D14 → U14                     6 / 7

Upper signals arrive amplified from the upright. U1 to U4 shape each
station's upper (A, 10 µs) and lower (B, 22 µs) signals. Follow AINnP
and AINnN to U6. Every lower landing takes the red anode at pad 1.

BUILD AND SERVICE
223 top factory placements. Hand fit J1, U41 and the four FDS1010s.
J1 is the host plug. Withdraw male contact 17 (KEY). J2 is the solder
joint to the upright. Its contact 17 carries CAL.
Assembly.pdf      Part locators, service terminals and detector landings
Layout.txt        Build sequence, limits and the P1 service terminal map
Analog.txt        Circuit values, sensitivity model and bench checks
Build budget.txt  Quantities, cost assumptions and allocation holds
Factory BOM.csv   Parts to place       Factory CPL.csv   Machine positions
Factory cost.csv  Cost worksheet       Schematic.pdf     Printable sheet

EDITING
Open the matching project and use its local symbol and footprint tables.
Use the V6 Electrical harness on a disposable copy for design edits.
Compare pin groups and run ERC, refilled DRC and schematic parity.
Parts and interfaces.md covers host pins, temperatures and the board joint.
