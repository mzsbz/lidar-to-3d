"""Looks for places where light falls into a closed room, such as a roof that ends above its wall.

One sees such a gap as a bright line in a dark window. The scan cannot show it, because it has few
points there.
"""

import numpy as np

from rebuild.building import Room
from rebuild.surface import Solid

RAYS = 2_000_000  # for each room
HOLE_FROM = 5  # rays that leave. A few can slip through the shared edge of two triangles

_FOLLOWED = 500  # rays that leave, followed to the place where they do
_STEP = 0.05  # metres between two places along such a ray
_FARTHEST = 60.0  # metres along it
_OPEN = 0.25  # a place is outdoors when so much of the sky and the horizon is seen from there
_LOOKS = 24  # directions in which one looks for that
_ONE_HOLE = 1.0  # metres: what is nearer to a hole belongs to it
_MOST_NAMED = 3


def leaving(room: Room, solid: Solid) -> tuple[int, list[list[float]]]:
    """How many rays from places in a room leave the building, and through which holes.

    They go level or upwards, because a building may have no floor. The largest hole comes first.
    """
    chance = np.random.default_rng(0)
    starts = chance.uniform(room.box.lower, room.box.upper, (RAYS, 3)).astype(np.float32)
    ways = _upwards(chance, RAYS)
    length, _ = solid.first_hit(starts, ways)
    leaves = np.flatnonzero(~np.isfinite(length))
    if not len(leaves):
        return 0, []
    some = leaves[:_FOLLOWED]
    return len(leaves), _holes(_ways_out(starts[some], ways[some], solid))


def _upwards(chance: np.random.Generator, count: int) -> np.ndarray:
    ways = chance.normal(size=(count, 3))
    ways[:, 2] = np.abs(ways[:, 2])
    return (ways / np.linalg.norm(ways, axis=1, keepdims=True)).astype(np.float32)


def _ways_out(starts: np.ndarray, ways: np.ndarray, solid: Solid) -> np.ndarray:
    """The first place along each ray that is outdoors."""
    looks = _upwards(np.random.default_rng(1), _LOOKS)
    result = np.empty_like(starts)
    steps = np.arange(0, _FARTHEST, _STEP, dtype=np.float32)
    for i, (start, way) in enumerate(zip(starts, ways, strict=True)):
        places = start + steps[:, None] * way
        length, _ = solid.first_hit(
            np.repeat(places, _LOOKS, axis=0), np.tile(looks, (len(places), 1))
        )
        is_open = np.isinf(length).reshape(-1, _LOOKS).mean(axis=1) >= _OPEN
        result[i] = places[is_open.argmax()] if is_open.any() else places[-1]
    return result


def _holes(places: np.ndarray) -> list[list[float]]:
    """The middle of each hole, that with the most rays first."""
    result = []
    while len(places) and len(result) < _MOST_NAMED:
        away = np.linalg.norm(places[:, None] - places, axis=2)
        densest = int((away <= 2 * _STEP).sum(axis=1).argmax())
        belongs = away[densest] <= _ONE_HOLE
        near = away[densest] <= 4 * _STEP
        result.append(np.median(places[near].astype(float), axis=0).round(2).tolist())
        places = places[~belongs]
    return result
