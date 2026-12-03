# Parts and interfaces

Each detector lands on the board nearest its seat. The upright handles the four upper FDS100s. The motherboard handles the four lower FDS1010s, then shapes and digitizes all eight signals together. MicroLab supplies the processor, timestamps events, reads temperatures and logs events to its own storage. Its second SPI bus writes compressed waveform windows to the Amazon Basics 256 GB microSD card already on hand for the first instrument. The [host replay](../Firmware/Data%20replay.md) exercises candidate records for both cards. Flight firmware and host qualification remain open.

### Where the parts go

| Area | Design |
| --- | --- |
| Upper seats | Hand solder each FDS100 to its own three hole group on the upright. Connect the anode directly to its OPA365AIDBVR. Keep the 20 MΩ and 2.2 pF feedback pair and the separate 2.2 pF calibration capacitor at that input. Each amplifier has its own 100 nF bypass and 33 Ω output resistor. Paths 1 and 2 share one 10 kΩ and 1 µF cathode filter. Paths 3 and 4 share a second. The upright also carries a passive thermistor. [Parts and lead identity](../Daughterboard/README.txt) |
| Lower seats | Hand solder each FDS1010 directly into its own two hole group on the motherboard. Fit a 3 MΩ anode return at each lower landing. Put the factory fitted OPA365 and feedback pair on the **top face** at that landing, within the cassette relief. Trim and support the detector leads without loading the ceramic. Feed the nearby shaper from the amplifier output. [Lower input schematic](Motherboard.kicad_sch) |
| Receiver | J2 sits beneath the upright solder row. Each amplified upper output passes through a 1 µF motherboard capacitor before its 3.16 kΩ shaper input resistor. Each local lower output feeds its resistor directly. One dual OPA2320AIDRGT shapes each detector pair. A fifth dual buffers the midpoint. Put the ADS131M08IPBSR next to the differential input networks and its 8.192 MHz clock. [Analog circuit](Analog.txt) |
| Host end | J1 uses two rows of 17 edge lands at 2 mm pitch. The hand fitted Molex 0877583416 has a 2.6 mm solder tail. Fit a sacrificial 1.6 mm coupon and check both faces, key, seat depth and withdrawal before releasing this use of a through hole header. [Header drawing and supplier](https://www.digikey.com/en/products/detail/molex/0877583416/717568) |
| Power and card | Protected 12 V feeds the LMR51610 buck. The 5 V output feeds the filtered cathode bias and two TPS7A8101 regulators. AVDD supplies the amplifiers, ADC and oscillator. SD_3V3 supplies the card and its side of the SPI buffer. The factory fits the hinged Molex socket on the motherboard top near the host. Keep the switching node and card write currents away from the receiver. [Power and storage circuits](Motherboard.kicad_sch) |
| Temperature | All three sensors are Vishay NTCS0805E3103FMT. NEAR belongs at the host end clear of the buck and card regulator. FAR belongs in the X 104 to 110 mm reservation beyond paths 3 and 4. The upright contributes only its thermistor. Each 10 kΩ divider has a 1 kΩ series resistor and 100 nF at the host ADC. At 25 °C and 3.3 V the nominal reading is half scale, the thermistor dissipates 0.27 mW, and the input settles to about 1% in 2.8 ms after a step. Calibrate against the installed host reference and a known thermometer. |

Both PCBs use four copper layers. Give amplified outputs and digital signals continuous adjacent ground returns. The motherboard uses layer 2. On the upright the local reference plane follows the routed face, layer 2 for front copper and layer 3 for back copper. At each amplifier, keep the summing node on the component face with no via or probe stub. Place the feedback network at the input and output pins and bypass the supply at the package. A small local plane clearance can reduce input capacitance. Keep the VMID guard local to the summing node. Keep SD clock, oscillator, buck switch copper and switching current loops clear of the eight input circuits. Inspect and clean the high impedance areas after soldering. The ADC runs continuously during SD writes, so verify pickup in that state. [TI guidance on photodiode amplifier layout](https://www.ti.com/document-viewer/lit/html/SSZTBC4)

### Path markings

For each family use four separate, directly soldered lead groups. Below each group put the family name, station number and a small square divided into four, with the matching quadrant filled. Label each individual lead too. Station order, looking from the end opposite the MicroLab module, is 1 upper left, 2 upper right, 3 lower left and 4 lower right. Both boards carry the station marks and lead identities on both faces. Read the local quadrant in the indicated end view when soldering. Leave the ID visible after assembly where the cassette permits. Compare the copper and station marks with a numbered cassette before approving the markings. The upright assembly drawing identifies the installed faces. Use its factory CPL for placement and the hand BOM for detector fitting. [Upright assembly drawing](../Daughterboard/Assembly.svg)

### Direct solder joint

The motherboard J2 and daughterboard J1 are copper lands. The upright stands on the motherboard. Secure the boards in the shared holder, with the shells, shutter and detector frames removed. Solder each pair from the upright front (negative cassette Y). Pin 1 faces the MicroLab nose. Each even contact returns the preceding odd contact to ground.

| Odd contacts | Signal in pin order |
| --- | --- |
| 1, 3, 5, 7 | OUT1A, OUT2A, OUT3A, OUT4A to ADC channels 0, 2, 4, 6 |
| 9, 11, 13 | AVDD at 3.16 V nominal, filtered detector BIAS, VMID at 1.58 V nominal |
| 15, 17 | TEMP_UP to its divider, attenuated CAL from the motherboard |

The FDS1010 outputs stay on the motherboard and feed ADC channels 1, 3, 5 and 7. The separate MicroLab connector J1 on the motherboard has the removable key contact at position 17. All 18 positions of the solder joint are used.

### MicroLab

| Host contacts | Assignment in contact order |
| --- | --- |
| 1, 2 | GP1 and GP0 debug access |
| 3 through 8 | GP3 ADC DIN, GP2 clock, GP5 chip select, GP4 ADC DOUT, GP7 reset/sync, GP6 data ready |
| 9, 10 | GP9 calibration, GP8 acquisition enable |
| 11 through 16 | GP11 SD CMD, GP10 clock, GP13 chip select, GP12 DAT0, GP15 rail good, GP14 SD enable |
| 17, 18 | Isolated bottom key land, ground opposite. Withdraw the entire male contact 17. |
| 19 through 22 | Reserved SWDIO, USB DN, SWCLK and USB DP. Each has its own isolated land. |
| 23 through 26 | GP26 NEAR, GP27 FAR, GP28 upright, GP29 spare. A keyed bench breakout can supply a 3.3 V timing strobe to contact 26 when enabled in the application. |
| 27 through 34 | 3.3 V, 3.3 V, ground, 3.3 V, ground, 12 V, 12 V, 12 V |

Start with GP8 and GP14 low and both chip selects high. Enable acquisition with GP8, wait for GP15, release GP7 and allow the bias and filters to settle. Read back the ADC configuration and verify CRC before enabling the card. Set GP26 through GP28 for analog input with pulls and digital inputs disabled. [Host limits](../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md) · [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf)

At 12.5 MHz, a 240 bit frame fits in 19.2 µs. The return bit has only 40 ns. At the 3.3 V ratings the outbound U45 clock path can take 11 ns, the ADC up to 20 ns from rising clock to valid DOUT, and U45 up to 11 ns back to the host. The 42 ns total exceeds the half cycle before allowing for host setup, loads or traces. For bring up use SPI mode 1 at a lower sample rate. The ISS300 1.4.0 provider configuration uses a 48 MHz peripheral clock. Divide by six for 8 MHz. The 30 µs transfer leaves 1.25 µs per 32 kS/s frame. If the measured peripheral clock is 50 MHz, divide by six for 8.333 MHz. That gives 60 ns per half cycle and 28.8 µs per full frame, leaving 2.45 µs per 32 kS/s frame for all gaps. Hold chip select through the frame. Scope clock and return data at existing digital pins, and compare DRDY and CRC counts during simultaneous writes before accepting a rate. [ADC timing, §§6.6 and 6.7](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [Translator timing, §7.11](https://www.ti.com/lit/ds/symlink/txu0304.pdf)

### Assembly

Quote five of each PCB, with two motherboards assembled on top and two uprights assembled on the back. The motherboard has 223 factory placements across 46 codes, including L1, J4, F1 and RT1/RT2. Hand fit J1, U41 and four FDS1010s. The upright has 15 rear factory placements across seven MPNs. Hand fit its 14 front parts and four FDS100s. White corner and end marks identify hand work. The extra factory inspection outlines appear in the KiCad fabrication layers. [Physical markings](../Verification/Factory%20review/Physical%20markings.md) The detectors and the Amazon Basics 256 GB card for the first instrument are on hand. [Motherboard BOM](Factory%20BOM.csv) · [Upright BOM](../Daughterboard/Factory%20BOM.csv) · [Hand BOM](../Hand%20BOM.csv) · [Build budget and spares](Build%20budget.txt)

Fit all 14 front upright parts, then inspect and clean the electronics and record warm baselines with the detectors absent. Use the upright spring fixture to check its rails, CAL and all four outputs. With power disconnected, secure the two boards in the shared holder with the shells, shutter and detector frames off. Solder, clean and inspect all 18 fillets. Install the supported detectors and repeat the leakage, dark signal and acquisition checks before closing the cassette. [Rev 3 assembly sequence](../Mechanical/Rev%203/Fit%20record.md#assembly) · [Electrical acceptance](../Control.md#assembly-and-power-checks)

Run `python3 Tools/check_electrical.py --layout` to compare the saved BOMs and placement files to the native designs. Use `--write-bom --write-cpl` after a reviewed change to regenerate them. The supplier review lists the open part allocations, panel tooling, pin 1 previews on each assembled face, and the 20 motherboard thermal drills for epoxy fill and copper caps. Request marked CAM, process confirmation and first article inspection before releasing an order. [Motherboard positions](Factory%20CPL.csv) · [Upright positions](../Daughterboard/Factory%20CPL.csv) · [Supplier review](../Verification/Factory%20review/Supplier%20review.md)
