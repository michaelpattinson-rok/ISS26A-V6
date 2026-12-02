# Earlier V6 component choices

Archived at the V6 reset. The parts, assignments and estimates below belong to the retired design. See [design choices](Design%20choices.md) for context.

Quantities are per instrument. The daughter has 265 factory SMT placements on one face. The team fits 37 motherboard items, the daughter header and eight detectors. The [parts list](Components.md#previous-parts-list) groups native references by assembly method. [Board areas](Design%20choices.md) · [20 contact pin map](Acquisition.md#internal-connector)

## Detector landings

| Detector | Geometry and legend | Electrical starting point |
| --- | --- | --- |
| Thorlabs FDS100, TO-5 | From the **bottom view**, 1 anode, 2 case ground, 3 cathode. Mark the tab and all three functions. Leads are 0.4 mm diameter on a 5.1 mm circle, 38.1 mm long. Flange 9.1 mm, tab span 10.2 mm, height 3.5 mm. Return case separately to quiet ground. | 13 mm² active area. At 25 °C and 20 V reverse bias, 24 pF typical and 20 nA maximum dark current. Characterize at the lower trial bias. [Thorlabs Rev M, pp1 and 3](../Mechanical/Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf) |
| Thorlabs FDS1010, ceramic | Pin 1 red wire is anode, pin 2 cathode. Two 30 AWG leads, 69.3 ± 2.5 mm long. Body 11.4 × 13.2 × 1.2 mm, active square 10 × 10 mm. The drawing gives no toleranced wire pitch. Measure the actual lead exit, insulation and tinned diameter before selecting hole spacing. | At 25 °C and 5 V reverse bias, 375 pF typical and 600 nA maximum dark current. Allow separate bias filtering and DC return. Both families have a 25 V absolute reverse maximum. [Thorlabs Rev J, pp1 and 3](../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf) |

## Daughterboard

| Qty | Part and package | Location and purpose |
| ---: | --- | --- |
| 8 | TI OPA1656IDR, SOIC-8, JLC C1849431 | One dual immediately beside each detector group. First half integrates charge, second half shapes the pulse. Run on clean 5 V with 2.00 V midpoint inside the input common mode range. [TI](https://www.ti.com/lit/ds/symlink/opa1656.pdf) · [JLC](https://jlcpcb.com/partdetail/OPA1656IDR/C1849431) |
| 2 | TI TLV9062IDSGR, WSON-8, LCSC C2058009 | One midpoint circuit per family. Divide 5 V using 2 kΩ plus 1 kΩ above the tap and 2 kΩ below it, bypass with 10 µF, buffer, then isolate with 47 Ω and at least 4.7 µF effective. The second follower drives ADC midpoint loads. Check buffer stability with guard and filter capacitance. [TI](https://www.ti.com/product/TLV9062/part-details/TLV9062IDSGR) |
| 1 | TI TMUX1119DCKR, SC70-6, LCSC C2673327 | Place outside the guards. Switch ground or buffered 2.00 V onto separate 1 MΩ/1 kΩ and 200 kΩ/1 kΩ attenuators. A 2.2 pF capacitor per channel gives nominal 4.4 fC and 21.9 fC calibration steps. Measure actual amplitude. Provide independent single channel injection. [TI](https://www.ti.com/product/TMUX1119/part-details/TMUX1119DCKR) |
| 1 | TI ADS131M08IPBSR, TQFP-32, JLC C2862610 | Eight simultaneous differential inputs, internal 1.2 V reference, gain one, 24 bit output and CRC. Start at 32 kS/s with OSR 128. AVDD and DVDD each have 1 µF. CAP has 220 nF. C954 fits 100 nF from REFIN to AGND for continuous acquisition under the data sheet characterization conditions. Remove C954 before testing current detect wake mode. [TI](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [JLC](https://jlcpcb.com/partdetail/TexasInstruments-ADS131M08IPBSR/C2862610) |
| 1 | YXC OT2JI-111-8.192M, 3.2 × 2.5 mm, JLC C7425393 | The 8.192 MHz CMOS clock runs from the 3.16 V ADC rail and gives 32 kS/s at OSR 128. Verify clock amplitude and startup on the board. [JLC](https://jlcpcb.com/partdetail/8414353-OT2JI_111_8192M/C7425393) |
| 3 + 1 | TI TMUX1511PWR, TSSOP-14, LCSC C2866750, and TLV803EA29DBZR, SOT-23, LCSC C1852114 | At ADC, trial isolation of eight attenuated positive signals and two bank midpoint feeds to the negative dividers. Power switches and 2.93 V supervisor from ADC AVDD. Pull switch enables up to AVDD on supervisor release and add discharge paths on isolated inputs. Scope both pins against their instantaneous supply during sequencing and abrupt loss. [Switch off state](https://www.ti.com/lit/ds/symlink/tmux1511.pdf) · [Supervisor](https://www.ti.com/product/TLV803E) |
| 1 | TI TMP117AIDRVR, WSON-6, LCSC C699536 | AFE temperature from the analog row. Use host 3.3 V, 100 nF and address strap to SDA. [TI](https://www.ti.com/lit/ds/symlink/tmp117.pdf) |
| 1 | Hirose HIF3F-20PA-2.54DS(71), keyed right angle male, through hole | Hand fit after SMT. Check housing, withdrawal stroke, iron access and M2 driver clearance with its actual mate. [DigiKey](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/HIF3F-20PA-2-54DS-71/4306185) |
| 1 | TI TPS26601RHFR, VQFN-24, C1849471 | U21 takes fused 12 V from Hirose pin 1. Its latched breaker feeds the acquisition buck and returns protected 12 V through pin 20 for the SD module. [TI protection modes and trip curves](https://www.ti.com/lit/ds/symlink/tps2660.pdf) |
| 1 each | Panasonic AQY4C2P1X, TSON-4, JLC C6507086 and Diodes B140HW-7, SOD-123, JLC C134429 | The normally closed PhotoMOS holds shutdown against RTN until GP8 goes high. The separate Schottky clamps negative excursions at the protected output. [PhotoMOS](https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqy4c2p1x) · [Schottky](https://jlcpcb.com/partdetail/DiodesIncorporated-B140HW7/C134429) |
| 1 each | TI LMR51606YFDBVR, SOT-23-6, C22439294 and Bourns SRP4020TA-220M, shielded 22 µH, C1847949 | Produce 5.63 V nominal at 1.1 MHz forced PWM. Use 10 µF at 25 V and a local 100 nF input bypass, and 22 µF at the inductor output. Keep the switching loops short. Measure ripple and coupling to the closest detector. [Buck](https://jlcpcb.com/partdetail/TexasInstruments-LMR51606YFDBVR/C22439294) · [Inductor](https://jlcpcb.com/partdetail/BOURNS-SRP4020TA220M/C1847949) |
| 2 | TI TPS7A8101DRBT, 3 × 3 mm VSON, C139650 | U24 supplies 3.16 V nominal to the ADC, clock and acquisition logic. Its supervisor releases U25 to supply 5.0 V nominal to the amplifiers. Each output uses a 22 µF 0805 capacitor. Verify at least 4.7 µF effective at bias and temperature, startup headroom and the ADC limits during abrupt rail loss. [TI](https://www.ti.com/product/TPS7A8101) · [JLC](https://jlcpcb.com/partdetail/TexasInstruments-TPS7A8101DRBT/C139650) |
| 2 + 2 | TI SN74LVC541ARGYR, VQFN-20, LCSC C2675517 and Diodes 2N7002DW-7-F, SOT-363, JLC C83571 | The daughter rail buffer receives SCLK, DIN, CS, SYNC and CAL. The host rail buffer returns DOUT, DRDY and power good. The dual MOSFETs gate the buffers and 5 V regulator. Confirm JLC sourcing or consignment for the VQFN buffer. [TI](https://www.ti.com/lit/ds/symlink/sn74lvc541a.pdf) · [Exact Mouser part](https://www.mouser.com/ProductDetail/Texas-Instruments/SN74LVC541ARGYR) · [Dual MOSFET](https://jlcpcb.com/partdetail/DiodesIncorporated-2N7002DW_7F/C83571) |
| 1 | TI TLV809EA46DBZR, SOT-23, LCSC C1852111 | U26 qualifies the 5 V amplifier rail at 4.63 V nominal. Its output reaches GP11 through the host rail buffer once ADC power qualifies. [TI](https://www.ti.com/product/TLV809E/part-details/TLV809EA46DBZR) |

**Each charge channel.** A 10 kΩ cathode feed and 1 µF bypass set the bias filter. A Murata GRM1885C1H103JA01D 10 nF C0G capacitor couples the anode to the summing node. An 0805 CRCW080510M0FKEA returns the FDS100 anode to ground. The FDS1010 uses RC0805FR-071ML, limiting bias loss to about 0.61 V at 600 nA. Two 10 MΩ parts in series and 2.2 pF across the pair give 44 µs nominal feedback decay. The 3.16 kΩ / 100 kΩ inverting shaper has a 100 pF capacitor on FDS100 and 220 pF on FDS1010. Each calibration capacitor has a removable zero ohm link for individual injection. Keep the input coupling capacitor in 0603 and the high value resistors in 0805. Smaller 0402 parts leave room for the detector joints. The native BOM records each fitted MPN. Detector board

**Power good and idle states.** U16 qualifies the ADC rail at 2.93 V nominal and releases after 200 ms typical above its rising threshold. U26 uses a second 200 ms typical release delay after 5 V qualifies. GP11 goes high when both rails qualify. The base holds GP11 low while the return buffer is disabled or the daughter is absent. A 10 kΩ pull holds the ADC DOUT buffer input low while the ADC output is in high impedance. Use the firmware checks for converter identity, configuration and valid data. [Supervisors](https://www.ti.com/lit/ds/symlink/tlv803e.pdf) · [ADC output](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

**ADC input and rail loss.** A 2 kΩ series feed and two 2 kΩ shunts, one on each side of the positive input switch, give a nominal one third ratio when closed. The ADC pin has its own 2 kΩ discharge when open. At a 5 V shaper output the isolated switch input stays at or below 2.5 V in steady state. The negative leg uses the switched family midpoint and a 2 kΩ / 1 kΩ divider. A 1 nF differential capacitor is fitted per pair. The nominal differential swing is −0.67 to +1.00 V against the internal 1.2 V reference. Both legs present about 667 Ω with the switch closed before switch resistance and ADC loading. The supervisor can take 50 µs to assert. Measure both input pins against their instantaneous AVDD limit during abrupt or partial rail collapse. A 2 Ω switch resistance can create roughly 1.3 mV bank baseline shift because four negative branches share a switch. Measure baseline against temperature and drive each channel individually to quantify coupling. [ADC operating limits](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [Switch limits](https://www.ti.com/lit/ds/symlink/tmux1511.pdf)

**Sensitivity.** A first order pulse model including the converter sinc³ response gives roughly 14% raw peak variation with arrival phase for FDS100 and 10% for FDS1010. A white noise calculation at 300 K assuming total nodes of 65 and 420 pF gives about 0.3 to 0.5 fC RMS at 1 to 20 nA leakage and 0.9 to 2.6 fC RMS at 25 to 600 nA respectively. The voltage noise, shot noise and bleed resistor terms depend on bias, capacitance and shaping. Board leakage, pickup, low frequency noise and template fitting still require measurement. Sweep 0.5 to 300 fC including overload, measure false coincidences with one input excited, and set science thresholds from efficiency at temperature. If bandwidth limits pulse separation, compare TI ADS8588SIPMR, LQFP-64, on a separate bench interface. Its ±5 V range has a 16 kHz analog bandwidth. Changing ADC would require new layout and host timing. [TI SAR](https://www.ti.com/lit/ds/symlink/ads8588s.pdf) · [R45 pulse study](../../ISS%20Main/R45%20electrical%20and%20physics%20design.docx)

## Factory part types

The current daughter BOM has **265 factory SMT placements and 47 unique factory MPNs** across acquisition, power and the host interface. The earlier estimate of 27 MPNs covered acquisition alone. Confirm factory matches for LCSC listings, consignment for the compact buffers if needed, and exact sourcing for the 5.90 kΩ resistor. Check eligible Basic and Preferred Extended parts, actual loading fees, minimum order quantities and attrition against a factory quote. [Parts list](Components.md#previous-parts-list) · [Source list](Components.md#previous-parts-list) · [JLC pricing](https://jlcpcb.com/help/article/pcb-assembly-price)

| Use | Selected MPN or value | JLC ID |
| --- | --- | --- |
| 100 nF X7R bypass | Samsung CL05B104KO5NNNC, 0402 | C1525 Basic |
| 10 kΩ and 100 kΩ, 1% | 0402WGF1002TCE and 0402WGF1003TCE | C25744 and C25741 Basic |
| Removable zero ohm link | 0402WGF0000TCE | C17168 Basic |
| 220 nF ADC CAP | Samsung CL10B224KA8NNNC, 0603 | C21120 Basic |

For calibration, reuse the 0805 RC0805FR-071ML for 1 MΩ and use two of the selected 100 kΩ resistors in series for 200 kΩ. For both midpoint dividers, use the existing 0.1% RT0402BRD071KL and RT0402BRD072KL. This removes the separate 1 MΩ, 200 kΩ, precision 15 kΩ and precision 10 kΩ reels. The midpoint remains 2.00 V nominal, with 1.6 mA additional draw across both banks. Keep the C0G feedback, injection, coupling and shaping capacitors and the 0805 detector bleed resistors. Their dielectric, leakage and stability matter at the input.

## Motherboard

The table counts fitted pieces, including the module and its supplied four pin strip separately. The loose 256 GB card is excluded. Use SOIC packages with visible leads and individual passives in 0805 or larger. Assembly uses DigiKey parts and a purchased Pololu module.

| Qty | Area | Selected parts and connections |
| ---: | --- | --- |
| 4 | Entry and connectors | Molex 0877583416 host mate, Hirose HIF3FB-20DA-2.54DSA(71) straight female, Molex 0472192001 hinged SD socket and Littelfuse 0451.250MRL series fuse candidate. Withdraw host pin 17 and retain its isolated labeled pad. The fuse feeds internal pin 1. [Host mate](https://www.digikey.com/en/products/detail/molex/0877583416/717568) · [Hirose mating list](https://www.hirose.com/en/product/p/CL0616-0204-5-71) · [Female socket](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/HIF3FB-20DA-2-54DSA-71/1828699) · [SD socket](https://www.digikey.com/en/products/detail/molex/0472192001/3044807) · [Fuse](https://www.digikey.com/en/products/detail/littelfuse-inc/0451-250MRL/700810) |
| 6 | Temperature | Two TI TMP75AIDR in SOIC-8, two 100 nF bypasses and two 3.3 kΩ host bus pullups. FAR uses 0x48, NEAR uses 0x49. Keep NEAR clear of the SD regulator. The daughter TMP117 uses 0x4A. [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TMP75AIDR/736070) |
| 9 | SD power | Pololu D24V5F3 (2842) and supplied strip, one NX3008NBK,215 at GP10, one 2N7002-7-F at shutdown, one 47 kΩ gate pullup, a 10 µF input capacitor, 22 µF and 100 nF at the socket, and a 1 kΩ discharge resistor. Feed the module from internal pin 20. GP10 and the two transistors hold SHDN low at reset and release it to enable writes. The module pulls SHDN toward VIN internally. [DigiKey Marketplace](https://www.digikey.com/en/products/detail/pololu/2842/10451169) · [Pololu schematic and pin behavior](https://www.pololu.com/product/2842) |
| 13 | SD interface | Two 74LVC125AS14-13 SOIC buffers with two 100 nF bypasses. An NX3008NBK,215 and DMN2050L-7 control the enables. One 4816P-1-103LF array provides eight isolated 10 kΩ resistors for five card pullups, card CLK low, host CS high and a return buffer enable pullup. A 4.7 kΩ resistor holds GP10 low at reset. Four 33 Ω resistors damp the buffer outputs. The SD powered buffer drives CLK, CMD and CS when GP10 is asserted. The host powered buffer returns DAT0 when the SD rail is present. Verify partial power behavior. [Buffers](https://www.digikey.com/en/products/detail/diodes-incorporated/74LVC125AS14-13/4249434) · [Array](https://www.digikey.com/en/products/detail/bourns-inc/4816P-1-103LF/1958036) · [FETs](https://www.digikey.com/en/products/detail/diodes-incorporated/2N7002-7-F/717681) |
| 5 | MicroLab digital interface | Two 4.7 kΩ pulls hold GP4 DOUT and GP11 power good low. A 47 kΩ pull holds GP6 DRDY high. Two 33 Ω series resistors at the host mate serve GP2 SCLK and GP3 DIN. Keep ADC and SD clocks on separate buses. |

Use the saved DigiKey passive selections for the stated values. The 0805 resistors are Yageo RC0805FR-071KL, RC0805FR-073K3L, RC0805FR-0733RL and RC0805FR-0747KL. The 100 nF capacitor is CC0805KRX7R9BB104. The module input and card bulk choices are GRM31CR71E106KA12L and GRM32ER71C226KE18L. Check effective capacitance at the operating voltage. [Passive ordering details](Components.md#previous-parts-list)

Select Kingston SDCS3/256GB. Qualify the actual lot for SPI initialization, peak write current, busy time and interrupted writes. Order five bare boards of each design with two daughters populated on one face. For two instruments, allow a spare connector pair, module and card, one spare of each base IC type and spare common passives. Use team stock or Thorlabs for the eight detectors per instrument. [Card](https://www.digikey.com/en/products/detail/kingston-technology/SDCS3-256GB/26858492) · [FDS100](https://www.thorlabs.com/item/FDS100) · [FDS1010](https://www.thorlabs.com/item/FDS1010)

## Power and fit to confirm

At 10.8 V input and assumed 85% conversion efficiency, a 90 mA acquisition load on 5.63 V plus a 170 mA write on 3.28 V implies about 116 mA at the entry before other losses. The amplifiers alone draw 62.4 mA typical on 5 V. These are planning loads. Measure startup and simultaneous acquisition and writes. The 49.9 kΩ ILIM resistor sets 240 mA nominal overload regulation. The estimated 210 mA breaker threshold and 4 ms delay carry the manufacturer’s tolerance and need bench confirmation. At 12 V the 100 nF slew capacitor targets about 9.6 ms. The nominal undervoltage thresholds are 9.35 V falling and 10.12 V rising. Overvoltage trips near 14.28 V and releases near 13.20 V. Confirm thresholds and fuse coordination against the host specification. U21’s thermal pad follows its RTN pin. The normally closed PhotoMOS contact keeps shutdown referenced to RTN during reverse input. Two parallel 10 kΩ resistors hold GP8 low at reset. Keep the RTN island and its control parts together during routing. The upstream trace and Hirose contact rely on the base fuse for faults ahead of the electronic breaker. A trip removes both ADC and SD power. [Electronic fuse](https://www.ti.com/lit/ds/symlink/tps2660.pdf)

Fit the actual 20 contact housings, SD module with its strip and hinged socket in the closed cassette. Check extraction, the M2 driver envelope, detector solder access and heat at the three temperature sites. The hardware fit and noise figures remain unmeasured.

## Previous parts list

Quantities are per board. The source and order codes record the previous sourcing pass.

### Motherboard

| Part | Qty | Value | References | Assembly and source |
| --- | ---: | --- | --- | --- |
| Littelfuse 0451.250MRL | 1 | 250mA | F1 | Hand, DigiKey |
| Molex 0472192001 | 1 | microSDXC | J3 | Hand, DigiKey |
| Molex 0877583416 | 1 | 0877583416 | J1 | Hand, DigiKey |
| Pololu 2842 | 1 | D24V5F3 | U1 | Hand, DigiKey Marketplace |
| Diodes Incorporated 2N7002-7-F | 1 | 2N7002-7-F | Q2 | Hand, DigiKey |
| Bourns 4816P-1-103LF | 1 | 8 × 10K | RN1 | Hand, DigiKey |
| Diodes Incorporated 74LVC125AS14-13 | 2 | 74LVC125AS14-13 | U2, U3 | Hand, DigiKey |
| Yageo CC0805KRX7R9BB104 | 5 | 100n | C3, C4, C5, C6, C7 | Hand, DigiKey |
| Diodes Incorporated DMN2050L-7 | 1 | DMN2050L-7 | Q4 | Hand, DigiKey |
| Murata GRM31CR71E106KA12L | 1 | 10u/25 | C1 | Hand, DigiKey |
| Murata GRM32ER71C226KE18L | 1 | 22u/16 | C2 | Hand, DigiKey |
| Hirose HIF3FB-20DA-2.54DSA(71) | 1 | HIF3FB-20DA-2.54DSA(71) | J2 | Hand, DigiKey |
| Nexperia NX3008NBK,215 | 2 | NX3008NBK,215 | Q1, Q3 | Hand, DigiKey |
| Yageo RC0805FR-071KL | 1 | 1K | R8 | Hand, DigiKey |
| Yageo RC0805FR-0733RL | 6 | 33R | R1, R2, R10, R11, R12, R13 | Hand, DigiKey |
| Yageo RC0805FR-073K3L | 2 | 3K3 | R14, R15 | Hand, DigiKey |
| Yageo RC0805FR-0747KL | 3 | 47K | R4, R6, R9 | Hand, DigiKey |
| Yageo RC0805FR-074K7L | 3 | 4K7 | R3, R5, R7 | Hand, DigiKey |
| Texas Instruments TMP75AIDR | 2 | TMP75 NEAR 0x49 / TMP75 FAR 0x48 | U4, U5 | Hand, DigiKey |
| Pololu  | 1 | Supplied 1 × 4 straight strip, 2.54 mm | U1 strip | Included accessory, Included with Pololu 2842 |
| Kingston SDCS3/256GB | 1 | 256 GB microSDXC | J3 media | Removable medium, DigiKey, qualify actual media lot |

### Daughterboard

| Part | Qty | Value | References | Assembly and source |
| --- | ---: | --- | --- | --- |
| Thorlabs FDS100 | 4 | FDS100 | J2, J4, J6, J8 | Hand, Detector supplier |
| Thorlabs FDS1010 | 4 | FDS1010 | J3, J5, J7, J9 | Hand, Detector supplier |
| Hirose HIF3F-20PA-2.54DS(71) | 1 | HIF3F-20PA-2.54DS(71) | J1 | Hand, DigiKey |
| UNI-ROYAL 0402WGF0000TCE | 8 | 0R | R107, R207, R307, R407, R507, R607, R707, R807 | JLC front, JLC Basic C17168 |
| UNI-ROYAL 0402WGF1002TCE | 21 | 10k | R102, R202, R302, R402, R502, R602, R702, R802, R940, R950, R960, R961, R962, R963, R964, R973, R975, R977, R980, R982, R993 | JLC front, JLC Basic C25744 |
| UNI-ROYAL 0402WGF1003TCE | 20 | 100k | R106, R206, R306, R406, R506, R606, R706, R806, R932, R934, R965, R966, R967, R968, R969, R970, R971, R983, R984, R992 | JLC front, JLC Basic C25741 |
| UNI-ROYAL 0402WGF7502TCE | 1 | 75k | R974 | JLC front, JLC Basic C25798 |
| Diodes Incorporated 2N7002DW-7-F | 2 | 2N7002DW-7-F | Q1, Q2 | JLC front, JLC Extended C83571 |
| Texas Instruments ADS131M08IPBSR | 1 | ADS131M08IPBSR | U17 | JLC front, JLC Extended C2862610 |
| Panasonic Industry AQY4C2P1X | 1 | AQY4C2P1X | U22 | JLC front, JLC Extended C6507086 |
| Diodes Incorporated B140HW-7 | 1 | B140HW-7 | D1 | JLC front, JLC Extended C134429 |
| Samsung Electro-Mechanics CL05B104KO5NNNC | 23 | 100n | C105, C205, C305, C405, C505, C605, C705, C805, C912, C922, C930, C940, C941, C942, C943, C953, C954, C960, C961, C962, C963, C965, C979 | JLC front, JLC Basic C1525 |
| Samsung Electro-Mechanics CL10B104KB8NNNC | 2 | 100n 50V | C964, C967 | JLC front, JLC Basic C1591 |
| Samsung Electro-Mechanics CL10B105KA8NNNC | 10 | 1u | C101, C201, C301, C401, C501, C601, C701, C801, C950, C951 | JLC front, JLC Extended C29936 |
| Samsung Electro-Mechanics CL10B224KA8NNNC | 1 | 220n | C952 | JLC front, JLC Basic C21120 |
| Vishay CRCW080510M0FKEA | 20 | 10M | R101, R103, R104, R203, R204, R301, R303, R304, R403, R404, R501, R503, R504, R603, R604, R701, R703, R704, R803, R804 | JLC front, JLC Extended C844596 |
| Taiyo Yuden EMK316BB7226ML-T | 1 | 22u 16V | C968 | JLC front, JLC Extended C385906 |
| Murata GRM1555C1H101JA01D | 6 | 100p C0G | C104, C304, C504, C704, C931, C932 | JLC front, JLC Extended C77177 |
| Murata GRM1555C1H102JA01D | 8 | 1n C0G | C107, C207, C307, C407, C507, C607, C707, C807 | JLC front, JLC Extended C76947 |
| Murata GRM1555C1H221JA01D | 4 | 220p C0G | C204, C404, C604, C804 | JLC front, JLC Extended C71693 |
| Murata GRM1555C1H2R2CA01D | 16 | 2.2p C0G | C103, C106, C203, C206, C303, C306, C403, C406, C503, C506, C603, C606, C703, C706, C803, C806 | JLC front, LCSC catalog; confirm JLC match C85938 |
| Murata GRM155R71C474KE01D | 4 | 470n | C971, C972, C976, C977 | JLC front, JLC Extended C471404 |
| Murata GRM1885C1H103JA01D | 8 | 10n C0G | C102, C202, C302, C402, C502, C602, C702, C802 | JLC front, LCSC catalog; confirm JLC match C85973 |
| Murata GRM21BR61C106KE15L | 6 | 10u | C910, C911, C920, C921, C969, C974 | JLC front, JLC Extended C77075 |
| Murata GRM21BR61C226ME44K | 2 | 22u LDO | C970, C975 | JLC front, JLC Extended C3901113 |
| Murata GRM31CR71E106KA12L | 1 | 10u 25V | C966 | JLC front, JLC Extended C77093 |
| Texas Instruments LMR51606YFDBVR | 1 | LMR51606YFDBVR | U23 | JLC front, JLC Extended C22439294 |
| Texas Instruments OPA1656IDR | 8 | OPA1656IDR | U1, U2, U3, U4, U5, U6, U7, U8 | JLC front, JLC Extended C1849431 |
| YXC OT2JI-111-8.192M | 1 | OT2JI-111-8.192M | Y1 | JLC front, JLC Extended C7425393 |
| Yageo RC0402FR-0710K5L | 1 | 10.5k | R990 | JLC front, JLC Extended C171695 |
| Yageo RC0402FR-07110KL | 1 | 110k | R976 | JLC front, LCSC catalog; confirm JLC match C138065 |
| Yageo RC0402FR-073K16L | 8 | 3.16k | R105, R205, R305, R405, R505, R605, R705, R805 | JLC front, JLC Extended C163466 |
| Yageo RC0402FR-0749K9L | 1 | 49.9k | R978 | JLC front, JLC Extended C137969 |
| Yageo RC0402FR-075K9L | 1 | 5.90k | R985 | JLC front, DigiKey exact MPN; confirm JLC sourcing |
| Yageo RC0402FR-0760K4L | 2 | 60.4k | R979, R981 | JLC front, LCSC catalog; confirm JLC match C327333 |
| Yageo RC0603FR-0733RL | 2 | 33R | R951, R972 | JLC front, LCSC catalog; confirm JLC match C108661 |
| Yageo RC0603FR-0747RL | 2 | 47R | R912, R922 | JLC front, JLC Extended C114623 |
| Yageo RC0805FR-071ML | 5 | 1M | R201, R401, R601, R801, R930 | JLC front, JLC Extended C107700 |
| Yageo RT0402BRD071KL | 12 | 1k 0.1% | R111, R211, R311, R411, R511, R611, R711, R811, R913, R923, R931, R933 | JLC front, JLC Extended C852624 |
| Yageo RT0402BRD072KL | 38 | 2k 0.1% | R108, R109, R110, R112, R208, R209, R210, R212, R308, R309, R310, R312, R408, R409, R410, R412, R508, R509, R510, R512, R608, R609, R610, R612, R708, R709, R710, R712, R808, R809, R810, R812, R910, R911, R920, R921, R986, R991 | JLC front, LCSC catalog; confirm JLC match C852711 |
| Texas Instruments SN74LVC541ARGYR | 2 | SN74LVC541ARGYR | U19, U20 | JLC front, LCSC catalog identity; Mouser exact MPN; confirm JLC sourcing or consignment C2675517 |
| Bourns SRP4020TA-220M | 1 | 22uH | L1 | JLC front, JLC Extended C1847949 |
| Texas Instruments TLV803EA29DBZR | 1 | TLV803EA29DBZR | U16 | JLC front, JLC Extended C1852114 |
| Texas Instruments TLV809EA46DBZR | 1 | TLV809EA46DBZR | U26 | JLC front, LCSC catalog; confirm JLC match C1852111 |
| Texas Instruments TLV9062IDSGR | 2 | TLV9062IDSGR | U10, U11 | JLC front, JLC Extended C2058009 |
| Texas Instruments TMP117AIDRVR | 1 | TMP117AIDRVR | U18 | JLC front, JLC Extended C699536 |
| Texas Instruments TMUX1119DCKR | 1 | TMUX1119DCKR | U12 | JLC front, JLC Extended C2673327 |
| Texas Instruments TMUX1511PWR | 3 | TMUX1511PWR | U13, U14, U15 | JLC front, LCSC catalog; confirm JLC match C2866750 |
| Texas Instruments TPS26601RHFR | 1 | TPS26601RHFR | U21 | JLC front, LCSC catalog; confirm JLC match C1849471 |
| Texas Instruments TPS7A8101DRBT | 2 | TPS7A8101DRBT | U24, U25 | JLC front, JLC Extended C139650 |
