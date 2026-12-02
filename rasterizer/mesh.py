"""Small Wavefront OBJ loader with separate position, normal and UV indices."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .math3d import normalize


@dataclass
class Mesh:
    positions: np.ndarray
    triangles: np.ndarray
    normals: np.ndarray | None = None  # Per triangle, per corner, xyz.
    uvs: np.ndarray | None = None
    colors: np.ndarray | None = None
    name: str = "Model"

    def __post_init__(self):
        self.positions = np.asarray(self.positions, dtype=float)
        self.triangles = np.asarray(self.triangles, dtype=np.int64)
        if self.positions.ndim != 2 or self.positions.shape[1] != 3:
            raise ValueError("Positions must have shape (vertices, 3).")
        if self.triangles.ndim != 2 or self.triangles.shape[1] != 3 or not len(self.triangles):
            raise ValueError("A mesh needs at least one triangle.")
        if not np.isfinite(self.positions).all():
            raise ValueError("Model coordinates must be finite.")
        if self.triangles.min() < 0 or self.triangles.max() >= len(self.positions):
            raise ValueError("Triangle index is outside the vertex list.")
        if self.normals is None:
            vertices = self.positions[self.triangles]
            face_normals = np.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 2] - vertices[:, 0])
            vertex_normals = np.zeros_like(self.positions)
            for corner in range(3):
                np.add.at(vertex_normals, self.triangles[:, corner], face_normals)
            self.normals = normalize(vertex_normals)[self.triangles]
        self.normals = normalize(self.normals)
        if self.uvs is None:
            self.uvs = np.zeros((len(self.triangles), 3, 2))
        if self.colors is None:
            self.colors = np.ones((len(self.triangles), 3, 3))
        for label, values, shape in [("Normals", self.normals, (len(self.triangles), 3, 3)),
                                     ("UVs", self.uvs, (len(self.triangles), 3, 2)),
                                     ("Colors", self.colors, (len(self.triangles), 3, 3))]:
            if np.shape(values) != shape or not np.isfinite(values).all():
                raise ValueError(f"{label} must have finite values and shape {shape}.")

    def normalized(self, size=2.8):
        low, high = self.positions.min(axis=0), self.positions.max(axis=0)
        extent = float(np.max(high - low))
        if extent < 1e-12:
            raise ValueError("Model has no spatial extent.")
        return Mesh((self.positions - (low + high) / 2) * size / extent,
                    self.triangles.copy(), self.normals.copy(), np.array(self.uvs),
                    np.array(self.colors), self.name)


def parse_obj(text, name="Imported OBJ"):
    positions, normals, uvs, faces, corner_normals, corner_uvs = [], [], [], [], [], []

    def index(raw, count):
        number = int(raw)
        value = number - 1 if number > 0 else count + number
        if number == 0 or not 0 <= value < count:
            raise ValueError(f"Invalid OBJ index {raw} for {count} entries.")
        return value

    for line_number, raw in enumerate(text.splitlines(), 1):
        words = raw.partition("#")[0].split()
        if not words:
            continue
        try:
            if words[0] in ("v", "vn"):
                if len(words) < 4:
                    raise ValueError("A position or normal requires x, y, z.")
                (positions if words[0] == "v" else normals).append(list(map(float, words[1:4])))
            elif words[0] == "vt":
                if len(words) < 3:
                    raise ValueError("A texture coordinate requires u, v.")
                uvs.append(list(map(float, words[1:3])))
            elif words[0] == "f":
                if len(words) < 4:
                    raise ValueError("A face requires at least three corners.")
                corners = []
                for entry in words[1:]:
                    parts = entry.split("/")
                    if len(parts) > 3:
                        raise ValueError("Invalid face entry.")
                    p = index(parts[0], len(positions))
                    t = index(parts[1], len(uvs)) if len(parts) > 1 and parts[1] else None
                    n = index(parts[2], len(normals)) if len(parts) > 2 and parts[2] else None
                    corners.append((p, t, n))
                # Fan triangulation supports triangles and convex polygons.
                for i in range(1, len(corners) - 1):
                    triangle = [corners[0], corners[i], corners[i + 1]]
                    faces.append([c[0] for c in triangle])
                    corner_normals.append([c[2] for c in triangle])
                    corner_uvs.append([c[1] for c in triangle])
        except (ValueError, IndexError) as error:
            raise ValueError(f"OBJ line {line_number}: {error}") from error
    mesh = Mesh(positions, faces, name=name)
    # Missing corner normals retain the area-weighted normals generated above.
    for i, triangle in enumerate(corner_normals):
        for j, normal_index in enumerate(triangle):
            if normal_index is not None:
                normal = normalize(normals[normal_index])
                if np.linalg.norm(normal) > 0:
                    mesh.normals[i, j] = normal
            uv_index = corner_uvs[i][j]
            if uv_index is not None:
                mesh.uvs[i, j] = uvs[uv_index]
    if not np.isfinite(mesh.normals).all() or not np.isfinite(mesh.uvs).all():
        raise ValueError("OBJ normals and UVs must be finite.")
    return mesh


def load_obj(path):
    path = Path(path)
    return parse_obj(path.read_text(encoding="utf-8-sig"), path.stem)
