"""Cycles settings and headless camera rendering for the V6 gallery."""
import argparse
import json
from pathlib import Path
import sys
import time

import bpy


def quality(scene):
    scene.render.engine = 'CYCLES'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 1024
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_min_samples = 64
    scene.cycles.adaptive_threshold = .003
    scene.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
    scene.cycles.filter_width = 1.0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_prefilter = 'ACCURATE'
    scene.cycles.denoising_quality = 'HIGH'
    scene.cycles.denoising_use_gpu = True
    scene.render.use_simplify = False
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 30


def render():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--view', action='append')
    parser.add_argument('--scale', type=int, default=100, choices=range(1, 101), metavar='1..100')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    preferences = bpy.context.preferences.addons['cycles'].preferences
    if 'METAL' not in [v[0] for v in preferences.get_device_types(bpy.context)]:
        raise RuntimeError('Cycles did not find the Metal backend.')
    preferences.compute_device_type = 'METAL'
    preferences.refresh_devices()
    for device in preferences.devices:
        device.use = device.type == 'METAL'
    devices = [d.name for d in preferences.devices if d.use]
    if not devices:
        raise RuntimeError('Cycles did not find a Metal GPU.')
    if not preferences.has_oidn_gpu_devices():
        raise RuntimeError('Open Image Denoise could not use the selected GPU.')

    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    for name in args.view or sorted(bpy.data.scenes.keys()):
        scene = bpy.data.scenes[name]
        if not scene.camera or Path(name).name != name:
            raise ValueError(name)
        quality(scene)
        scene.render.resolution_percentage = args.scale
        dest = out / (name + '.png')
        partial = out / (name + '.partial.png')
        scene.render.filepath = str(partial)
        start = time.monotonic()
        print('Rendering', name, 'on', ', '.join(devices), flush=True)
        bpy.ops.render.render(write_still=True, scene=name)
        partial.replace(dest)
        print('V6 CAMERA ' + json.dumps(dict(view=name, seconds=round(time.monotonic()-start, 2),
              engine=scene.render.engine, devices=devices, scale=args.scale,
              width=scene.render.resolution_x*args.scale//100, height=scene.render.resolution_y*args.scale//100,
              samples=scene.cycles.samples, minimum=scene.cycles.adaptive_min_samples,
              threshold=round(scene.cycles.adaptive_threshold, 4), filter=scene.cycles.pixel_filter_type,
              filter_width=scene.cycles.filter_width, denoiser=scene.cycles.denoiser,
              quality=scene.cycles.denoising_quality, prefilter=scene.cycles.denoising_prefilter,
              guides=scene.cycles.denoising_input_passes, gpu_denoising=scene.cycles.denoising_use_gpu)), flush=True)


if __name__ == '__main__':
    render()
