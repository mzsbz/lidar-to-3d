"""Tiled roofs. Runs in Blender only.

From the scan: the columns run down the slope, 20.2 cm apart, and wander by about 1 cm. The ends of
the tiles lie in straight lines, about 37 cm apart. In the mean of many of them, each tile falls by
1 cm less than the roof. So each lies 1 cm over the one below it, and the ends can be measured: they
are 33 cm apart on the nave, as its `courses` say. The ridge is 24 cm wide, its tiles are 36.5 cm
long, and light mortar lies between them. The rolls are very even in tone. The hollows differ much
more: some are dark with growth, and most of those of the lowest course are.

Growth lies on them in two ways. Nearly half of the hollows have some, strong in every tenth: soft
dark spots, 20 to 60 cm long, which fade up the rolls on both sides. And some tiles are dark as a
whole: there the growth fills the hollow, covers the rolls and ends sharply where the next tile
begins. Such a tile has 0.4 to 0.7 of the light of the others. They lie alone or two or three
together, and more of them in some areas than in others. On most of the nave it is one of 100, but
one of three behind the towers and in the shade of the nave, so a slope can say how many are where.

Partly seen: the wave of a tile. The points on the roof are 2 to 4 cm apart and show no wave at all.
But the sun stood across it, and its light and shade are in the colours, on each slope another one.
A roll that takes three quarters of the width and is about 5 cm high explains both best; with one
of 3 cm the error is twice as large. So a slope states the surface around which its tiles go up and
down, and the checks measure that.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import radians
from statistics import NormalDist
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

WIDE, LONG = 0.202, 0.37  # what is seen of one tile
_STEP = 0.011  # from one course up to the next
_ROLL, _BROAD = 0.050, 0.76  # how high a roll is, and its share of the width
_THICK = 0.05  # of everything below the tiles
_BACK = 0.008  # the first course steps back, because its end leans out over the eaves
# Across one tile, from 0 to 1, and how high it is there: first the roll, then the hollow.
_ACROSS = np.array([0, 0.137, 0.274, 0.38, 0.486, 0.623, _BROAD, 0.88])
_WAVE = np.where(
    _ACROSS < _BROAD,
    _ROLL * np.sin(np.pi * np.clip(_ACROSS / _BROAD, 0, 1)) ** 0.75,
    -0.007 * np.sin(np.pi * np.clip((_ACROSS - _BROAD) / (1 - _BROAD), 0, 1)),
)
_MIDDLE = np.interp(np.arange(400) / 400, [*_ACROSS, 1], [*_WAVE, _WAVE[0]]).mean()
_HOLLOW = ((_ROLL - _WAVE) / (_ROLL - _WAVE.min())) ** 0.65  # how much dirt lies there
_UNLIKE = 0.2  # and how much that differs from one hollow to the next
# Up one tile, from 0 to 1, and how much more dirt lies there: most below the end of the next one.
_ALONG = np.array([0, 1])
_SHADE = np.array([0, 0.1])
# Growth in the hollows of nearly half of the tiles, but in few of them much.
_GROWS = 0.15, 1.8  # above the first there is some, up to the second more and more
_GOES_ON = 0.7  # how much of a spot is left on the next tile, where it fades out
_DOWNHILL = 0.2  # how much of it goes on to the tile below
_EAVES = np.array([1.6, 0.4])  # more of it on the lowest courses, where the rain is slow
_TONES = 0.33  # how far the tones of the usual tiles spread
_DARK = 0.01  # the share of the tiles that are dark as a whole
_DARKER = -1.45, -1.1  # their tones, from the darkest one
_BLACK = 0.6, 1.0  # and how much growth sits in their hollows
_ALIKE = 0.45  # how much of each neighbour's chance to be dark is in that of a tile
_GATHER = 0.5  # and how much of it comes from the area where it lies
_AREA = 5, 9  # courses and columns from the middle of one area to the next
# From the hollow up the roll on each side of it, to the top: on a usual tile and on a dark one.
_CLIMBS = np.array([1, 0.9, 0.6, 0.3, 0.1])
_DARK_CLIMBS = np.array([1, 0.95, 0.8, 0.6, 0.45])
_WANDER, _EVERY = 0.008, 2.5  # how far the columns leave their line, and on what length
_SHORTEST = 0.02  # what has to be left of a course that was cut

_RIDGE = 0.24, 0.074, 0.365  # width, height and what is seen of the length of a tile
_JOINT = 0.03, 0.09  # how wide the mortar between two of them is, from one joint to another
_SEAM = 0.04  # how far they are apart below it
_OVER = 0.006

_FLOOR = 4, 2  # columns and courses from one place to the next below the tiles
_BENDS = 8  # as many places across at least, or one for each column, where a narrow roof bends
_GRID = 0.2  # metres from one place to the next of its mean surface
_CORNER = radians(26)  # what is sharper is an edge. A roll bends by 20 degrees at each place
_LIGHTEST = 1.6  # the tone of a single tile. The others are between -1 and 1
_CLEANEST = 0.2  # how much less dirt lies on it, all over the tile
_PANE = 2.0  # the tone of glass
_OVER_TILE = 0.002, 0.008  # its lower and its upper side, over the clay of the tile


@dataclass(frozen=True)
class Roof:
    """Its slopes and its panes in the order they were asked for. Ridge and mortar hang below the
    first slope."""

    slopes: tuple[Any, ...]
    ridge: Any | None
    mortar: Any | None
    panes: tuple[Any, ...] = ()


@dataclass(frozen=True)
class Single:
    """A tile that differs from the others: the one at this place, seen from above."""

    x: float
    y: float
    light: float  # from -1, much darker than the others, to 1, much lighter


@dataclass(frozen=True)
class Courses:
    """Where the ends of a slope's tiles were measured. All in metres.

    `long` is how far it is up the slope from one course to the next. `second` says how far up the
    slope the second course begins, at places along the eaves, from their left end. The first course
    and the last one take what is left. If that is less than `least` at the top, the tiles before
    it go on to the end.
    """

    long: float
    second: Sequence[tuple[float, float]]
    least: float = _SHORTEST

    def ends(self, along: np.ndarray, height: float) -> np.ndarray:
        """How far up the slope each course begins at these places, and last where the top is."""
        second = np.interp(along, *np.array(self.second, float).T)
        count = int((height - self.least - second.max()) / self.long) + 1
        if second.min() < _SHORTEST or count < 1:
            raise RefusedError(
                f"the second course of a tiled roof begins {second.min():.2f} to {second.max():.2f}"
                f" m up its slope of {height:.2f} m, so nothing is left of the first or the last"
            )
        between = second + np.arange(count)[:, None] * self.long
        return np.concatenate(
            [np.zeros((1, len(along))), between, np.full((1, len(along)), height)]
        )


def tiled_roof(
    slopes: Sequence[Sequence[Place]],
    ridge: Sequence[Place] | None = None,
    seed: int = 0,
    heights: Sequence[Face | None] | None = None,
    singles: Sequence[Single] = (),
    panes: Sequence[Place] = (),
    courses: Sequence[Courses | None] | None = None,
    dark: Sequence[Face | None] | None = None,
) -> Roof:
    """Slopes of tiles, and a ridge along a line.

    Each slope is a flat outline with its corners in turn: first the left and the right end of the
    eaves, as seen from outside. The tiles go up and down around it. The ridge's line is where the
    slopes meet, with as many points as it has bends.

    `heights` are for slopes that sag, one for each slope or None. It is a `Face` that lies down: at
    places of x and y it says how high the tiles are, its rows from the highest y to the lowest. The
    tiles move straight up or down to there, so their columns and courses stay straight from above.

    `panes` are places, seen from above, where a tile of glass lies instead of one of clay, and how
    far it stands out over its neighbours. It is a thing of its own over the clay, which nobody sees
    through it.

    `courses` say for each slope where its tiles end, or None. Then they are equally long from the
    eaves to the top.

    `dark` say for each slope how many of its tiles are dark as a whole, or None for as many as
    usual. It is a `Face` like the heights: of a thousand tiles at places of x and y.
    """
    nothing = [None] * len(slopes)
    of_each = zip(slopes, heights or nothing, courses or nothing, dark or nothing, strict=True)
    laid = [
        _slope(corners, seed + i, face, ends, shares)
        for i, (corners, face, ends, shares) in enumerate(of_each)
    ]
    for single in singles:
        if not any([slope.has(single) for slope in laid]):
            raise RefusedError(
                f"the single tile at {single.x:g}, {single.y:g} lies on no slope of its roof"
            )
    glass = []
    for x, y, proud in panes:
        found = [pane for slope in laid if (pane := slope.pane(x, y, proud)) is not None]
        if not found:
            raise RefusedError(f"the pane at {x:g}, {y:g} lies on no slope of its roof")
        glass.append(found[0])
    line = None if ridge is None else _ridge(ridge, seed)
    things = []
    for slope in laid:
        thing = mesh_object(slope.tiles)
        attributes.write(thing.data, stone.LOW, "FLOAT", "POINT", slope.low)
        attributes.write(thing.data, stone.TONE, "FLOAT", "FACE", slope.tone)
        attributes.write(thing.data, stone.GROWTH, "FLOAT", "POINT", slope.growth)
        _cut(thing.data, slope.cuts)
        slope.settle(thing.data)
        finish(thing, Material.ROOF_TILE)
        thing.data.set_sharp_from_angle(angle=_CORNER)
        mean.state(thing, slope.mean())
        things.append(thing)
    if line is None:
        return Roof(tuple(things), None, None, tuple(glass))
    tiles, low, tone, mortar = line
    top = mesh_object(tiles)
    attributes.write(top.data, stone.LOW, "FLOAT", "POINT", low)
    attributes.write(top.data, stone.TONE, "FLOAT", "FACE", tone)
    finish(top, Material.ROOF_TILE)
    bed = mesh_object(mortar)
    attributes.write(bed.data, stone.DUST, "FLOAT", "POINT", np.ones(len(mortar.vertices)))
    finish(bed, Material.CEMENT)
    top.parent = bed.parent = things[0]
    return Roof(tuple(things), top, bed, tuple(glass))


@dataclass(frozen=True)
class _Slope:
    """Tiles over the whole width and height of an outline, still flat, and how to finish them."""

    tiles: Shape
    low: np.ndarray  # for each corner
    growth: np.ndarray  # for each corner
    tone: np.ndarray  # for each face
    owner: np.ndarray  # the course and the column of the tile of each face, or -1
    cuts: list[Cut]
    outline: np.ndarray  # its corners, first the left end of the eaves
    axes: np.ndarray  # along the eaves, up the slope and out of it
    start: np.ndarray  # the lower left corner of all tiles
    size: np.ndarray  # along the eaves and up the slope
    ends: np.ndarray  # how far up each course begins, on both sides of each column, and the top
    face: Face | None

    def tile(self, x: float, y: float) -> tuple[int, int] | None:
        """The course and the column of the tile at a place, if the place is on this slope."""
        # In turn around a slope that faces up, the inside is on the left as seen from above.
        ways = np.roll(self.outline, -1, axis=0) - self.outline
        if (
            ways[:, 0] * (y - self.outline[:, 1]) - ways[:, 1] * (x - self.outline[:, 0])
        ).min() < 0:
            return None
        place = np.array([x, y, 0.0])
        place[2] = self.plane(place[None])[0]
        along, up = (self.axes[:2] @ (place - self.start)).tolist()
        columns = self.ends.shape[1] - 1
        column = min(int(along / self.size[0] * columns), columns - 1)
        course = int((self.ends[1:-1, column : column + 2].mean(axis=1) <= up).sum())
        return course, column

    def corners(self, tile: tuple[int, int]) -> np.ndarray:
        """The corners of a tile, along its lower end and along its upper one. The last one of each
        is the first one of the tile beside it."""
        course, column = tile
        around, across = (self.ends.shape[1] - 1) * len(_ACROSS) + 1, len(_ACROSS)
        first = course * len(_ALONG) * around + column * across
        return first + np.arange(len(_ALONG))[:, None] * around + np.arange(across + 1)

    def pane(self, x: float, y: float, proud: float) -> Any | None:
        """A tile of glass over the one at a place, if the place is on this slope."""
        tile = self.tile(x, y)
        if tile is None:
            return None
        places = np.asarray(self.tiles.vertices)[self.corners(tile)]
        under, over = _OVER_TILE
        # The hollow below one that stands out is seen by nobody.
        low, high = (places + up * self.axes[2] for up in (under + proud / 2, over + proud))
        rings = np.concatenate([low, high[:, ::-1]], axis=1)
        thing = mesh_object(lofted("Pane", [self.settled(ring) for ring in rings]))
        attributes.write(thing.data, stone.LOW, "FLOAT", "POINT", np.full(rings[..., 0].size, 0.1))
        tone = np.full(len(thing.data.polygons), _PANE)
        attributes.write(thing.data, stone.TONE, "FLOAT", "FACE", tone)
        finish(thing, Material.ROOF_TILE)
        thing.data.set_sharp_from_angle(angle=_CORNER)
        # The scan shows no wave there either.
        course, column = tile
        wide = self.size[0] / (self.ends.shape[1] - 1)
        around = [(0, 0), (1, 0), (1, 1), (0, 1)]
        corners = [((column + i) * wide, self.ends[course + j, column + i]) for i, j in around]
        flat = np.array(corners) @ self.axes[:2] + self.start
        flat += proud * self.axes[2]
        mean.state(thing, Shape("Mean", self.settled(flat), [(0, 1, 2), (0, 2, 3)]))
        return thing

    def has(self, single: Single) -> bool:
        """Give the tile at a place its own tone, if the place is on this slope."""
        tile = self.tile(single.x, single.y)
        if tile is None:
            return False
        self.tone[(self.owner == tile).all(axis=1)] = _LIGHTEST * single.light
        # Its dirt and its growth too, only at places where no other tile begins.
        inside = self.corners(tile)[:, 1:-1].ravel()
        self.low[inside] -= _CLEANEST * single.light
        self.growth[inside] = max(0.0, -single.light)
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


def _slope(
    corners: Sequence[Place],
    seed: int,
    face: Face | None,
    courses: Courses | None,
    dark: Face | None,
) -> _Slope:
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
    along = np.linspace(0, width, round(width / WIDE) + 1)
    if courses is None:
        ends = np.linspace(0, height, round(height / LONG) + 1)[:, None].repeat(len(along), axis=1)
    else:
        ends = courses.ends(along, height)
    start = np.array([left, foot, 0]) @ axes + outline[0]
    shares = np.full((len(ends) - 1, len(along) - 1), _DARK)
    if dark is not None:
        # At the middle of each tile, as seen from above.
        up = (ends[:-1, :-1] + ends[1:, 1:]) / 2
        across = np.broadcast_to((along[:-1] + along[1:]) / 2, up.shape)
        middles = np.stack([across, up], axis=-1) @ axes[:2] + start
        shares = dark.at(middles[..., 0], middles[..., 1])
    shape, low, growth, tone, owner = _tiles(width, height, ends, shares, seed)
    return _Slope(
        Shape("Tiles", shape.vertices @ axes + start, shape.faces),
        low,
        growth,
        tone,
        owner,
        _cuts(flat, (left, foot, right, top), axes, outline[0]),
        outline,
        axes,
        start,
        np.array([width, height]),
        ends,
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
    width: float, height: float, ends: np.ndarray, shares: np.ndarray, seed: int
) -> tuple[Shape, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Lying flat, with `low` and `growth` for each corner, `tone` and the tile for each face.

    It is one closed body: the tiles above, and a flat side below with a place every few tiles, so
    that it can bend with them.
    """
    chance = np.random.default_rng(seed)
    courses, columns = ends.shape[0] - 1, ends.shape[1] - 1
    x = np.append((np.arange(columns)[:, None] + _ACROSS).ravel(), columns)
    wave = np.append(np.tile(_WAVE, columns), _WAVE[0])
    column = np.minimum(np.arange(len(x)) // len(_ACROSS), columns - 1)
    # Where two tiles touch, neither lifts nor slips, so that no gap opens.
    held = np.append(np.tile(np.sin(np.pi * _ACROSS), columns), 0)
    slip = 0.004 * chance.uniform(-1, 1, (courses + 1, columns))[:, column] * held
    slip[[0, -1]] = 0
    lift = 0.0025 * chance.uniform(-1, 1, (courses, 2, columns))[:, :, column] * held
    t = _ALONG[None, :, None]
    end = np.stack([np.interp(x, np.arange(columns + 1), row) for row in ends]) + slip
    y = end[:-1, None] * (1 - t) + end[1:, None] * t
    z = wave + lift[:, :1] * (1 - t) + lift[:, 1:] * t + _STEP * (0.5 - t) - _MIDDLE
    aside = _wandering(chance, x * width / columns, width, height, courses)
    across = x * width / columns + aside[:-1, None] * (1 - t) + aside[1:, None] * t
    rows = np.stack([across, y, z], axis=-1).reshape(-1, len(x), 3)
    rows[0, :, 1] += _BACK
    count, n = len(rows), len(x)
    a = (np.arange(count - 1)[:, None] * n + np.arange(n - 1)).ravel()
    faces = np.stack([a, a + 1, a + n + 1, a + n], axis=1).tolist()

    # Below, from the top of the slope back to the eaves.
    every = min(_FLOOR[0], max(1, columns // _BENDS))
    places = np.append(np.arange(0, columns, every) * len(_ACROSS), n - 1)
    behind = len(_ALONG) * np.arange(0, courses, _FLOOR[1])[::-1]
    floor = rows[np.array([count - 1, *behind])[:, None], places]
    floor[:, :, 2] = -_THICK
    wide, first, last = len(places), count * n, count * n + (len(floor) - 1) * len(places)
    a = (first + np.arange(len(floor) - 1)[:, None] * wide + np.arange(wide - 1)).ravel()
    faces += np.stack([a, a + 1, a + wide + 1, a + wide], axis=1).tolist()
    # Then upright along the eaves and along the top, and on both sides.
    for i, (start, end) in enumerate(pairwise(places.tolist())):
        faces.append([*range(end, start - 1, -1), last + i, last + i + 1])
        faces.append([*range((count - 1) * n + start, (count - 1) * n + end + 1),
                      first + i + 1, first + i])  # fmt: skip
    around = np.arange(count) * n, first + np.arange(len(floor)) * wide
    left, right = np.concatenate(around), np.concatenate([around[0] + n - 1, around[1] + wide - 1])
    faces += [left.tolist(), right[::-1].tolist()]

    baked = np.clip(chance.normal(0, _TONES, (courses, columns)), -1, 1)
    baked = _darkened(baked, shares, seed)
    # The end of a tile that lies on the course below belongs to the tile above.
    owner = np.full((len(faces), 2), -1)
    rows_of = np.minimum((np.arange(count - 1) + 1) // len(_ALONG), courses - 1)
    owner[: (count - 1) * (n - 1), 0] = np.repeat(rows_of, n - 1)
    owner[: (count - 1) * (n - 1), 1] = np.tile(column[:-1], count - 1)
    tone = np.where(owner[:, 0] < 0, 0, baked[owner[:, 0], owner[:, 1]])
    # Dirt gathers in the hollow, in some more than in others, and thins out up the roll.
    unlike = np.clip(chance.normal(1, _UNLIKE, (courses, columns)), 0, 2)[:, column]
    is_deep = np.append(np.tile(_WAVE < 0, columns), False)
    hollow = np.append(np.tile(_HOLLOW, columns), _HOLLOW[0])
    low = (hollow * np.where(is_deep, unlike, 1))[:, None] + _SHADE[:, None]
    hidden = np.ones(len(floor) * wide)
    low = np.concatenate([low.ravel(), hidden])
    growth = np.concatenate([_growth(chance, baked < -1).ravel(), hidden])
    corners = np.concatenate([rows.reshape(-1, 3), floor.reshape(-1, 3)])
    return Shape("Tiles", corners, [tuple(face) for face in faces]), low, growth, tone, owner


def _wandering(
    chance: np.random.Generator, x: np.ndarray, width: float, height: float, courses: int
) -> np.ndarray:
    """How far each place across the slope lies beside its line, for the lower end of each course.

    The two outermost columns stay where they are, because they end at a wall.
    """
    wide, high = (max(2, round(length / _EVERY)) for length in (width, height))
    knots = chance.normal(0, _WANDER, (high + 1, wide + 1))
    knots[:, [0, -1]] = 0
    of_knots = np.stack([np.interp(x, np.linspace(0, width, wide + 1), row) for row in knots])
    at = np.linspace(0, high, courses + 1)
    below = np.minimum(at.astype(int), high - 1)
    share = (0.5 - 0.5 * np.cos(np.pi * (at - below)))[:, None]
    return of_knots[below] * (1 - share) + of_knots[below + 1] * share


def _darkened(baked: np.ndarray, shares: np.ndarray, seed: int) -> np.ndarray:
    """The tones of all tiles, with some of them dark: as many as `shares` say at each place."""
    chance = np.random.default_rng([seed, 2])
    # A tile has something of the chance of two of its neighbours, so the dark ones lie in groups.
    courses, columns = shares.shape
    loose = chance.normal(0, 1, (courses + 1, columns + 1))
    own = loose[:-1, :-1] + _ALIKE * (loose[1:, :-1] + loose[:-1, 1:])
    own /= np.sqrt(1 + 2 * _ALIKE**2)
    # And there are areas with more of them and with fewer.
    along, across = _slowly(courses, _AREA[0]), _slowly(columns, _AREA[1])
    areas = along @ chance.normal(0, 1, (along.shape[1], across.shape[1])) @ across.T
    own = np.sqrt(1 - _GATHER**2) * own + _GATHER * areas
    least = np.vectorize(NormalDist().inv_cdf)(1 - np.clip(shares, 1e-6, 1 - 1e-6))
    return np.where(own > least, chance.uniform(*_DARKER, shares.shape), baked)


def _slowly(count: int, every: int) -> np.ndarray:
    """What each of `count` tiles in a row has of numbers that lie `every` tiles apart. If those are
    independent and all spread by 1, so does what the tiles get."""
    away = np.arange(count)[:, None] / every - np.arange(count // every + 2)
    shares = np.clip(1 - abs(away), 0, 1)
    return shares / np.linalg.norm(shares, axis=1, keepdims=True)


def _growth(chance: np.random.Generator, is_dark: np.ndarray) -> np.ndarray:
    """How much black growth sits at each corner of the tiles, from 0 to 1: at both ends of each
    course, from the first column to the last. It sits in the hollows and follows the water, and a
    spot of it fades out on the next tiles. On the dark tiles there is much of it, and it climbs
    further and ends with them."""
    courses, columns = is_dark.shape
    own = chance.normal(0, 1, (courses, columns))
    for course in range(courses - 2, -1, -1):
        own[course] = _DOWNHILL * own[course + 1] + np.sqrt(1 - _DOWNHILL**2) * own[course]
    lowest = min(courses, len(_EAVES))
    own[:lowest] += _EAVES[:lowest, None]
    own = np.clip((own - _GROWS[0]) / (_GROWS[1] - _GROWS[0]), 0, 1)
    # A hollow is the last place of its tile. What climbs on lies on this tile and on the next one.
    across, reach = len(_ACROSS), len(_CLIMBS)
    result = np.zeros((courses, len(_ALONG), columns * across + 1))
    ends = own[:, None] * chance.uniform(0.35, 1, (courses, len(_ALONG), columns))
    above, below = ends[1:, 0], ends[:-1, -1]
    ends[1:, 0], ends[:-1, -1] = (
        np.maximum(above, _GOES_ON * below),
        np.maximum(below, _GOES_ON * above),
    )
    on_dark = chance.uniform(*_BLACK, ends.shape)
    hollows = np.arange(columns) * across + across - 1
    for step in range(1 - reach, reach):
        at = np.minimum(hollows + step, columns * across)
        there = np.where(
            is_dark[:, None], on_dark * _DARK_CLIMBS[abs(step)], ends * _CLIMBS[abs(step)]
        )
        result[..., at] = np.maximum(result[..., at], there)
    return result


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
        starts_at = a + (_SEAM / 2 if i else -_OVER) * way
        ends_at = b + (_OVER if i == count - 1 else 0) * way
        ends = [_place(starts_at), _place(ends_at)]
        tiles.append(swept("Ridge", arch(0, float(lifted[i])), ends, up))
        # They are dirtier than the rolls all over, and most along the edges, where those begin.
        aside = (tiles[-1].vertices - a) @ _aside(way)
        lows.append(0.6 + 0.8 * np.abs(aside / half) ** 3)
        if i:
            over = arch(0.003, float(lifted[i - 1 : i + 1].max()))
            wide = max(_SEAM + 0.01, float(chance.uniform(*_JOINT)))
            collar = [_place(a - _SEAM / 2 * way), _place(a + (wide - _SEAM / 2) * way)]
            band = swept("Mortar", over, collar, up)
            # Smeared on by hand, so its edges are no straight lines.
            around = np.linspace(0, 5, len(band.vertices) // 2)
            ends = [np.interp(around, range(6), chance.uniform(-1, 1, 6)) for _ in range(2)]
            places = band.vertices + 0.012 * np.concatenate(ends)[:, None] * way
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
    baked = np.clip(chance.normal(-0.5, 0.6, count), -1, 1)
    tone = np.repeat(baked, [len(tile.faces) for tile in tiles])
    return joined("Ridge", tiles), np.concatenate(lows), tone, joined("Mortar", mortar)


def _aside(way: np.ndarray) -> np.ndarray:
    """Level and to the right of a way."""
    right = np.cross(way, [0, 0, 1])
    return right / np.linalg.norm(right)


def _place(point: np.ndarray) -> Place:
    x, y, z = point.tolist()
    return x, y, z
