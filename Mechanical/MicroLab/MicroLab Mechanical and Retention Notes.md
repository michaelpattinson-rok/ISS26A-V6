# MicroLab mechanical and retention notes

**Summary:** This note separates the provider's nominal experiment volume from source-card/enclosure geometry and received-hardware measurements. It records the source-CAD card-groove dimensions, the clear-tube/aluminum-end material discrepancy, and the axial retention, end-cap gap, launch-load and mass questions that remain unresolved. It supports planning and inspection; it does not certify fit, a retention design, permitted modifications or flight qualification.

Updated **2026-10-20**. Source files are described in the [mechanical folder guide](Mechanical/Mechanical%20Folder%20Guide.md).

## Dimensions and boundaries

| Item | Value | Evidence and limit |
| --- | --- | --- |
| Nominal internal experiment space | 105 ×45 ×44 mm | [Provider MicroLab guide](IRLD1-ISS%20Research%20Lab%20MicroLab-111026-234518.pdf), p1. No common usable-volume datum, local intrusion map or tolerance is given. |
| Source experiment-card maximum outline | 121 ×44 mm | [Blank-card STEP](ISS300_Exp_Template.step); shaped shoulders/tabs must be preserved. This includes a different boundary from usable experiment space. |
| Component-width illustration | 40 mm central width within the 44 mm card | [Experiment-board guide](IRLD1-Experiment%20Circuit%20Board-170926-225414.pdf), p5. Its edge allowances are not a measured groove-depth specification. |
| Source middle tube outer bounds | Approximately 48 ×47.5 ×130.5 mm | Original source model, not usable cavity dimensions. |
| Nominal slot opening at the card edge | Approximately 1.888 mm | Derived from the preserved source-CAD cross-section at world Y=50 mm; drafted slot faces, not a uniform tolerance-controlled slot specification. |
| Groove depth into each side | Approximately 1.0 mm | Same source section, from lip to back. |
| Centered 44 mm card: edge-to-groove-back clearance | Approximately 0.5 mm on each side | Nominal geometric calculation; actual lateral float and assembled frame need measurement. |
| Centered card: edge overlap under each lip | Approximately 0.5 mm | Same nominal source section; not a strength or retention rating. |

Groove values derive from the saved [native rail-section response](../../V3/Agents/Runtime/MainV3/36-rail-faces-response.json) and [rail-seating evidence](../../V3/Agents/Runtime/MainV3/Discrepancy%20Review/rail-seating-evidence.json), with the earlier [rail/connector review](../../V3/Agents/04%20Mechanical/MainV3/Rail%20and%20Connector%20Review.md) documenting source identity and its limits. They describe a source model at one section, not a newly measured received MicroLab.

The reference groove has inclined faces. Subtracting a chosen PCB thickness from 1.888 mm gives only a nominal clearance at that section: coatings, bow, manufacturing tolerance, the groove's slope, shims and connector pose still matter. No board thickness is selected by this note. The custom card's 121 mm length cannot be compared directly with the guide's 105 mm usable-space statement to infer end-cap interference or free volume.

## What retains the card?

The source model contains longitudinal card-edge guides and the host connector. Guides constrain lateral/vertical motion but do not establish a positive axial lock. The supplied records do not establish a rated detent, card-to-enclosure screw, controlled end-cap clamp/preload or connector retention force. End pieces can geometrically bound travel without holding the card firmly or unloading connector/solder joints.

The [V4 native interface review](../../V4/Agents/Runtime/Native%20Review%20Candidate%202026-10-20/Reports/Interface%20Decision.md) explicitly leaves a positive axial load path unresolved. Screws attaching a detector frame to the PCB do not, by themselves, attach that PCB to the host. A rigid CAD fixture is an assembly-position device, not physical hardware.

| Question | Status |
| --- | --- |
| Actual fitted-cap gap to the fully seated current card/frame | Unconfirmed; needs a dimensioned assembled interface or received-unit measurement. |
| Surface intentionally contacted/preloaded by the end cap | Unconfirmed. |
| Specified axial acceleration, retention force, shock/vibration spectrum and test criteria | Not found in the supplied provider references. |
| Permission for foam, added clips/screws or host alterations | Not established by the supplied documents. |
| Maximum experiment mass and allowed additional retention volume | Not found; the team's approximate 0.1 kg assembly is not an approved limit. |

For scale only, a 0.1 kg assembly produces 9.81 N at10 g, 19.61 N at20 g and 29.42 N at30 g, using F=ma. These are illustrative inertial loads, not MicroLab test requirements, and include no design margin or dynamic response.

## Materials: preserve the discrepancy

The original provider guide p1 says **aluminum enclosure**; the source tube is named `EnclosureMetalPrinted`. Later user clarification, recorded in the [source/model record](../../V3/Agents/04%20Mechanical/MainV3/Model%20and%20Source%20Record.md), describes **a mostly transparent, acrylic-like plastic middle tube and aluminum end assemblies**. That is the current project interpretation, not verified polymer/alloy identification. Display opacity is not optical transmission; neither filenames nor rendered appearance establish thermal, structural or radiation-transport properties.

Obtain actual material grade, wall/slot dimensions and hardware revision before using them in strength, thermal or particle-transport calculations. Keep source geometry and user-reported material identity separately labeled until reconciled.

## Retention design implications

The experiment-board guide p1 explicitly says the custom PCB can provide mounting points for mechanical components. It does not authorize drilling the host, changing its seals, or loading its end cap with an arbitrary spacer.

A candidate solution is positive axial capture through the experiment frame into an accepted host stop, with independent detector-body and lead retention. A compliant pad may remove rattle, but its compression, tolerance stack, creep and material acceptability need definition. Do not assume foam alone is a qualified launch restraint or apply uncontrolled preload through the PCB/header. Preserve connector seating, tool access, enclosure closure/seals and all required clearance.

Before releasing a particular card/frame, confirm the actual end-cap gap/contact face, groove geometry, permitted retention method/materials, maximum mass and provider load/test requirements. Existing V3 custom-model gap values and printed capture features are design-specific; they are not a published stock-MicroLab fit or a validated V4 retention solution.
