"""Tiled roofs. Runs in Blender only.

From the scan: the columns run straight down the slope, 20 cm apart. The ends of the tiles lie in
straight lines, 37 cm apart. A tile has a light band and a darker one beside it. The ridge is 24 cm
wide, its tiles are 36.5 cm long, and light mortar lies between them.

Invented: the wave of a tile. The points on the roof are 2 to 4 cm apart and show no wave at all, so
only its colours tell of one. It is the usual clay tile with a roll beside a hollow.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit.objects import finish, joined
from rebuild.for_blender import attributes
from rebuild.for_blender.site import RefusedError, mesh_object
from rebuild.shapes import swept
from rebuild.volumes import Shape

type Place = tuple[float, float, float]

WIDE, LONG = 0.20, 0.37  # what is seen of one tile
_STEP = 0.016  # from one course up to the next
_ROLL = 0.040
_THICK = 0.05  # of everything below the tiles
_BACK = 0.008  # the first course steps back, because its end leans out over the eaves
# Across one tile, from 0 to 1, and how high it is there: first the roll, then the hollow.
_ACROSS = np.array([0, 0.03, 0.08, 0.16, 0.25, 0.34, 0.43, 0.52, 0.6, 0.65, 0.68, 0.76, 0.86, 0.95])
_WAVE = np.where(
    _ACROSS < 0.68,
    _ROLL * np.sin(np.pi * np.clip(_ACROSS / 0.68, 0, 1)) ** 0.75,
    -0.007 * np.sin(np.pi * np.clip((_ACROSS - 0.68) / 0.32, 0, 1)),
)
_MIDDLE = np.interp(np.arange(400) / 400, [*_ACROSS, 1], [*_WAVE, _WAVE[0]]).mean()
# Up one tile, from 0 to 1, and how much more dirt lies there: most below the end of the next one.
_ALONG = np.array([0, 0.86, 1])
_SHADE = np.array([0.1, 0, 0.5])

_RIDGE = 0.24, 0.074, 0.365  # width, height and what is seen of the length of a tile
_JOINT = 0.04
_OVER = 0.006


@dataclass(frozen=True)
class Roof:
    """Its slopes in the order they were asked for. Ridge and mortar hang below the first."""

    slopes: tuple[Any, ...]
    ridge: Any | None
    mortar: Any | None


def tiled_roof(
    slopes: Sequence[Sequence[Place]], ridge: tuple[Place, Place] | None = None, seed: int = 0
) -> Roof:
    """Slopes of tiles, and a ridge along a line.

    Each slope is a flat outline with its corners in turn: first the left and the right end of the
    eaves, as seen from outside. The tiles go up and down around it. The ridge's line is where the
    slopes meet.
    """
    shapes = [_slope(corners, seed + i) for i, corners in enumerate(slopes)]
    things = []
    for shape, low, tone, cuts in shapes:
        thing = mesh_object(shape)
        attributes.write(thing.data, stone.LOW, "FLOAT", "POINT", low)
        attributes.write(thing.data, stone.TONE, "FLOAT", "FACE", tone)
        _cut(thing.data, cuts)
        finish(thing, Material.ROOF_TILE)
        things.append(thing)
    if ridge is None:
        return Roof(tuple(things), None, None)
    tiles, low, tone, mortar = _ridge(*ridge, seed)
    top = mesh_object(tiles)
    attributes.write(top.data, stone.LOW, "FLOAT", "POINT", low)
    attributes.write(top.data, stone.TONE, "FLOAT", "FACE", tone)
    finish(top, Material.ROOF_TILE)
    bed = mesh_object(mortar)
    attributes.write(bed.data, stone.DUST, "FLOAT", "POINT", np.ones(len(mortar.vertices)))
    finish(bed, Material.CEMENT)
    top.parent = bed.parent = things[0]
    return Roof(tuple(things), top, bed)


def _slope(
    corners: Sequence[Place], seed: int
) -> tuple[Shape, np.ndarray, np.ndarray, list[tuple[np.ndarray, np.ndarray]]]:
    """Tiles over the whole width and height of the outline, their values, and what to cut."""
    outline = np.array(corners, float)
    along = outline[1] - outline[0]
    along /= np.linalg.norm(along)
    out = sum(np.cross(a - outline[0], b - outline[0]) for a, b in pairwise(outline[1:]))
    out /= np.linalg.norm(out)
    if out[2] <= 0:
        raise RefusedError(
            "a slope of a tiled roof looks down. First comes the left end of its eaves"
        )
    axes = np.stack([along, np.cross(out, along), out])
    flat = (outline - outline[0]) @ axes.T
    if np.ptp(flat[:, 2]) > 0.02:
        raise RefusedError("the corners of a slope of a tiled roof do not lie in a plane")
    (left, foot), (right, top) = flat[:, :2].min(axis=0), flat[:, :2].max(axis=0)
    width, height = right - left, top - foot
    if width < WIDE:
        raise RefusedError(f"a tiled roof {width:g} m wide is narrower than a tile, {WIDE:g} m")
    if height < LONG:
        raise RefusedError(f"a tiled roof {height:g} m long is shorter than a tile, {LONG:g} m")
    shape, low, tone = _tiles(width, height, seed)
    places = (shape.vertices + np.array([left, foot, 0])) @ axes + outline[0]
    cuts = _cuts(flat, (left, foot, right, top), axes, outline[0])
    return Shape("Tiles", places, shape.faces), low, tone, cuts


def _tiles(width: float, height: float, seed: int) -> tuple[Shape, np.ndarray, np.ndarray]:
    """Lying flat, with `low` for each corner and `tone` for each face.

    It is one closed body: the tiles above, a flat side below.
    """
    columns, courses = round(width / WIDE), round(height / LONG)
    chance = np.random.default_rng(seed)
    x = np.append((np.arange(columns)[:, None] + _ACROSS).ravel(), columns)
    wave = np.append(np.tile(_WAVE, columns), _WAVE[0])
    column = np.minimum(np.arange(len(x)) // len(_ACROSS), columns - 1)
    # Where two tiles touch, neither lifts nor slips, so that no gap opens.
    held = np.append(np.tile(np.sin(np.pi * _ACROSS), columns), 0)
    slip = 0.004 * chance.uniform(-1, 1, (courses + 1, columns))[:, column] * held
    slip[[0, -1]] = 0
    lift = 0.0025 * chance.uniform(-1, 1, (courses, 2, columns))[:, :, column] * held
    t = _ALONG[None, :, None]
    course = np.arange(courses)[:, None, None]
    y = (course + t) * height / courses + slip[:-1, None] * (1 - t) + slip[1:, None] * t
    z = wave + lift[:, :1] * (1 - t) + lift[:, 1:] * t + _STEP * (0.5 - t) - _MIDDLE
    rows = np.stack([np.broadcast_to(x * width / columns, y.shape), y, z], axis=-1)
    rows = rows.reshape(-1, len(x), 3)
    rows[0, :, 1] += _BACK
    floor = rows[[-1, 0]].copy()
    floor[:, :, 2] = -_THICK
    # Around the body: up over the tiles, and back below them.
    rings = np.concatenate([rows, floor])
    count, n = len(rings), len(x)
    a = np.arange(count)[:, None] * n + np.arange(n - 1)
    b = np.roll(a, -1, axis=0)
    quads = np.stack([a, a + 1, b + 1, b], axis=-1).reshape(-1, 4)
    ends = np.arange(count) * n
    faces = [tuple(face) for face in quads.tolist()]
    faces += [tuple(ends.tolist()), tuple((ends[::-1] + n - 1).tolist())]
    baked = np.clip(chance.normal(0, 0.55, (courses, columns)), -1, 1)
    tone = np.zeros((count, n - 1))
    # The end of a tile that lies on the course below belongs to the tile above.
    owner = np.minimum((np.arange(count - 2) + 1) // len(_ALONG), courses - 1)
    tone[:-2] = baked[owner][:, column[:-1]]
    # Dirt gathers in the hollow and thins out up the roll, whose top is at 0.34.
    hollow = 0.5 - 0.5 * np.cos(2 * np.pi * (x - 0.34))
    low = hollow + np.tile(_SHADE, courses)[:, None]
    low = np.concatenate([low, np.ones((2, n))])
    return Shape("Tiles", rings.reshape(-1, 3), faces), low.ravel(), np.append(tone, [0, 0])


def _cuts(
    flat: np.ndarray, box: tuple[float, float, float, float], axes: np.ndarray, start: np.ndarray
) -> list[tuple[np.ndarray, np.ndarray]]:
    """A place on each side of the outline that is no side of the box, and its way out.

    The top is cut upright, so that it meets the other slope, or a wall, and does not run into it.
    """
    left, foot, right, top = box
    uphill = np.array([*axes[1, :2], 0.0])
    result = [(np.array([left, top, 0]) @ axes + start, uphill / np.linalg.norm(uphill))]
    for a, b in zip(flat, np.roll(flat, -1, axis=0), strict=True):
        way = b[:2] - a[:2]
        level = abs(way[1]) < 1e-6 and (abs(a[1] - foot) < 1e-6 or abs(a[1] - top) < 1e-6)
        upright = abs(way[0]) < 1e-6 and (abs(a[0] - left) < 1e-6 or abs(a[0] - right) < 1e-6)
        if not level and not upright and np.linalg.norm(way) > 1e-6:
            out = np.array([way[1], -way[0], 0]) / np.linalg.norm(way)
            result.append((a @ axes + start, out @ axes))
    return result


def _cut(mesh: Any, cuts: Sequence[tuple[np.ndarray, np.ndarray]]) -> None:
    if not cuts:
        return
    form = bmesh.new()
    form.from_mesh(mesh)
    for place, out in cuts:
        everything = [*form.verts, *form.edges, *form.faces]
        bmesh.ops.bisect_plane(
            form, geom=everything, plane_co=place, plane_no=out, dist=1e-6, clear_outer=True
        )
        open_edges = [edge for edge in form.edges if edge.is_boundary]
        bmesh.ops.contextual_create(form, geom=open_edges)
    form.to_mesh(mesh)
    form.free()


def _ridge(start: Place, end: Place, seed: int) -> tuple[Shape, np.ndarray, np.ndarray, Shape]:
    """Half-round tiles one after the other with `low` for each corner and `tone` for each face,
    and the mortar between and below them."""
    first, last = np.array(start, float), np.array(end, float)
    length = float(np.linalg.norm(last - first))
    width, height, seen = _RIDGE
    if length < seen:
        raise RefusedError(
            f"a ridge {length:g} m long is shorter than one of its tiles, {seen:g} m"
        )
    way = (last - first) / length
    count = round(length / seen)
    chance = np.random.default_rng([seed, 1])
    half = width / 2
    radius = (half**2 + height**2) / (2 * height)
    reach = np.arcsin(half / radius)
    angle = np.linspace(-reach, reach, 13)
    drop = height - 0.03  # its edges lie that far below the line where the slopes meet

    def arch(grown: float, lifted: float = 0.0) -> list[tuple[float, float]]:
        over = [
            (float((radius + grown) * np.sin(a)), float((radius + grown) * np.cos(a)) - radius)
            for a in angle
        ]
        return [(x, y + height - drop + lifted) for x, y in over]

    lifted = chance.uniform(-0.002, 0.002, count)
    tiles, mortar = [], []
    for i in range(count):
        a, b = (first + way * length * j / count for j in (i, i + 1))
        # The outermost ones stand out a little over the ends of the slopes.
        starts_at = a + (_JOINT / 2 if i else -_OVER) * way
        ends_at = b + (_OVER if i == count - 1 else 0) * way
        tiles.append(
            swept("Ridge", arch(0, float(lifted[i])), [_place(starts_at), _place(ends_at)])
        )
        if i:
            over = arch(0.003, float(lifted[i - 1 : i + 1].max()))
            collar = [_place(a - _JOINT / 2 * way), _place(a + (_JOINT / 2 + 0.01) * way)]
            band = swept("Mortar", over, collar)
            # Smeared on by hand, so its edges are no straight lines.
            around = np.linspace(0, 5, len(band.vertices) // 2)
            ends = [np.interp(around, range(6), chance.uniform(-1, 1, 6)) for _ in range(2)]
            places = band.vertices + 0.009 * np.concatenate(ends)[:, None] * way
            mortar.append(Shape("Mortar", places, band.faces))
    # The bed lies behind the edges of the tiles, and is seen in the hollows below them.
    bed = [(-half + 0.02, -drop - 0.05), (half - 0.02, -drop - 0.05)]
    bed += [(half - 0.022, -drop + 0.012), (0, 0), (-half + 0.022, -drop + 0.012)]
    inside = [_place(first + 0.004 * way), _place(last - 0.004 * way)]
    mortar.append(swept("Mortar", bed, inside))
    baked = np.clip(chance.normal(0.3, 0.55, count), -1, 1)
    tone = np.repeat(baked, [len(tile.faces) for tile in tiles])
    ridge = joined("Ridge", tiles)
    # Dirt gathers along the edges, where the tiles below begin.
    aside = (ridge.vertices - first) @ np.cross(way, [0, 0, 1])
    low = 0.3 + 1.1 * np.abs(aside / half) ** 3
    return ridge, low, tone, joined("Mortar", mortar)


def _place(point: np.ndarray) -> Place:
    x, y, z = point.tolist()
    return x, y, z
