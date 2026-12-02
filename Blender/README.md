# V6 MicroLab in Blender

For the current Rev 3 cassette, board faces and joint cameras, open the [editable V6 gallery](../Visual%20Rendering/README.md).

[Complete MicroLab](MicroLab.blend) · [V6 Boards and Towers](V6%20Boards%20and%20Towers.blend)

**MicroLab.blend** opens the complete instrument. Choose **Exposed MicroLab** to hide the clear guide without moving the populated boards, towers, host electronics or end assemblies. Choose **Board surface markings** for a close view of the two boards. The front and back white legends and ISS logos are native KiCad artwork imported as editable geometry, alongside the routed copper, plated pads and solder mask. Materials distinguish the printed cassette, detector cases, lead insulation, optical faces and housing. The FDS100 names and quadrant marks sit below the installed cans on both faces of the upright. Each Blender file records the KiCad source hashes so the artwork can be checked against the routed boards.

**V6 Boards and Towers.blend** appends only the experiment collection. Frame 90 shows the two tower assemblies separated around the upright. Frame 1 restores the source registration. The carriers, lids, seats, detectors, combs, bracket, restraint and fasteners remain individually selectable. Intermediate poses illustrate the stack and mating directions. The saved scene depicts the Rev 1 cassette. For the routed boards use the current holder, solder the joint with the shells and shutter removed, then fit the supported detectors. [Current assembly order](../Mechanical/Rev%202%20M2.5/Fit%20record.md#assembly)

The provider supplied the 98 host and enclosure solids in the Fusion assembly. The saved scenes use the KiCad artwork at their embedded source hashes. The [current physical markings and board views](../Verification/Factory%20review/Physical%20markings.md) include subsequent silkscreen changes. The PCB source export supplied 212 motherboard and 29 upright package models. Twelve motherboard packages use dimensioned visual models placed on their routed footprints. Their underlying Fusion clearance envelopes are retained in the hidden **Construction references** collection of the complete file. The clear guide material follows the project’s current interpretation. No extra provider markings were added where the source supplied none.

[Closed instrument](Views/Complete%20MicroLab.png) · [Exposed instrument](Views/Exposed%20MicroLab.png) · [Board artwork close view](Views/Board%20surface%20markings.png) · [Exploded assembly](Views/Boards%20and%20towers%20exploded.png)

### Rebuild from V6

Run from the V6 folder with the installed KiCad and Blender. The Fusion export uses the running local Fusion session and opens a copy of the mechanical archive. Rebuilds write temporary data under `Blender/.work`.

```sh
python3 'Mechanical/Rev 1/Source/fusion_run.py' Blender/Source/export_fusion.py
python3 Blender/Source/export_boards.py
'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3' Blender/Source/read_placements.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python Blender/Source/build_microlab.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python Blender/Source/build_exploded.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python Blender/Source/verify_scenes.py
```
