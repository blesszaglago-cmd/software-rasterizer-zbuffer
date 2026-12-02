"""Edge-function triangle coverage with a top-left fill rule.

Both implementations sample pixel centres with 8-bit fixed subpixel precision.
Only coverage changes between scalar and NumPy backends; all other work is shared.
"""

import numpy as np

SUBPIXEL = 256
HALF = SUBPIXEL // 2


def edge(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def is_top_left(a, b):
    dx, dy = b - a
    return bool(dy < 0 or (dy == 0 and dx > 0))


def triangle_samples(screen, width, height, backend="numpy"):
    if backend not in ("numpy", "scalar"):
        raise ValueError("Backend must be numpy or scalar.")
    points = np.rint(np.asarray(screen)[:, :2] * SUBPIXEL).astype(np.int64)
    order = np.arange(3)
    area = int(edge(points[0], points[1], points[2]))
    empty = (np.empty(0, dtype=int), np.empty(0, dtype=int), np.empty((0, 3)))
    if area == 0:
        return empty
    if area < 0:
        order = np.array([0, 2, 1])
        points = points[order]
        area = -area
    low = np.maximum((points.min(axis=0) - HALF + SUBPIXEL - 1) // SUBPIXEL, 0)
    high = np.minimum((points.max(axis=0) - HALF) // SUBPIXEL, [width - 1, height - 1])
    if np.any(low > high):
        return empty
    pairs = [(points[1], points[2]), (points[2], points[0]), (points[0], points[1])]
    coefficients = [(int(a[1] - b[1]), int(b[0] - a[0]),
                     int(a[0] * b[1] - a[1] * b[0]), is_top_left(a, b)) for a, b in pairs]
    if backend == "numpy":
        grid_x, grid_y = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
        px, py = grid_x * SUBPIXEL + HALF, grid_y * SUBPIXEL + HALF
        values = np.stack([a * px + b * py + c for a, b, c, _ in coefficients], axis=-1)
        include = np.array([rule for _, _, _, rule in coefficients])
        inside = np.all((values > 0) | ((values == 0) & include), axis=-1)
        xs, ys, bary = grid_x[inside], grid_y[inside], values[inside] / area
    else:
        xs, ys, weights = [], [], []
        for y in range(int(low[1]), int(high[1]) + 1):
            py = y * SUBPIXEL + HALF
            for x in range(int(low[0]), int(high[0]) + 1):
                px = x * SUBPIXEL + HALF
                values = [a * px + b * py + c for a, b, c, _ in coefficients]
                if all(v > 0 or (v == 0 and coefficients[i][3]) for i, v in enumerate(values)):
                    xs.append(x)
                    ys.append(y)
                    weights.append(values)
        if not xs:
            return empty
        xs, ys, bary = np.array(xs), np.array(ys), np.array(weights, float) / area
    original_order = np.empty_like(bary)
    original_order[:, order] = bary
    return xs, ys, original_order
