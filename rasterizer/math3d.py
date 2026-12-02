"""Column-vector transforms, stored in ordinary NumPy arrays."""

import numpy as np


def normalize(v):
    v = np.asarray(v, dtype=np.float64)
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.divide(v, length, out=np.zeros_like(v), where=length > 1e-14)


def translation(x, y, z):
    matrix = np.eye(4)
    matrix[:3, 3] = (x, y, z)
    return matrix


def scaling(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def rotation_y(degrees):
    angle = np.radians(degrees)
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])


def look_at(eye, target, up=(0, 1, 0)):
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    forward = normalize(target - eye)
    right = normalize(np.cross(forward, up))
    if np.linalg.norm(right) < 1e-12:
        raise ValueError("Camera direction and up vector must be different directions.")
    camera_up = np.cross(right, forward)
    matrix = np.eye(4)
    matrix[:3, :3] = np.stack([right, camera_up, -forward])
    matrix[:3, 3] = -matrix[:3, :3] @ eye
    return matrix


def perspective(fov_y_degrees, aspect, near, far):
    if not (0 < fov_y_degrees < 180 and aspect > 0 and 0 < near < far):
        raise ValueError("Perspective requires 0 < FOV < 180, aspect > 0, and 0 < near < far.")
    f = 1 / np.tan(np.radians(fov_y_degrees) / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0],
                     [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
                     [0, 0, -1, 0]])


def transform_points(points, matrix):
    homogeneous = np.column_stack([points, np.ones(len(points))])
    return homogeneous @ np.asarray(matrix).T


def transform_normals(normals, model):
    # Normals need the inverse transpose, including when scales are unequal.
    normal_matrix = np.linalg.inv(model[:3, :3]).T
    return normalize(np.asarray(normals) @ normal_matrix.T)


def viewport(ndc, width, height):
    screen = np.array(ndc, copy=True)
    screen[:, 0] = (ndc[:, 0] + 1) * width / 2
    screen[:, 1] = (1 - ndc[:, 1]) * height / 2  # Image y points downward.
    screen[:, 2] = (ndc[:, 2] + 1) / 2
    return screen


def interpolate(attributes, barycentric, clip_w, correct=True):
    """Interpolate attributes, never the already-divided NDC depth."""
    weights = np.asarray(barycentric, float)
    if correct:
        weights = weights / np.asarray(clip_w)[None, :]
        weights = weights / weights.sum(axis=1, keepdims=True)
    return weights @ np.asarray(attributes)
