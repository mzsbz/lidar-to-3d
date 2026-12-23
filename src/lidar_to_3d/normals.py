"""Smooth normals, which decide how a viewer shades the surface."""

import numpy as np

_UP = (0.0, 0.0, 1.0)  # in the scan's axes
# Triangles cancel each other when less than this share of them is left.
_LEAST_LEFT = 1e-6


def smooth(vertices: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """One normal of length 1 for each vertex, in single precision.

    It is made from all the triangles around the vertex, and larger ones count more. With their
    angles as weights, a tiny folded triangle would show as a wedge on a plain wall.
    """
    a, b, c = (vertices[triangles[:, i]].astype(np.float64) for i in range(3))
    facing = np.cross(b - a, c - a)  # as long as twice the area
    areas = np.linalg.norm(facing, axis=1)
    corners = triangles.ravel()

    def summed(values: np.ndarray) -> np.ndarray:
        return np.bincount(corners, np.repeat(values, 3), len(vertices))

    sums = np.column_stack([summed(facing[:, axis]) for axis in range(3)])
    lengths = np.linalg.norm(sums, axis=1)
    is_nothing = lengths <= _LEAST_LEFT * summed(areas)
    sums[is_nothing] = _of_the_largest(facing, areas, triangles, is_nothing)
    lengths[is_nothing] = np.linalg.norm(sums[is_nothing], axis=1)
    return (sums / lengths[:, None]).astype(np.float32)


def _of_the_largest(
    facing: np.ndarray, areas: np.ndarray, triangles: np.ndarray, chosen: np.ndarray
) -> np.ndarray:
    """For each chosen vertex the direction of its largest triangle, or up if none has an area."""
    at_chosen = np.flatnonzero(chosen[triangles.ravel()])
    triangle = at_chosen // 3
    at_chosen = at_chosen[(areas[triangle] > 0)]
    triangle = at_chosen // 3
    order = np.argsort(areas[triangle], kind="stable")
    result = np.tile(_UP, (len(chosen), 1))
    # Of several values for one vertex the last one stays, which is that of the largest.
    result[triangles.ravel()[at_chosen][order]] = facing[triangle[order]]
    return result[chosen]
