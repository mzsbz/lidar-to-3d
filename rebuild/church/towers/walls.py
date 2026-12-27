"""Walls around something, as one body, and what runs along them. Runs in Blender only.

Places on a side are given as measures.py says: how far to the right, how far into the wall, and up.
"""

from collections.abc import Callable, Mapping, Sequence
from itertools import accumulate, pairwise, zip_longest
from typing import Any

import numpy as np

from rebuild.church import volumes
from rebuild.church.kit.bodies import inset, nearest, with_few_faces
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, rectangle, relief
from rebuild.church.towers.measures import ROUND, Uneven
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Ends = tuple[float, float, float, float]  # x0, y0, x1, y1

# A quarter circle at an outer corner. Each wall has half of it, in two pieces.
_BEND = 1 - np.cos(np.pi / 4)  # how far its middle is behind both walls, for a radius of 1
_PIECES = (1 - np.sin(np.pi / 8), 1.0, 2.5)  # the last one ends a narrow strip that is flat
# The same at the edge of a hole or of a floor, all of it: how far each line lies from the edge.
_ARRIS = (0.076, 0.293, 0.617, 1.0, 2.5)
_FADE = 0.9  # metres: how far from a corner its lean moves the wall


def turned(
    side: Side, right: np.ndarray | float, into: np.ndarray | float, up: np.ndarray | float
) -> np.ndarray:
    """Places on a side as x, y and z of the church."""
    ways = np.array([side.right, -side.outwards, side.up])
    return np.stack(np.broadcast_arrays(right, into, up), axis=-1) @ ways


def behind(
    walls: Uneven, side: Side, right: np.ndarray | float, up: np.ndarray | float
) -> np.ndarray:
    """How far into the wall the face of this side lies there."""
    plane: volumes.Plane = getattr(walls.planes, side)
    *middle, height = walls.planes.middle
    here = side.right.sum() * np.asarray(right) - np.abs(side.right[:2]) @ middle
    flat = plane.at + plane.along * here + plane.up * (np.asarray(up) - height)
    uneven = walls.by[side].at(right, up) if side in walls.by else 0.0
    return -side.outwards.sum() * flat + uneven


def corner(
    walls: Uneven, side: Side, up: np.ndarray, out: np.ndarray, out_after: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Where a side ends at its right: how far to the right, and how far into the wall.

    This side lies so much further out than its wall, and the one after it by another number.
    """
    after = ROUND[(ROUND.index(side) + 1) % 4]
    right, into = np.zeros(len(up)), np.zeros(len(up))
    for _ in range(8):  # both sides are nearly straight, so this settles at once
        right = out_after - behind(walls, after, into, up)
        into = behind(walls, side, right, up) - out
    return right, into


def ends(walls: Uneven, side: Side, up: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where a side begins and where it ends, at these heights."""
    before = ROUND[ROUND.index(side) - 1]
    none = np.zeros(len(up))
    # What is into the wall of the side before is to the right on this one.
    return corner(walls, before, up, none, none)[1], corner(walls, side, up, none, none)[0]


def square(box: Ends, out: float = 0.0) -> Uneven:
    """Four flat walls around a room, or so much further out."""
    x0, y0, x1, y1 = box
    places = (y0 - out, x1 + out, y1 + out, x0 - out)
    return Uneven(volumes.Walls((0, 0, 0), *(volumes.Plane(at, 0, 0) for at in places)), {})


def hollow(shape: Shape, material: str, *hidden: Uneven) -> Any:
    """An object of a ring. Its flat sides that nobody sees, such as its void, get few faces."""
    planes = [
        (axis, plane)
        for walls in hidden
        for axis, plane in zip((1, 0, 1, 0), walls.planes[1:], strict=True)
    ]

    def is_hidden(face: Any) -> bool:
        return any(
            all(abs(corner.co[axis] - plane.at) < 1e-4 for corner in face.verts)
            for axis, plane in planes
        )

    return with_few_faces(made(shape, material), is_hidden)


def ring(
    name: str,
    walls: Uneven,
    void: Uneven,
    foot: float,
    tops: Sequence[float],
    peaks: Mapping[Side, Sequence[Pair]] | None = None,
    holes: Mapping[Side, Sequence[Sequence[Pair]]] | None = None,
    cell: float = 0.1,
    soft: float = 0.0,
    fade: float = _FADE,
    arris: float = 0.0,
) -> Shape:
    """Four walls around a void, as one body that is open above and below.

    `tops` are the heights of its corners, from the front left one on, and `peaks` places of its
    upper edge between them. Its faces are made of squares of the size `cell`. `soft` is the
    radius of its corners, and `arris` that of the outer edges of its holes. Holes have to stay
    further from the corners than `fade`. It is made flat, as if it were cut open at the front left
    corner, and then folded.
    """
    holes = holes or {}
    middle = np.array([(foot + max(tops)) / 2])
    spans = [ends(walls, side, middle) for side in ROUND]
    sides = [(float(start[0]), float(stop[0])) for start, stop in spans]
    starts = [0.0, *accumulate(stop - start for start, stop in sides)]
    whole = starts[-1]

    def flat(i: int, places: Sequence[Pair]) -> list[Pair]:
        return [(starts[i] + right - sides[i][0], up) for right, up in places]

    upper = [(whole, tops[0])]
    for i, side in reversed(list(enumerate(ROUND))):
        upper += [*reversed(flat(i, (peaks or {}).get(side, ()))), (starts[i], tops[i])]
    outline = [(0.0, foot), (whole, foot), *upper]
    columns, rows = set(starts[1:-1]), _between(foot, max(z for _, z in upper), cell)
    for start, stop in pairwise(starts):
        near = [soft * (piece - _BEND) for piece in _PIECES if soft]
        columns |= {*_between(start, stop, cell)}
        columns |= {*(start + a for a in near), *(stop - a for a in near)}
    layers = [Layer(outline, 0.0)]
    pairs = zip_longest(*[iter(sorted(columns))] * 2, fillvalue=whole)
    layers += [Layer(rectangle(a, foot, b, 100.0), 0.0) for a, b in pairs]
    pairs = zip_longest(*[iter(rows)] * 2, fillvalue=100.0)
    layers += [Layer(rectangle(0.0, a, whole, b), 0.0) for a, b in pairs]
    for i, side in enumerate(ROUND):
        for hole in holes.get(side, ()):
            layers += [Layer(flat(i, line), 0.0) for line in around(hole, arris) if arris]
        layers += [Layer(flat(i, hole), None) for hole in holes.get(side, ())]
    body = _folded(relief(name, layers, 1.0), whole)

    across, level, up = body.vertices.T
    places = np.zeros((len(across), 3))
    number = np.clip(np.searchsorted(starts, across + 1e-4) - 1, 0, 3)
    for i, side in enumerate(ROUND):
        for surface, radius, depth in ((walls, soft, 0.0), (void, 0.0, 1.0)):
            here = (number == i) & (level == depth)
            along, z = across[here] - starts[i], up[here]
            right, into = _on(surface, side, sides[i], along, z, radius, fade)
            if surface is walls and arris:
                into += sum(rounded(hole, right, z, arris) for hole in holes.get(side, ()))
            places[here] = turned(side, right, into, z)
    return Shape(name, places, body.faces)


def around(edge: Sequence[Pair], radius: float) -> list[list[Pair]]:
    """Lines beside an edge, outside of it, along which a face gets corners for `rounded`.

    With a radius below zero they lie inside."""
    return [inset(edge, -radius * away) for away in _ARRIS]


def rounded(edge: Sequence[Pair], right: np.ndarray, up: np.ndarray, radius: float) -> np.ndarray:
    """How far a face falls back at places near an edge, so that this is a quarter circle."""
    away, _ = nearest(edge, right, up, np.zeros(len(edge)))
    return _drop(away, radius)


def plate(
    name: str,
    walls: Uneven,
    side: Side,
    start: float,
    stop: float,
    borders: Callable[[Side, float], Pair],
    soft: float,
    proud: float = 0.001,
    thick: float = 0.02,
    cell: float = 0.1,
) -> Shape:
    """A thin layer around the corner between a side and the next one, that stands out so `proud`.

    It goes from `start` on this side to `stop` on the next one. `borders` gives its foot and its
    top at a place of a side, and `soft` is the radius of the corner of the walls.
    """
    after = ROUND[(ROUND.index(side) + 1) % 4]
    radius = soft + proud
    faces = (_moved(walls, proud), radius), (_moved(walls, proud - thick), 0.0)
    middle = np.array([sum(borders(side, start)) / 2])
    # Where both sides begin and end half way up, on the outer face and on the inner one.
    spans = [
        {s: tuple(float(end[0]) for end in ends(surface, s, middle)) for s in (side, after)}
        for surface, _ in faces
    ]
    here, there = spans[0][side], spans[0][after]
    # How far from the corner: less than zero on this side, and more on the next one.
    near = [radius * (piece - _BEND) for piece in _PIECES]
    before, beyond = here[1] - start, stop - there[0]
    columns = [
        *np.linspace(-before, -near[-1], round(before / cell) + 1),
        *(-near[1], -near[0], 0.0, near[0], near[1]),
        *np.linspace(near[-1], beyond, round(beyond / cell) + 1),
    ]
    foot, top = borders(side, start)
    count = round((top - foot) / cell) + 1

    def outline(at: float) -> np.ndarray:
        wall, right = (after, there[0] + at) if at > 0 else (side, here[1] + at)
        up = np.linspace(*borders(wall, right), count)
        rows = []
        for (surface, bend), span, z in zip(faces, spans, (up, up[[-1, 0]]), strict=True):
            first, last = span[wall]
            along = np.full(len(z), at if at > 0 else last - first + at)
            place = _on(surface, wall, (first, last), along, z, bend, _FADE)
            rows.append(turned(wall, *place, z))
        return np.concatenate(rows)

    return lofted(name, [outline(float(at)) for at in columns])


def run(
    name: str,
    walls: Uneven,
    height: float,
    places: Mapping[Side, Sequence[float]],
    section: Callable[[Side, float], Sequence[Pair]],
) -> Shape:
    """A cornice around all four sides, with a mitre at each corner.

    `section` gives its outline at a place of a side: how far it stands out from the wall, which
    counts as it is at this height, and up. It has equally many corners everywhere.
    """

    def at_a_corner(side: Side) -> np.ndarray:
        after = ROUND[(ROUND.index(side) + 1) % 4]
        up = np.array([height])
        here = np.array(section(side, float(ends(walls, side, up)[1][0])))
        there = np.array(section(after, float(ends(walls, after, up)[0][0])))
        level = np.full(len(here), height)
        right, into = corner(walls, side, level, here[:, 0], there[:, 0])
        return turned(side, right, into, (here[:, 1] + there[:, 1]) / 2)

    rings = []
    for side in ROUND:
        for right in places[side]:
            out, up = np.array(section(side, right)).T
            rings.append(turned(side, right, behind(walls, side, right, height) - out, up))
        rings.append(at_a_corner(side))
    return lofted(name, rings, is_closed=True)


def _between(start: float, end: float, cell: float) -> list[float]:
    """Places between two ends that divide the way into pieces of about this size."""
    return np.linspace(start, end, max(1, round((end - start) / cell)) + 1)[1:-1].tolist()


def _folded(body: Shape, whole: float) -> Shape:
    """Without the two ends where a ring was cut open. Their corners become the same."""
    across, level, up = body.vertices.T
    cut = [np.flatnonzero(np.abs(across - end) < 1e-4) for end in (0.0, whole)]
    first, last = (here[np.lexsort((up[here], level[here]))] for here in cut)
    same = np.arange(len(across))
    same[last] = first
    numbers = [set(here.tolist()) for here in cut]
    kept = [face for face in body.faces if not any(set(face) <= number for number in numbers)]
    used = np.delete(np.arange(len(across)), last)
    index = np.searchsorted(used, same)
    faces = [tuple(int(index[corner]) for corner in face) for face in kept]
    return Shape(body.name, body.vertices[used], faces)


def _on(
    walls: Uneven,
    side: Side,
    span: Pair,
    along: np.ndarray,
    up: np.ndarray,
    soft: float,
    fade: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Where a flat place comes to lie on a side: to the right, and into the wall.

    `span` is where the side begins and ends when it is flat, and `along` counts from there. Only
    near the corners does it differ from where the wall really ends at that height.
    """
    start, stop = span
    first, last = ends(walls, side, up)
    near = np.maximum(1 - along / fade, 0), np.maximum(1 - (stop - start - along) / fade, 0)
    shift = (first + _BEND * soft - start) * near[0] + (last - _BEND * soft - stop) * near[1]
    right = start + along + shift
    away = np.maximum(np.minimum(right - first, last - right), 0)
    return right, behind(walls, side, right, up) + _drop(away, soft)


def _drop(away: np.ndarray, radius: float) -> np.ndarray:
    """How far back a round edge lies, so far from its end."""
    return radius - np.sqrt(radius**2 - np.maximum(radius - away, 0) ** 2)


def _moved(walls: Uneven, out: float) -> Uneven:
    """The same walls, each of them so much further out."""
    middle, *planes = walls.planes
    ways = (-1, 1, 1, -1)  # of the front, the right, the back and the left one
    moved = [p._replace(at=p.at + way * out) for p, way in zip(planes, ways, strict=True)]
    return Uneven(volumes.Walls(middle, *moved), walls.by)
