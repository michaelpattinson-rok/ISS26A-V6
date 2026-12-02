# FDS100 detector reference guide

**Summary:** This collection contains two unchanged Thorlabs FDS100 datasheets and official TI references for its proposed amplifier and separate ADC bank. It explains the detector specifications, verified package pinout and the limits of applying optical specifications to the ISS experiment. The newer retrieved FDS100 revision is Rev M (2017), not a verified current 2026 release. V4's proposed 2×2, four-pair integration is documented separately and is not established by these PDFs.

Collected and checked: **2026-10-20**, America/Los_Angeles.

## Downloaded files and provenance

| File | Source and use |
| --- | --- |
| [FDS100 specification, Rev M, 2017-09-06](FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf) | Four-page Thorlabs document, retrieved from a [public mirror](https://macrogroup.ru/upload/iblock/5bc/1bpviqjtzx5xmnw1mbftafsmolnazvvd/FDS100_SpecSheet.pdf). Preferred retrieved FDS100 reference: p1 specifications, p2 example optical circuit/response, p3 package and pin drawing, p4 handling information. |
| [Historical FDS100 specification, Rev K, 2013-04-17](Historical/FDS100-Thorlabs-SpecSheet-RevK-2013-04-17.pdf) | Three-page manufacturer document from a [University of Pennsylvania mirror](https://www.seas.upenn.edu/~belab/equipment/electrical/FDS100-photodiode.pdf). Historical comparison only; do not mix revisions silently. |
| [ADS8584S ADC datasheet, Rev A, April 2017](Circuit%20References/ADS8584S-TI-Datasheet-RevA-2017-04.pdf) | Unchanged [official TI download](https://www.ti.com/lit/ds/symlink/ads8584s.pdf), 61 pages. Separate four-channel-bank acquisition candidate; not a purchased or qualified selection. |
| [OPA1655/OPA1656 amplifier datasheet, Rev C, September 2022](Circuit%20References/OPA1655-OPA1656-TI-Datasheet-RevC-2022-09.pdf) | Unchanged [official TI download](https://www.ti.com/lit/ds/symlink/opa1656.pdf), 42 pages. OPA1656 SOIC-8 pinout on p3. |

[Source Manifest.json](Source%20Manifest.json) records exact URLs, retrieval date, page counts, sizes and SHA-256 hashes. The four PDFs total 7,978,635 bytes. Direct Thorlabs spec/catalog links tested during this import returned HTML, not valid PDF bytes; those responses were rejected. This collection therefore does not certify the manufacturer's latest revision, stock, price or application approval. [Product page](https://www.thorlabs.com/item/FDS100).

## Manufacturer specifications

Use **Rev M p1** and its stated 25 °C measurement condition unless otherwise noted.

| Property | Published value / condition |
| --- | --- |
| Detector / package | Silicon photodiode / TO-5 |
| Active area | 13 mm²; drawing shows 3.6 ×3.6 mm |
| Optical range | 350–1100 nm |
| Peak / responsivity | 980 nm / 0.65 A/W |
| Capacitance | 24 pF typical at 20 V reverse bias |
| Dark current | 1 nA typical, 20 nA maximum at 20 V |
| Rise / fall | 10 ns /10 ns at 632 nm, 50 Ω load, 20 V |
| Reverse-voltage maximum | 25 V |
| Operating / storage | −40 to +100 °C / −55 to +125 °C |

Rev K p1 gives **0.60 A/W**, whereas Rev M gives **0.65 A/W**; retain that revision distinction. Neither optical responsivity value is a charged-particle calibration.

## Package connections and dimensions

Verified visually against **Rev M p3**, including its **bottom view** and diode symbol:

| Manufacturer lead | Function | Proposed connection |
| ---: | --- | --- |
| 1 | Anode | Dedicated channel input network |
| 2 | Case / ground | Quiet ground return |
| 3 | Cathode | Filtered positive bias |

Drawing dimensions include 8.3 mm can diameter, 9.1 mm flange diameter, 10.2 mm tab-inclusive span, 3.5 mm package height, 38.1 mm leads, 0.4 mm lead diameter and a 5.1 mm lead circle. Recheck received parts and clearances; these are not tolerance-qualified V4 seat dimensions.

Use manufacturer numbering for a direct footprint. A harness landing arranged **A/K/CASE** has a different physical order; label and map it explicitly. Do not infer lead polarity from a rotated top-view photograph.

## Meaning for this experiment

The device produces analog photocurrent under optical illumination; it does not provide a digital pulse, particle identity or energy word. In the proposed direct-ionization application, collected charge must first be amplified and shaped, then sampled by an ADC. Thresholding, height extraction and event association belong to the acquisition system.

The specified wavelength range describes light, not the energies or species of ionizing radiation detected. These PDFs do not establish depletion depth, charge-collection efficiency, ISS count rate, minimum-ionizing-particle efficiency, window/base stopping power, warm-temperature leakage or launch qualification. The 10 ns optical response is not the timing resolution of the planned amplifier/ADC chain. Values measured at 20 V must not be treated as guaranteed at the proposed lower bias.

An FDS100 can supply a separately measured upper reference if its useful particle response and noise support that role. It does not amplify an FDS1010 or lower that detector's intrinsic noise. Keeping lower pretrigger/post-trigger samples after an upper trigger can avoid demanding a lower threshold crossing, but requires a calibrated estimator and accidental-coincidence analysis.

The upper active area is about 13% of the 100 mm² FDS1010 area. That area ratio alone is not the paired-event efficiency: separation, angles, thresholds and the full package/material stack affect acceptance. Its window and metal base are additional material upstream of the coupon. All stations, including the empty control, need matched invariant construction and documented material paths.

## Related project records

- [V4 FDS100 reference and integration notes](../../V4/Agents/01%20Requirements%20and%20Sources/FDS100%20Reference%20and%20Integration%20Notes.md): latest requested architecture and provisional pin allocation.
- [Existing FDS1010 primary reference](../FDS1010%20References/FDS1010-SpecSheet-RevJ-2025-02-07.pdf): separate detector and revision; do not substitute its pin/package data.
- [Earlier FDS1010 ISS count forecast](../../Agents/FDS1010%20ISS%20Count%20Forecast%202026-10-20/FDS1010%20Count%20Forecast.md): conditional FDS1010 singles study, not a prediction for the new upper detectors or coincidence system.

No native board, schematic, firmware or CAD was modified by this reference import. Extraction, visual inspection and download-attempt records are under `Agents/FDS100 Reference Import 2026-10-20`.
