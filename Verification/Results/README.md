# V6 test results

1 December 2026. These results cover the routed boards, generated manufacturing files, desktop acquisition code and saved print files.

| Check | Result |
| --- | --- |
| KiCad 10.0.8 | Both boards passed ERC, DRC and schematic parity. Copper reconstruction matched 680 motherboard terminals and 100 upright terminals. All 26 packaged fabrication files matched fresh plots apart from timestamps. |
| Assembly | JLCPCB fits 223 parts on the motherboard top, including J4 MicroSD and L1, and 15 on the upright back. The team fits 6 motherboard parts and 18 upright parts and solders the 18 seam contacts. [Register by footprint](Assembly%20register.csv) |
| Receiver simulation | All eight injected signals reached their assigned ADC channels. At 375 pF and 10 nA leakage the SPICE transient gave 1.814 to 2.016 mV for a 0.5 fC lower pulse over 128 sample phases. The analytical noise estimate was 2.404 mV RMS. Independent triggering still needs a bench measurement. |
| Desktop acquisition | The nominal replay recovered 43,200 events. After a torn host row, 48 of 63 cut positions also lost the following intact row. A rejected batch retained a partial event. [Replay summary](Acquisition%20replay.txt) |
| Mechanical files | The Fusion archive opened as an intact container. Both H2D projects reopened and resliced independently. All seven saved toolpaths matched their digests. The 29 cassette parts retained their source mesh geometry. The two reader tabs cleared their pockets in the sliced paths. [File and plate checks](File%20checks.json) |

[Motherboard component locator](Motherboard%20locator.html) · [Upright component locator](Daughterboard%20locator.html)

[Native and receiver check results](Electrical%20checks.txt) · [Inputs for both runs](Electrical%20inputs.json) · [Earlier December 1 reports and fault cases](Electrical%20evidence.zip) · [Station 1 bench procedure](../Electrical/Improvement%20review/Station%201%20bench.md) · [Supplier requirements](../Factory%20review/Supplier%20review.md)

File checks.json records the local run directories for the earlier evidence ZIP. The later native and receiver summaries above identify their own runs and input hashes. The schematic links, current component locators and offline galleries were checked after the project reorganization.

Run `./Tools/Electrical/ee check` and `./Tools/Electrical/ee simulate` from V6 to repeat the electrical checks. Physical fit, dark response and acquisition during card writes need hardware.
