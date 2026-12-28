"""Bodies whose faces are uneven, as old walls and steps are. Runs in Blender only.

Those with a face follow a function that says where it lies, such as `Face.at` of `kit/faces.py`.
"""

from collections.abc import Callable, Sequence
from math import radians
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils import Vector  # pyright: ignore[reportMissingImports]
from mathutils.geometry import area_tri, delaunay_2d_cdt  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import faces, plaster
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, rectangle, relief
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Pair3 = tuple[float, float, float]
type At = Callable[[np.ndarray, np.ndarray], np.ndarray]  # y at places of x and z

# A quarter circle in four pieces: how far from the edge, and how far back, as shares of the radius.
_ROUND = tuple((1 - np.cos(a), 1 - np.sin(a)) for a in np.radians((0, 22.5, 45, 67.5, 90)))
_FADE = 0.05  # metres: how far a spot of bleached paint reaches
_FLAT = 1e-4  # metres: how far a flat side may leave its plane
_SLIVER = 1e-7  # square metres: a face as small as this has no width
_PALE = 2.0  # how light it is; at 1 it is darker than in the scan


def slab(
    name: str,
    outline: Sequence[Pair],
    face: At,
    back: float,
    holes: Sequence[Sequence[Pair]] = (),
    cell: float = 0.1,
    soft: float | Sequence[float] = 0.0,
    lines: Sequence[Sequence[Pair]] = (),
) -> Shape:
    """An upright body with an outline in x and z, whose face follows `face`.

    The face is made of squares of the size `cell`, so that its bends and the marks on it are
    smooth. Where it bends more sharply, it also gets corners along `lines`, each an outline.
    `soft` is the radius of its outer edges: one number, or one for each corner of the outline.
    """
    radii = np.broadcast_to(np.array(soft, float), len(outline))
    is_soft = bool(radii.any())
    # A flat narrow strip behind the round edge keeps the round shading from the large squares.
    rings = [inset(outline, radii * out) for out in (*(a for a, _ in _ROUND[1:]), 2.5) if is_soft]
    layers = [Layer(outline, 0.0), *(Layer(ring, 0.0) for ring in (*rings, *lines))]
    layers += [Layer(strip, 0.0) for strip in strips(outline, cell)]
    layers += [Layer(hole, None) for hole in holes]
    flat = relief(name, layers, 1.0)
    x, y, z = flat.vertices.T
    drop = np.zeros(len(x))
    if is_soft:
        away, radius = nearest(outline, x, z, radii)
        drop = radius - np.sqrt(radius**2 - np.maximum(radius - away, 0) ** 2)
    y = np.where(y < 0.5, face(x, z) + drop, back)
    return Shape(name, np.stack([x, y, z], axis=1), flat.faces)


def floor(
    name: str,
    outline: Sequence[Pair],
    top: At,
    bottom: float,
    holes: Sequence[Sequence[Pair]] = (),
    cell: float = 0.1,
    soft: float | Sequence[float] = 0.0,
    lines: Sequence[Sequence[Pair]] = (),
) -> Shape:
    """The same lying down: an outline in x and y, and how high its top is there."""
    lying = slab(name, outline, lambda x, y: -top(x, y), -bottom, holes, cell, soft, lines)
    x, down, y = lying.vertices.T
    return Shape(name, np.stack([x, y, -down], axis=1), lying.faces)


def along(name: str, places: Sequence[float], outline: Callable[[float], Sequence[Pair]]) -> Shape:
    """A body along x. `outline` says for a place what its section is there, in y and z."""
    return lofted(name, [np.insert(np.array(outline(x), float), 0, x, axis=1) for x in places])


def wander(count: int, every: int, by: float, seed: int) -> np.ndarray:
    """How far a border strays at each of so many sections: up to `by`, and always the same."""
    knots = np.random.default_rng(seed).uniform(-by, by, count // every + 2)
    return faces.curve(np.arange(count), np.arange(len(knots)) * every, knots)


def layer(name: str, rings: Sequence[np.ndarray]) -> Shape:
    """A thin body on top of another one. Its ends are in it, and have the small faces of a tint."""

    def end(ring: np.ndarray) -> list[np.ndarray]:
        middle = ring.mean(axis=0)
        return [middle + (ring - middle) * share for share in (0.05, 0.3, 0.55, 0.8)]

    return lofted(name, [*end(rings[0]), *rings, *reversed(end(rings[-1]))])


def fade(thing: Any, rings: Sequence[np.ndarray], bleached: Sequence[np.ndarray]) -> None:
    """Bleach the top of a layer, and let that end slowly.

    `bleached` says for points of each ring, from its first one on, how much: from 0 to 1.
    """
    places = np.concatenate([r[: len(b), :2] for r, b in zip(rings, bleached, strict=True)])
    shares = np.concatenate(bleached)
    spots = zip(places.tolist(), shares.tolist(), strict=True)
    tints = [
        plaster.Tint(x, y, _FADE, _FADE, light=_PALE * share, dust=share) for (x, y), share in spots
    ]
    plaster.tint([thing], Side.TOP, tints)


def worn(
    name: str, rings: Sequence[np.ndarray], bleached: Sequence[np.ndarray], seed: int
) -> Shape:
    """Dust and mortar on such a layer, where it is bleached most.

    It is uneven, so that towards its borders it breaks up into patches. The layer itself is as
    `fade` takes it.
    """
    top = np.stack([ring[: len(b)] for ring, b in zip(rings, bleached, strict=True)])
    share = np.stack(bleached)[..., None]
    length = np.linalg.norm(np.diff(top, axis=0), axis=2).max(axis=1).sum()
    # About 4 cm between two places, both ways.
    for count in (int(length / 0.04) + 2, 2 * top.shape[1]):
        at, old = np.linspace(0, len(top) - 1, count), np.arange(len(top))
        top, share = (np.swapaxes(faces.curve(at, old, field), 0, 1) for field in (top, share))
    along, across = np.gradient(top, axis=0), np.gradient(top, axis=1)
    out = np.cross(across, along)
    out *= np.sign(out[..., 2].sum()) / np.linalg.norm(out, axis=2, keepdims=True)
    rough = np.random.default_rng(seed).normal(size=(*share.shape[:2], 1))
    lift = 0.012 * share - 0.007 + 0.0025 * rough
    upper, lower = top + lift * out, top - 0.02 * out
    return layer(name, list(np.concatenate([upper, lower[:, ::-1]], axis=1)))


def stretches(there: np.ndarray) -> list[slice]:
    """Where something is there at two sections or more that follow each other."""
    ends = np.flatnonzero(np.diff(np.concatenate([[False], there, [False]]).astype(int)))
    pairs = zip(ends[::2].tolist(), ends[1::2].tolist(), strict=True)
    return [slice(start, end) for start, end in pairs if end - start > 1]


def plain(shape: Shape, material: str, hidden: Pair3 = (0, 1, 0)) -> Any:
    """An object of it. Its flat side that nobody sees, by default the back, gets few faces."""
    return with_few_faces(made(shape, material), lambda face: face.normal.dot(hidden) > 0.9999)


def with_few_faces(thing: Any, is_hidden: Callable[[Any], bool]) -> Any:
    """The same object. Where it is flat and `is_hidden` says so of a face, it gets few of them."""
    form = bmesh.new()
    form.from_mesh(thing.data)
    # Faces without a width stay: where they are, the rim would run there and back.
    hidden = [face for face in form.faces if is_hidden(face)]
    old = set(form.faces)
    for patch in _patches([face for face in hidden if face.calc_area() > _SLIVER]):
        _lay_anew(form, patch)
    flat = {face for face in hidden if face.is_valid}
    flat.update(face for face in form.faces if face not in old and is_hidden(face))
    edges = [edge for edge in form.edges if all(face in flat for face in edge.link_faces)]
    corners = [corner for corner in form.verts if any(face in flat for face in corner.link_faces)]
    bmesh.ops.dissolve_limit(form, angle_limit=radians(0.05), verts=corners, edges=edges)
    form.to_mesh(thing.data)
    form.free()
    return thing


def _patches(hidden: Sequence[Any]) -> list[list[Any]]:
    """Which of the faces hang together, edge by edge."""
    left = dict.fromkeys(hidden)
    patches = []
    while left:
        patch = [left.popitem()[0]]
        for face in patch:  # it grows while it is read
            for other in (other for edge in face.edges for other in edge.link_faces):
                if other in left:
                    del left[other]
                    patch.append(other)
        patches.append(patch)
    return patches


def _lay_anew(form: Any, patch: Sequence[Any]) -> None:
    """Triangles between the corners of its rim, in place of the faces of a flat patch.

    Without it all is right too, but slow: Blender joins faces edge by edge, and looks at all that
    are left each time. For the back of a long wall that takes 11 s. A patch that is not flat, or
    whose rim crosses itself, stays as it is.
    """
    sides = [(loop.vert, loop.link_loop_next.vert) for face in patch for loop in face.loops]
    there = set(sides)
    rim = [side for side in sides if side[::-1] not in there]
    corners = list(dict.fromkeys(corner for side in rim for corner in side))
    normal = max(patch, key=lambda face: face.calc_area()).normal.copy()
    along = normal.orthogonal().normalized()
    up = normal.cross(along)
    away = [corner.co - corners[0].co for corner, _ in sides]
    if max(abs(way.dot(normal)) for way in away) > _FLAT:
        return
    number = {corner: i for i, corner in enumerate(corners)}
    ways = [corner.co - corners[0].co for corner in corners]
    flat = [Vector((way.dot(along), way.dot(up))) for way in ways]
    pairs = [(number[p], number[q]) for p, q in rim]
    places, _, found, sources, *_ = delaunay_2d_cdt(flat, pairs, [], 0, 1e-7, True)
    # Where two parts of the rim touch, two corners share a place.
    place = {i: at for at, source in enumerate(sources) for i in source}
    borders = {(place[number[p]], place[number[q]]): p for p, q in rim}
    if len(borders) < len(rim) or not all(sources):
        return
    triangles = _within(found, borders)
    area = sum(area_tri(*(places[i] for i in triangle)) for triangle in triangles)
    if abs(area - sum(face.calc_area() for face in patch)) > _SLIVER * len(rim):
        return
    example = patch[0]
    material, smooth = example.material_index, example.smooth
    edges = dict.fromkeys(edge for face in patch for edge in face.edges)
    inner = dict.fromkeys(corner for corner, _ in sides if corner not in number)
    bmesh.ops.delete(form, geom=list(patch), context="FACES_ONLY")
    for triangle in _with_corners(triangles, borders):
        face = form.faces.new(triangle)
        face.material_index, face.smooth = material, smooth
    for edge in edges:
        if not edge.link_faces:
            form.edges.remove(edge)
    for corner in inner:
        if not corner.link_edges:
            form.verts.remove(corner)
    form.normal_update()


def _third(triangles: Sequence[Sequence[int]]) -> dict[tuple[int, int], int]:
    """For each side the third place of the triangle on its left."""
    return {(t[i], t[(i + 1) % 3]): t[(i + 2) % 3] for t in triangles for i in range(3)}


def _within(
    triangles: Sequence[Sequence[int]], borders: dict[tuple[int, int], Any]
) -> list[tuple[int, int, int]]:
    """The triangles on the left of the borders, without those in holes or around it all."""
    third = _third(triangles)
    inside = {}
    open_ = list(borders)
    for p, q in open_:  # it grows while it is read
        if (p, q) in third:
            triangle = p, q, third[p, q]
            first = triangle.index(min(triangle))
            triangle = triangle[first], triangle[first - 2], triangle[first - 1]
            if triangle not in inside:
                inside[triangle] = None
                sides = [(triangle[i - 1], triangle[i]) for i in range(3)]
                open_ += [(b, a) for a, b in sides if (a, b) not in borders]
    return list(inside)


def _with_corners(
    triangles: Sequence[tuple[int, int, int]], borders: dict[tuple[int, int], Any]
) -> list[list[Any]]:
    """Corners instead of places. A border knows the corner where it begins."""
    third = _third(triangles)

    def corner(p: int, q: int) -> Any:
        """The corner at p for the triangle on the left of p to q: that of the next border."""
        while (p, q) not in borders:
            q = third[q, p]
        return borders[p, q]

    return [[corner(t[i], t[(i + 1) % 3]) for i in range(3)] for t in triangles]


def strips(outline: Sequence[Pair], cell: float) -> list[list[Pair]]:
    """Every other row and column of squares. Their borders are the lines of all."""
    (x0, z0), (x1, z1) = np.min(outline, axis=0), np.max(outline, axis=0)
    columns = np.linspace(x0, x1, 2 * max(1, round((x1 - x0) / cell / 2)) + 1)
    rows = np.linspace(z0, z1, 2 * max(1, round((z1 - z0) / cell / 2)) + 1)
    return [
        *(rectangle(a, z0, b, z1) for a, b in zip(columns[::2], columns[1::2], strict=False)),
        *(rectangle(x0, a, x1, b) for a, b in zip(rows[::2], rows[1::2], strict=False)),
    ]


def inset(outline: Sequence[Pair], by: float | np.ndarray) -> list[Pair]:
    """The same outline, given against the clock, moved inwards: by one number, or one for each
    corner. Less than zero is outwards."""
    corners = np.array(outline, float)
    runs = np.roll(corners, -1, axis=0) - corners
    runs /= np.linalg.norm(runs, axis=1)[:, None]
    inwards = np.stack([-runs[:, 1], runs[:, 0]], axis=1)
    before = np.roll(inwards, 1, axis=0)
    middle = before + inwards
    middle /= (middle * inwards).sum(axis=1)[:, None]
    moved = corners + np.broadcast_to(by, len(corners))[:, None] * middle
    return [(float(x), float(z)) for x, z in moved]


def nearest(
    outline: Sequence[Pair], x: np.ndarray, z: np.ndarray, values: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """How far each place is from the line, and the value of the line there.

    `values` has a number for each corner of the outline.
    """
    places = np.stack([x, z], axis=1)
    away, value = np.full(len(x), np.inf), np.zeros(len(x))
    corners = np.array(outline, float)
    ends = np.roll(corners, -1, axis=0), np.roll(values, -1)
    for a, b, first, last in zip(corners, ends[0], values, ends[1], strict=True):
        way = b - a
        share = np.clip((places - a) @ way / (way @ way), 0, 1)
        here = np.linalg.norm(places - a - share[:, None] * way, axis=1)
        value = np.where(here < away, first + share * (last - first), value)
        away = np.minimum(away, here)
    return away, value
