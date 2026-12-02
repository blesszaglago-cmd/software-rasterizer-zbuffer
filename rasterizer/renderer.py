"""The complete model -> view -> clip -> pixels -> shaded image pipeline."""

from dataclasses import dataclass, field
from time import perf_counter

import numpy as np
from PIL import Image

from .geometry import CLIP_PLANES, clip_polygon, triangulate_polygon
from .lighting import BASE_COLOR, illuminate
from .math3d import interpolate, look_at, normalize, perspective, transform_normals, transform_points, viewport
from .raster import triangle_samples
from .scenes import Scene

BACKGROUND = (13, 21, 35)


@dataclass(frozen=True)
class RenderOptions:
    width: int = 640
    height: int = 480
    shading: str = "phong"
    lights: str = "both"
    backend: str = "numpy"
    cull: bool = True
    perspective_correct: bool = True

    def __post_init__(self):
        if type(self.width) is not int or type(self.height) is not int or not (16 <= self.width <= 4096 and 16 <= self.height <= 4096):
            raise ValueError("Image width and height must be integers between 16 and 4096.")
        for value, choices, label in [(self.shading, ("flat", "gouraud", "phong"), "Shading"),
                                      (self.lights, ("directional", "point", "both"), "Lights"),
                                      (self.backend, ("numpy", "scalar"), "Backend")]:
            if value not in choices:
                raise ValueError(f"{label} must be one of {choices}.")
        if type(self.cull) is not bool or type(self.perspective_correct) is not bool:
            raise ValueError("Culling and perspective correction must be booleans.")


@dataclass
class RenderResult:
    image: np.ndarray
    depth: np.ndarray
    stats: dict = field(default_factory=dict)

    def pil_image(self):
        return Image.fromarray(self.image)

    def depth_image(self):
        """Scene-normalised depth: nearest visible surface white, farthest grey."""
        valid = np.isfinite(self.depth)
        out = np.zeros(self.depth.shape, dtype=np.uint8)
        if valid.any():
            values = self.depth[valid]
            span = float(values.max() - values.min())
            out[valid] = (55 + 200 * (1 - (values - values.min()) / max(span, 1e-12))).astype(np.uint8)
        return Image.fromarray(out)


def render(scene: Scene, options: RenderOptions | None = None):
    options = options or RenderOptions()
    started = perf_counter()
    mesh = scene.mesh
    width, height = options.width, options.height
    image = np.empty((height, width, 3), np.uint8)
    image[:] = BACKGROUND
    depth = np.full((height, width), np.inf)
    stats = dict(input_triangles=len(mesh.triangles), culled_triangles=0, clipped_triangles=0,
                 rejected_triangles=0, rasterized_triangles=0, shaded_fragments=0,
                 width=width, height=height, backend=options.backend, shading=options.shading,
                 lights=options.lights)
    world = transform_points(mesh.positions, scene.model)[:, :3]
    view = look_at(scene.eye, scene.target)
    projection = perspective(45, width / height, scene.near, scene.far)
    clip_positions = transform_points(world, projection @ view)
    normals = transform_normals(mesh.normals, scene.model)

    for triangle_index, indices in enumerate(mesh.triangles):
        world_corners = world[indices]
        face_vector = np.cross(world_corners[1] - world_corners[0], world_corners[2] - world_corners[0])
        if np.linalg.norm(face_vector) < 1e-14:
            stats["rejected_triangles"] += 1
            continue
        centroid = world_corners.mean(axis=0)
        front = np.dot(face_vector, np.asarray(scene.eye) - centroid) > 0
        if options.cull and not front:
            stats["culled_triangles"] += 1
            continue
        face_normal = normalize(face_vector) * (1 if front else -1)
        corner_normals = normals[triangle_index] * (1 if front else -1)
        colors = np.asarray(mesh.colors[triangle_index])
        gouraud = (illuminate(world_corners, corner_normals, scene.eye, colors * BASE_COLOR, options.lights)
                   if options.shading == "gouraud" and not scene.unlit else np.zeros((3, 3)))
        packed = np.column_stack([clip_positions[indices], world_corners, corner_normals,
                                  mesh.uvs[triangle_index], colors, gouraud])
        distances = packed[:, :4] @ CLIP_PLANES.T
        if np.all(distances >= 0):
            triangles = [packed]
        else:
            polygon = clip_polygon(packed)
            if len(polygon) < 3:
                stats["rejected_triangles"] += 1
                continue
            stats["clipped_triangles"] += 1
            triangles = triangulate_polygon(polygon)
        flat_color = (illuminate(centroid, face_normal, scene.eye, colors.mean(axis=0) * BASE_COLOR, options.lights)[0]
                      if options.shading == "flat" and not scene.unlit else None)
        for triangle in triangles:
            clip_w = triangle[:, 3]
            if np.any(clip_w <= 1e-12):
                continue
            ndc = triangle[:, :3] / clip_w[:, None]
            screen = viewport(ndc, width, height)
            xs, ys, barycentric = triangle_samples(screen, width, height, options.backend)
            if not len(xs):
                continue
            stats["rasterized_triangles"] += 1
            # NDC depth is linear in screen space. Applying 1/w again is wrong.
            values = barycentric @ screen[:, 2]
            passing = (values >= -1e-10) & (values <= 1 + 1e-10) & (values < depth[ys, xs])
            xs, ys, values, barycentric = xs[passing], ys[passing], values[passing], barycentric[passing]
            if not len(xs):
                continue
            attrs = interpolate(triangle[:, 4:], barycentric, clip_w, options.perspective_correct)
            if scene.checkerboard:
                uv = attrs[:, 6:8]
                cells = np.floor(uv * 14).astype(np.int64)
                light = ((cells[:, 0] + cells[:, 1]) % 2) == 0
                shaded = np.where(light[:, None], [0.92, 0.94, 0.96], [0.10, 0.26, 0.32])
            elif scene.unlit:
                shaded = attrs[:, 8:11]
            elif options.shading == "flat":
                shaded = np.broadcast_to(flat_color, (len(xs), 3))
            elif options.shading == "gouraud":
                shaded = attrs[:, 11:14]
            else:
                shaded = illuminate(attrs[:, :3], attrs[:, 3:6], scene.eye, attrs[:, 8:11] * BASE_COLOR, options.lights)
            image[ys, xs] = np.rint(np.clip(shaded, 0, 1) * 255).astype(np.uint8)
            depth[ys, xs] = np.clip(values, 0, 1)
            stats["shaded_fragments"] += len(xs)
    stats["visible_pixels"] = int(np.isfinite(depth).sum())
    stats["render_ms"] = (perf_counter() - started) * 1000
    return RenderResult(image, depth, stats)
