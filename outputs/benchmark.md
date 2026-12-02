# Measured rendering performance

Scene: teapot. Resolution: 640 x 480. Shading: phong. Lights: both. Repeats: 3, after one warm-up per backend.

| Backend | Median render time |
|---|---:|
| Scalar Python coverage | 283.79 ms |
| NumPy coverage | 221.65 ms |

Measured speedup: 1.28x. RGB images are identical; depth matches within 1e-12.

Both paths render the same model, camera, resolution, shading, and lights. The optimisation replaces Python loops over bounding-box pixels with NumPy array operations. Other pipeline stages are shared. The gain depends on triangle size and machine; small triangles can favour scalar coverage.

Timing scope: Complete render; excludes OBJ loading, PNG/GIF encoding, HTTP, and display.

Test machine: Linux-6.18.64-x86_64-with-glibc2.41; Python 3.12.16; NumPy 2.3.5; Pillow 13.0.0.

Run the benchmark on the presenting laptop to obtain its own measurements. The animation's playback rate is separate from the renderer's generation speed.
