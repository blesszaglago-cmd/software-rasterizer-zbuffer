"""World-space ambient + Lambert diffuse + Phong reflection specular lighting."""

import numpy as np

from .math3d import normalize

BASE_COLOR = np.array([0.12, 0.64, 0.68])


def illuminate(positions, normals, eye, albedo, lights="both"):
    positions = np.atleast_2d(positions)
    normals = normalize(np.atleast_2d(normals))
    albedo = np.broadcast_to(albedo, positions.shape)
    view = normalize(np.asarray(eye) - positions)
    result = 0.12 * albedo
    sources = []
    if lights in ("both", "directional"):
        direction = np.broadcast_to(normalize([-0.6, 0.9, 1.0]), positions.shape)
        sources.append((direction, np.array([0.78, 0.9, 1.0]), 0.9))
    if lights in ("both", "point"):
        delta = np.array([2.6, 2.8, 2.2]) - positions
        distance = np.linalg.norm(delta, axis=1, keepdims=True)
        attenuation = 1.8 / (1 + 0.09 * distance + 0.035 * distance ** 2)
        sources.append((normalize(delta), np.array([1.0, 0.78, 0.52]), attenuation))
    for direction, color, strength in sources:
        ndotl = np.maximum(np.sum(normals * direction, axis=1, keepdims=True), 0)
        reflection = 2 * ndotl * normals - direction
        specular = np.maximum(np.sum(reflection * view, axis=1, keepdims=True), 0) ** 48
        specular = np.where(ndotl > 0, specular, 0)
        result = result + strength * color * (albedo * ndotl + 0.55 * specular)
    return np.clip(result, 0, 1)
