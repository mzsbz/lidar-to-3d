"""Which side of the surface is outside: the one that can be seen from there.

Normals estimated from points know the plane but not the side. Passing one side on from point
to point is not reliable: one wrong step turns everything behind it. Here every part of the
surface is looked at from many directions instead, and neighbours are heard as well.
"""

import numpy as np

# Lengths are in measures, the multiples of :mod:`lidar_to_3d.meshing`.
_COPY_CUBES = 4
_VIEW_SQUARES = 6

_DIRECTIONS = 48
_FIXED_SIDE = 0.2  # its part of the decision, which only matters when the votes are even
_ROUNDS = 30
_NEIGHBOURS = 8

# The outside is not clear when the vote is weaker than this on half of the surface.
_WEAK = 0.2


def outward(points: np.ndarray, normals: np.ndarray, measure: float) -> tuple[np.ndarray, bool]:
    """The normals, each turned to the outside, and whether the outside is clear.

    The sign of a normal that goes in does not matter. Where front and back can be seen
    equally well, as on a facade alone, all of the surface still gets the same side.
    """
    # Decided on a copy with fewer points. They keep their own normals: estimated again, those
    # of a small piece would mix with whatever is near it.
    chosen = _nearest_to_centres(points, _COPY_CUBES * measure)
    copy, copy_normals = points[chosen], normals[chosen]
    signs, sureness = _decide(copy, copy_normals, _VIEW_SQUARES * measure)
    nearest = _neighbours(copy, points, 1)[:, 0]
    faced = copy_normals * signs[:, None]
    agrees = np.einsum("ij,ij->i", normals, faced[nearest]) >= 0
    is_clear = bool((sureness < _WEAK).mean() < 0.5)
    return np.where(agrees[:, None], normals, -normals), is_clear


def _nearest_to_centres(points: np.ndarray, width: float) -> np.ndarray:
    """For every cube of this width that holds points, the one nearest to its centre."""
    offsets = (points - points.min(axis=0)) / width
    cubes = np.floor(offsets).astype(np.int64)
    distances = ((offsets - cubes - 0.5) ** 2).sum(axis=1)
    _, ny, nz = cubes.max(axis=0) + 1
    numbers = (cubes[:, 0] * ny + cubes[:, 1]) * nz + cubes[:, 2]
    order = np.lexsort((distances, numbers))
    return order[np.flatnonzero(np.diff(numbers[order], prepend=-1))]


def _decide(points: np.ndarray, normals: np.ndarray, width: float) -> tuple[np.ndarray, np.ndarray]:
    """For each point the sign that turns its normal outward, and how sure that is, from 0 to 1."""
    count = len(points)
    around = _neighbours(points, points, min(_NEIGHBOURS + 1, count))[:, 1:]
    # Neighbours whose normals point the other way vote with the opposite sign, and those
    # across a sharp edge count little.
    alike = np.einsum("ijk,ik->ij", normals[around], normals)
    influence = alike * np.abs(alike) / max(around.shape[1], 1)

    signs, sureness = np.ones(count), np.zeros(count)
    hidden = np.arange(count)
    while len(hidden) > 0:
        # Each has one value for every point, and nothing for those already decided.
        votes, weights, fixed_side = np.zeros((3, count))
        votes[hidden], weights[hidden] = _votes(points[hidden], normals[hidden], width)
        fixed_side[hidden] = weights[hidden] * (
            normals[hidden] @ _main_horizontal_direction(normals[hidden], weights[hidden])
        )
        votes = _with_neighbours(votes, around, influence)
        weights = _with_neighbours(weights, around, np.abs(influence))
        fixed_side = _with_neighbours(fixed_side, around, influence)
        reached = hidden[weights[hidden] > 0]
        if len(reached) == 0:
            break
        decision = (1 - _FIXED_SIDE) * votes[reached] + _FIXED_SIDE * fixed_side[reached]
        signs[reached] = np.where(decision < 0, -1, 1)
        sureness[reached] = np.abs(votes[reached]) / weights[reached]
        # What no vote reached lies behind the rest, so look again without the rest.
        hidden = hidden[weights[hidden] <= 0]
    return signs, sureness


def _with_neighbours(values: np.ndarray, around: np.ndarray, influence: np.ndarray) -> np.ndarray:
    """The values after some rounds in which each point adds those of its neighbours."""
    result = values
    for _ in range(_ROUNDS):
        result = values + (influence * result[around]).sum(axis=1)
    return result


def _votes(points: np.ndarray, normals: np.ndarray, width: float) -> tuple[np.ndarray, np.ndarray]:
    """How much more of each point's front than of its back is seen, and how much of both."""
    votes, weights = np.zeros(len(points)), np.zeros(len(points))
    for direction in _directions():
        seen = _outermost(points, direction, width)
        vote = normals[seen] @ direction
        votes[seen] += vote
        weights[seen] += np.abs(vote)
    return votes, weights


def _directions() -> np.ndarray:
    """Spread evenly over the upper half of a sphere, along a spiral."""
    turns = np.arange(_DIRECTIONS) + 0.5
    height = turns / _DIRECTIONS
    angle = np.pi * (1 + 5**0.5) * turns
    radius = np.sqrt(1 - height**2)
    return np.column_stack([radius * np.cos(angle), radius * np.sin(angle), height])


def _outermost(points: np.ndarray, direction: np.ndarray, width: float) -> np.ndarray:
    """The points seen from far away in this direction: the first in each square of the view."""
    reference = [1.0, 0.0, 0.0] if direction[2] > 0.9 else [0.0, 0.0, 1.0]
    across = np.cross(direction, reference)
    across /= np.linalg.norm(across)
    columns, rows = (
        np.floor(points @ axis / width).astype(np.int64)
        for axis in (across, np.cross(direction, across))
    )
    rows -= rows.min()
    squares = (columns - columns.min()) * (rows.max() + 1) + rows
    heights = points @ direction
    highest = np.full(squares.max() + 1, -np.inf)
    np.maximum.at(highest, squares, heights)
    return np.flatnonzero(heights == highest[squares])


def _main_horizontal_direction(normals: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Along which horizontal line the normals point most. Always the same end of it."""
    flat = normals[:, :2]
    _, axes = np.linalg.eigh((flat * weights[:, None]).T @ flat)
    main = axes[:, -1]
    return np.append(main * np.sign(main[np.argmax(np.abs(main))]), 0)


def _neighbours(points: np.ndarray, queries: np.ndarray, count: int) -> np.ndarray:
    """The numbers of the points nearest to each query, the nearest first."""
    import open3d as o3d

    def tensor(positions: np.ndarray) -> o3d.core.Tensor:
        return o3d.core.Tensor.from_numpy(np.ascontiguousarray(positions, dtype=np.float32))

    search = o3d.core.nns.NearestNeighborSearch(tensor(points))
    search.knn_index()
    numbers, _ = search.knn_search(tensor(queries), count)
    return numbers.numpy()
