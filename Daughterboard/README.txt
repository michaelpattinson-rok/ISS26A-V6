ISS26A V6  /  UPRIGHT DAUGHTERBOARD
Four FDS100 charge amplifiers and the 18 contact motherboard joint

About.pdf       Board orientation and illustrated signal paths
Schematic.pdf   Select a station in the index to trace its circuit
Assembly.pdf    Part locations, soldering and inspection

FIND A SIGNAL
Open Daughterboard.kicad_pro. Find a detector reference in Schematic Editor
or select its saved FDS100 viewport in PCB Editor. D and U references in
this table belong to the upright. ADC numbers refer to motherboard U6.

Station       Landing   Amplifier   Output   Upright J1 = Motherboard J2   ADC
1 Upper left   D11       U11         OUT1A    1                              0
2 Upper right  D21       U21         OUT2A    3                              2
3 Lower left   D31       U31         OUT3A    5                              4
4 Lower right  D41       U41         OUT4A    7                              6

View stations from the end opposite MicroLab. On every detector, pad 1 is
the anode, pad 2 the grounded case and pad 3 the cathode. Each anode goes
directly to OPA365 pin 4. Local feedback is 20 MΩ in parallel with 2.2 pF
(44 µs nominal). Pin 1 drives OUTnA through 33 Ω. On the motherboard the
upper shaper is 10 µs. K12 and K34 each bias one pair through 10 kΩ / 1 µF.

J1 SEAM
Odd pins 1/3/5/7 carry OUT1A/2A/3A/4A. Pins 9/11/13/15/17 carry AVDD,
BIAS, VMID, TEMP_UP and CAL. All even pins return to ground. Pin 1 faces
MicroLab. Host connector contact 17 on the motherboard is the separate KEY.

ASSEMBLY
JLCPCB fits 15 back parts. Solder all 14 front SMT parts on the loose PCB.
U21 and U41 have five exposed leads on 0.95 mm pitch. Tack one corner,
check pin 1, and inspect each lead under magnification. The remaining
front parts are 0805: C203, C204, C205, C301, C403, C404, C405, R101,
R203, R403, R404 and TH1. Keep the unmarked 2.2 pF capacitors identified.
R103/R303 need factory allocation of exact Vishay CRCW080520M0JPEAHR.
R203/R403 use the same part bought loose. Confirm the 2.2 pF KEMET
C0805C229C5GACTU allocation before ordering.

FIRST ARTICLE
1. Clean and dry the input networks. On the unjoined, detector-free board,
   check rail resistance, then power the spring fixture with a current
   limit. At C105, P2.1 is AVDD (3.16 V nominal) and P2.2 is ground.
   Log four baselines at room and warm temperature and exercise common CAL.
2. Disconnect power. Secure both boards with M1.4 hardware in the holder
   with the shells, shutter and detector frames off. Solder and inspect
   all 18 front fillets and both toes. Rehearse iron and wick on the coupon.
3. Seat the detectors in their frames before forming the leads. Solder
   stations 1/3 on the back and 2/4 on the front. Rehearse the station 4
   anode beside C301: the Rev 3 model has 0.004 mm extra tip allowance.
4. Compare dark baselines to the detector-free run. Each nA of steady
   current shifts the ideal output by 20 mV. Inject a single channel to
   assess identity and pair crosstalk. Common CAL excites all channels.

DRAWINGS AND CHECKS
Assembly.pdf      Front/back locator and assembly sequence
Assembly.svg      Editable drawing source         Schematic.pdf   Sheet
Factory BOM.csv   Rear placements by part         Factory CPL.csv Positions
Factory cost.csv  Sourcing worksheet
check_layout.py   Native pin, guard, return, mount and envelope checks

Four anode routes measure 4.495 / 4.610 / 4.495 / 4.610 mm. Keep these
inputs and feedback on the amplifier face, clear of vias and probe stubs.
The 57 × 36.4 × 1.6 mm board has three round Ø1.60 mm mounting holes and
one 2.20 × 1.60 mm slot. The front joint has 0.90 × 2.20 mm lands at
1.50 mm pitch. Qualify tool access and fit with real solder and parts.
Use disposable copies for edits. Check joined receiver and pad membership
after any change to J1. Coordinate physical interface changes with V6.
