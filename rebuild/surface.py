"""Surfaces made of triangles: reading today's model, cutting, and finding what is near."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.building import Frame

if TYPE_CHECKING:
    import open3d as o3d


@dataclass(frozen=True)
class Surface:
    """Triangles by the numbers of their corners, counter-clockwise from outside."""

    vertices: np.ndarray
    triangles: np.ndarray

    @cached_property
    def corners(self) -> np.ndarray:
        """n x 3 x 3, in double precision."""
        return self.vertices[self.triangles].astype(np.float64)

    @cached_property
    def _facing(self) -> np.ndarray:
        """As long as twice the area."""
        a, b, c = np.moveaxis(self.corners, 1, 0)
        return np.cross(b - a, c - a)

    @cached_property
    def areas(self) -> np.ndarray:
        return np.linalg.norm(self._facing, axis=1) / 2

    @cached_property
    def normals(self) -> np.ndarray:
        """Of length 1, or 0 for a triangle without an area."""
        return self._facing / np.maximum(2 * self.areas, 1e-30)[:, None]


def read_model(path: Path) -> Surface:
    """A finished GLB of the pipeline, at the scan's coordinates and with Z up."""
    import trimesh

    if not path.is_file():
        raise LidarTo3dError(f"The model {path} does not exist. Check the path.")
    try:
        scene = trimesh.load_scene(path, process=False)
        parts = [part for part in scene.dump() if isinstance(part, trimesh.Trimesh)]
    except Exception as error:  # trimesh raises whatever its parsers do
        raise LidarTo3dError(f"The model {path} cannot be read as a GLB: {error}") from error
    if not parts or not sum(len(part.faces) for part in parts):
        raise LidarTo3dError(f"The model {path} has no triangles.")
    starts = np.cumsum([0, *(len(part.vertices) for part in parts)])
    x, y, z = np.concatenate([np.asarray(part.vertices, dtype=np.float64) for part in parts]).T
    triangles = [np.asarray(p.faces) + start for p, start in zip(parts, starts, strict=False)]
    return Surface(np.column_stack([x, -z, y]), np.concatenate(triangles).astype(np.int32))


def in_frame(model: Surface, frame: Frame) -> Surface:
    return Surface(frame.place(model.vertices).astype(np.float32), model.triangles)


def cut(surface: Surface, axis: int, at: float) -> np.ndarray:
    """The lines in which a plane across an axis cuts the triangles: n x 2 x 3."""
    height = surface.vertices[:, axis].astype(np.float64)[surface.triangles] - at
    # A corner in the plane counts as above it, so every triangle has two sides or none.
    above = height >= 0
    crossed = above.any(axis=1) & ~above.all(axis=1)
    corners = surface.vertices[surface.triangles[crossed]].astype(np.float64)
    height, above = height[crossed], above[crossed]
    # The corner that is alone on its side of the plane, and the two others.
    alone = np.where(above.sum(axis=1) == 1, above.argmax(axis=1), above.argmin(axis=1))
    rows = np.arange(len(corners))
    ends = []
    for step in (1, 2):
        other = (alone + step) % 3
        start, end = corners[rows, alone], corners[rows, other]
        share = height[rows, alone] / (height[rows, alone] - height[rows, other])
        place = start + (end - start) * share[:, None]
        place[:, axis] = at
        ends.append(place)
    return np.stack(ends, axis=1)


def farthest(corners: np.ndarray, other: Surface) -> tuple[float, np.ndarray]:
    """How far triangles go away from another surface, and where that is."""
    pieces, _ = _split(corners.astype(np.float64), _CELL)
    places = pieces.reshape(-1, 3)
    distance = Solid(other).nearest(places)[2]
    most = int(distance.argmax())
    return float(distance[most]), places[most]


class Solid:
    """Finds what is near to a place or in the way of a ray.

    Where two parts touch, two triangles are equally near, and at an edge too. Open3D then gives
    whichever its search meets first, which differs from processor to processor. So it only says
    what is there: the distances are measured here, and `kind` settles which triangle counts. It has
    a number for each triangle, and the lowest wins. Without it such a triangle can be any of them.
    """

    NOTHING = 0xFFFFFFFF  # Open3D's number for a ray that hits no triangle

    def __init__(self, surface: Surface, kind: np.ndarray | None = None) -> None:
        import open3d as o3d

        self._surface = surface
        self._kind = kind
        self._cells = None if kind is None else _Cells(surface, kind)
        # A ball around each triangle, for a rough test.
        corners = surface.corners
        middle = (corners.min(axis=1) + corners.max(axis=1)) / 2
        away = corners - middle[:, None]
        self._middle = middle.astype(np.float32)
        self._radius = np.sqrt(_dot(away, away).max(axis=1)).astype(np.float32)
        self._scene = o3d.t.geometry.RaycastingScene()
        self._scene.add_triangles(
            _tensor(surface.vertices.astype(np.float32)),
            _tensor(surface.triangles.astype(np.uint32)),
        )

    def nearest(self, places: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The nearest place on the surface, its triangle, and how far away it is."""
        found = self._scene.compute_closest_points(_tensor(places.astype(np.float32)))
        triangle = found["primitive_ids"].numpy().astype(np.int64)
        there, distance = closest(self._surface.corners[triangle], places)
        if self._cells is not None:
            close = np.flatnonzero(distance <= SETTLED)
            for row, other in self._within(places[close], distance[close]):
                row = close[row]
                _, away = closest(self._surface.corners[other], places[row])
                chosen = _first(row, away, self._kind_of(other), away, other)
                row, other = row[chosen], other[chosen]
                triangle[row] = other
                there[row], distance[row] = closest(self._surface.corners[other], places[row])
            # Further away the cells do not hold everything that may be as near. There the
            # triangles count that touch each other at the nearest place.
            far = np.flatnonzero(distance > SETTLED)
            for row, other in self._within(there[far], np.zeros(len(far))):
                row = far[row]
                _, away = closest(self._surface.corners[other], there[row])
                row, other = row[away <= TOUCHING], other[away <= TOUCHING]
                chosen = _first(row, np.zeros(len(row)), self._kind_of(other), other)
                row, other = row[chosen], other[chosen]
                triangle[row] = other
                there[row], distance[row] = closest(self._surface.corners[other], places[row])
        return there, triangle, distance

    def first_hit(self, places: np.ndarray, direction: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """For a ray from each place: the distance, infinite for none, and the triangle."""
        rays = np.empty((len(places), 6), dtype=np.float32)
        rays[:, :3], rays[:, 3:] = places, direction
        found = self._scene.cast_rays(_tensor(rays))
        return found["t_hit"].numpy(), found["primitive_ids"].numpy().astype(np.int64)

    def hits(
        self, places: np.ndarray, axis: int, sign: int, reach: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """What a ray along an axis meets first within reach: its row, the distance, the triangle.

        Of triangles at the same distance the one that is turned towards the place counts, as when
        looking from there, and then the lowest `kind`.
        """
        assert self._cells is not None
        direction = np.zeros(3)
        direction[axis] = sign
        length, triangle = self.first_hit(places, direction)
        rows = np.flatnonzero(length <= reach + 0.001)
        rows = rows[np.abs(self._surface.normals[triangle[rows], axis]) > _GRAZED]
        triangle, start = triangle[rows], places[rows].astype(np.float64)

        def along_the_ray() -> np.ndarray:
            normal, corner = self._surface.normals[triangle], self._surface.corners[triangle, 0]
            return sign * _dot(normal, corner - start) / normal[:, axis]

        there = start.copy()
        there[:, axis] += sign * along_the_ray()
        for row, other in self._within(there, np.zeros(len(there))):
            _, away = closest(self._surface.corners[other], there[row])
            along = self._surface.normals[other, axis]
            touches = (away <= TOUCHING) & (np.abs(along) > _GRAZED)
            row, other, along = row[touches], other[touches], along[touches]
            chosen = _first(
                row, np.zeros(len(row)), sign * along > 0, self._kind_of(other), along, other
            )
            triangle[row[chosen]] = other[chosen]
        length = along_the_ray()
        is_met = length <= reach
        return rows[is_met], length[is_met], triangle[is_met]

    def _within(
        self, places: np.ndarray, reach: np.ndarray
    ) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """Pairs of a place and a triangle from the cells that can be within its reach.

        Where there are many small triangles nearly all are further away. The ball around each says
        so much quicker than the exact distance, which is only for those that are left.
        """
        assert self._cells is not None
        roughly, reach = places.astype(np.float32), (reach + _ROUGH).astype(np.float32)
        for row, other in self._cells.near(places):
            away = roughly[row] - self._middle[other]
            can_be = _dot(away, away) <= (reach[row] + self._radius[other]) ** 2
            yield row[can_be], other[can_be]

    def _kind_of(self, triangle: np.ndarray) -> np.ndarray:
        assert self._kind is not None
        return self._kind[triangle]


# Metres. Differences up to this count as none: a corner in single precision is about as exact.
TOUCHING = 1e-5
SETTLED = 0.025  # up to this distance triangles that do not touch each other are compared too
_ROUGH = 1e-4  # more than TOUCHING and all rounding in single precision
_CELL = 0.1
_PIECE = 200_000  # triangles whose cells are made at once. For all of a church they take 13 GB
_GRAZED = 1e-6  # a triangle at a smaller angle than this is not met by a ray


class _Cells:
    """The triangles near each cube of 10 cm, for those cubes that have several kinds of them."""

    def __init__(self, surface: Surface, kind: np.ndarray) -> None:
        # What is near each other goes into one piece, so that the pieces share few cubes.
        order = np.lexsort(np.floor(surface.corners[:, 0] / 2).T)
        pieces = [order[start : start + _PIECE] for start in range(0, len(order), _PIECE)]
        found = []
        for piece in pieces:
            name, row = self._around(surface.corners[piece])
            kinds = kind[piece[row]]
            found.append(_lowest_and_highest(name, kinds, kinds))
        names, lowest, highest = (np.concatenate(part) for part in zip(*found, strict=True))
        names, lowest, highest = _lowest_and_highest(names, lowest, highest)
        self._names = names[lowest < highest]
        # Then the lists of those cubes alone. Each entry is one number, which sorts quickly.
        entries = [np.empty(0, np.int64)]
        for piece in pieces if len(self._names) else []:
            name, row = self._around(surface.corners[piece])
            cell = np.minimum(np.searchsorted(self._names, name), len(self._names) - 1)
            is_mixed = self._names[cell] == name
            entries.append(cell[is_mixed] * len(kind) + piece[row[is_mixed]])
        entry = np.sort(np.concatenate(entries))
        self._triangle = (entry % len(kind)).astype(np.int32)
        self._count = np.bincount(entry // len(kind), minlength=len(self._names))
        self._first = np.cumsum(self._count) - self._count

    @classmethod
    def _around(cls, corners: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Pairs of a cube, by its name, and a triangle near it, by its row. Sorted, each once."""
        small, triangle = _split(corners, 2 * _CELL)
        lower = np.floor((small.min(axis=1) - SETTLED) / _CELL).astype(np.int64)
        size = np.floor((small.max(axis=1) + SETTLED) / _CELL).astype(np.int64) - lower + 1
        one, nth = _each(size.prod(axis=1))
        size = size[one]
        steps = [nth // (size[:, 1] * size[:, 2]), nth // size[:, 2] % size[:, 1], nth % size[:, 2]]
        names, cell = np.unique(cls._name(lower[one] + np.column_stack(steps)), return_inverse=True)
        pairs = np.unique(cell * len(corners) + triangle[one])
        return names[pairs // len(corners)], pairs % len(corners)

    @staticmethod
    def _name(cells: np.ndarray) -> np.ndarray:
        x, y, z = (cells.astype(np.int64) + 2**20).T
        return x << 42 | y << 21 | z

    def near(self, places: np.ndarray) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """Pairs of a place in such a cube, by its number, and a triangle near the cube.

        Some places at a time, each with all of its triangles.
        """
        if not len(self._names):
            return
        name = self._name(np.floor(places.astype(np.float64) / _CELL))
        cell = np.minimum(np.searchsorted(self._names, name), len(self._names) - 1)
        inside = np.flatnonzero(self._names[cell] == name)
        cell = cell[inside]
        parts = np.cumsum(self._count[cell]) // 2_000_000
        for part in np.split(np.arange(len(cell)), np.flatnonzero(np.diff(parts)) + 1):
            row, nth = _each(self._count[cell[part]])
            yield inside[part][row], self._triangle[self._first[cell[part]][row] + nth]


def _lowest_and_highest(
    name: np.ndarray, low: np.ndarray, high: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each name once, with the lowest of its `low` and the highest of its `high`."""
    order = np.argsort(name, kind="stable")
    names, first = np.unique(name[order], return_index=True)
    return names, np.minimum.reduceat(low[order], first), np.maximum.reduceat(high[order], first)


def _first(row: np.ndarray, distance: np.ndarray, *order: np.ndarray) -> np.ndarray:
    """For each row, in which equal numbers are together or not, the entry that counts.

    That is the nearest, and of those that are as near the first by `order`, the last of which
    has to tell all of them apart.
    """
    if not len(row):
        return np.empty(0, np.int64)
    _, which = np.unique(row, return_inverse=True)
    least = np.full(which.max() + 1, np.inf)
    np.minimum.at(least, which, distance)
    tied = np.flatnonzero(distance <= least[which] + TOUCHING)
    tied = tied[np.lexsort([*(key[tied] for key in reversed(order)), which[tied]])]
    return tied[np.flatnonzero(np.diff(which[tied], prepend=-1))]


def _each(counts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For [2, 3] the rows 0 0 1 1 1 and the numbers 0 1 0 1 2."""
    row = np.repeat(np.arange(len(counts)), counts)
    return row, np.arange(len(row)) - (np.cumsum(counts) - counts)[row]


def _split(corners: np.ndarray, longest: float) -> tuple[np.ndarray, np.ndarray]:
    """Triangles cut in halves until no side is longer, and the triangle that each came from."""
    triangle = np.arange(len(corners))
    done = []
    while len(corners):
        sides = corners[:, [1, 2, 0]] - corners
        length = _dot(sides, sides)
        side = length.argmax(axis=1)
        rows = np.arange(len(corners))
        is_done = length[rows, side] <= longest**2
        done.append((corners[is_done], triangle[is_done]))
        start, end, other = (corners[rows, (side + i) % 3][~is_done] for i in range(3))
        middle = (start + end) / 2
        halves = [np.stack([start, middle, other], 1), np.stack([middle, end, other], 1)]
        corners, triangle = np.concatenate(halves), np.tile(triangle[~is_done], 2)
    return np.concatenate([c for c, _ in done]), np.concatenate([t for _, t in done])


def closest(corners: np.ndarray, places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each place the nearest place of its own triangle, and the distance.

    In double precision, with nothing whose rounding depends on the processor.
    """
    places = places.astype(np.float64)
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    ab, ac, ap = b - a, c - a, places - a
    abab, abac, acac, abap, acap = (
        _dot(ab, ab), _dot(ab, ac), _dot(ac, ac), _dot(ab, ap), _dot(ac, ap),
    )  # fmt: skip
    area = np.maximum(abab * acac - abac * abac, 1e-30)
    v, w = (acac * abap - abac * acap) / area, (abab * acap - abac * abap) / area
    there = a + v[:, None] * ab + w[:, None] * ac
    outside = np.flatnonzero((v < 0) | (w < 0) | (v + w > 1) | (area <= 1e-24))
    least = np.full(len(outside), np.inf)
    for start, end in ((a, b), (b, c), (c, a)):
        start, side, place = start[outside], (end - start)[outside], places[outside]
        share = _dot(place - start, side) / np.maximum(_dot(side, side), 1e-30)
        found = start + np.clip(share, 0, 1)[:, None] * side
        away = _dot(place - found, place - found)
        better = away < least
        least[better] = away[better]
        there[outside[better]] = found[better]
    return there, np.sqrt(_dot(places - there, places - there))


def _dot(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    product = a * b
    return product[..., 0] + product[..., 1] + product[..., 2]


def _tensor(values: np.ndarray) -> "o3d.core.Tensor":
    import open3d as o3d

    return o3d.core.Tensor.from_numpy(np.ascontiguousarray(values))
