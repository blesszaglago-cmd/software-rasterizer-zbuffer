# Brief 15 implementation map

| Task | Source | How to demonstrate | Verification |
|---|---|---|---|
| 1. Model, view, projection, viewport | `math3d.py`; `renderer.py` | Rotate the teapot or cube. Inspect matrices and transformed positions. | Camera, projection boundary, viewport, composition, and normal-transform tests. |
| 2. Edge functions and top-left rule | `raster.py` | Choose **First triangle**. Follow barycentric colour interpolation. | Adjacent triangles fill a rectangle without holes or double coverage. Both backends preserve coverage. |
| 3. Z-buffer and depth image | `renderer.py` | Choose **Z-buffer overlap**, then **Depth buffer**. | Reversing triangle order preserves colour and depth. Analytical test checks unequal clip w. |
| 4. Three shading methods and two light types | `lighting.py`; `renderer.py` | Compare shading cards and light selector on the teapot. | Distinct shading/light images and point-light attenuation test. |
| 5. Perspective correction | `math3d.py`; `renderer.py` | Choose **Perspective checkerboard** and toggle correction. | Known interpolation example; checkerboard RGB changes while depth stays equal. |
| 6. Culling and near clipping | `geometry.py`; `renderer.py` | Toggle culling on the cube. Choose **Near-plane clipping**. | All six clip planes, intersection attributes, and eye-crossing geometry; cube visibility preserved by culling. |
| 7. Model, animation, timings | `assets/utah_teapot.obj`; `evidence.py` | Open `turntable.gif`, `teapot_phong.png`, and `benchmark.md`. | 640 x 480 output. Benchmark checks colour and depth equality. GIF test checks frame count and duration. |

The interface adds group demonstration controls. HTTP and CLI tests verify actual PNG, depth, and GIF generation. GitHub Actions runs the automated suite on Windows and Linux.

Image texture mapping, shadow mapping, and MSAA remain optional extensions. The presentation and final report can be prepared from the working build, walkthrough, and generated evidence.
