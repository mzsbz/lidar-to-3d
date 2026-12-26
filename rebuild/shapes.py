"""Bodies made of outlines one after the other, with NumPy alone.

Mostly they lie along a path: a profile with mitred corners, and a tube.

A region or the kit turns one into an object with `mesh_object` of for_blender/site.py.
"""

from collections.abc import Sequence

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.volumes import Shape

type Place = tuple[float, float, float]

_SHARPEST = 5.0  # degrees between two runs. Below it a mitre would be a spike


def swept(
    name: str,
    profile: Sequence[tuple[float, float]],
    path: Sequence[Place],
    normal: Place = (0, 0, 1),
    is_closed: bool = False,
) -> Shape:
    """A profile along a path that lies in a plane, with a mitre at each corner.

    `normal` points out of the plane towards you. The first number of a profile's point is how far
    it lies to the right of the way, and the second how far along `normal`. So a cornice with the
    usual normal, up, runs around a building against the clock as seen from above: its first
    number points outwards, the second one up. A closed path does not repeat its first point.
    A path that crosses itself further on is not noticed.
    """
    outline = np.array(profile, float).reshape(-1, 2)
    if len(outline) < 3:
        raise LidarTo3dError(f"the shape '{name}' needs a profile of at least 3 points")
    x, y = outline.T
    if abs(x @ np.roll(y, -1) - y @ np.roll(x, -1)) < 1e-12:
        raise LidarTo3dError(f"the shape '{name}' has a profile without an area")
    points = np.array(path, float).reshape(-1, 3)
    out = np.array(normal, float) / np.linalg.norm(normal)
    if np.ptp(points @ out) > 1e-6:
        raise LidarTo3dError(f"the path of the shape '{name}' does not lie in a plane")
    ways = _ways(name, points, is_closed)
    offsets = outline[:, :1] * np.cross(ways[0], out) + outline[:, 1:] * out
    return _along(name, points, ways, offsets, is_closed)


def tube(name: str, path: Sequence[Place], radius: float, sides: int = 16) -> Shape:
    """A round bar or pipe along any path. For a round bend, give more points.

    With fewer sides it shows flat ones, because the kit shades them as edges from 28 degrees on.
    """
    if radius <= 0:
        raise LidarTo3dError(f"the shape '{name}' has a radius of {radius:g}")
    points = np.array(path, float).reshape(-1, 3)
    ways = _ways(name, points, False)
    # Any direction across the first run, but the same each time.
    across = np.cross(ways[0], np.eye(3)[np.abs(ways[0]).argmin()])
    across /= np.linalg.norm(across)
    angle = 2 * np.pi * np.arange(sides)[:, None] / sides
    offsets = radius * (np.cos(angle) * across + np.sin(angle) * np.cross(ways[0], across))
    return _along(name, points, ways, offsets, False)


def lofted(name: str, rings: Sequence[np.ndarray] | np.ndarray, is_closed: bool = False) -> Shape:
    """A body through outlines with equally many corners, whose faces look outwards.

    The first and the last outline are its ends. A closed one has none and leads back to the first.
    """
    count, around = len(rings), len(rings[0])
    faces = [
        (i * around + j, i * around + k, following * around + k, following * around + j)
        for i in range(count if is_closed else count - 1)
        for following in [(i + 1) % count]
        for j in range(around)
        for k in [(j + 1) % around]
    ]
    if not is_closed:
        last = (count - 1) * around
        faces += [tuple(reversed(range(around))), tuple(range(last, last + around))]
    result = Shape(name, np.concatenate(rings), faces)
    if result.volume < 0:  # the outlines were given the other way round
        return Shape(name, result.vertices, [tuple(reversed(face)) for face in faces])
    return result


def _ways(name: str, points: np.ndarray, is_closed: bool) -> np.ndarray:
    """The direction of each run. The last one of a closed path leads back to the start."""
    least = 3 if is_closed else 2
    if len(points) < least:
        raise LidarTo3dError(f"the shape '{name}' needs a path of at least {least} points")
    runs = np.roll(points, -1, axis=0) - points
    if not is_closed:
        runs = runs[:-1]
    lengths = np.linalg.norm(runs, axis=1)
    if lengths.min() < 1e-6:
        at = int(lengths.argmin())
        raise LidarTo3dError(
            f"the path of the shape '{name}' has the same point twice, {at + 1} and "
            f"{(at + 1) % len(points) + 1}"
        )
    return runs / lengths[:, None]


def _along(
    name: str, points: np.ndarray, ways: np.ndarray, offsets: np.ndarray, is_closed: bool
) -> Shape:
    """`offsets` are the corners of the profile around the first run, square to it."""
    count = len(points)
    rings = []
    for i in range(count):
        before = ways[i - 1] if i or is_closed else ways[0]
        after = ways[i] if i < len(ways) else ways[-1]
        if before @ after < -np.cos(np.radians(_SHARPEST)):
            raise LidarTo3dError(
                f"the path of the shape '{name}' turns back on itself at point {i + 1}"
            )
        if i:
            offsets = _turned(offsets, ways[i - 1], after)
        # Along its run, each corner goes on to the plane that halves the angle.
        halving = before + after
        shift = (offsets @ halving) / (after @ halving)
        rings.append(points[i] + offsets - shift[:, None] * after)
    for i, way in enumerate(ways):
        following = (i + 1) % count
        if ((rings[following] - rings[i]) @ way).min() < 1e-6:
            raise LidarTo3dError(
                f"the shape '{name}' is too thick for its bends between points {i + 1} and "
                f"{following + 1}"
            )
    return lofted(name, rings, is_closed)


def _turned(offsets: np.ndarray, before: np.ndarray, after: np.ndarray) -> np.ndarray:
    """Turned as the path turns, and not around the path itself."""
    axis, cosine = np.cross(before, after), before @ after
    along = (offsets @ axis)[:, None] * axis / (1 + cosine)
    return offsets * cosine + np.cross(axis, offsets) + along
