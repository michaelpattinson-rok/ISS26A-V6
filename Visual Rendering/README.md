# V6 gallery source

Open [V6 Gallery.blend](V6%20Gallery.blend) in Blender. It opens on the two boards in their lower holder. Use the **Scene** selector to choose among 32 cameras. Four of them supply the panels in the connector sheet. In the Outliner, expand the board or cassette collections to select packages, detector leads, screws or printed parts. The scenes share mesh data. Editing a shared mesh affects every view that uses it.

The Blender file contains its geometry, materials, orthographic cameras and lights. For **F12** with Metal, select the GPU under **Preferences → System → Cycles Render Devices**. The camera renders have transparent backgrounds. The Station 1 optical section is cut through the Rev 3 meshes at Y = −10.55 mm, the plane used by the Fusion analysis **Optical centers 1 and 3**. The native capture remains in the mechanical project. [Fusion design](../Mechanical/Rev%203/V6%20Rev%203%20Mechanical.f3d) · [Native section capture](../Mechanical/Rev%203/Views/Station%201%20optical%20section.png) · [Fusion view script](../Mechanical/Rev%203/Source/views3.py)

| Location | Contents |
| --- | --- |
| [Inputs](Inputs/) | KiCad fabrication artwork and placed packages, package coordinates, board hashes and Rev 3 Fusion meshes in assembly coordinates. |
| [Source](Source/) | CAD exporters, scene builder, Metal Cycles runner and gallery exporter. The builder shares materials and geometry tools with the [MicroLab scenes](../Blender/Source/). |
| [Cool Images](../Cool%20Images/README.md) | Finished gallery, 4K copies and notes on modeled parts and markings. |

## Solder and hardware

The component feet sit in a thin solder layer on the KiCad copper. Each exposed terminal has a curved fillet sized to its land. The detector joints wrap around the emerging leads. At the right angle joint, 18 fillets join the motherboard to the contact face of the upright. The upright’s rear face stays clear. Factory and hand assembly views show the joints fitted at each stage.

The screws have helical threads, chamfered tips and recessed drives. The M1.4 pan head uses a catalogue cross recess. The M2.5 socket head takes a 2 mm hex key. The host plug is shown seated. Its nominal free tail gap is 1.50 mm and the modeled outer copper faces span 1.59 mm. Confirm plug fit on the nose coupon and check the kit screw heads before using the model to judge driver access. [M1.4 head reference](https://www.accu.co.uk/phillips-pan-head-screws/65355-SIP-M1-4-5-A2) · [Rev 3 hardware](../Mechanical/Rev%203/Fit%20record.md)

## Render from the saved scene

From V6, run a single camera with the project’s existing Python environment. This adds the gallery background. Use `--scale 25` for a smaller preview.

```sh
.tools/electrical/venv/bin/python 'Visual Rendering/Source/render.py' --view '02 The eighteen mating lands'
```

To rebuild the gallery, render the raw camera PNGs, then stage both image sizes. The runner requires Metal and checks for GPU Open Image Denoise. It writes a completed camera file only after Blender has saved the full frame. A camera can be rerun by passing its name with `--view`.

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b 'Visual Rendering/V6 Gallery.blend' \
  --disable-autoexec --python-exit-code 1 -P 'Visual Rendering/Source/cycles_camera.py' \
  -- .tools/gallery-render/masters
.tools/electrical/venv/bin/python 'Visual Rendering/Source/gallery_export.py' \
  .tools/gallery-render/masters .tools/gallery-render/staged-gallery
```

The scene views render at a 7680 pixel long edge. Connector panels render at their exact size within the 8K sheet. The exporter draws comparison captions at the final size and downsamples the finished images to a 3840 pixel long edge. Factory and hand soldered pairs share a camera. The before and after views preserve transparency. Only the comparison sheets have assembly captions.

The gallery uses up to 1024 adaptive Cycles samples, a floor of 64 samples, a noise threshold of 0.003 and a 1 pixel Blackman Harris filter. Open Image Denoise uses High quality, Accurate prefiltering and color, albedo and normal inputs. Depth of field and motion blur are off. The silk and device codes come from geometry. The gallery check compared pin numbers, component leads, the upright fillets and screw threads at 1:1 with denoising on and off.

## Refresh after a CAD change

Only refresh the input that changed. The PCB exporter applies gallery package substitutions to a temporary copy. Use `--contacts-only` to refresh just the exposed lands and dimensioned terminals. The Fusion exporter uses the running local Fusion bridge and closes its imported archive without saving.

```sh
'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3' 'Visual Rendering/Source/export_boards.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' --read-only 'Visual Rendering/Source/export_mechanical.py'
mkdir -p .tools/gallery-render
V6_GALLERY_CAMERA_SOURCE="$PWD/Visual Rendering/V6 Gallery.blend" \
V6_GALLERY_BLEND="$PWD/.tools/gallery-render/Gallery.blend" \
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec \
  --python-exit-code 1 -P 'Visual Rendering/Source/build_gallery.py'
/Applications/Blender.app/Contents/MacOS/Blender -b '.tools/gallery-render/Gallery.blend' \
  --disable-autoexec --python-exit-code 1 -P 'Visual Rendering/Source/check_contacts.py'
```

The build checks the PCB hashes and assembly register. The saved scene check tests each fillet against the metal terminal, copper and mask, then checks screw pitch, drive depth and the assembly stages. Supplying the current gallery as the camera source keeps its framing and light positions.

The [cassette guide](../Mechanical/Cassette.pdf) uses the Rev 3 renders. Its separate generator is [cassette_guide.py](Source/cassette_guide.py).
