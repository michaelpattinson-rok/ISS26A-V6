# V6 test results

[December 2 preorder closeout](../Electrical/End%20to%20end/Closeout.md) records the trigger correction and the final electrical, firmware, mechanical and retrieval checks.

2 December 2026. These results cover the routed boards, generated manufacturing files, desktop acquisition code and saved print files.

| Check | Result |
| --- | --- |
| KiCad 10.0.8 | Both boards passed ERC, DRC and schematic parity. Copper reconstruction matched 680 motherboard terminals and 100 upright terminals. All 26 packaged fabrication files matched fresh plots apart from timestamps. |
| Assembly | JLCPCB fits 223 parts on the motherboard top, including J4 MicroSD and L1, and 15 on the upright back. The team fits 6 motherboard parts and 18 upright parts and solders the 18 seam contacts. [Register by footprint](Assembly%20register.csv) |
| Receiver simulation | All eight injected signals reached their ADC channels. At 375 pF and 10 nA a 0.5 fC lower pulse reached 1.815 to 2.016 mV over 128 phases. Joined noise was 2.546 mV RMS. The fitted 220 pF shaper gave 0.54 to 0.58 fC known time uncertainty at 32 kS/s. Independent triggering still needs a bench measurement. [Three shapers at three rates](../Electrical/Rear%20sensitivity/README.md#sampling-rate-and-rear-shaping) |
| Power, recovery and interference | Sixteen power cases, eight overload conditions, 28 pickup cases and four shared midpoint noise cases. The feedback fault was detected. [Results and signed traces](../Electrical/Transient%20regressions/Results.md) |
| Desktop acquisition | The ground reader recovered 43,200 events, waveform windows and temperature sets from the two simulated month exports. Shuffled or duplicate packets preserved all four disputed metadata keys. A separate fixture verified 4,096 signed ADC samples. Pairing requires a calibrated and fully observed interval. [Recovery checks](../../Firmware/Recovery.md#reproduce-the-checks) |
| Mechanical files | The Fusion archive opened as an intact container. Both H2D projects reopened and resliced independently. All eight saved toolpaths matched their digests. The 29 cassette parts retained their source mesh geometry. The reader tabs cleared their pockets and the card insertion path cleared the tested card envelope. [File and plate checks](File%20checks.json) |
| Rev 3 assembly | The 22 mm host coupon matches the production nose and all 34 lands. The registered models cleared 418,023 sampled guide trajectories, all 12 PCB screw positions, 18 seam contacts and 20 detector leads in the documented assembly order. Loaded repair at contacts 1, 3 and 16 needs more disassembly. Socket keying, retention and actual tool access need a bench trial. [Geometry and workshop checks](../../Mechanical/Fit/Stage%203/README.md) |

[Motherboard component locator](Motherboard%20locator.html) · [Upright component locator](Daughterboard%20locator.html)

[Native and receiver check results](Electrical%20checks.txt) · [Inputs for both runs](Electrical%20inputs.json) · [Earlier December 1 reports and fault cases](Electrical%20evidence.zip) · [Station 1 bench procedure](../Electrical/Improvement%20review/Station%201%20bench.md) · [Supplier requirements](../Factory%20review/Supplier%20review.md)

File checks.json preserves the December 1 archive hashes. Its `print_recheck_2026_12_02` entry gives the current Bambu project hashes and independent reslice results. The later native and receiver summaries above identify their own runs and input hashes. The schematic links, current component locators and offline galleries were checked after the project reorganization.

Run `./Tools/Electrical/ee check` and `./Tools/Electrical/ee simulate` from V6 to repeat the electrical checks. Physical fit, dark response and acquisition during card writes need hardware.
