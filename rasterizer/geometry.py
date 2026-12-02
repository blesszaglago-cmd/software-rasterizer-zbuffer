"""Homogeneous clipping before the perspective divide."""

import numpy as np


# A vertex is inside each plane when dot(plane, clip_position) >= 0.
# OpenGL-style clip coordinates are a mathematical convention, not an API call.
CLIP_PLANES = np.array([[1, 0, 0, 1], [-1, 0, 0, 1], [0, 1, 0, 1],
                        [0, -1, 0, 1], [0, 0, 1, 1], [0, 0, -1, 1]], float)


def clip_polygon(vertices):
    """Sutherland-Hodgman. Columns 0:4 are clip xyzw; others are attributes."""
    polygon = np.asarray(vertices, float)
    for plane in CLIP_PLANES:
        if len(polygon) == 0:
            break
        distances = polygon[:, :4] @ plane
        if np.all(distances >= 0):
            continue
        if np.all(distances < 0):
            return np.empty((0, polygon.shape[1]))
        result = []
        previous, previous_distance = polygon[-1], distances[-1]
        for current, distance in zip(polygon, distances):
            if (distance >= 0) != (previous_distance >= 0):
                t = previous_distance / (previous_distance - distance)
                result.append(previous + t * (current - previous))
            if distance >= 0:
                result.append(current)
            previous, previous_distance = current, distance
        polygon = np.array(result)
    return polygon


def triangulate_polygon(polygon):
    return [polygon[[0, i, i + 1]] for i in range(1, len(polygon) - 1)]
