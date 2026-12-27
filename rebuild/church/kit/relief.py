"""Flat things with steps in them, such as a frame or the leaf of a door. Runs in Blender only."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from mathutils import Vector  # pyright: ignore[reportMissingImports]
from mathutils.geometry import delaunay_2d_cdt  # pyright: ignore[reportMissingImports]

from rebuild.volumes import Shape

type Pair = tuple[float, float]

_THIN = 1e-7  # metres


@dataclass(frozen=True)
class Layer:
    """Part of a relief, by its outline in x and z. `front` is where its face lies along y.

    Smaller is further out. None makes a hole.
    """

    outline: Sequence[Pair]
    front: float | None


def relief(name: str, layers: Sequence[Layer], back: float) -> Shape:
    """One body with a flat back, painted with layers: a later one covers an earlier one.

    Nothing reaches beyond the first layer. Where two pieces cross, they are one body, so no two
    faces lie in the same place.
    """
    corners, triangles = _triangles([layer.outline for layer in layers])
    fronts = sorted({layer.front for layer in layers if layer.front is not None} | {back})
    middles = corners[triangles].mean(axis=1)
    level = np.full(len(triangles), -1)
    for layer in layers:
        inside = _inside(layer.outline, middles)
        level[inside] = -1 if layer.front is None else fronts.index(layer.front)
    level[~_inside(layers[0].outline, middles)] = -1
    _drop_slivers(corners[triangles], triangles, level)
    return _body(name, corners, triangles[level >= 0], level[level >= 0], np.array(fronts))


def _drop_slivers(corners: np.ndarray, triangles: np.ndarray, level: np.ndarray) -> None:
    """Points on a straight edge are off it by the rounding. A triangle between them that lies
    outside, but counts as inside, would tear the body."""
    sides = np.roll(corners, -1, axis=1) - corners
    area = np.abs(sides[:, 0, 0] * sides[:, 1, 1] - sides[:, 0, 1] * sides[:, 1, 0])
    thin = np.flatnonzero(area / np.linalg.norm(sides, axis=2).max(axis=1) < _THIN)
    thin = [i for i in thin.tolist() if level[i] >= 0]
    while thin:  # one after the other, because the next one may lie behind the last
        own = triangles[level >= 0]
        edges = {(p, q) for corner in own.tolist() for p, q in _around(corner)}
        free = {(p, q) for p, q in edges if (q, p) not in edges}
        at_edge = {p for edge in free for p in edge}
        for i in thin:
            open_ = [edge for edge in _around(triangles[i].tolist()) if edge in free]
            third = set(triangles[i].tolist()) - {p for edge in open_ for p in edge}
            # Where its third corner is at an edge too, it holds two pieces together.
            if open_ and not third & at_edge:
                level[i] = -1
                thin.remove(i)
                break
        else:
            return


def _around(corner: Sequence[int]) -> list[tuple[int, int]]:
    return list(zip(corner, [*corner[1:], corner[0]], strict=True))


def is_open(layers: Sequence[Layer], places: np.ndarray) -> np.ndarray:
    """Whether a relief of these layers has a hole at each place, given as x and z."""
    result = np.zeros(len(places), bool)
    for layer in layers:
        result[_inside(layer.outline, places)] = layer.front is None
    return result


def bar(start: Pair, end: Pair, width: float) -> list[Pair]:
    """The outline of a straight piece."""
    a, b = np.array(start, float), np.array(end, float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.array([-way[1], way[0]]) * width / 2
    return _pairs([a - side, b - side, b + side, a + side])


def rectangle(left: float, foot: float, right: float, top: float) -> list[Pair]:
    return [(left, foot), (right, foot), (right, top), (left, top)]


def arc(middle: Pair, radius: float, start: float, end: float, count: int) -> list[Pair]:
    """Points on a circle, against the clock. The angles are in degrees from the right."""
    angle = np.radians(np.linspace(start, end, count))
    x, z = middle
    return _pairs(np.stack([x + radius * np.cos(angle), z + radius * np.sin(angle)], axis=1))


def disc(middle: Pair, radius: float, count: int = 64) -> list[Pair]:
    return arc(middle, radius, 0, 360 - 360 / count, count)


def _pairs(points: Sequence[np.ndarray] | np.ndarray) -> list[Pair]:
    return [(float(x), float(z)) for x, z in points]


def _triangles(outlines: Sequence[Sequence[Pair]]) -> tuple[np.ndarray, np.ndarray]:
    """Triangles whose edges run along all outlines. They cover more than the outlines do."""
    points, edges = [], []
    for outline in outlines:
        first, count = len(points), len(outline)
        points += [Vector(place) for place in outline]
        edges += [(first + i, first + (i + 1) % count) for i in range(count)]
    corners, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-6, False)
    return np.array([place[:] for place in corners]), np.array(faces)


def _inside(outline: Sequence[Pair], places: np.ndarray) -> np.ndarray:
    """Whether a line from each place to the right crosses the outline an odd number of times."""
    a = np.array(outline, float)
    b = np.roll(a, -1, axis=0)
    x, z = places[:, 0, None], places[:, 1, None]
    crosses = (a[:, 1] > z) != (b[:, 1] > z)
    rise = np.where(a[:, 1] == b[:, 1], 1, b[:, 1] - a[:, 1])
    at = a[:, 0] + (z - a[:, 1]) / rise * (b[:, 0] - a[:, 0])
    return (crosses & (x < at)).sum(axis=1) % 2 == 1


def _body(
    name: str, corners: np.ndarray, triangles: np.ndarray, level: np.ndarray, fronts: np.ndarray
) -> Shape:
    """The triangles at the level of each, the back, and the walls between two levels."""
    last = len(fronts) - 1
    beside = {
        (int(p), int(q)): int(at)
        for corner, at in zip(triangles, level, strict=True)
        for p, q in zip(corner, np.roll(corner, -1), strict=True)
    }
    # Each corner's upright edge is cut at every level that a face around it has.
    there = defaultdict(lambda: {last})
    for (p, _), at in beside.items():
        there[p].add(at)
    index: dict[tuple[int, int], int] = {}

    def vertex(corner: int, at: int) -> int:
        return index.setdefault((corner, at), len(index))

    faces = []
    for corner, at in zip(triangles.tolist(), level.tolist(), strict=True):
        faces.append(tuple(vertex(p, at) for p in corner))
        faces.append(tuple(vertex(p, last) for p in reversed(corner)))
    for (p, q), at in beside.items():
        behind = beside.get((q, p), last)
        if at < behind:
            down = [vertex(p, i) for i in sorted(there[p]) if at <= i <= behind]
            up = [vertex(q, i) for i in sorted(there[q], reverse=True) if at <= i <= behind]
            faces.append((*down, *up))
    places = np.array([(*corners[corner], fronts[at]) for corner, at in index])
    return Shape(name, places[:, [0, 2, 1]], faces)
