"""Scenes whose surface is known from how they are made. Lengths are in measures.

A surface is its points and, for each of them, the direction in which it faces.
"""

import numpy as np

type Surface = tuple[np.ndarray, np.ndarray]


def patch(corner, side, other, facing, density: float = 1.5, seed: int = 0) -> Surface:
    """Random points on a parallelogram, with this many in a square of one measure."""
    side, other, facing = (np.array(edge, dtype=float) for edge in (side, other, facing))
    count = int(np.linalg.norm(np.cross(side, other)) * density)
    along = np.random.default_rng([seed, count]).random((count, 2))
    points = np.array(corner) + along[:, :1] * side + along[:, 1:] * other
    return points, np.tile(facing / np.linalg.norm(facing), (count, 1))


def floor(width: float, height: float = 0) -> Surface:
    return patch((0, 0, height), (width, 0, 0), (0, width, 0), (0, 0, 1))


def ball(centre, radius: float, density: float = 1.5) -> Surface:
    count = int(4 * np.pi * radius**2 * density)
    facing = np.random.default_rng(count).normal(size=(count, 3))
    facing /= np.linalg.norm(facing, axis=1, keepdims=True)
    return np.array(centre) + radius * facing, facing


def join(*surfaces: Surface) -> Surface:
    points, facing = zip(*surfaces, strict=True)
    return np.concatenate(points), np.concatenate(facing)


def walls(corner, size) -> Surface:
    """The four sides of an upright box."""
    x, y, z = corner
    width, depth, height = size
    along, across, up = (width, 0, 0), (0, depth, 0), (0, 0, height)
    return join(
        patch((x, y, z), along, up, (0, -1, 0), seed=1),
        patch((x, y + depth, z), along, up, (0, 1, 0), seed=2),
        patch((x, y, z), across, up, (-1, 0, 0), seed=3),
        patch((x + width, y, z), across, up, (1, 0, 0), seed=4),
    )


def box(corner, size) -> Surface:
    x, y, z = corner
    width, depth, height = size
    along, across = (width, 0, 0), (0, depth, 0)
    return join(
        walls(corner, size),
        patch((x, y, z), along, across, (0, 0, -1), seed=5),
        patch((x, y, z + height), along, across, (0, 0, 1), seed=6),
    )


def house(corner, size) -> Surface:
    """Walls and a gable roof half as high as the walls, open below."""
    x, y, z = corner
    width, depth, height = size
    top, rise, half = z + height, height / 2, width / 2
    gables = []
    for front, facing in ((y, -1), (y + depth, 1)):
        points, normals = patch(
            (x, front, top), (width, 0, 0), (0, 0, rise), (0, facing, 0), seed=facing + 8
        )
        below = points[:, 2] - top < rise * (1 - np.abs(points[:, 0] - x - half) / half)
        gables.append((points[below], normals[below]))
    return join(
        walls(corner, size),
        *gables,
        patch((x, y, top), (half, 0, rise), (0, depth, 0), (-rise, 0, half), seed=10),
        patch((x + width, y, top), (-half, 0, rise), (0, depth, 0), (rise, 0, half), seed=11),
    )


def town() -> Surface:
    """Ground, two houses, a free-standing wall and a ball in the air."""
    first, second = ((20, 20, 0), (40, 60, 30)), ((90, 40, 0), (50, 50, 40))
    wall = ((20, 120, 0), (60, 12, 25))
    points, normals = floor(180)
    under = np.zeros(len(points), dtype=bool)
    for (x, y, _), (width, depth, _) in (first, second, wall):
        inside = (points[:, :2] > (x, y)) & (points[:, :2] < (x + width, y + depth))
        under |= inside.all(axis=1)
    x, y, _ = wall[0]
    width, depth, height = wall[1]
    return join(
        (points[~under], normals[~under]),
        house(*first),
        house(*second),
        walls(*wall),
        patch((x, y, height), (width, 0, 0), (0, depth, 0), (0, 0, 1), seed=12),
        ball((130, 140, 25), 12),
    )


def turned(points: np.ndarray, degrees: float) -> np.ndarray:
    """Turned about the vertical axis."""
    cosine, sine = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return points @ np.array([[cosine, sine, 0], [-sine, cosine, 0], [0, 0, 1]])
