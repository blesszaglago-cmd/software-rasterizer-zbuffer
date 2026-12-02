"""Reproducible images, animation, and measured scalar/NumPy comparison."""

from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import platform
import statistics
import sys

import numpy as np
import PIL
from PIL import Image, ImageDraw, ImageFont

from .renderer import RenderOptions, render
from .scenes import ROOT, make_scene


def save_result(result, image_path, depth_path=None):
    image_path = Path(image_path)
    image_path.parent.mkdir(parents=True, exist_ok=True)
    result.pil_image().save(image_path)
    if depth_path:
        depth_path = Path(depth_path)
        depth_path.parent.mkdir(parents=True, exist_ok=True)
        result.depth_image().save(depth_path)


def comparison(images, labels, path):
    # Labels are presentation annotations. They do not take part in rendering.
    width, height = images[0].size
    canvas = Image.new("RGB", (width * len(images), height + 50), (13, 21, 35))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=20)
    for i, (im, label) in enumerate(zip(images, labels)):
        canvas.paste(im.convert("RGB"), (i * width, 50))
        draw.text((i * width + 20, 15), label, font=font, fill=(224, 236, 244))
    canvas.save(path)


def generate_demos(output="outputs", progress=print):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    records = {}
    shading_images = []
    options = RenderOptions()
    for shading in ("flat", "gouraud", "phong"):
        result = render(make_scene("teapot", -20), replace(options, shading=shading))
        save_result(result, output / f"teapot_{shading}.png", output / "teapot_depth.png" if shading == "phong" else None)
        shading_images.append(result.pil_image())
        records[f"teapot_{shading}"] = result.stats
        progress(f"Saved teapot_{shading}.png")
    comparison(shading_images, ["Flat shading", "Gouraud shading", "Phong shading"], output / "shading_comparison.png")
    checker_images = []
    for correct, name in [(False, "affine"), (True, "correct")]:
        result = render(make_scene("checkerboard"), replace(options, perspective_correct=correct))
        save_result(result, output / f"checkerboard_{name}.png")
        checker_images.append(result.pil_image())
        records[f"checkerboard_{name}"] = result.stats
    comparison(checker_images, ["Without perspective correction", "With perspective correction"],
               output / "perspective_comparison.png")
    for name in ("triangle", "overlap", "clipping", "cube"):
        result = render(make_scene(name), options)
        save_result(result, output / f"{name}.png", output / f"{name}_depth.png")
        records[name] = result.stats
        progress(f"Saved {name}.png")
    lighting_images = []
    for light in ("directional", "point", "both"):
        result = render(make_scene("teapot", -20), replace(options, lights=light))
        save_result(result, output / f"light_{light}.png")
        lighting_images.append(result.pil_image())
    comparison(lighting_images, ["Directional light", "Point light", "Both lights"], output / "lighting_comparison.png")
    culled = render(make_scene("teapot", -20), options)
    unculled = render(make_scene("teapot", -20), replace(options, cull=False))
    save_result(unculled, output / "teapot_no_culling.png")
    records["culling_on"] = culled.stats
    records["culling_off"] = unculled.stats
    comparison([unculled.pil_image(), culled.pil_image()],
               ["Back-face culling off", "Back-face culling on"], output / "culling_comparison.png")
    asset = ROOT / "assets" / "utah_teapot.obj"
    report = {"resolution": [640, 480], "model": "Historic Utah Teapot, 1987 version",
              "model_sha256": hashlib.sha256(asset.read_bytes()).hexdigest(), "renders": records}
    (output / "evidence.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def turntable(path="outputs/turntable.gif", frames=48, fps=12, scene_name="teapot", options=None, progress=print, custom_mesh=None):
    if not 2 <= frames <= 360 or not 1 <= fps <= 50:
        raise ValueError("Use 2 to 360 frames and 1 to 50 frames per second.")
    options = options or RenderOptions()
    images = []
    timings = []
    for i in range(frames):
        result = render(make_scene(scene_name, -20 + 360 * i / frames, custom_mesh), options)
        images.append(result.pil_image().quantize(colors=128))
        timings.append(result.stats["render_ms"])
        progress(f"Frame {i + 1}/{frames}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # GIF durations are in centiseconds. Distribute rounding to preserve total time.
    durations = [10 * (round((i + 1) * 100 / fps) - round(i * 100 / fps)) for i in range(frames)]
    images[0].save(path, save_all=True, append_images=images[1:], duration=durations, loop=0, disposal=2)
    return {"frames": frames, "fps": fps, "playback_seconds": sum(durations) / 1000,
            "mean_render_ms": statistics.mean(timings), "path": str(path)}


def benchmark(path="outputs/benchmark.json", repeats=3, scene_name="teapot", options=None, progress=print):
    if not 1 <= repeats <= 20:
        raise ValueError("Benchmark repeats must be between 1 and 20.")
    options = options or RenderOptions()
    scene = make_scene(scene_name, -20)
    measurements, results = {}, {}
    for backend in ("scalar", "numpy"):
        settings = replace(options, backend=backend)
        render(scene, settings)  # Exclude one warm-up per backend.
        times = []
        for i in range(repeats):
            result = render(scene, settings)
            times.append(result.stats["render_ms"])
            progress(f"{backend}: run {i + 1}/{repeats}, {times[-1]:.2f} ms")
        measurements[backend] = {"samples_ms": times, "median_ms": statistics.median(times)}
        results[backend] = result
    images_equal = bool(np.array_equal(results["scalar"].image, results["numpy"].image))
    masks_equal = bool(np.array_equal(np.isfinite(results["scalar"].depth), np.isfinite(results["numpy"].depth)))
    depth_equal = bool(np.allclose(results["scalar"].depth, results["numpy"].depth, rtol=0, atol=1e-12))
    if not (images_equal and masks_equal and depth_equal):
        raise RuntimeError("Benchmark failed: scalar and NumPy outputs disagree.")
    report = {"scene": scene_name, "options": asdict(options), "repeats": repeats, "warmups_per_backend": 1,
              "timing_scope": "Complete render; excludes OBJ loading, PNG/GIF encoding, HTTP, and display",
              "machine": {"platform": platform.platform(), "processor": platform.processor(),
                          "python": sys.version.split()[0], "numpy": np.__version__, "pillow": PIL.__version__},
              "backends": measurements,
              "speedup": measurements["scalar"]["median_ms"] / measurements["numpy"]["median_ms"],
              "images_identical": images_equal, "depth_masks_identical": masks_equal,
              "depth_equal_at_1e_minus_12": depth_equal}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    text = (f"# Measured rendering performance\n\nScene: {scene_name}. Resolution: {options.width} x {options.height}. "
            f"Shading: {options.shading}. Lights: {options.lights}. Repeats: {repeats}, after one warm-up per backend.\n\n"
            "| Backend | Median render time |\n|---|---:|\n"
            f"| Scalar Python coverage | {measurements['scalar']['median_ms']:.2f} ms |\n"
            f"| NumPy coverage | {measurements['numpy']['median_ms']:.2f} ms |\n\n"
            f"Measured speedup: {report['speedup']:.2f}x. RGB images are identical; depth matches within 1e-12.\n\n"
            "Both paths render the same model, camera, resolution, shading, and lights. The optimisation replaces "
            "Python loops over bounding-box pixels with NumPy array operations. Other pipeline stages are shared. "
            "The gain depends on triangle size and machine; small triangles can favour scalar coverage.\n\n"
            f"Timing scope: {report['timing_scope']}.\n\n"
            f"Test machine: {report['machine']['platform']}; Python {report['machine']['python']}; "
            f"NumPy {report['machine']['numpy']}; Pillow {report['machine']['pillow']}.\n\n"
            "Run the benchmark on the presenting laptop to obtain its own measurements. The animation's playback "
            "rate is separate from the renderer's generation speed.\n")
    path.with_suffix(".md").write_text(text, encoding="utf-8")
    return report
