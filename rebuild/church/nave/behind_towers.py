"""Where the nave's roof meets the bell chambers. Runs in Blender only.

Entries 108 and 111 of the parts list. Behind each bell chamber one more row of tiles lies against
its wall, 15 to 33 cm over the roof, on a body of mortar that comes down to the roof behind it. A
light strip of mortar runs along the foot of that, and goes on below the tower's cornice down to the
gutter. Along the inner sides of the bell chambers a small fillet of mortar is black with growth.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.roofs import WIDE, Single, tiled_roof
from rebuild.church.nave import roof_heights
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Point = tuple[float, float]


@dataclass(frozen=True)
class Shelf:
    """The row of tiles behind one bell chamber. All in metres in the church."""

    roof: Face
    top: Sequence[Point]  # x, and how high its tiles lie in the middle of it
    falls: float  # how much they fall for each metre to the back
    edge: float  # the y where its tiles end
    foot: float  # the y where the mortar below them meets the roof
    corner: Sequence[Point]  # how the mortar rises at the inner end: x, and its share of the height
    light: float  # the x of the one light tile
    strip: Point  # the x of both ends of the light strip
    fillet: Sequence[Point]  # x, and how high over the roof at the first x
    higher: Sequence[Point]  # y, and how much higher the fillet is there


# Measured in stripes of 15 cm along x, between y 4.28 and 4.46.
LEFT = Shelf(
    roof=roof_heights.LEFT,
    top=(
        (-9.65, 11.811), (-9.4, 11.81), (-9.25, 11.812), (-9.1, 11.833), (-8.95, 11.876),
        (-8.8, 11.943), (-8.65, 12.0), (-8.5, 12.053), (-8.35, 12.112), (-8.2, 12.179),
        (-8.05, 12.224), (-7.9, 12.294), (-7.75, 12.367), (-7.6, 12.434),
    ),
    falls=0.2,
    edge=4.58,
    foot=4.71,
    corner=((-7.45, 0.0), (-7.50, 0.55), (-7.57, 0.9), (-7.66, 1.0)),
    light=-9.1,
    strip=(-7.95, -10.5),
    fillet=((-7.34, 0.0), (-7.40, 0.05), (-7.45, 0.12), (-7.50, 0.18), (-7.62, 0.22)),
    higher=((1.0, 0.035), (2.2, 0.035), (2.6, -0.01), (3.0, 0.005), (3.5, 0.0)),
)  # fmt: skip
RIGHT = Shelf(
    roof=roof_heights.RIGHT,
    top=(
        (7.6, 12.245), (7.75, 12.188), (7.9, 12.112), (8.05, 12.053), (8.2, 11.991),
        (8.35, 11.914), (8.5, 11.808), (8.65, 11.744), (8.8, 11.696), (8.95, 11.639),
        (9.1, 11.619), (9.25, 11.61), (9.4, 11.6), (9.65, 11.575),
    ),
    falls=0.13,
    edge=4.57,
    foot=4.68,
    corner=((7.58, 0.0), (7.63, 0.5), (7.70, 0.9), (7.78, 1.0)),
    light=9.3,
    strip=(8.0, 10.45),
    fillet=((7.50, 0.0), (7.56, 0.02), (7.61, 0.07), (7.645, 0.14), (7.76, 0.18)),
    higher=((1.0, 0.035), (2.2, 0.035), (2.6, 0.02), (3.1, 0.015), (3.5, 0.0)),
)  # fmt: skip

_WALL = 4.06  # inside the back walls of the bell chambers
_DIRTY = -0.4  # these tiles are dark, but for one
_BED = 0.045  # how far the mortar stays below the mean height of its tiles
_DOWN = 0.12  # how far everything goes on below the roof
_STEP = 0.12  # metres from one section of the mortar to the next
_FILLET = 1.05, 4.67  # its first and its last y, inside the gable and at the end of the shelf
# The light strip: how far before the foot of the mortar each point is, and how high over the roof.
_STRIP = (
    (0.10, -_DOWN),
    (0.10, 0.10),
    (0.055, 0.10),
    (0.015, 0.06),
    (-0.015, 0.02),
    (-0.02, -_DOWN),
)


def build(site: Site, tiles_of_the_nave: Any) -> None:
    for side, shelf in ((Side.LEFT, LEFT), (Side.RIGHT, RIGHT)):
        middle = (_WALL + shelf.edge) / 2
        at = np.arange(shelf.top[0][0] + WIDE / 2, shelf.top[-1][0], WIDE)
        singles = [Single(x, middle, _DIRTY) for x in at.tolist()]
        singles.append(Single(shelf.light, middle, 0.75))
        roof = tiled_roof([_outline(shelf)], None, 111, [_heights(shelf)], singles)
        (tiles,) = roof.slopes
        name = f"Row of tiles behind the {side} bell chamber"
        site.add(tiles, name, parent=tiles_of_the_nave, seen="seen")
        chance = np.random.default_rng(111 if side is Side.LEFT else 211)
        bed = made(_bed(shelf, chance), Material.CEMENT)
        fillet = made(_fillet(shelf, chance), Material.CEMENT)
        for thing, name in ((bed, "behind"), (fillet, "beside")):
            name = f"Mortar {name} the {side} bell chamber"
            site.add(thing, name, parent=tiles_of_the_nave, seen="seen")
            black = np.ones(len(thing.data.vertices))
            attributes.write(thing.data, stone.GROWTH, "FLOAT", "POINT", black)
        strip = made(_strip(shelf, chance), Material.CEMENT)
        light = np.full(len(strip.data.vertices), 0.12)
        attributes.write(strip.data, stone.GROWTH, "FLOAT", "POINT", light)
        site.add(strip, f"Strip of mortar behind the {side} tower", entry=111, seen="seen")


def _outline(shelf: Shelf) -> list[tuple[float, float, float]]:
    """A flat one through its middle. First the left end of the eaves, as seen from behind."""
    x, z = np.array(shelf.top).T
    fall, middle = np.polyfit(x, z, 1)
    right, left = x.min(), x.max()
    half = shelf.falls * (shelf.edge - _WALL) / 2
    return [
        (at, y, fall * at + middle + up)
        for at, y, up in (
            (left, shelf.edge, -half),
            (right, shelf.edge, -half),
            (right, _WALL, half),
            (left, _WALL, half),
        )
    ]


def _heights(shelf: Shelf) -> Face:
    """The same with the bends that it really has."""
    x = np.array(shelf.top)[:, 0]
    at = np.linspace(x.min(), x.max(), 15)
    level = np.interp(at, *np.array(shelf.top).T) * 1000
    half = shelf.falls * (shelf.edge - _WALL) / 2 * 1000
    rows = [[round(z) for z in (level + up).tolist()] for up in (-half, half)]
    return Face(x.min(), _WALL, (at[1] - at[0], shelf.edge - _WALL), rows)


def _bed(shelf: Shelf, chance: np.random.Generator) -> Shape:
    """The mortar below the tiles, from inside the wall to the roof behind them."""
    rows = sorted(shelf.top)
    inner, outer = (rows[0][0], rows[-1][0])
    if abs(inner) > abs(outer):
        inner, outer = outer, inner
    corner_at, corner_share = np.array(shelf.corner).T
    ways = np.arange(abs(corner_at[-1]) + _STEP, abs(outer), _STEP)
    places = [*corner_at.tolist(), *(np.sign(outer) * ways).tolist(), outer]
    rings = []
    for x in places:
        share = np.interp(abs(x), np.abs(corner_at), corner_share)
        level = np.interp(x, *np.array(rows).T) - _BED
        fall = shelf.falls * (shelf.edge - _WALL) / 2
        foot = shelf.foot + chance.normal(0, 0.008)
        ground = float(shelf.roof.at(x, foot))
        nose = shelf.edge - 0.015 + chance.normal(0, 0.006)
        y = [_WALL, _WALL, nose, nose + 0.02, (nose + foot) / 2, foot, foot + 0.01]
        up = [-_DOWN, level + fall, level - fall, level - fall - 0.03, 0.0, 0.02, -_DOWN]
        z = np.array(up)
        z[[0, 5, 6]] += ground
        z[4] = ground + 0.35 * (level - fall - ground) + chance.normal(0, 0.006)
        z[1:5] = ground + share * (z[1:5] - ground) - (1 - share) * 0.03
        rings.append(np.stack([np.full(len(y), x), y, z], axis=1))
    return lofted("Mortar", rings)


def _fillet(shelf: Shelf, chance: np.random.Generator) -> Shape:
    """The mortar along the inner side of the bell chamber."""
    x, up = np.array(shelf.fillet).T
    rings = []
    for y in np.linspace(*_FILLET, 14):
        ground = float(shelf.roof.at(x[0], y))
        more = np.interp(y, *np.array(shelf.higher).T)
        height = ground + up * chance.uniform(0.85, 1.15) + more * (up > 0)
        side = x + chance.normal(0, 0.006, len(x))
        at = np.array([*side, side[-1], side[0]])
        z = np.array([*height, ground - _DOWN * 2, ground - _DOWN * 2])
        rings.append(np.stack([at, np.full(len(at), y), z], axis=1))
    return lofted("Fillet", rings)


def _strip(shelf: Shelf, chance: np.random.Generator) -> Shape:
    first, last = shelf.strip
    before, up = np.array(_STRIP).T
    rings = []
    for x in np.linspace(first, last, 22):
        y = shelf.foot - before + chance.normal(0, 0.005, len(before))
        # Both ends run out.
        full = min(1.0, 0.25 + 3 * min(abs(x - first), abs(last - x)))
        over = np.where(up > 0, up * full + chance.normal(0, 0.006, len(up)), up)
        z = shelf.roof.at(np.full(len(y), x), y) + over
        rings.append(np.stack([np.full(len(y), x), y, z], axis=1))
    return lofted("Strip", rings)
