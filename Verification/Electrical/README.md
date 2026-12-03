# Electrical verification

## December 2, 2026

The [December 2 detector to export verification](End%20to%20end/README.md) covers both native boards, the MicroLab builds, power transients and blind charge trials. A negative baseline excursion suppressed later channel crossings while both exports reported continuous capture. The report includes the two retrievable exports and the closed station test for this failure.

## Earlier acceptance records

For the December 1 single face production issue, use the [current factory package](../Factory%20review/README.md), [upright hand sequence](../../Daughterboard/README.txt) and [factory versus fitted views](../../Cool%20Images/Hand%20assembly/Actual%20size.pdf). The acceptance package below records its November source hashes.

The [rear detector sensitivity comparison](Rear%20sensitivity/README.md) quantifies the 0.5 fC response, reverse bias, gain headroom and loaded loop stability. Use the [closed station 1 procedure](Improvement%20review/Station%201%20bench.md) for physical measurements.

[Open the offline review](Baseline/index.html) for both schematics, 54 close-ups covering 27 regions, four copper layers per board, front and underside assembly views, native 3D and searchable component locators. [Daily commands and safe editing](../../Tools/Electrical/README.md) · [Accepted source fingerprints](setup-source-hashes.json) · [Toolchain paths](Doctor/environment.json)

| Evidence | Result |
|---|---|
| Native designs | Motherboard 164 connected pin groups and 680 terminals. Daughterboard 20 groups and 100 terminals. Four FDS100 first stages are on the upright. Four amplified outputs cross the 18 lands to the motherboard, which also carries the four local FDS1010 first stages and eight inputs to the ADS131M08. [Motherboard membership](Baseline/Motherboard/connectivity.json) · [Daughterboard membership](Baseline/Daughterboard/connectivity.json) |
| Native rules and factory files | Zero reported ERC violations, DRC violations, unconnected items or parity findings under the existing project rules. Both BOM/CPL pairs matched, including 221 motherboard and 29 upright placements. All 26 packaged artwork files matched fresh plots. Copper/drill reconstruction recovered the expected pin groups at two resolutions and detected injected opens and shorts. [Raw CAM check](Baseline/CAM.log) · [Joint and assembly](Baseline/joint.log) · [Configured rules and severity](Baseline/Motherboard/drc.json) |
| Editable copies | Each board received one schematic annotation and one PCB legend change. The identity edit preserved the file bytes. The two intentional replacements preserved all other source bytes. The native editors reopened the edited examples on isolated copies. Both boards retained pin membership, footprint geometry and native rule findings. Removing a routed OUT1A segment produced an unconnected item on each faulty copy. The temporary fault copies were discarded. [Before and after](Editing/index.html) · [Comparison results](Acceptance/comparison.json) · [GUI identity](Acceptance/editors.json) |
| Circuit model | A 1 kΩ, 1 µF step returned 0.632119 V after 1 ms. Joined transient analysis at 375 pF, 10 nA and 0.5 fC gave **1.814 to 2.016 mV** on ADC 1 across 128 arrival phases. The separate analytical estimate gave 1.821 to 2.024 mV peak, 2.404 mV RMS noise and known-arrival SNR 0.95 to 1.03. [Signed trace and assumptions](Baseline/simulation/assumptions.json) · [Transient sweeps](Baseline/simulation/sweep.csv) · [Analytical noise](Baseline/noise.log) · [AC response](Baseline/simulation/ac.svg) |

### Visual and physical limits

Both schematic previews and the copper, assembly, 3D and critical region views were opened for inspection. The updated ADC reference crop includes U6 and C50. The upright seam crop shows every pad number and all nine signal labels. Reading a mirrored physical underside is essential when identifying anode and cathode. Fabrication references can overlap printed marks in the combined assembly overlay. Use the copper and legend view to distinguish physical ink. A crop can intentionally clip unrelated neighbors near its boundary.

The motherboard references ten unavailable stock model paths. Sixteen motherboard and nine daughterboard footprints have no model assigned, including the detector landings, both joint halves and several mechanical features. Omitted bodies have no verified height in the KiCad views. [Model coverage by footprint](Acceptance/model-coverage.json) [Motherboard model inventory](Baseline/Motherboard/geometry.json) · [Upright model inventory](Baseline/Daughterboard/geometry.json)

The numerical checks use linear amplifiers and ideal rails. They do not characterize warm leakage, board pickup, clipping or radiation response. First article work still includes dark detector charge scans and false trigger rates, single channel crosstalk, SD idle versus writing, host power and startup, ADC timing/CRC/missed frames during writes, recovery after interrupted writes and physical Rev 3 fit. Exact upright 20 MΩ feedback resistor allocation also remains an order hold. [Bench sequence](../../Control.md) · [Supplier review](../Factory%20review/Supplier%20review.md) · [Mechanical Rev 3](../../Mechanical/Rev%203/Fit%20record.md)

Repeated native 3D renders produced small pixel differences outside the edited text. Use pin groups, footprint data, native source and the matching 2D view to interpret a difference. Early setup trials selected a redundant route segment that DRC correctly accepted. The final fault test opens a confirmed OUT1A connection. The initial loose KiCad copies failed strict signature assessment after acquiring cloud metadata. The accepted installation uses the notarized app inside its original image. macOS controls trust records and filesystem metadata.

The [current motherboard locator](../Results/Motherboard%20locator.html) and [current upright locator](../Results/Daughterboard%20locator.html) use the routed production files. The local launcher stages each run under .tools/electrical/runs. This directory preserves the accepted November reviews. For the current boards and assembly counts, open the [December results](../Results/README.md). [Acceptance checks](Acceptance/results.json) · [Installed Python licenses](python-licenses.json)

### Improvement review, November 30, 2026

The [decision report](Improvement%20review/README.md) includes fresh native, CAM and receiver checks, [annotated service views and schematic proposals](Improvement%20review/Views/index.html), and a [station 1 bench procedure](Improvement%20review/Station%201%20bench.md). The desktop cut test lost an intact successor at 48 of 63 truncation positions. The feedback value fault appeared in the compare report while its exit status remained zero. The nominal lower known arrival SNR was 0.86 to 0.94 with modeled shared midpoint noise. Qualification still needs measurements on the actual card, instrument and Rev 3 fixture. [Ranked evidence](Improvement%20review/Findings.md)
