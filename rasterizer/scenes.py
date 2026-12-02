"""Deterministic teaching scenes and the bundled Utah Teapot."""

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np

from .math3d import rotation_y
from .mesh import Mesh, load_obj

ROOT = Path(__file__).resolve().parent.parent
SCENES = {
    "teapot": "Utah teapot", "cube": "Cube", "triangle": "First triangle",
    "overlap": "Z-buffer overlap", "checkerboard": "Perspective checkerboard",
    "clipping": "Near-plane clipping",
}


@dataclass
class Scene:
    mesh: Mesh
    model: np.ndarray = field(default_factory=lambda: np.eye(4))
    eye: tuple = (0, 1.4, 4.5)
    target: tuple = (0, 0, 0)
    near: float = 0.1
    far: float = 30.0
    unlit: bool = False
    checkerboard: bool = False


@lru_cache(maxsize=1)
def teapot():
    return load_obj(ROOT / "assets" / "utah_teapot.obj").normalized(size=3.4)


def make_scene(name="teapot", angle=0.0, custom_mesh=None):
    if custom_mesh is not None:
        return Scene(custom_mesh.normalized(), rotation_y(angle))
    if name not in SCENES:
        raise ValueError(f"Unknown scene: {name}")
    if name == "teapot":
        return Scene(teapot(), rotation_y(angle))
    if name == "cube":
        positions = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
                              [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]])
        faces = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 4, 7], [0, 7, 3],
                 [1, 2, 6], [1, 6, 5], [3, 7, 6], [3, 6, 2], [0, 1, 5], [0, 5, 4]]
        mesh = Mesh(positions, faces, name="Cube")
        corners = mesh.positions[mesh.triangles]
        n = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        mesh.normals = np.repeat(n[:, None, :], 3, axis=1)
        return Scene(mesh, rotation_y(angle))
    if name == "triangle":
        colors = np.array([[[1, 0.25, 0.23], [0.18, 0.87, 0.73], [0.3, 0.5, 1]]])
        mesh = Mesh([[-1.15, -0.85, 0], [1.15, -0.85, 0], [0, 1.0, 0]], [[0, 1, 2]],
                    colors=colors, name="RGB triangle")
        return Scene(mesh, rotation_y(angle), eye=(0, 0, 3.2), unlit=True)
    if name == "overlap":
        positions = [[-1, -.7, .1], [1, -.7, -.4], [0, 1, .3],
                     [-.9, .7, .4], [-.2, -1, -.6], [1.1, .6, .2]]
        colors = np.repeat(np.array([[[.13, .76, .86]], [[1, .5, .21]]]), 3, axis=1)
        mesh = Mesh(positions, [[0, 1, 2], [3, 4, 5]], colors=colors, name="Intersecting triangles")
        return Scene(mesh, rotation_y(angle), eye=(0, 0, 3.2), unlit=True)
    if name == "checkerboard":
        mesh = Mesh([[-1.6, -.8, 1], [1.6, -.8, 1], [1.6, -.8, -3], [-1.6, -.8, -3]],
                    [[0, 1, 2], [0, 2, 3]],
                    uvs=np.array([[[0, 0], [1, 0], [1, 1]], [[0, 0], [1, 1], [0, 1]]]),
                    name="Receding checkerboard")
        return Scene(mesh, rotation_y(angle), eye=(0, 1.5, 3), target=(0, -.6, -.8),
                     unlit=True, checkerboard=True)
    mesh = Mesh([[-.9, -.65, -1.8], [.9, -.65, -1.8], [0, .9, -.3]], [[0, 1, 2]],
                colors=np.array([[[.2, .82, .86]] * 3]), name="Near-plane crossing")
    return Scene(mesh, rotation_y(angle), eye=(0, 0, 0), target=(0, 0, -1), near=.65, unlit=True)
