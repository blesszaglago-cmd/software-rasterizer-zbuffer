# Understand the renderer step by step

## 1. Image and mesh arrays

The colour image is a NumPy array with shape `(480,640,3)`. Each pixel has red, green, and blue values from 0 to 255. A second array with shape `(480,640)` stores depth, initially positive infinity.

A mesh has 3D positions and triangles referencing three positions each. Normals describe surface orientation. UV coordinates locate a surface pattern. Separate per-corner attributes preserve OBJ normal and UV seams.

Start with `python main.py render --scene triangle`. Read `mesh.py` and `renderer.py` to connect the arrays with the image.

## 2. Model, view, projection, viewport

Using column-vector notation:

`clip_position = projection @ view @ model @ object_position`

- **Model** positions, rotates, and scales the object.
- **View** puts the camera at the origin, looking along negative z.
- **Projection** creates clip coordinates `(x,y,z,w)`. Dividing by `w` makes distant geometry appear smaller.
- **Viewport** converts divided coordinates into pixels and reverses y because image rows increase downward.

NumPy stores batches as rows, so the implementation multiplies by transposed matrices. This is the same calculation as the column-vector expression. Normals use the inverse transpose of the model matrix's linear part, preserving their direction under unequal axis scales.

## 3. Clip before dividing by w

The visible region satisfies `-w <= x <= w`, `-w <= y <= w`, and `-w <= z <= w`. The near plane requires `z+w >= 0`.

`geometry.py` applies Sutherland-Hodgman polygon clipping against all six planes. For an edge whose signed endpoint distances are `d0` and `d1`, its intersection parameter is `t=d0/(d0-d1)`. The intersection is `vertex0+t*(vertex1-vertex0)`.

Packed vertices include un-divided attributes, so clip positions, world positions, normals, UVs, and colours all use the same intersection parameter. A clipped polygon is triangulated into a fan. Division by `w` happens afterward.

Choose **Near-plane clipping** in the browser. The top vertex crosses the near boundary while the lower vertices remain inside, producing a newly cut surface boundary.

## 4. Edge functions and barycentric coordinates

For edge endpoints `a`, `b` and sample `p`:

`E(a,b,p)=(bx-ax)*(py-ay)-(by-ay)*(px-ax)`

Three consistently oriented edge tests establish whether a sample is inside. A bounding box limits the search. Samples are pixel centres `(x+0.5,y+0.5)`.

Coverage uses 8-bit fixed subpixel coordinates, so shared-edge equality is consistent. With image y pointing down and positive oriented area, include an edge when it travels upward, or travels rightward while horizontal. This top-left rule assigns shared-edge samples to exactly one adjacent triangle.

The first barycentric weight is `lambda0=E(v1,v2,p)/E(v0,v1,v2)`. Cycle the vertices for the other two weights. The three sum to 1.

### Worked triangle example

Let `A=(10.5,10.5)`, `B=(50.5,10.5)`, `C=(10.5,50.5)`. Pixel `(20,20)` is sampled at `P=(20.5,20.5)`.

The oriented doubled area is `40*40=1600`. The opposite-edge values are `800,400,400`, giving barycentric weights `(0.5,0.25,0.25)`.

With red, green, and blue corner colours, affine interpolation gives `(0.5,0.25,0.25)`, approximately `(128,64,64)` in the 8-bit image. The first-triangle scene demonstrates this blending. Read `raster.py`: Python loops and NumPy arrays evaluate the same coverage equations.

## 5. Z-buffer visibility

Interpolate already-divided depth using screen barycentric weights and map it to 0 to 1. Smaller values are closer. A fragment updates both colour and depth only when its depth is smaller than the stored value.

Intersecting surfaces can change visibility inside a triangle without depending on submission order. NDC depth is linear in screen space. Do not apply attribute perspective correction to it a second time. An analytical test checks unequal vertex depths.

The saved depth PNG normalises finite depths within the visible scene. It visualises the floating-point Z-buffer. Brighter visible surfaces are closer; black is background.

## 6. Perspective-correct interpolation

World positions, normals, UVs, and vertex colours use:

`attribute=sum(lambda_i*attribute_i/w_i)/sum(lambda_i/w_i)`

For barycentric weights `(0.25,0.25,0.5)`, clip w values `(1,2,4)`, and UVs `(0,0),(1,0),(0,1)`, affine interpolation gives `(0.25,0.5)`. Correcting by w gives normalised weights `(0.5,0.25,0.25)` and UV `(0.25,0.25)`.

The checkerboard uses a receding rectangle and the parity of `floor(u*14)+floor(v*14)`. Toggle correction to see the affine pattern distort across the triangle boundary. This required demonstration uses a procedural pattern without an external texture image.

## 7. Shading and lighting

| Method | Calculation | Visible consequence |
|---|---|---|
| Flat | Light each face using its geometric normal and centroid | Triangle boundaries remain visible. |
| Gouraud | Light vertices, then interpolate their lit RGB values | Smooth colour transitions; a highlight between vertices can be missed. |
| Phong | Interpolate position, normal, and material colour, then light each visible pixel | Highlights follow the interpolated surface more accurately. |

All methods use ambient, Lambert diffuse, and Phong specular lighting. The diffuse term is `albedo*max(N dot L,0)`. The reflected direction is `R=2*(N dot L)*N-L`; the specular term uses `max(R dot V,0)^48`. Specular light is suppressed when the light is behind the surface.

A directional light has a constant direction. A point light has a position, so direction and attenuation vary with the shaded location. Its attenuation here is `1.8/(1+0.09*d+0.035*d*d)`.

Material and light values are demonstration choices. The project writes bounded RGB values directly to an 8-bit display image. It does not implement full colour management or physically based materials.

## 8. Back-face culling

For an outward normal N, centroid C, and camera E, a triangle faces the camera when `N dot (E-C)>0`. Culling skips other faces. Imported models need consistent outward winding. With culling disabled, the demo flips back-facing normals for two-sided lighting.

## 9. Fair timing

The benchmark fixes model, camera, dimensions, lights, shading, and other pipeline stages. It changes only bounding-box coverage between Python loops and NumPy arrays. Each backend gets one warm-up and the same number of measured runs.

It checks complete RGB images and floating-point depths before reporting a speedup. Timings exclude OBJ loading, encoding, HTTP, and display. Raw samples, median times, machine details, and dependency versions are saved.

Array setup can cost more than scalar coverage for very small triangles, so gains depend on the scene and computer. Repeat the benchmark on the presentation laptop.

## 10. Turntable output

The model rotates around its vertical axis while camera and lights stay fixed. Each frame is a normal rendered image. Pillow assembles the images into a GIF, with durations rounded to its centisecond time units.

A 48-frame GIF at 12 fps plays for 4 seconds. Generation can take longer. Playback rate and rendering speed measure different things.

## Sources

- The supplied Brief 15 worksheet defines the required tasks.
- [University of Utah, official Utah Teapot page](https://graphics.cs.utah.edu/teapot/) supplies the model and provenance.
- [NumPy broadcasting documentation](https://numpy.org/doc/stable/user/basics.broadcasting.html) explains the array operations.
- [Pillow tutorial](https://pillow.readthedocs.io/en/stable/handbook/tutorial.html) documents image and animated GIF output.

The equations and worked examples above correspond to the implementation and its tests.
