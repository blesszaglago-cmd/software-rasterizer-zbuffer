# Bundled Utah Teapot

`utah_teapot.obj` is a triangle mesh of the historic **Utah Teapot**, originally developed at the **University of Utah** by **Martin Newell**. This asset uses the 1976 scaling by **Jim Blinn** and the 1987 rounded bottom by **Frank Crow**.

Source: [University of Utah's official Teapot page](https://graphics.cs.utah.edu/teapot/). Retrieved 2 December 2026.

The source page states that its model files may be used freely, including commercially. It requests identification of the Utah Teapot and acknowledgement of its University of Utah origin. That attribution is retained here and in the main README. The source page provides its use terms.

## Export details

- Triangle mesh resolution: **6**.
- Triangles: **2,256**.
- Positions: **1,274**.
- Normal entries: **1,274**.
- Texture-coordinate entries: **1,560**.
- Components: handle, spout, lid, and body.
- Bottom: round. Interior: none. Blinn scaling: enabled.
- Triangulated tips and both sides enabled; shared positions welded.
- Official generator option bitmask: **210764095**.
- Axis rotation: `(x,y,z) -> (x,z,-y)` for y-up coordinates, preserving handedness and winding.

The official page's mesh generator exported the asset. Its viewer and rendering code are not included or used at runtime. The Python renderer independently loads the OBJ and calculates images.

The model is centred and uniformly scaled when loaded. The source geometry, indices, normals, and UVs remain in the bundled OBJ so the project works without downloading models during a presentation.
