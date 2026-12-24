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


def floor(width: float, height: float = 0, density: float = 1.5) -> Surface:
    return patch((0, 0, height), (width, 0, 0), (0, width, 0), (0, 0, 1), density)


def ball(centre, radius: float, density: float = 1.5) -> Surface:
    count = int(4 * np.pi * radius**2 * density)
    facing = np.random.default_rng(count).normal(size=(count, 3))
    facing /= np.linalg.norm(facing, axis=1, keepdims=True)
    return np.array(centre) + radius * facing, facing


def join(*surfaces: Surface) -> Surface:
    points, facing = zip(*surfaces, strict=True)
    return np.concatenate(points), np.concatenate(facing)


def walls(corner, size, density: float = 1.5) -> Surface:
    """The four sides of an upright box."""
    x, y, z = corner
    width, depth, height = size
    along, across, up = (width, 0, 0), (0, depth, 0), (0, 0, height)
    return join(
        patch((x, y, z), along, up, (0, -1, 0), density, seed=1),
        patch((x, y + depth, z), along, up, (0, 1, 0), density, seed=2),
        patch((x, y, z), across, up, (-1, 0, 0), density, seed=3),
        patch((x + width, y, z), across, up, (1, 0, 0), density, seed=4),
    )


def box(corner, size, density: float = 1.5) -> Surface:
    x, y, z = corner
    width, depth, height = size
    along, across = (width, 0, 0), (0, depth, 0)
    return join(
        walls(corner, size, density),
        patch((x, y, z), along, across, (0, 0, -1), density, seed=5),
        patch((x, y, z + height), along, across, (0, 0, 1), density, seed=6),
    )


def disc(radius: float, height: float, facing: int, density: float, seed: int) -> Surface:
    """A level disc about the Z axis, which faces up (1) or down (-1)."""
    corner, width = (-radius, -radius, height), 2 * radius
    points, normals = patch(
        corner, (width, 0, 0), (0, width, 0), (0, 0, facing), density, seed=seed
    )
    inside = np.linalg.norm(points[:, :2], axis=1) < radius
    return points[inside], normals[inside]


def tube(radius: float, bottom: float, top: float, density: float, seed: int) -> Surface:
    """The side of an upright cylinder about the Z axis, which faces away from it."""
    count = int(2 * np.pi * radius * (top - bottom) * density)
    around, up = np.random.default_rng([seed, count]).random((count, 2)).T
    angle = 2 * np.pi * around
    facing = np.column_stack([np.cos(angle), np.sin(angle), np.zeros(count)])
    points = radius * facing
    points[:, 2] = bottom + up * (top - bottom)
    return points, facing


def figurine(ring: float, step: float, dome: float, density: float = 1.5) -> Surface:
    """A column on a round base 300 wide and 60 high, whose underside is hollow.

    From the rim inwards the underside has a flat ring this wide, a step up and a shallow dome.
    The surface is closed: there is nothing between base and column.
    """
    radius, base, column, top = 150, 60, 60, 180
    points, normals = disc(radius, 0, -1, density, seed=21)
    distance = np.linalg.norm(points[:, :2], axis=1)
    inner = radius - ring
    hollow = distance < inner
    points[hollow, 2] = step + dome * (1 - (distance[hollow] / inner) ** 2)
    normals[hollow, :2] = -2 * dome * points[hollow, :2] / inner**2
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    side, inwards = tube(inner, 0, step, density, seed=22)
    shelf, up = disc(radius, base, 1, density, seed=24)
    open_above = np.linalg.norm(shelf[:, :2], axis=1) > column
    return join(
        (points, normals),
        (side, -inwards),
        tube(radius, 0, base, density, seed=23),
        (shelf[open_above], up[open_above]),
        tube(column, base, top, density, seed=25),
        disc(column, top, 1, density, seed=26),
    )


def lens(edge: float, density: float = 1.5) -> Surface:
    """A closed round shape 120 wide that gets thinner towards its rim, as a stone tool does.

    Top and bottom are shallow domes 12 high. Between their rims is an upright edge this high.
    """
    radius, dome = 60, 12
    halves = []
    for facing, seed in ((1, 42), (-1, 40)):
        points, normals = disc(radius, 0, facing, density, seed)
        outwards = points[:, :2] / radius
        points[:, 2] = facing * (edge / 2 + dome * (1 - (outwards**2).sum(axis=1)))
        normals[:, :2] = 2 * dome / radius * outwards
        halves.append((points, normals / np.linalg.norm(normals, axis=1, keepdims=True)))
    return join(*halves, tube(radius, -edge / 2, edge / 2, density, seed=43))


def thin_wall(thickness: float, density: float = 1.5) -> Surface:
    """An upright wall 100 long and 50 high, with a top, on a ground with no points under it."""
    points, normals = floor(150, density=density)
    x, y, length, height = 20, 60, 100, 50
    inside = (points[:, :2] > (x, y)) & (points[:, :2] < (x + length, y + thickness))
    under = inside.all(axis=1)
    top = patch((x, y, height), (length, 0, 0), (0, thickness, 0), (0, 0, 1), density, seed=6)
    return join(
        (points[~under], normals[~under]),
        walls((x, y, 0), (length, thickness, height), density),
        top,
    )


def roofed_ground(width: float, height: float, density: float = 1.5) -> Surface:
    """A square roof this wide at this height, above a ground that reaches 50 further."""
    roof = patch((50, 50, height), (width, 0, 0), (0, width, 0), (0, 0, 1), density, seed=31)
    return join(floor(width + 100, density=density), roof)


def two_thirds(surface: Surface, generator: np.random.Generator) -> Surface:
    """A part of the points at random: the same surface, scanned once more."""
    points, facing = surface
    chosen = generator.random(len(points)) < 2 / 3
    return points[chosen], facing[chosen]


def house(corner, size, density: float = 1.5) -> Surface:
    """Walls and a gable roof half as high as the walls, open below."""
    x, y, z = corner
    width, depth, height = size
    top, rise, half = z + height, height / 2, width / 2
    gables = []
    for front, facing in ((y, -1), (y + depth, 1)):
        points, normals = patch(
            (x, front, top), (width, 0, 0), (0, 0, rise), (0, facing, 0), density, facing + 8
        )
        below = points[:, 2] - top < rise * (1 - np.abs(points[:, 0] - x - half) / half)
        gables.append((points[below], normals[below]))
    along, west, east = (0, depth, 0), (half, 0, rise), (-half, 0, rise)
    return join(
        walls(corner, size, density),
        *gables,
        patch((x, y, top), west, along, (-rise, 0, half), density, seed=10),
        patch((x + width, y, top), east, along, (rise, 0, half), density, seed=11),
    )


def town(density: float = 1.5) -> Surface:
    """Ground, two houses, a free-standing wall and a ball in the air."""
    first, second = ((20, 20, 0), (40, 60, 30)), ((90, 40, 0), (50, 50, 40))
    wall = ((20, 120, 0), (60, 12, 25))
    points, normals = floor(150, density=density)
    under = np.zeros(len(points), dtype=bool)
    for (x, y, _), (width, depth, _) in (first, second, wall):
        inside = (points[:, :2] > (x, y)) & (points[:, :2] < (x + width, y + depth))
        under |= inside.all(axis=1)
    x, y, _ = wall[0]
    width, depth, height = wall[1]
    return join(
        (points[~under], normals[~under]),
        house(*first, density),
        house(*second, density),
        walls(*wall, density),
        patch((x, y, height), (width, 0, 0), (0, depth, 0), (0, 0, 1), density, seed=12),
        ball((110, 125, 30), 12, density),
    )


# Where the pierced floor has its round holes and the squares above it, by their diameter and
# diagonal.
HOLES = {6: (15, 20), 9: (35, 20), 12: (60, 20), 20: (95, 20)}
SQUARES = {6: (25, 45), 14: (75, 45)}
FLOOR = (120, 60)
ABOVE = 30


def pierced_floor(kind: str, pitch: float, larger: float = 1) -> np.ndarray:
    """A floor with round holes, and squares that float above it.

    The points are this far apart, on a grid or at random. `larger` stretches the holes, the
    squares and the distances between them, but not the pitch.
    """
    floor = sheet(kind, pitch, (FLOOR[0] * larger, FLOOR[1] * larger))
    for width, centre in HOLES.items():
        distance = np.linalg.norm(floor[:, :2] - np.array(centre) * larger, axis=1)
        floor = floor[distance >= width * larger / 2]
    parts = [floor]
    for diagonal, centre in SQUARES.items():
        side = diagonal * larger / 2**0.5
        square = sheet(kind, pitch, (side, side))
        parts.append(square - square.mean(axis=0) + np.array([*centre, ABOVE]) * larger)
    points = np.concatenate(parts)
    points[:, 2] += np.random.default_rng(6).normal(size=len(points)) * 0.05
    return points


def moved(points: np.ndarray, *by: float) -> np.ndarray:
    return points + np.array(by)


def sheet(kind: str, pitch: float, size: tuple[float, float]) -> np.ndarray:
    """Points this far apart on a level rectangle, on a grid or at random."""
    width, depth = size
    if kind == "grid":
        x, y = np.meshgrid(np.arange(0, width, pitch), np.arange(0, depth, pitch))
        return np.column_stack([x.ravel(), y.ravel(), np.zeros(x.size)])
    count = int(width * depth / pitch**2)
    return np.random.default_rng([7, count]).random((count, 3)) * (width, depth, 0)


def twigs() -> np.ndarray:
    """Thin straight branches in all directions, which touch here and there."""
    generator = np.random.default_rng(0)
    starts = generator.random((150, 3)) * 60
    along = generator.normal(size=(150, 3))
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    points = starts[:, None] + np.arange(0, 40, 0.35)[:, None] * along[:, None]
    points = points.reshape(-1, 3)
    return thinned(points + generator.normal(size=points.shape) * 0.8, 1)


def small_balls(radius: float, rows: int) -> np.ndarray:
    """Balls in a square of so many rows, far enough apart to stay separate."""
    one, _ = ball((0, 0, 0), radius, density=1)
    return np.concatenate([moved(one, 20 * x, 20 * y, 0) for x in range(rows) for y in range(rows)])


def thinned(points: np.ndarray, detail: float) -> np.ndarray:
    """One point for each cube of this width, the average of those in it, as from ingest."""
    cubes = np.floor((points - points.min(axis=0)) / detail).astype(np.int64)
    _, cube, counts = np.unique(cubes, axis=0, return_inverse=True, return_counts=True)
    sums = np.zeros((len(counts), 3))
    np.add.at(sums, cube.ravel(), points)
    return sums / counts[:, None]


def tilted(points: np.ndarray, degrees: float) -> np.ndarray:
    """Turned about the X axis. The negative angle undoes it."""
    cosine, sine = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return points @ np.array([[1, 0, 0], [0, cosine, sine], [0, -sine, cosine]])


def turned(points: np.ndarray, degrees: float) -> np.ndarray:
    """Turned about the vertical axis."""
    cosine, sine = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return points @ np.array([[cosine, sine, 0], [-sine, cosine, 0], [0, 0, 1]])
