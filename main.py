"""Run the local demo or generate reproducible coursework evidence."""

import argparse
import json
import sys

from rasterizer import RenderOptions, make_scene, render
from rasterizer.evidence import benchmark, generate_demos, save_result, turntable
from rasterizer.mesh import load_obj
from rasterizer.scenes import SCENES


def common(parser):
    parser.add_argument("--scene", choices=SCENES, default="teapot")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--shading", choices=("flat", "gouraud", "phong"), default="phong")
    parser.add_argument("--lights", choices=("directional", "point", "both"), default="both")
    parser.add_argument("--backend", choices=("numpy", "scalar"), default="numpy")
    parser.add_argument("--no-cull", action="store_true")
    parser.add_argument("--affine", action="store_true", help="Disable perspective correction for comparison")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command")
    serve = subs.add_parser("serve", help="Open the browser demo on this computer")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--no-browser", action="store_true")
    image = subs.add_parser("render", help="Render a single PNG")
    common(image)
    image.add_argument("--angle", type=float, default=-20)
    image.add_argument("--obj", help="Load an external OBJ instead of a built-in scene")
    image.add_argument("--output", default="outputs/render.png")
    image.add_argument("--depth-output")
    demos = subs.add_parser("demos", help="Generate all required still-image demonstrations")
    demos.add_argument("--output", default="outputs")
    animation = subs.add_parser("turntable", help="Generate a rotating GIF")
    common(animation)
    animation.add_argument("--frames", type=int, default=48)
    animation.add_argument("--fps", type=int, default=12)
    animation.add_argument("--obj")
    animation.add_argument("--output", default="outputs/turntable.gif")
    timings = subs.add_parser("benchmark", help="Measure and verify scalar versus NumPy rendering")
    common(timings)
    timings.add_argument("--repeats", type=int, default=3)
    timings.add_argument("--output", default="outputs/benchmark.json")
    args = parser.parse_args(argv)
    try:
        if args.command in (None, "serve"):
            from rasterizer.server import serve as start_server
            start_server(getattr(args, "port", 8000), not getattr(args, "no_browser", False))
            return 0
        if args.command == "demos":
            generate_demos(args.output)
            print(f"Saved demonstrations to {args.output}")
            return 0
        options = RenderOptions(args.width, args.height, args.shading, args.lights, args.backend,
                                not args.no_cull, not args.affine)
        if args.command == "render":
            model = load_obj(args.obj) if args.obj else None
            result = render(make_scene(args.scene, args.angle, model), options)
            save_result(result, args.output, args.depth_output)
            print(json.dumps(result.stats, indent=2))
        elif args.command == "turntable":
            model = load_obj(args.obj) if args.obj else None
            print(json.dumps(turntable(args.output, args.frames, args.fps, args.scene, options, custom_mesh=model), indent=2))
        else:
            print(json.dumps(benchmark(args.output, args.repeats, args.scene, options), indent=2))
        return 0
    except (ValueError, OSError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
