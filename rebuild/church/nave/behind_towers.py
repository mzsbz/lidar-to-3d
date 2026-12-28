"""Where the nave's roof meets the bell chambers. Runs in Blender only.

Entries 108, 111 and 233 of the parts list. Behind each bell chamber one more row of tiles lies
against its wall, 15 to 33 cm over the roof, on a body of mortar that comes down to the roof behind
it. A light strip of mortar runs along the foot of that, and goes on below the tower's cornice down
to the gutter. Along the inner sides of the bell chambers a small fillet of mortar is black with
growth.

Beside the left bell chamber a slab of cement lies more than a metre above the tiles. It begins at
the ledge behind the gable and ends before the back of the chamber. The points from the air show its
top and its edge, and the roof goes on below it.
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
    strip: Point  # the x of both ends of the light strip. It runs out at the first one
    swells: Sequence[tuple[float, float, float]]  # x, and how far it goes up and back there
    beside: Sequence[float]  # the places along x at which the fillet was measured
    fillet: Sequence[tuple[float, ...]]  # y, and how high it is at them, over the roof at the first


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
    swells=(
        (-10.5, 0.062, 0.04), (-10.3, 0.055, 0.035), (-9.85, 0.036, 0.03), (-9.55, 0.034, 0.028),
        (-9.35, 0, 0),
    ),
    beside=(-7.33, -7.365, -7.40, -7.44, -7.48, -7.52, -7.62),
    fillet=(
        (1.35, 0.0, 0.03, 0.14, 0.15, 0.16, 0.17, 0.19),
        (1.65, 0.0, 0.02, 0.12, 0.14, 0.15, 0.16, 0.19),
        (1.95, 0.0, 0.02, 0.07, 0.10, 0.16, 0.20, 0.22),
        (2.25, 0.0, 0.03, 0.06, 0.13, 0.19, 0.22, 0.24),
        (2.55, 0.0, -0.01, 0.0, 0.04, 0.09, 0.18, 0.24),
        (2.85, 0.0, -0.01, 0.01, 0.03, 0.10, 0.11, 0.16),
        (3.15, 0.0, 0.0, -0.01, 0.02, 0.12, 0.13, 0.15),
        (3.45, 0.0, -0.01, -0.02, 0.03, 0.12, 0.18, 0.21),
        (3.75, 0.0, -0.01, -0.03, 0.0, 0.10, 0.17, 0.2),
        (4.05, 0.0, -0.01, -0.02, 0.08, 0.14, 0.17, 0.2),
        (4.35, 0.0, 0.01, 0.01, 0.08, 0.11, 0.11, 0.14),
        (4.65, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.01),
    ),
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
    swells=((9.95, 0, 0), (10.1, 0.038, 0), (10.45, 0.034, 0.022)),
    beside=(7.48, 7.53, 7.565, 7.60, 7.625, 7.64, 7.76),
    fillet=(
        (1.35, 0.0, 0.0, 0.04, 0.10, 0.2, 0.28, 0.32),
        (1.65, 0.0, -0.01, 0.02, 0.06, 0.13, 0.21, 0.25),
        (1.95, 0.0, 0.02, 0.04, 0.08, 0.14, 0.22, 0.26),
        (2.25, 0.0, 0.0, 0.05, 0.09, 0.14, 0.22, 0.26),
        (2.55, 0.0, 0.0, 0.02, 0.04, 0.11, 0.2, 0.24),
        (2.85, 0.0, 0.0, 0.01, 0.06, 0.11, 0.19, 0.23),
        (3.15, 0.0, -0.01, -0.01, 0.06, 0.11, 0.17, 0.2),
        (3.45, 0.0, -0.02, -0.02, 0.02, 0.08, 0.15, 0.18),
        (3.75, 0.0, -0.01, 0.0, 0.08, 0.1, 0.14, 0.17),
        (4.05, 0.0, -0.01, -0.02, 0.01, 0.06, 0.13, 0.16),
        (4.35, 0.0, -0.01, -0.01, 0.0, 0.03, 0.05, 0.06),
        (4.65, 0.0, -0.01, -0.02, -0.01, 0.0, 0.0, 0.01),
    ),
)  # fmt: skip

_WALL = 4.06  # inside the back walls of the bell chambers
_DIRTY = -0.6  # these tiles are dark, but for one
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

# The slab: at each y where its edge is, how many millimetres over 13 m its top is there, and how
# many at places across it. A hollow of 2 to 5 cm runs along it, 30 cm from the wall, and mortar
# climbs up to the wall. Behind y 2.3 it has a hump. The last 9 cm turn round a corner.
_ACROSS_SLAB = (-7.42, -7.35, -7.27, -7.19, -7.11, -7.03)
_SLAB: tuple[tuple[float, float, int, tuple[int, ...]], ...] = (
    (0.93, -7.290, 632, (660, 645)),
    (1.09, -7.290, 632, (664, 645)),
    (1.10, -6.720, 627, (672, 642, 629, 628, 624, 625)),
    (1.20, -6.700, 626, (678, 640, 620, 624, 624, 626)),
    (1.40, -6.715, 626, (698, 629, 594, 606, 627, 630)),
    (1.50, -6.760, 627, (704, 624, 584, 594, 627, 630)),
    (1.70, -6.790, 622, (702, 617, 575, 580, 621, 620)),
    (1.90, -6.830, 611, (692, 612, 581, 586, 614, 617)),
    (2.10, -6.885, 610, (692, 614, 596, 610, 629, 631)),
    (2.30, -6.880, 605, (703, 628, 612, 630, 646, 640)),
    (2.50, -6.900, 610, (710, 644, 622, 646, 668, 652)),
    (2.60, -6.970, 620, (714, 654, 638, 660, 676, 650)),
    (2.80, -6.985, 636, (735, 682, 678, 712, 690, 650)),
    (3.00, -6.975, 650, (756, 712, 706, 744, 718, 664)),
    (3.10, -6.980, 664, (764, 722, 718, 752, 727, 682)),
    (3.20, -6.985, 674, (764, 730, 723, 748, 724, 692)),
    (3.30, -7.050, 690, (752, 727, 718, 732, 716)),
    (3.39, -7.130, 698, (734, 714, 704, 712)),
    (3.43, -7.240, 698, (722, 706)),
)
_SLAB_THICK = 0.08
_IN_THE_WALL, _AT_THE_WALL = -7.60, -7.557
# Mortar goes on up to the wall by this much from the first of these places. That far the corner is
# dark, and above it is the white of the wall.
_COVE = 0.05
_SLAB_POINTS = 10  # of its top, from the wall to the rim
# How much growth lies on it, along y: near the wall, and from x -7.1 to the edge, whose front half
# is beige in the scan. The rest of it is a warm brown, so dust lies on all of it, and the more the
# more growth there is.
_SLAB_GROWTH = (1.0, 0.68, 0.16), (1.75, 0.70, 0.22), (2.1, 0.72, 0.62), (3.43, 0.74, 0.72)
_SLAB_DUST = (0.1, 0.7), (0.55, 1.0)  # at so much growth so much dust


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
    slab = made(_slab(np.random.default_rng(233)), Material.CEMENT)
    x, y, _ = np.array([corner.co for corner in slab.data.vertices]).T
    at, near, far = np.array(_SLAB_GROWTH).T
    growth = np.interp(x, [-7.25, -7.1], [0, 1])
    growth = (1 - growth) * np.interp(y, at, near) + growth * np.interp(y, at, far)
    attributes.write(slab.data, stone.GROWTH, "FLOAT", "POINT", growth)
    dust = np.interp(growth, *_SLAB_DUST)
    attributes.write(slab.data, stone.DUST, "FLOAT", "POINT", dust)
    site.add(slab, "Slab beside the left bell chamber", entry=233, seen="seen")


def _slab(chance: np.random.Generator) -> Shape:
    """It was cast by hand: its rim is round and wavers by some millimetres."""
    rings = []
    for y, edge, at_edge, heights in _SLAB:
        edge += chance.normal(0, 0.004)
        measured = [_AT_THE_WALL, *_ACROSS_SLAB[: len(heights)], edge]
        height = 13 + np.array([heights[0] + 1000 * _COVE, *heights, at_edge]) / 1000
        top = np.linspace(_AT_THE_WALL, edge - 0.03, _SLAB_POINTS)
        x = np.array([_IN_THE_WALL, *top, edge - 0.008, edge, edge - 0.012, _IN_THE_WALL])
        z = np.interp(x, measured, height)
        z[1:-2] += chance.normal(0, 0.0015, _SLAB_POINTS + 2)
        z[-4] -= 0.010
        z[-3] -= 0.035
        z[-2:] = height[-1] - _SLAB_THICK, height.min() - _SLAB_THICK
        rings.append(np.stack([x, np.full(len(x), y), z], axis=1))
    return lofted("Slab", rings)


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
    x, (along, *measured) = np.array(shelf.beside), np.array(shelf.fillet).T
    rings = []
    for y in np.linspace(*_FILLET, 14):
        ground = float(shelf.roof.at(x[0], y))
        height = [ground + np.interp(y, along, up) + chance.normal(0, 0.004) for up in measured]
        side = x + chance.normal(0, 0.006, len(x))
        at = np.array([*side, side[-1], side[0]])
        z = np.array([*height, ground - _DOWN * 2, ground - _DOWN * 2])
        rings.append(np.stack([at, np.full(len(at), y), z], axis=1))
    return lofted("Fillet", rings)


def _strip(shelf: Shelf, chance: np.random.Generator) -> Shape:
    first, last = shelf.strip
    before, up = np.array(_STRIP).T
    at, higher, behind = np.array(shelf.swells).T
    rings = []
    for x in np.linspace(first, last, 22):
        y = shelf.foot - before + chance.normal(0, 0.005, len(before))
        full = min(1.0, 0.25 + 3 * abs(x - first))
        more = np.interp(x, at, higher)
        over = np.where(up > 0, up * full + more + chance.normal(0, 0.006, len(up)), up)
        z = shelf.roof.at(np.full(len(y), x), y) + over
        y[1:-1] += np.interp(x, at, behind) * (up[1:-1] < up.max())
        rings.append(np.stack([np.full(len(y), x), y, z], axis=1))
    return lofted("Strip", rings)
