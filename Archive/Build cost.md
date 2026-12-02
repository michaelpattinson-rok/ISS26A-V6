# Earlier V6 cost estimate

Archived at the V6 reset. The parts, assignments and estimates below belong to the retired design. See [design choices](Design%20choices.md) for context.

The current native design uses a 20 contact connector and 37 hand placements on each base. Price its YXC oscillator, integrated protection, quiet regulators, Pololu module, new connector pair and revised feeder list before using a delivered total. Five boards of each design and two factory populated daughters remain the order basis. The figures below preserve the earlier cost comparison. [Selected parts](Components.md)

29 November 2026, USD, delivered to San Jose, CA 95111. Order five of each design. JLC populates one face of two daughters and delivers the other three bare. All five motherboards arrive bare. Budget team population of two motherboards, both daughter headers and sixteen detectors. Three bare spares of each design remain. The figures below are allowances based on public pricing. Final artwork, stock, assembly tier, address and declared goods value determine checkout.

| PCB order | Five bare boards | Components installed by JLC | Assembly and inspection | Lot total |
| --- | ---: | ---: | ---: | ---: |
| Daughter, 79 × 36 mm | $35 | $100 for two | $140 for two | **$275** |
| Motherboard, 112 × 43.8 mm | $65 | $0 | $0 | **$65** |

That is **$7 per bare daughter**, **$127 per populated daughter** ($7 + $50 + $70) and **$13 per bare motherboard**, before freight and duty. Both designs assume four layers, nominal 1.6 mm FR4, standard copper, green mask, white silk both faces and ENIG. The motherboard exceeds 100 mm in one dimension. A $2 promotional board price would understate this order.

For one daughter the $50 parts allowance includes eight OPA1656 (about $10 at listed LCSC pricing), ADC (allow $15), clock and temperature sensor ($8), buffers, switches, supervisor and passives ($17). JLC inventory, part minimums and attrition affect the bill. For the two assemblies, Economic setup plus stencil starts at $9.71. The current sourcing table confirms 23 JLC Extended parts and one Basic. At $3.07 per Extended part, the Economic feeder allowance starts at $70.61 before the six remaining LCSC matches and the oscillator. Standard uses a different feeder charge. Allow $9.84 for six eligible leadless packages to receive X-ray and about $1.60 per thousand SMT joints. The $140 allowance leaves room for more feeders, panel tooling, inspection and a Standard order if needed. The exact oscillator has a DigiKey listing. Include the JLC global sourcing or consignment charge when comparing both tiers to the final BOM. Do not place detectors or the male header on the factory BOM. [Assembly rate card](https://jlcpcb.com/help/article/pcb-assembly-price) · [Amplifier listing](https://www.lcsc.com/product-image/C1849431.html) · [ADC listing](https://jlcpcb.com/partdetail/TexasInstruments-ADS131M08IPBSR/C2862610)

## Parts purchased separately

| DigiKey group | Quantity to buy | Allowance |
| --- | --- | ---: |
| Host and internal connectors | 3 Molex host headers, 3 Hirose males, 3 Hirose females. One spare of each | $42 |
| Base power and logic | 3 each input protection controller, dual MOSFET, sense resistor, buck, inductor, each regulator, supervisor and each LVC buffer. One base repair set | $90 |
| Base temperature | 5 TMP1075 in SOIC, four installed and one spare | $6 |
| Passives and rework inventory | Base passives for two plus at least 10 spares per common value. One spare ADC, two OPA1656, one oscillator, one midpoint dual and one protection switch for daughter repair | $62 |
| Storage electronics | Three sets of hinged socket, TXU0304, buck, shielded inductor, enable circuit and passives. Two fitted and one repair set | $36 |
| 256 GB media | Two cards and one spare. Use the listed $76.34 successor price for the allowance. Qualify the actual SPI card lot | $229.02 |
| **DigiKey merchandise** | Reconfirm cut tape, minimums and stock by exact MPN | **$465.02** |

The DigiKey total covers hand parts and loose spares. The assembled daughter electronics are already paid for at JLC. Allow about **$57 of fitted base electronics** per base, or **$146.34 per hand populated motherboard with a 256 GB card** including its PCB, before freight, tax and labor. The rest of the cart covers daughter headers and spares. Male headers list at about $3.44, female sockets about $4.72, input protection controller about $8.05 and the low noise SOIC 5 V regulator about $8.57. The budget includes hand accessible packages on the base and one factory placed TMP117 per daughter. [Controller](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC4368IMS-1-PBF/6820037) · [Regulator](https://www.digikey.com/en/products/detail/analog-devices-inc/LT1763CS8-5-PBF/961471) [Male header](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/HIF3FC-16PA-2-54DS-71/3978199) · [Female socket](https://www.digikey.com/en/products/detail/hirose-electric-co-ltd/HIF3FB-16DA-2-54DSA-71/3978219) · [Buck](https://www.digikey.com/en/products/detail/texas-instruments/LMR51606YFDBVR/22116862)

**Detector sourcing is the exception.** We found manufacturer and scientific distributor listings for the exact Thorlabs parts. A DigiKey or JLC listing for either exact detector remains unverified. For two instruments, fit eight of each family. Budget ten of each so there are two spares per family. At distributor list prices of $17.55 for FDS100 and $65.46 for FDS1010, that is $175.50 + $654.60 = **$830.10**, including $166.02 of spares. Count usable team stock first. Confirm the actual seller price, shipping, stock and termination compliance before ordering. [FDS100](https://www.thorlabs.com/item/FDS100) · [FDS1010](https://www.thorlabs.com/item/FDS1010) · [Distributor price listings](https://www.govsci.com/searching/supplier/Thorlabs/keyword/Thorlabs/category/699/)

The successor card price is a procurement allowance for a 256 GB lot. The selected SDCS2 generation is discontinued. Confirm SPI compatibility before buying its replacement. [DigiKey 256 GB listing](https://www.digikey.com/en/products/detail/kingston-technology/SDCS3-256GB/26858492)

## Delivered budget

| Shipment | Goods and assembly | US import allowance | Freight | CA tax allowance | Delivered |
| --- | ---: | ---: | ---: | ---: | ---: |
| JLC, both designs together | $340.00 | $119.00 | $35.00 | $34.00 | **$528.00** |
| DigiKey, US ground | $465.02 | Included in domestic price assumption | $8.49 | $46.50 | **$520.01** |
| Detectors, domestic seller | $830.10 | Included in domestic price assumption | $20.00 | $83.01 | **$933.11** |
| **Total** | **$1,635.12** | **$119.00** | **$63.49** | **$163.51** | **$1,981.12** |

The two PCB lots and electronics total **$1,048.01 delivered** if both detector sets and spares are already on hand. JLC's published US advance collection table lists **35% for PCB and 35% for SMT**. The estimate applies that once to $340 and assumes no separate imported stencil. Replace it with the displayed DDP amount at checkout. Sales tax uses San Jose's published 10% on merchandise and assembly as a planning basis. Recheck street address, taxable charges, brokerage or distributor surcharges, freight and any split shipments. A $50 change in the JLC goods value moves this estimate by about $72.50 with those assumptions. Labor, bench equipment, cassette print, M3 hardware, team soldering supplies and qualification testing are outside the electronics estimate. [JLC tariff table](https://rs.jlcpcb.com/static/image/news/Tariff-us.png) · [JLC DDP policy](https://jlcpcb.com/help/article/us-tariff-policy-faq) · [DigiKey shipping](https://www.digikey.com/en/help-support/delivery-information/delivery-time-and-cost) · [California rates](https://cdtfa.ca.gov/taxes-and-fees/rates.aspx)

## Fabrication and inspection

Specify lead free ENIG finish, lead free SAC305 assembly paste and compatible team solder. Match the exact manufacturer part and termination to its declaration. Confirm both Thorlabs packages, including the wire ends. A RoHS statement can include exemptions. Obtain the lot specific evidence if the requirement is zero lead. Use the same approved process on the hand assembled base.

Request fab netlist electrical test on all ten boards, optical inspection of daughter placements and solder joints, and X-ray coverage of hidden joints on both assembled daughters. Confirm included checks, any extra fee, and what records will accompany the order. Review the actual drill, copper, mask, paste, both silk views, BOM, rotation and assembly preview before release. Check panel rails and depanelization tabs against the socket and sensor joints. JLC's default assembly terms do not include board washing. Qualify a cleaning and drying procedure compatible with the detectors and demonstrate dark leakage on both finished daughters. Incoming tests cover host isolation, rails, addresses, individual detector mapping and pulse noise in the closed cassette. [JLC quality control](https://jlcpcb.com/about-us/quality-control) · [Assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) · [Assembly terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service)
