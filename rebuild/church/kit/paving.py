"""A paving of small set stones, laid as a sheet over the ground. Runs in Blender only.

    laid = paving.lay("Forecourt", outline, height, [paving.Inlay(petal, tone=0.7)])
    paving.tint([laid.ground, *laid.inlays], [paving.Tint(3, 1, 0.8, 0.5, joint=-0.6)])

The stones of the plain come from the material, those of the inlays and around them are cut out of
the sheet one by one. laying.py and borders.py say where each lies. All have the material `paving`
of the kit.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils import Vector  # pyright: ignore[reportMissingImports]
from mathutils.geometry import delaunay_2d_cdt  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import Material, borders, laying
from rebuild.church.kit.borders import Inlay, Net
from rebuild.church.kit.laying import Course, Pair
from rebuild.church.kit.objects import finish
from rebuild.for_blender import attributes
from rebuild.for_blender.site import RefusedError
from rebuild.outlines import Outline

__all__ = ["Course", "Inlay", "Paving", "Tint", "inlay", "lay", "tint"]

_STRAIGHT = Course()
_CLEAR = 0.45  # of a step: no corner of the even squares is nearer to a line than that


@dataclass(frozen=True)
class Paving:
    """What `lay` made: open sheets that share their borders, so that no gap is seen."""

    ground: Any  # the plain, with the grey stones around the inlays
    inlays: list[Any]  # the light stones of each inlay


def lay(
    name: str,
    outline: Sequence[Pair],
    height: Callable[[np.ndarray], np.ndarray],
    inlays: Sequence[Inlay] = (),
    holes: Sequence[Sequence[Pair]] = (),
    course: Course = _STRAIGHT,
    stone: float = laying.USUAL,
    step: float = 0.25,
    seed: int = 0,
) -> Paving:
    """Lay stones inside an outline, seen from above.

    `height` says how high the ground is at many places, n x 2. The sheet has even squares of
    `step` metres and smaller faces where stones are laid one by one. An inlay may reach the
    outline. Then its stones look a little over it, for the wall that stands there.
    """
    random = np.random.default_rng(seed)
    nets = borders.nets(inlays, course, stone, seed, [outline, *holes])
    sheet = _sheet(outline, holes, nets, step)
    faces = [sheet.triangles]
    places, inset = [sheet.places], [np.zeros(len(sheet.places))]
    laid, light, tone = ([np.zeros(len(sheet.triangles))] for _ in range(3))
    owner = [np.full(len(sheet.triangles), -1)]
    count = len(sheet.places)
    # The last one stands for the grey stones, which have the number -1.
    worn = np.array([*(inlay.worn for inlay in inlays), 1.0])
    tones = np.array([*(inlay.tone for inlay in inlays), 0.0])
    for net, own in zip(nets, sheet.corners, strict=True):
        stones = _Stones(net)
        number = stones.inlay
        is_light = random.random(len(number)) >= worn[number]
        places.append(stones.middle)
        inset.append(stones.reach)
        side, end, stone_of = stones.sides()
        faces.append(np.stack([own[side], own[end], count + stone_of], axis=1))
        count += len(number)
        for values, value in (
            (laid, random.uniform(0.001, 1, len(number))),
            (light, is_light.astype(float)),
            (tone, tones[number]),
            (owner, number),
        ):
            values.append(value[stone_of])
    flat = np.concatenate(places)
    share = stone / laying.USUAL
    corners = np.column_stack([flat, height(flat)])
    at = {
        laying.COURSE: np.column_stack([course.at(flat) / share, np.full(len(flat), share)]),
        laying.INSET: np.concatenate(inset),
    }
    of = {laying.LAID: laid, laying.LIGHT: light, laying.TONE: tone}
    of = {key: np.concatenate(values) for key, values in of.items()}
    triangles, belongs = _upwards(flat, np.concatenate(faces)), np.concatenate(owner)

    def part(title: str, number: int) -> Any:
        rows = belongs == number
        return _thing(title, corners, triangles[rows], at, {k: v[rows] for k, v in of.items()})

    return Paving(part(name, -1), [part(f"{name}, inlay {i + 1}", i) for i in range(len(inlays))])


def inlay(outline: Outline) -> Inlay:
    """What was traced from the scan. Its `edge` says how many of the stones are worn."""
    return Inlay(outline.points, outline.tone, outline.edge)


@dataclass(frozen=True)
class Tint:
    """A spot of the paving that looks different, seen from above. It fades out around its middle.

    0 is the paving as it usually is.
    """

    x: float  # its middle
    y: float
    wide: float  # metres along x from the middle to where it is half gone, or nearly
    deep: float  # the same along y
    light: float = 0.0  # -1 dark, 1 light
    joint: float = 0.0  # -1 washed out and dark, 0 earth, 1 pale mortar up to the top
    earth: float = 0.0  # 0 none, 1 it hides the stones
    missing: float = 0.0  # how many stones are gone, 0 to 1


_USUAL = 0.06  # how strongly the usual paving holds out against the spots
_KEYS = tuple(field.name for field in fields(Tint))[4:]


def tint(things: Sequence[Any], spots: Sequence[Tint]) -> None:
    """Lay the spots over the sheets of a paving. Before `marks.put`, which passes them on."""
    bpy.context.view_layer.update()
    given = np.array([[getattr(spot, key) for key in _KEYS] for spot in spots])
    middle = np.array([(spot.x, spot.y) for spot in spots])
    reach = np.array([(spot.wide, spot.deep) for spot in spots])
    for thing in things:
        mesh = thing.data
        if laying.COURSE not in mesh.attributes:
            raise RefusedError(f"'{thing.name}' is no paving, so it cannot be tinted")
        own = np.empty(3 * len(mesh.vertices), np.float32)
        mesh.vertices.foreach_get("co", own)
        matrix = np.array(thing.matrix_world)
        places = (own.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])[:, :2]
        away = (places[:, None] - middle) / reach
        weight = np.exp(-(away**2).sum(axis=2))
        found = weight @ given / (weight.sum(axis=1, keepdims=True) + _USUAL)
        for i, key in enumerate(_KEYS):
            attributes.write(mesh, f"tint_{key}", "FLOAT", "POINT", found[:, i])


# --- the sheet


@dataclass(frozen=True)
class _Sheet:
    places: np.ndarray  # n x 2: its corners, and those of the stones of all nets
    triangles: np.ndarray  # of the plain alone
    corners: list[np.ndarray]  # for each net, where its corners are among the places


def _sheet(
    outline: Sequence[Pair], holes: Sequence[Sequence[Pair]], nets: Sequence[Net], step: float
) -> _Sheet:
    """The plain between the outline, the holes and the stones that are laid one by one."""
    lines = [_cut(loop, step) for loop in (outline, *holes)]
    points = [place for line in lines for place in line]
    edges = []
    first = 0
    for line in lines:
        edges += [(first + i, first + (i + 1) % len(line)) for i in range(len(line))]
        first += len(line)
    rims = []
    for net in nets:
        own = np.unique(np.array(net.rim, int).ravel())
        rims.append(own)
        number = {int(corner): first + i for i, corner in enumerate(own)}
        points += net.places[own].tolist()
        edges += [(number[a], number[b]) for a, b in net.rim]
        first += len(own)
    given = np.array(points, float)
    even = _even(given, np.array(edges, int), step)
    corners, _, faces, first_of, *_ = delaunay_2d_cdt(
        [Vector(place) for place in (*points, *even.tolist())], edges, [], 0, 1e-6, True
    )
    places = np.array([corner[:] for corner in corners], float)
    where = np.empty(len(points) + len(even), int)
    for i, origins in enumerate(first_of):
        where[origins] = i
    # As exact as they were given, because Blender's vectors are not.
    places[where[: len(points)]] = given
    triangles = np.array(faces, int)
    middles = places[triangles].mean(axis=1)
    starts, ends = given[np.array(edges, int)].swapaxes(0, 1)
    count = sum(map(len, lines))
    is_plain = borders.is_within(starts[:count], ends[:count], middles)
    if nets:
        is_plain &= ~borders.is_within(starts[count:], ends[count:], middles)
    triangles = triangles[is_plain]
    result, count, begin = [], len(places), sum(map(len, lines))
    added = [places]
    for net, own in zip(nets, rims, strict=True):
        number = np.full(len(net.places), -1)
        number[own] = where[begin : begin + len(own)]
        begin += len(own)
        rest = np.flatnonzero(number < 0)
        number[rest] = count + np.arange(len(rest))
        count += len(rest)
        added.append(net.places[rest])
        result.append(number)
    return _Sheet(np.concatenate(added), triangles, result)


def _upwards(places: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    a, b, c = np.moveaxis(places[triangles], 1, 0)
    is_down = (b - a)[:, 0] * (c - a)[:, 1] < (b - a)[:, 1] * (c - a)[:, 0]
    return np.where(is_down[:, None], triangles[:, ::-1], triangles)


def _cut(loop: Sequence[Pair], step: float) -> list[Pair]:
    """The line with corners at least every step, the same from both of its sides."""
    result = []
    for a, b in zip(loop, [*loop[1:], loop[0]], strict=True):
        low, high = np.array(min(a, b), float), np.array(max(a, b), float)
        count = max(1, int(np.ceil(np.hypot(*(high - low)) / step - 1e-9)))
        between = [low + (high - low) * i / count for i in range(1, count)]
        if tuple(a) != tuple(low):
            between.reverse()
        result += [(float(x), float(y)) for x, y in (a, *between)]
    return result


def _even(points: np.ndarray, edges: np.ndarray, step: float) -> np.ndarray:
    """The corners of even squares inside the box, without those that lie close to a line."""
    low, high = np.floor(points.min(axis=0) / step), np.ceil(points.max(axis=0) / step)
    columns, rows = (np.arange(a, b + 1) for a, b in zip(low, high, strict=True))
    x, y = np.meshgrid(columns, rows)
    is_free = np.ones(x.shape, bool)
    a, b = points[edges[:, 0]], points[edges[:, 1]]
    # Places on the lines, close enough to each other that none of the squares is missed.
    count = max(1, int(np.ceil(np.hypot(*(b - a).T).max() / (_CLEAR * step / 2))))
    on_lines = np.concatenate([a + (b - a) * i / count for i in range(count)])
    on_lines = np.unique(np.round(on_lines / (step / 10)), axis=0) / 10 - low
    for beside in ((0, 0), (0, 1), (1, 0), (1, 1)):
        corner = np.floor(on_lines) + np.array(beside)
        near = np.hypot(*(on_lines - corner).T) < _CLEAR
        column, row = corner[near].astype(int).T
        some = (row >= 0) & (row < x.shape[0]) & (column >= 0) & (column < x.shape[1])
        is_free[row[some], column[some]] = False
    return np.stack([x[is_free], y[is_free]], axis=1) * step


class _Stones:
    """The stones of a net, each with a place from which all of its sides are seen."""

    def __init__(self, net: Net) -> None:
        middle, nearest, reach = _seen(net.places, net.stones)
        is_good = nearest > 0
        self._corners = [net.stones[i] for i in np.flatnonzero(is_good)]
        inlay = np.array(net.inlay)
        pieces, belongs = [], []
        for i in np.flatnonzero(~is_good):
            some = _simple(net.places, net.stones[i])
            pieces += some
            belongs += [net.inlay[i]] * len(some)
        self.middle, self.reach, self.inlay = middle[is_good], reach[is_good], inlay[is_good]
        if pieces:
            middle, _, reach = _seen(net.places, pieces)
            self._corners += pieces
            self.middle = np.concatenate([self.middle, middle])
            self.reach = np.concatenate([self.reach, reach])
            self.inlay = np.concatenate([self.inlay, belongs])

    def sides(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Of all stones, one after the other: where each side starts and ends, and its stone."""
        starts = np.concatenate(self._corners)
        ends = np.concatenate([[*corners[1:], corners[0]] for corners in self._corners])
        return starts, ends, np.repeat(np.arange(len(self._corners)), list(map(len, self._corners)))


def _simple(places: np.ndarray, corners: list[int]) -> list[list[int]]:
    """A stone in two or more pieces, each with a place from which all of its sides are seen."""
    count = len(corners)
    if count < 4 or _seen(places, [corners])[1][0] > 0:
        return [corners]
    halves = [
        half
        for i in range(count)
        for j in range(i + 2, count - (i == 0))
        for half in (corners[i : j + 1], corners[j:] + corners[: i + 1])
    ]
    worst = _seen(places, halves)[1].reshape(-1, 2).min(axis=1)
    best = int(worst.argmax())
    if worst[best] <= 0 and count < 6:
        return [corners]
    return [piece for half in halves[2 * best : 2 * best + 2] for piece in _simple(places, half)]


def _seen(
    places: np.ndarray, stones: Sequence[list[int]]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each stone a place inside of it, how far away the nearest side is there, and how far
    inside that is counted for the material. Below 0 a side is not seen from there."""
    count = np.array(list(map(len, stones)))
    most = int(count.max())
    corners = places[np.array([[*stone, *stone[:1] * (most + 1 - len(stone))] for stone in stones])]
    start, end = corners[:, :-1], corners[:, 1:]
    side = end - start
    length = np.hypot(side[..., 0], side[..., 1])
    inwards = np.stack([-side[..., 1], side[..., 0]], axis=-1)
    inwards /= np.maximum(length, 1e-12)[..., None]
    cross = start[..., 0] * end[..., 1] - end[..., 0] * start[..., 1]
    area = cross.sum(axis=1) / 2
    is_flat = area < 1e-8
    middle = ((start + end) * cross[..., None]).sum(axis=1)
    middle /= np.where(is_flat, 1, 6 * area)[:, None]
    middle[is_flat] = start[is_flat, 0]
    is_side = np.arange(most) < count[:, None]

    def nearest() -> tuple[np.ndarray, np.ndarray]:
        away = (inwards * (middle[:, None] - start)).sum(axis=2)
        away = np.where(is_side, away, np.inf)
        which = away.argmin(axis=1)
        return which, away[np.arange(len(away)), which]

    # Out of a notch, away from the side that is not seen.
    enough = 0.15 * np.sqrt(np.maximum(area, 0))
    for _ in range(30):
        which, away = nearest()
        far = np.flatnonzero(~is_flat & (away < enough))
        if not len(far):
            break
        middle[far] += inwards[far, which[far]] * (1.1 * enough - away)[far][:, None]
    _, away = nearest()
    away[is_flat] = -np.inf
    return middle, away, np.where(away > 0, 2 * area / length.sum(axis=1), 0)


def _thing(
    name: str,
    places: np.ndarray,
    triangles: np.ndarray,
    at: dict[str, np.ndarray],
    of: dict[str, np.ndarray],
) -> Any:
    used, corners = np.unique(triangles, return_inverse=True)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(used))
    mesh.vertices.foreach_set("co", places[used].astype(np.float32).ravel())
    mesh.loops.add(corners.size)
    mesh.loops.foreach_set("vertex_index", corners.astype(np.int32).ravel())
    mesh.polygons.add(len(triangles))
    mesh.polygons.foreach_set("loop_start", np.arange(0, corners.size, 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    for key, values in at.items():
        kind = "FLOAT" if values.ndim == 1 else "FLOAT_VECTOR"
        attributes.write(mesh, key, kind, "POINT", values[used])
    for key, values in of.items():
        attributes.write(mesh, key, "FLOAT", "FACE", values)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    finish(thing, Material.PAVING)
    return thing
