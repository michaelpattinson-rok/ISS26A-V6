# V6 gallery source

Open [V6 Gallery.blend](V6%20Gallery.blend) in Blender. It opens on the two boards in their lower holder. Use the **Scene** selector at the top right to choose a board face, a factory or hand soldered state, or one of the seven assembly views. Press **F12** to render that camera. In the Outliner, expand the board or cassette collections to select individual packages, detector leads, screws or printed parts. The scenes share mesh data. Editing a shared mesh affects every view that uses it.

The file contains its geometry, materials, orthographic cameras and studio lights. It opens independently of Fusion and KiCad. The optical section, the sixteenth gallery image, was captured in Fusion from the section analysis named **Optical centers 1 and 3**. Its editable source and original capture are in the mechanical project. [Fusion design](../Mechanical/Rev%203/V6%20Rev%203%20Mechanical.f3d) · [Section capture](../Mechanical/Rev%203/Views/Station%201%20optical%20section.png) · [Fusion view script](../Mechanical/Rev%203/Source/views3.py)

## Folder guide

| Location | Contents |
| --- | --- |
| [Inputs](Inputs/) | Separate KiCad GLB exports for fabrication artwork and placed packages on each board, package coordinates, PCB source hashes and the Rev 3 Fusion mesh export in assembly coordinates. |
| [Source](Source/) | Scripts to refresh the KiCad and Fusion inputs, rebuild the Blender document and render new PNGs. The scene builder reuses the V6 [Blender geometry and material tools](../Blender/Source/). |
| [Cool Images](../Cool%20Images/README.md) | The published gallery and its notes on component models, device markings and solder fillets. |
| [Earlier Blender scenes](../Blender/README.md) | The complete MicroLab and the earlier boards and towers scene. These retain their own mechanical revision and poses. |

## Render a new image

From V6, this command uses the saved scene and the project’s existing Python environment. The command adds the neutral gallery background. Blender’s F12 render has a transparent background.

```sh
.tools/electrical/venv/bin/python 'Visual Rendering/Source/render.py' --view '02 The eighteen mating lands'
```

Output goes to `Visual Rendering/Renders`. Omit `--view` to render all fifteen Blender scenes and include the Fusion section. Use `--scale 25` for a quick preview. The published images remain in Cool Images.

## Refresh after a CAD change

Only refresh the inputs for the design that changed. Run the following commands from V6. The Fusion export uses the running local Fusion bridge, opens the saved archive for reading and closes it without saving. The PCB exporter applies the gallery package substitutions to a temporary copy. For materials or camera changes alone, edit the saved Blender file directly.

```sh
'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3' 'Visual Rendering/Source/export_boards.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' --read-only 'Visual Rendering/Source/export_mechanical.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P 'Visual Rendering/Source/build_gallery.py'
```

The final command rebuilds **V6 Gallery.blend** at its original path. Save hand edited versions under another name before rebuilding. The build checks the current factory references, package counts and nominal Fusion body bounds. When board placement, package choice or mechanical revision changes, review the registration and the affected views against the native files before publishing.

The [cassette guide](../Mechanical/Cassette.pdf) uses the published Rev 3 renders. Rebuild it with [cassette_guide.py](Source/cassette_guide.py) using Python, ReportLab and Pillow.
