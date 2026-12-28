"""The three tiled roofs of the rear wing, their gutters, and the mortar at the feet of the upper
walls. Runs in Blender only.

Entries 141 to 143 and 149 to 151 of the parts list.
"""

import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit.bodies import floor, plain
from rebuild.church.kit.faces import Face
from rebuild.church.kit.gutters import gutter
from rebuild.church.kit.objects import made
from rebuild.church.kit.roofs import Courses, tiled_roof
from rebuild.church.rear_wing import dirt, left, right, roof_heights
from rebuild.church.rear_wing.upper_openings import MORTAR, MORTAR_ENDS, SILLS
from rebuild.church.rear_wing.walls import START
from rebuild.church.volumes import WING_RIDGE, WING_RIDGE_AT
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.views import Side
from rebuild.volumes import Shape

type Place = tuple[float, float, float]

# The x of the lowest tiles' ends, and where a slope ends above: at the upper walls, and at the
# ridge.
_LOW = {Side.LEFT: (-8.95, -4.40), Side.RIGHT: (8.91, 4.41)}
_HIGH = {Side.LEFT: (-4.04, WING_RIDGE_AT), Side.RIGHT: (4.05, WING_RIDGE_AT)}
# How far the tiles' ends lie apart as seen from above, read from their dark lines in the photos
# from the air, and how far from the eaves the second course begins.
_LOW_COURSES = {Side.LEFT: (0.341, 0.285), Side.RIGHT: (0.346, 0.35)}
_HIGH_COURSES = {Side.LEFT: (0.325, 0.325), Side.RIGHT: (0.322, 0.32)}
_LEAST = 0.2  # what is shorter below the wall or the ridge belongs to the tile before it
# Where the first and the last column end: inside the nave, and below the mortar before the low back
# walls or inside the back wall. Between them the rows lie where the photos show them, as far as
# columns of one width can: 76 to 78 of them, 20.2 cm apart.
_LOW_ENDS = {Side.LEFT: (31.81, 47.149), Side.RIGHT: (31.759, 47.116)}
_HIGH_ENDS = {Side.LEFT: (31.765, 47.325), Side.RIGHT: (31.714, 47.416)}
# The last tiles of a low roof end where the mortar begins, which lies lower than their rolls: the
# x at both ends of the roof. On the left it differs by 3 cm, so the middle is taken.
_LAST = {Side.LEFT: (-4.68, -4.68), Side.RIGHT: (4.80, 4.64)}
_LOW_END = 47.07  # where 20 cm of mortar begin before the low back walls
_HIGH_END = 47.27  # of the ridge, inside the cover of the gable
_OVER = 0.03  # the ridge tiles rise so far over the line where the slopes meet

_ENDS = (START, 47.36)  # of the gutters
# The mortar before the low back walls: where it begins and ends, how far the first half of it
# stays below the tiles, and how thick it is.
_BEFORE, _UNDER, _THICK = (46.82, 47.36), 0.055, 0.2
# The mortar at the feet of the upper walls: where it ends, how far it goes on into the wall and
# under the tiles, and how far below them its body reaches.
_FEET, _IN_WALL, _UNDER_TILES, _BELOW_TILES = 47.36, 0.05, 0.05, 0.1
_DOWN = 0.0, 0.0, -1.0
_EDGE, _UNDER_SILL = 0.005, 0.015  # it goes down so far inside the edges of a sill, and so deep


def build(site: Site) -> None:
    heights = {Side.LEFT: roof_heights.LEFT, Side.RIGHT: roof_heights.RIGHT}
    for i, side in enumerate((Side.LEFT, Side.RIGHT)):
        slope = _slope(*_LOW[side], heights[side], *_LOW_ENDS[side])
        (thing,) = tiled_roof(
            [_shortened(slope, _LAST[side])],
            seed=141 + i,
            heights=[heights[side]],
            courses=[_courses(slope, _LOW_COURSES[side])],
            dark=[dirt.DARK_TILES[side]],
        ).slopes
        site.add(thing, f"Low roof of the rear wing, {side}", entry=141, seen="seen")

    upper = {Side.LEFT: roof_heights.UPPER_LEFT, Side.RIGHT: roof_heights.UPPER_RIGHT}
    slopes = [_slope(*_HIGH[side], face, *_HIGH_ENDS[side]) for side, face in upper.items()]
    along = [START, *(y for y, _ in WING_RIDGE), _HIGH_END]
    rows = np.array(WING_RIDGE)
    tops = np.interp(along, rows[:, 0], rows[:, 1]) - _OVER
    line = [(WING_RIDGE_AT, y, z) for y, z in zip(along, tops.tolist(), strict=True)]
    roof = tiled_roof(
        slopes,
        line,
        seed=149,
        heights=list(upper.values()),
        courses=[_courses(slopes[i], _HIGH_COURSES[side]) for i, side in enumerate(upper)],
        dark=[dirt.UPPER_DARK_TILES[side] for side in upper],
    )
    first, second = roof.slopes
    site.add(first, "Upper roof of the rear wing, left", entry=149, seen="seen")
    site.add(second, "Upper roof of the rear wing, right", parent=first)
    assert roof.ridge is not None
    assert roof.mortar is not None
    site.add(roof.ridge, "Ridge of the rear wing", entry=151, seen="seen")
    site.add(roof.mortar, "Ridge of the rear wing, mortar", parent=roof.ridge)

    for side, own in ((Side.LEFT, left), (Side.RIGHT, right)):
        eaves, top = _LOW[side]
        shape = gutter(eaves, heights[side], own.GUTTER, own.LOW_WALL, _ENDS)
        thing = plain(shape, Material.CEMENT, _DOWN)
        _grown(thing, lambda x, _: np.full(len(x), dirt.GUTTER))
        site.add(thing, f"Gutter of the rear wing, {side}", entry=142, seen="seen")
        thing = made(_before(eaves, top, heights[side], own.MORTAR), Material.CEMENT)
        _grown(thing, lambda _, y: np.interp(y, *dirt.MORTAR))
        site.add(thing, f"Mortar before the low back wall, {side}", entry=142, seen="seen")
        shape, below = _at_the_wall(side, heights[side], own.UPPER_FACE)
        thing = plain(shape, Material.CEMENT, below)
        _grown(thing, _wall_dirt(side, own.UPPER_FACE))
        site.add(thing, f"Mortar at the foot of the upper wall, {side}", entry=143, seen="seen")
        shape = gutter(_HIGH[side][0], upper[side], own.UPPER_GUTTER, own.UPPER_LOW_WALL, _ENDS)
        thing = plain(shape, Material.CEMENT, _DOWN)
        _grown(thing, lambda x, _: np.full(len(x), dirt.UPPER_GUTTER))
        site.add(thing, f"Upper gutter of the rear wing, {side}", entry=150, seen="seen")


def _slope(eaves: float, top: float, face: Face, start: float, end: float) -> list[Place]:
    """Flat, through the mean height of both edges. The tiles then follow the heights."""
    y = np.linspace(start, end, 30)
    low, high = (float(face.at(np.full(30, x), y).mean()) for x in (eaves, top))
    first, last = (start, end) if eaves > 0 else (end, start)  # the left one from outside first
    return [(eaves, first, low), (eaves, last, low), (top, last, high), (top, first, high)]


def _courses(slope: list[Place], measured: tuple[float, float]) -> Courses:
    (x0, _, z0), _, _, (x1, _, z1) = slope
    slant = float(np.hypot(1, (z1 - z0) / (x1 - x0)))
    long, second = measured
    return Courses(long * slant, [(0, second * slant)], _LEAST)


def _shortened(slope: list[Place], ends: tuple[float, float]) -> list[Place]:
    """The same slope, but it ends before the upper wall."""
    (eaves, _, low), _, (top, _, high), _ = slope
    result = slope[:2]
    for _, y, _ in slope[2:]:
        x = _last(ends, y)
        result.append((x, y, low + (x - eaves) / (top - eaves) * (high - low)))
    return result


def _last(ends: tuple[float, float], y: float) -> float:
    return ends[0] if y < sum(_ENDS) / 2 else ends[1]


def _before(eaves: float, top: float, tiles: Face, mortar: Face) -> Shape:
    """The mortar between the last tiles and the low back wall, which goes down with the roof."""

    def over(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        level = mortar.at(x, y)
        return np.where(y < _LOW_END - 0.02, np.minimum(level, 0) - _UNDER, level)

    (x0, x1), (y0, y1) = sorted((eaves, top)), _BEFORE
    outline = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    lines = [[(x0, y), (x1, y)] for y in (_LOW_END, _LOW_END - 0.05)]
    flat = floor("Mortar", outline, over, -_THICK, lines=lines)
    x, y, z = flat.vertices.T
    places = np.stack([x, y, z + tiles.at(x, np.minimum(y, _LOW_END))], axis=1)
    return Shape(flat.name, places, flat.faces)


def _at_the_wall(side: Side, tiles: Face, wall: Face) -> tuple[Shape, Place]:
    """It slopes from the wall down to the last tiles, and lies over some of them.

    Nobody sees its underside, so that is flat. The place says where it faces.
    """
    sign = float(side.outwards[0])

    def ends(y: np.ndarray) -> np.ndarray:
        """As measured, but no gap may open before the tiles."""
        measured = np.interp(y, *np.array(MORTAR_ENDS[side]).T)
        tiles_at = np.interp(y, _LOW_ENDS[side], np.abs(_LAST[side])) - wall.at(y, 8.5)
        return np.maximum(measured, tiles_at + 0.01)

    y = np.linspace(START, _FEET, 40)
    face = wall.at(y, 8.5)
    lip = face + ends(y)

    def over(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Over the tiles, and at last below them. Below the sills it stays out of sight."""
        out = sign * x - wall.at(y, 8.5)
        level = MORTAR[side].at(out, y)
        for sill in SILLS[side]:
            start, end = sill.along
            far, high = np.array(sill.top, float).T
            inside = (y > start + _EDGE) & (y < end - _EDGE) & (out < far[-1] / 1000)
            hidden = np.minimum(level, np.interp(out, far / 1000, high) - _UNDER_SILL)
            level = np.where(inside, hidden, level)
        past = np.clip((out - ends(y)) / _UNDER_TILES, 0, 1)
        return level - tiles.at(x, y) - _UNDER * past

    inner = [(sign * v, w) for v, w in zip(face - _IN_WALL, y, strict=True)]
    outer = [(sign * v, w) for v, w in zip(lip + _UNDER_TILES, y, strict=True)]
    outline = [*inner, *reversed(outer)]
    if sign > 0:
        outline.reverse()  # against the clock
    lines = [list(zip((sign * lip).tolist(), y.tolist(), strict=True))]
    for sill in SILLS[side]:
        start, end = sill.along
        for at in (start, start + 2 * _EDGE, end - 2 * _EDGE, end):
            first = float(wall.at(at, 8.5))
            past = float(ends(np.array(at))) + _UNDER_TILES
            lines.append([(sign * (first - _IN_WALL), at), (sign * (first + past), at)])
    flat = floor("Mortar", outline, over, -_BELOW_TILES, cell=0.06, lines=lines)
    x, y, z = flat.vertices.T
    level = tiles.at(x, y)
    (a, b, c), *_ = np.linalg.lstsq(np.stack([x, y, np.ones(len(x))], axis=1), level)
    is_below = np.isclose(z, -_BELOW_TILES)
    places = np.stack([x, y, z + np.where(is_below, a * x + b * y + c, level)], axis=1)
    length = float(np.sqrt(a**2 + b**2 + 1))
    return Shape(flat.name, places, flat.faces), (float(a) / length, float(b) / length, -1 / length)


def _wall_dirt(side: Side, wall: Face):
    """Black where it meets the wall, and in the shade of the nave all over."""
    levels = np.array(dirt.WALL_MORTAR[side]).T
    along = np.array(dirt.WALL_MORTAR_ALONG[side]).T

    def share(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        out = float(side.outwards[0]) * x - wall.at(y, 8.5)
        return np.interp(out, *levels) + np.interp(y, *along)

    return share


def _grown(thing, share) -> None:
    places = np.array([corner.co[:] for corner in thing.data.vertices])
    found = np.clip(share(places[:, 0], places[:, 1]), 0, 1)
    attributes.write(thing.data, stone.GROWTH, "FLOAT", "POINT", found)
