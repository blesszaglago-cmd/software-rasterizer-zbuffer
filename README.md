# Software Rasterizer with Z-Buffer

A Python and NumPy renderer for **Brief 15**. It transforms triangle meshes into shaded **640 x 480** images using software rasterization. A local browser interface lets the group choose scenes, shading, lights, rotation, and depth view.

The renderer calculates coverage, depth, interpolation, and lighting in Python. Pillow saves images and GIFs. The browser displays the resulting PNG images. No OpenGL, WebGL, or external rendering engine is used.

![Phong-shaded Utah Teapot](outputs/teapot_phong.png)

## Download and run on a Windows laptop

1. On this repository's page, choose **Code > Download ZIP**.
2. Right-click the downloaded ZIP and choose **Extract All**. Open the extracted project folder.
3. Make sure **Python 3.10 or newer** is installed.
4. Double-click **run_demo.bat**. On the first run, it creates a local virtual environment, installs NumPy and Pillow, and runs the automated checks.
5. A browser opens at **http://127.0.0.1:8000**. Keep the terminal window open while presenting. Press **Ctrl+C** in that terminal to stop.

The first setup needs internet access to install the two packages. After setup, the renderer, bundled model, and saved demonstrations work without internet. GitHub access, Git, API keys, and account sign-in are unnecessary on the presenting laptop.

If Windows does not associate `.bat` files with Command Prompt, open the extracted folder in VS Code, open its terminal, and run:

```powershell
.\run_demo.bat
```

For manual setup, including PyCharm instructions and common fixes, see [the Windows guide](docs/WINDOWS_SETUP.md).

## What the demo includes

| Required task | Implementation | Saved evidence |
|---|---|---|
| Model, view, projection, and viewport transforms | `math3d.py`, `renderer.py` | `outputs/teapot_phong.png` |
| Edge functions, bounding boxes, top-left fill rule | `raster.py` | `outputs/triangle.png`; shared-edge tests |
| Z-buffer and depth image | `renderer.py` | `outputs/overlap.png`, `outputs/teapot_depth.png` |
| Flat, Gouraud, and Phong shading; directional and point lights | `lighting.py`, `renderer.py` | `outputs/shading_comparison.png`, `outputs/lighting_comparison.png` |
| Perspective-correct interpolation and checkerboard comparison | `math3d.py`, `renderer.py` | `outputs/perspective_comparison.png` |
| Back-face culling and near-plane clipping | `renderer.py`, `geometry.py` | `outputs/culling_comparison.png`, `outputs/clipping.png` |
| Required model at 640 x 480, turntable, measured optimisation | Bundled Utah Teapot, `evidence.py` | `outputs/turntable.gif`, `outputs/benchmark.md` |

All six frustum planes are clipped before perspective division, including the required near plane. The OBJ loader handles separate normal/UV indices, negative indices, triangles, and convex polygon faces. It generates area-weighted smooth normals when the file omits them.

![Flat, Gouraud, and Phong shading](outputs/shading_comparison.png)

![Perspective interpolation comparison](outputs/perspective_comparison.png)

![Rotating Utah Teapot](outputs/turntable.gif)

The animation's playback speed is separate from the time required to calculate its frames. Actual scalar and optimised timings, machine information, and output-equivalence checks are recorded in [benchmark.md](outputs/benchmark.md) and [benchmark.json](outputs/benchmark.json).

## Browser controls

- Choose the Utah teapot, cube, first triangle, overlapping triangles, checkerboard, or near-plane clipping scene.
- Choose flat, Gouraud, or Phong shading and either light type or both lights.
- Toggle back-face culling and perspective correction. The checkerboard scene is the clearest correction comparison.
- Switch between the shaded image and scene-normalised depth buffer. Brighter visible surfaces are closer. Background pixels are black in the depth image.
- Rotate the model, save the displayed PNG, or export a 36-frame turntable GIF.
- Load a classmate's OBJ directly from their computer. The interactive importer accepts files up to 6 MB and 50,000 triangles. Very large models render slowly in Python.

The first-triangle, overlap, checkerboard, and clipping scenes use unlit colours to make their individual concepts easy to see. Use the teapot or cube to compare lighting and shading. The saved examples below the viewer use the fixed evidence settings; the main viewer reflects the current controls.

## Command-line use

Run these commands in the project folder with the virtual environment's Python. On Windows use `.venv\Scripts\python.exe` instead of `python` if your terminal has not activated the environment.

```bash
# Open the interactive demo.
python main.py

# Draw a first triangle and its depth buffer.
python main.py render --scene triangle --output outputs/first_triangle.png --depth-output outputs/first_depth.png

# Render the bundled model using another shading method or light.
python main.py render --scene teapot --shading gouraud --lights point --output outputs/gouraud_point.png

# Load another OBJ. Quote paths containing spaces.
python main.py render --obj "models/example.obj" --output outputs/custom.png

# Regenerate every required still-image example and comparison.
python main.py demos

# Generate the 640 x 480, 48-frame turntable at 12 fps playback.
python main.py turntable --frames 48 --fps 12

# Measure before/after coverage optimisation on this computer.
python main.py benchmark --repeats 3

# Run correctness and application checks.
python -m unittest discover -s tests -v
```

Use `python main.py --help` and `python main.py render --help` for options. For example, `--backend scalar`, `--no-cull`, and `--affine` expose the reference coverage implementation and comparisons. Command-line renders support custom image dimensions. The interactive demo always uses the worksheet's 640 x 480 resolution.

For Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Learn the code in order

1. Read [the build walkthrough](docs/BUILD_WALKTHROUGH.md), including a worked triangle example.
2. Follow the transformations in `rasterizer/math3d.py`.
3. Follow coverage and barycentric coordinates in `rasterizer/raster.py`.
4. Follow clipping in `rasterizer/geometry.py` and visibility in `rasterizer/renderer.py`.
5. Compare shading calculations in `rasterizer/lighting.py` and `renderer.py`.
6. Regenerate the demonstrations and inspect [the requirement map](docs/REQUIREMENTS_MAP.md).

The slideshow and group presentation will be prepared separately using the working renderer and its measured results.

## Scope and attribution

This build covers the seven required tasks. The checkerboard uses a procedural UV pattern to demonstrate interpolation. Image texture mapping, shadow mapping, and MSAA remain optional extensions. Convex OBJ polygons are triangulated with a fan; triangulate concave polygons in a modelling tool before import. OBJ materials and external textures are not loaded.

The bundled **Utah Teapot** originates at the **University of Utah**, initially modelled by **Martin Newell**, with the 1976 scaling by **Jim Blinn** and the 1987 rounded bottom by **Frank Crow**. See [asset provenance and use terms](assets/README.md). Package dependencies keep their respective licences.
