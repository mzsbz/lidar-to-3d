"""The three tiled roofs of the rear wing with their gutters. Runs in Blender only.

Entries 141, 142 and 149 to 151 of the parts list.
"""

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.bodies import floor
from rebuild.church.kit.faces import Face
from rebuild.church.kit.gutters import gutter
from rebuild.church.kit.objects import made
from rebuild.church.kit.roofs import tiled_roof
from rebuild.church.rear_wing import left, right, roof_heights
from rebuild.church.rear_wing.walls import START
from rebuild.church.volumes import WING_RIDGE, WING_RIDGE_AT
from rebuild.for_blender.site import Site
from rebuild.views import Side
from rebuild.volumes import Shape

type Place = tuple[float, float, float]

# The x of the lowest tiles' ends, and where a slope ends above: inside the upper walls, and at the
# ridge. Between them are as many courses as in the scan, 13 and 12.
_LOW = {Side.LEFT: (-8.95, -4.40), Side.RIGHT: (8.91, 4.41)}
_HIGH = {Side.LEFT: (-4.04, WING_RIDGE_AT), Side.RIGHT: (4.05, WING_RIDGE_AT)}
_LOW_END = 47.07  # 20 cm of mortar follow before the low back walls
_HIGH_END = 47.20  # inside the cover of the gable
_OVER = 0.03  # the ridge tiles rise so far over the line where the slopes meet

_ENDS = (START, 47.36)  # of the gutters
# The mortar before the low back walls: where it begins and ends, how far the first half of it
# stays below the tiles, and how thick it is.
_BEFORE, _UNDER, _THICK = (46.82, 47.36), 0.055, 0.2


def build(site: Site) -> None:
    heights = {Side.LEFT: roof_heights.LEFT, Side.RIGHT: roof_heights.RIGHT}
    for i, (side, face) in enumerate(heights.items()):
        slope = _slope(*_LOW[side], face, _LOW_END)
        (thing,) = tiled_roof([slope], seed=141 + i, heights=[face]).slopes
        site.add(thing, f"Low roof of the rear wing, {side}", entry=141, seen="seen")

    upper = {Side.LEFT: roof_heights.UPPER_LEFT, Side.RIGHT: roof_heights.UPPER_RIGHT}
    slopes = [_slope(*_HIGH[side], face, _HIGH_END) for side, face in upper.items()]
    along = [START, *(y for y, _ in WING_RIDGE), _HIGH_END]
    rows = np.array(WING_RIDGE)
    tops = np.interp(along, rows[:, 0], rows[:, 1]) - _OVER
    line = [(WING_RIDGE_AT, y, z) for y, z in zip(along, tops.tolist(), strict=True)]
    roof = tiled_roof(slopes, line, seed=149, heights=list(upper.values()))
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
        thing = made(shape, Material.CEMENT)
        site.add(thing, f"Gutter of the rear wing, {side}", entry=142, seen="seen")
        thing = made(_before(eaves, top, heights[side], own.MORTAR), Material.CEMENT)
        site.add(thing, f"Mortar before the low back wall, {side}", entry=142, seen="seen")
        shape = gutter(_HIGH[side][0], upper[side], own.UPPER_GUTTER, own.UPPER_LOW_WALL, _ENDS)
        thing = made(shape, Material.CEMENT)
        site.add(thing, f"Upper gutter of the rear wing, {side}", entry=150, seen="seen")


def _slope(eaves: float, top: float, face: Face, end: float) -> list[Place]:
    """Flat, through the mean height of both edges. The tiles then follow the heights."""
    y = np.linspace(START, end, 30)
    low, high = (float(face.at(np.full(30, x), y).mean()) for x in (eaves, top))
    first, last = (START, end) if eaves > 0 else (end, START)  # the left one from outside first
    return [(eaves, first, low), (eaves, last, low), (top, last, high), (top, first, high)]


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
