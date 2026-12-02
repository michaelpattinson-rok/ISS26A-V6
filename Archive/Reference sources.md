# Earlier designs and reference files

V6 shares detector families with earlier boards. Its two native KiCad projects and the Rev 3 cassette live in the [active project](../README.md). The V4 studies, package drawings and verifier scripts are included here. Links for V5, the Devboard and the shared Docker runner open in the wider ISS workspace. Use the [source register](Reference%20sources.json) to locate an original by path and checksum.

| Design | Sources |
| --- | --- |
| V5 R45 | [Mainboard s7](../../PCB's/V5/R45%20Main%20KiCad/R45_owner_routed.kicad_pro) · [Mezzanine m9d101](../../PCB's/V5/R45%20Half%20PCB/half_freeze5c.kicad_pro) · [MicroLab interface](../../ISS%20Main/ISS26-v1-Electrical-Mechanical-main%202/Reviews/FDS1010-Uncooled-Return-20261015/Performance-Plan-20261018/RELEASE-R45-20261112/R45-MICROLAB-ICD-20261119.md) |
| V5 verification | [Order review](../../PCB's/V5/Verification/R45%20V5%20Order%20Readiness%202026-11-28.md) · [Native check results](../../Docker/R45%20V5%20Verification/Runs/2026-11-28.1FYfYA/summary.json) · [Fabrication files](../../ISS%20Main/ISS26-v1-Electrical-Mechanical-main%202/Reviews/FDS1010-Uncooled-Return-20261015/Performance-Plan-20261018/RELEASE-R45-20261112/ORDER-PANELS-D99-20261119/PANEL_P1_gerbers_JLC.zip) |
| V4 | [Acquisition and connector plans](V4/) · [Circuit manifest](V4/V4%20Circuit%20Manifest.json) |
| V3 and Devboard E | [Design history](../Everything.md) · [Devboard project](../../Devboard%20E/) |
| Detector packages | [Thorlabs FDS100](../Mechanical/Detectors/FDS100/) · [Thorlabs FDS1010](../Mechanical/Detectors/FDS1010/) |
| Design tools | [Versioned V5 verifier and scripts](../Tools/Legacy%20KiCad/README.md) · [Shared V5 runner](../../Docker/R45%20V5%20Verification/README.md) |

The [source register](Reference%20sources.json) records 224 files by SHA256. Paths in the register are relative to the V6 root. The 162 V5 electrical and manufacturing files point to verified originals in the parent ISS workspace. The V4 studies, detector documents and earlier verifier scripts are retained locally, including the historical runner revision. For firmware extracted from a provider ZIP, the register identifies the member and its digest. The wider V3 and V4 collection is on the external ISS archive. Links inside frozen reference files use their original folder layout. The register gives the original location for those links. The [full FDS100 source folder](../../Context%20Resources/FDS100%20References/) includes the earlier Rev K drawing and the collection manifest.
