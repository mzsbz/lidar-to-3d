"""A plain rasteriser: what each pixel of an image shows of triangles laid flat.

It knows nothing of the code it checks and solves for every pixel in double precision. Rows
are counted from the bottom, like V.
"""

from dataclasses import dataclass

import numpy as np

_AT_ONCE = 5_000_000  # pixels


@dataclass(frozen=True)
class Flat:
    owner: np.ndarray  # size x size: the triangle that covers the middle of the pixel, or -1
    positions: np.ndarray  # size x size x 3: the place on the surface, NaN where there is none

    @property
    def covered(self) -> np.ndarray:
        return self.owner >= 0


def rasterise(vertices: np.ndarray, triangles: np.ndarray, uvs: np.ndarray, size: int) -> Flat:
    """`uvs` has two numbers for each of the three corners of each triangle."""
    owner = np.full((size, size), -1)
    positions = np.full((size, size, 3), np.nan)
    corners = uvs.astype(np.float64) * size
    places = vertices.astype(np.float64)[triangles]
    # The pixels whose middles lie in the box around each triangle.
    first = np.maximum(np.ceil(corners.min(axis=1) - 0.5), 0).astype(int)
    last = np.minimum(np.floor(corners.max(axis=1) - 0.5), size - 1).astype(int)
    width, height = np.maximum(last - first + 1, 0).T
    counts = width * height
    part = np.cumsum(counts) // _AT_ONCE
    for chosen in np.split(np.arange(len(triangles)), np.flatnonzero(np.diff(part)) + 1):
        one = np.repeat(chosen, counts[chosen])
        number = np.arange(len(one)) - np.repeat(
            np.cumsum(counts[chosen]) - counts[chosen], counts[chosen]
        )
        column = first[one, 0] + number % width[one]
        row = first[one, 1] + number // width[one]
        # Solve: middle = a + second * (b - a) + third * (c - a)
        a, b, c = (corners[one, i] for i in range(3))
        middle = np.column_stack([column, row]) + 0.5
        whole = _cross(b - a, c - a)
        with np.errstate(divide="ignore", invalid="ignore"):
            second = _cross(middle - a, c - a) / whole
            third = _cross(b - a, middle - a) / whole
            weights = np.column_stack([1 - second - third, second, third])
        inside = (weights >= 0).all(axis=1) & (whole != 0)
        one, column, row, weights = one[inside], column[inside], row[inside], weights[inside]
        owner[row, column] = one
        positions[row, column] = (weights[:, :, None] * places[one]).sum(axis=1)
    return Flat(owner, positions)


def patches(triangles: np.ndarray, uvs: np.ndarray) -> np.ndarray:
    """The number of the patch of each triangle.

    Two belong together when they share an edge that has the same UVs in both.
    """
    patch = list(range(len(triangles)))

    def first(triangle: int) -> int:
        while patch[triangle] != triangle:
            patch[triangle] = patch[patch[triangle]]
            triangle = patch[triangle]
        return triangle

    seen: dict[frozenset, int] = {}
    corners = [
        [(vertex, u, v) for vertex, (u, v) in zip(triangle, places, strict=True)]
        for triangle, places in zip(triangles.tolist(), uvs.tolist(), strict=True)
    ]
    for number, (a, b, c) in enumerate(corners):
        for edge in (frozenset((a, b)), frozenset((b, c)), frozenset((c, a))):
            patch[first(number)] = first(seen.setdefault(edge, number))
    return np.array([first(number) for number in range(len(patch))])


def around(places: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """Row and column of the four pixels that a viewer blends at each of these UVs."""
    low = np.floor(places * size - 0.5).astype(int)
    columns = low[:, :1] + [0, 1, 0, 1]
    rows = low[:, 1:] + [0, 0, 1, 1]
    return rows.clip(0, size - 1), columns.clip(0, size - 1)


def random_places(areas: np.ndarray, count: int) -> tuple[np.ndarray, np.ndarray]:
    """Places spread evenly over triangles with these areas: the triangle and the weights."""
    generator = np.random.default_rng(0)
    chosen = generator.choice(len(areas), count, p=areas / areas.sum())
    return chosen, generator.dirichlet([1, 1, 1], count)


def areas(corners: np.ndarray) -> np.ndarray:
    """Of triangles in the plane or in space, given by three corners each."""
    first, second = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    if corners.shape[2] == 2:
        return np.abs(_cross(first, second)) / 2
    return np.linalg.norm(np.cross(first, second), axis=1) / 2


def _cross(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
