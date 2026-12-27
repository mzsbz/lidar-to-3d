"""Tiled roofs. Runs in Blender only.

From the scan: the columns run straight down the slope, 20 cm apart. The ends of the tiles lie in
straight lines, 37 cm apart. A tile has a light band and a darker one beside it. The ridge is 24 cm
wide, its tiles are 36.5 cm long, and light mortar lies between them.

Invented: the wave of a tile. The points on the roof are 2 to 4 cm apart and show no wave at all, so
only its colours tell of one. It is the usual clay tile with a roll beside a hollow. So a slope
states the surface around which its tiles go up and down, and the checks measure that.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import radians
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import finish, joined
from rebuild.for_blender import attributes, mean
from rebuild.for_blender.site import RefusedError, mesh_object
from rebuild.shapes import lofted, swept
from rebuild.volumes import Shape

type Place = tuple[float, float, float]
type Cut = tuple[np.ndarray, np.ndarray]  # a place on a plane, and the way out

WIDE, LONG = 0.20, 0.37  # what is seen of one tile
_STEP = 0.016  # from one course up to the next
_ROLL = 0.040
_THICK = 0.05  # of everything below the tiles
_BACK = 0.008  # the first course steps back, because its end leans out over the eaves
# Across one tile, from 0 to 1, and how high it is there: first the roll, then the hollow.
_ACROSS = np.array([0, 0.05, 0.16, 0.34, 0.52, 0.63, 0.68, 0.84])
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

_FLOOR = 2  # courses from one place to the next below the tiles
_GRID = 0.25  # metres from one place to the next of its mean surface
_CORNER = radians(36)  # what is sharper is an edge. The crest of a roll has 32 degrees
_LIGHTEST = 2.0  # the tone of a single tile. The others are between -1 and 1
_CLEANEST = 0.2  # how much less dirt lies on it, all over the tile


@dataclass(frozen=True)
class Roof:
    """Its slopes in the order they were asked for. Ridge and mortar hang below the first."""

    slopes: tuple[Any, ...]
    ridge: Any | None
    mortar: Any | None


@dataclass(frozen=True)
class Single:
    """A tile that differs from the others: the one at this place, seen from above."""

    x: float
    y: float
    light: float  # from -1, much darker than the others, to 1, much lighter


def tiled_roof(
    slopes: Sequence[Sequence[Place]],
    ridge: Sequence[Place] | None = None,
    seed: int = 0,
    heights: Sequence[Face | None] | None = None,
    singles: Sequence[Single] = (),
) -> Roof:
    """Slopes of tiles, and a ridge along a line.

    Each slope is a flat outline with its corners in turn: first the left and the right end of the
    eaves, as seen from outside. The tiles go up and down around it. The ridge's line is where the
    slopes meet, with as many points as it has bends.

    `heights` are for slopes that sag, one for each slope or None. It is a `Face` that lies down: at
    places of x and y it says how high the tiles are, its rows from the highest y to the lowest. The
    tiles move straight up or down to there, so their columns and courses stay straight from above.
    """
    uneven = [None] * len(slopes) if heights is None else heights
    laid = [
        _slope(corners, seed + i, face)
        for i, (corners, face) in enumerate(zip(slopes, uneven, strict=True))
    ]
    for single in singles:
        if not any([slope.has(single) for slope in laid]):
            raise RefusedError(
                f"the single tile at {single.x:g}, {single.y:g} lies on no slope of its roof"
            )
    line = None if ridge is None else _ridge(ridge, seed)
    things = []
    for slope in laid:
        thing = mesh_object(slope.tiles)
        attributes.write(thing.data, stone.LOW, "FLOAT", "POINT", slope.low)
        attributes.write(thing.data, stone.TONE, "FLOAT", "FACE", slope.tone)
        _cut(thing.data, slope.cuts)
        slope.settle(thing.data)
        finish(thing, Material.ROOF_TILE)
        thing.data.set_sharp_from_angle(angle=_CORNER)
        mean.state(thing, slope.mean())
        things.append(thing)
    if line is None:
        return Roof(tuple(things), None, None)
    tiles, low, tone, mortar = line
    top = mesh_object(tiles)
    attributes.write(top.data, stone.LOW, "FLOAT", "POINT", low)
    attributes.write(top.data, stone.TONE, "FLOAT", "FACE", tone)
    finish(top, Material.ROOF_TILE)
    bed = mesh_object(mortar)
    attributes.write(bed.data, stone.DUST, "FLOAT", "POINT", np.ones(len(mortar.vertices)))
    finish(bed, Material.CEMENT)
    top.parent = bed.parent = things[0]
    return Roof(tuple(things), top, bed)


@dataclass(frozen=True)
class _Slope:
    """Tiles over the whole width and height of an outline, still flat, and how to finish them."""

    tiles: Shape
    low: np.ndarray  # for each corner
    tone: np.ndarray  # for each face
    owner: np.ndarray  # the course and the column of the tile of each face, or -1
    cuts: list[Cut]
    outline: np.ndarray  # its corners, first the left end of the eaves
    axes: np.ndarray  # along the eaves, up the slope and out of it
    start: np.ndarray  # the lower left corner of all tiles
    size: np.ndarray  # along the eaves and up the slope
    count: np.ndarray  # columns and courses
    face: Face | None

    def has(self, single: Single) -> bool:
        """Give the tile at a place its own tone, if the place is on this slope."""
        # In turn around a slope that faces up, the inside is on the left as seen from above.
        ways = np.roll(self.outline, -1, axis=0) - self.outline
        x, y = single.x - self.outline[:, 0], single.y - self.outline[:, 1]
        if (ways[:, 0] * y - ways[:, 1] * x).min() < 0:
            return False
        place = np.array([single.x, single.y, 0.0])
        place[2] = self.plane(place[None])[0]
        column, course = np.minimum(
            (self.axes[:2] @ (place - self.start) / self.size * self.count).astype(int),
            self.count - 1,
        )
        self.tone[(self.owner == (course, column)).all(axis=1)] = _LIGHTEST * single.light
        # Its bloom and its dirt too, only at places where no other tile begins.
        around, across = self.count[0] * len(_ACROSS) + 1, len(_ACROSS)
        first = course * len(_ALONG) * around + column * across
        inside = np.arange(1, across)
        for row in range(len(_ALONG) - 1):
            self.low[first + row * around + inside] -= _CLEANEST * single.light
        return True

    def plane(self, places: np.ndarray) -> np.ndarray:
        """How high the flat slope is at places seen from above."""
        out = self.axes[2]
        return self.start[2] - (places[:, :2] - self.start[:2]) @ out[:2] / out[2]

    def settle(self, mesh: Any) -> None:
        """Move everything straight up or down to where the heights are."""
        if self.face is None:
            return
        places = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", places)
        mesh.vertices.foreach_set("co", self.settled(places.reshape(-1, 3)).ravel())
        mesh.update()

    def settled(self, places: np.ndarray) -> np.ndarray:
        if self.face is None:
            return places
        result = places.copy()
        result[:, 2] += self.face.at(places[:, 0], places[:, 1]) - self.plane(places)
        return result

    def mean(self) -> Shape:
        """The surface around which the tiles go up and down, as large as the outline."""
        if self.face is None:
            corners = range(1, len(self.outline) - 1)
            return Shape("Mean", self.outline, [(0, i, i + 1) for i in corners])
        wide, high = np.ceil(self.size / _GRID).astype(int)
        along, up = np.meshgrid(np.linspace(0, 1, wide + 1), np.linspace(0, 1, high + 1))
        flat = np.stack([along * self.size[0], up * self.size[1]], axis=-1).reshape(-1, 2)
        a = (np.arange(high)[:, None] * (wide + 1) + np.arange(wide)).ravel()
        faces = np.stack([a, a + 1, a + wide + 2, a + wide + 1], axis=1).tolist()
        form = bmesh.new()
        corners = [form.verts.new(place) for place in (flat @ self.axes[:2] + self.start).tolist()]
        for face in faces:
            form.faces.new([corners[i] for i in face])
        for cut in self.cuts:
            _bisect(form, cut)
        bmesh.ops.triangulate(form, faces=form.faces[:])
        form.verts.index_update()
        places = np.array([corner.co[:] for corner in form.verts])
        triangles = [tuple(corner.index for corner in face.verts) for face in form.faces]
        form.free()
        return Shape("Mean", self.settled(places), triangles)


def _slope(corners: Sequence[Place], seed: int, face: Face | None) -> _Slope:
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
    if face is not None:
        _check_cover(face, outline)
    count = np.array([round(width / WIDE), round(height / LONG)])
    columns, courses = count.tolist()
    shape, low, tone, owner = _tiles(width, height, columns, courses, seed)
    start = np.array([left, foot, 0]) @ axes + outline[0]
    return _Slope(
        Shape("Tiles", shape.vertices @ axes + start, shape.faces),
        low,
        tone,
        owner,
        _cuts(flat, (left, foot, right, top), axes, outline[0]),
        outline,
        axes,
        start,
        np.array([width, height]),
        count,
        face,
    )


def _check_cover(face: Face, outline: np.ndarray) -> None:
    """Refuse heights that end before the slope does, because they would go on level there."""
    first = np.array([face.left, face.foot])
    last = first + np.array(face.step) * (len(face.rows[0]) - 1, len(face.rows) - 1)
    least, most = outline[:, :2].min(axis=0), outline[:, :2].max(axis=0)
    missing = [*(first - least), *(most - last)]
    for side, short in zip(("left", "front", "right", "back"), missing, strict=True):
        if short > 0.001:
            raise RefusedError(
                f"the heights of a tiled roof end {short:.2f} m before the slope on its {side} side"
            )


def _tiles(
    width: float, height: float, columns: int, courses: int, seed: int
) -> tuple[Shape, np.ndarray, np.ndarray, np.ndarray]:
    """Lying flat, with `low` for each corner and `tone` and the tile for each face.

    It is one closed body: the tiles above, a flat side below with a place every few courses, so
    that it can bend with them.
    """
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
    below = np.arange(0, courses, _FLOOR)[::-1]
    floor = rows[[-1, *(len(_ALONG) * i for i in below)]].copy()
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
    # The end of a tile that lies on the course below belongs to the tile above.
    owner = np.full((count, n - 1, 2), -1)
    top = len(rows)
    owner[:top, :, 0] = np.minimum((np.arange(top) + 1) // len(_ALONG), courses - 1)[:, None]
    owner[:top, :, 1] = column[:-1]
    owner = np.concatenate([owner.reshape(-1, 2), np.full((2, 2), -1)])
    tone = np.where(owner[:, 0] < 0, 0, baked[owner[:, 0], owner[:, 1]])
    # Dirt gathers in the hollow and thins out up the roll, whose top is at 0.34.
    hollow = 0.5 - 0.5 * np.cos(2 * np.pi * (x - 0.34))
    low = hollow + np.tile(_SHADE, courses)[:, None]
    low = np.concatenate([low, np.ones((len(floor), n))])
    return Shape("Tiles", rings.reshape(-1, 3), faces), low.ravel(), tone, owner


def _cuts(
    flat: np.ndarray, box: tuple[float, float, float, float], axes: np.ndarray, start: np.ndarray
) -> list[Cut]:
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


def _cut(mesh: Any, cuts: Sequence[Cut]) -> None:
    if not cuts:
        return
    form = bmesh.new()
    form.from_mesh(mesh)
    for cut in cuts:
        _bisect(form, cut)
        open_edges = [edge for edge in form.edges if edge.is_boundary]
        bmesh.ops.contextual_create(form, geom=open_edges)
    form.to_mesh(mesh)
    form.free()


def _bisect(form: Any, cut: Cut) -> None:
    """Take away what lies beyond a plane."""
    place, out = cut
    everything = [*form.verts, *form.edges, *form.faces]
    bmesh.ops.bisect_plane(
        form, geom=everything, plane_co=place, plane_no=out, dist=1e-6, clear_outer=True
    )


def _ridge(line: Sequence[Place], seed: int) -> tuple[Shape, np.ndarray, np.ndarray, Shape]:
    """Half-round tiles one after the other with `low` for each corner and `tone` for each face,
    and the mortar between and below them."""
    points = np.array(line, float)
    runs = np.diff(points, axis=0)
    lengths = np.linalg.norm(runs, axis=1)
    length = float(lengths.sum())
    width, height, seen = _RIDGE
    if length < seen:
        raise RefusedError(
            f"a ridge {length:g} m long is shorter than one of its tiles, {seen:g} m"
        )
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

    # Where the tiles meet. Each one lies straight between two of these places.
    along = np.append(0, np.cumsum(lengths))
    at = np.linspace(0, length, count + 1)
    joints = np.stack([np.interp(at, along, points[:, i]) for i in range(3)], axis=1)
    ways = np.diff(joints, axis=0)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    lifted = chance.uniform(-0.002, 0.002, count)
    tiles, lows, mortar = [], [], []
    for i in range(count):
        a, b, way = joints[i], joints[i + 1], ways[i]
        up = _place(np.cross(np.cross(way, [0, 0, 1]), way))
        # The outermost ones stand out a little over the ends of the slopes.
        starts_at = a + (_JOINT / 2 if i else -_OVER) * way
        ends_at = b + (_OVER if i == count - 1 else 0) * way
        ends = [_place(starts_at), _place(ends_at)]
        tiles.append(swept("Ridge", arch(0, float(lifted[i])), ends, up))
        # Dirt gathers along the edges, where the tiles below begin.
        aside = (tiles[-1].vertices - a) @ _aside(way)
        lows.append(0.3 + 1.1 * np.abs(aside / half) ** 3)
        if i:
            over = arch(0.003, float(lifted[i - 1 : i + 1].max()))
            collar = [_place(a - _JOINT / 2 * way), _place(a + (_JOINT / 2 + 0.01) * way)]
            band = swept("Mortar", over, collar, up)
            # Smeared on by hand, so its edges are no straight lines.
            around = np.linspace(0, 5, len(band.vertices) // 2)
            ends = [np.interp(around, range(6), chance.uniform(-1, 1, 6)) for _ in range(2)]
            places = band.vertices + 0.009 * np.concatenate(ends)[:, None] * way
            mortar.append(Shape("Mortar", places, band.faces))
    # The bed lies behind the edges of the tiles, and is seen in the hollows below them.
    bed = np.array(
        [
            (-half + 0.02, -drop - 0.05),
            (half - 0.02, -drop - 0.05),
            (half - 0.022, -drop + 0.012),
            (0, 0),
            (-half + 0.022, -drop + 0.012),
        ]
    )
    middle = joints.copy()
    middle[0] += 0.004 * ways[0]
    middle[-1] -= 0.004 * ways[-1]
    around = [_aside(way) for way in (ways[[0, *range(count)]] + ways[[*range(count), -1]])]
    mortar.append(
        lofted(
            "Mortar",
            [
                place + bed[:, :1] * aside + bed[:, 1:] * np.array([0, 0, 1])
                for place, aside in zip(middle, around, strict=True)
            ],
        )
    )
    baked = np.clip(chance.normal(0.3, 0.55, count), -1, 1)
    tone = np.repeat(baked, [len(tile.faces) for tile in tiles])
    return joined("Ridge", tiles), np.concatenate(lows), tone, joined("Mortar", mortar)


def _aside(way: np.ndarray) -> np.ndarray:
    """Level and to the right of a way."""
    right = np.cross(way, [0, 0, 1])
    return right / np.linalg.norm(right)


def _place(point: np.ndarray) -> Place:
    x, y, z = point.tolist()
    return x, y, z
