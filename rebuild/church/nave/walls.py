"""The two long walls of the nave with their openings, and the bands at their foot.

Entries 81, 82 and 84 of the parts list. Each side has its own numbers in `left.py` and
`right.py`. Runs in Blender only.
"""

from collections.abc import Sequence
from types import ModuleType
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.relief import Pair
from rebuild.church.kit.walls import behind, upright, wall
from rebuild.church.nave import left, middle, right, right_openings, small
from rebuild.church.nave.openings import holes
from rebuild.for_blender.site import Site
from rebuild.views import Side

SIDES: tuple[tuple[Side, ModuleType, int], ...] = ((Side.LEFT, left, -1), (Side.RIGHT, right, 1))
START = 4.25  # inside the towers, whose backs lie between 4.38 and 4.51

_NUMBERS = {Side.LEFT: 81, Side.RIGHT: 82}
_FOOT = 0.5  # below the ground
_INSIDE = 10.3  # how far from the middle the inner side of the long walls is
_LEVELS = (0.5, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)  # where the corners at the back are measured
_BEHIND = 0.003  # a side wall ends so far before the face of the back wall, which goes on over it
_BESIDE = 0.012  # and the back wall ends so far before the face of the side wall
_SOFT = 0.006  # the radius of their corners
_CELL = 0.13  # small enough for soft tones
_BAND_INSIDE = 10.7
_BAND_SOFT = 0.012
_BAND_END = 9.95  # around the corner it goes on into the raised strip of the rear wing


def build(site: Site) -> dict[Side, tuple[Any, list[Any]]]:
    """Each wall and the bands at its foot."""
    built = {}
    for side, own, sign in SIDES:
        top = float(own.CORNICE.corners([18.0])[0, [0, -1], 1].mean())  # inside the cornice
        levels = [z for z in _LEVELS if z < top - 0.3] + [top]
        edge = [(float(middle.FACE.at(sign * 10.9, z)) - _BEHIND, z) for z in levels]
        outline = [(START, _FOOT), *edge, (START, top)]
        soft = [0, *(_SOFT for _ in edge), 0]
        shape = wall(
            "Wall", side, own.FACE, outline, _INSIDE, _openings(side), soft=soft, cell=_CELL
        )
        shape = behind(shape, Side.BACK, middle.FACE, _BEHIND)
        thing = upright(shape, side, Material.RED_PLASTER)
        site.add(thing, f"Nave wall, {side}", entry=_NUMBERS[side], seen="seen")
        bands, around = _bands(side, own, sign)
        for i, band in enumerate(bands, 1):
            site.add(band, f"Foot band of the nave, {side} {i}", entry=84, seen="seen")
        site.add(around, f"Foot band of the nave around the corner, {side}", parent=bands[-1])
        built[side] = thing, bands
    return built


def corner(sign: int, z: float) -> float:
    """How far from the middle the back wall ends, just inside the face of the side wall."""
    own = left if sign < 0 else right
    return sign * (float(own.FACE.at(float(middle.FACE.at(sign * 10.9, z)), z)) - _BESIDE)


def _openings(side: Side) -> list[list[Pair]]:
    if side is Side.RIGHT:
        own = right_openings
        return [*holes(own.WINDOWS, own.DOORS, own.ROUND_WINDOW), *small.mouth_holes(own.MOUTHS)]
    own = left  # rough holes, until its windows and doors are built
    windows = [[(a, z), (b, z), (b, there), (a, here)] for a, b, z, here, there in own.WINDOWS]
    doors = []
    for at, half, foot, springing in own.DOORS:
        arch = [(at + half * np.cos(a), springing + half * np.sin(a)) for a in _angles(0, 180, 24)]
        doors.append([(at - half, foot), (at + half, foot), *arch])
    at, z, radius = own.ROUND_WINDOW
    ring = [(at + radius * np.cos(a), z + radius * np.sin(a)) for a in _angles(0, 360, 48)[:-1]]
    return [*windows, *doors, ring]


def _angles(first: float, last: float, count: int) -> np.ndarray:
    return np.radians(np.linspace(first, last, count + 1))


def _bands(side: Side, own: ModuleType, sign: int) -> tuple[list[Any], Any]:
    """They stand out a little, and stop at the doors. The last one goes on around the corner, and
    that piece comes on its own."""
    along, high = zip(*own.BAND_TOP, strict=True)
    things, around = [], None
    for start, end in own.BANDS:
        is_last = (start, end) == own.BANDS[-1]
        end = own.BAND_BACK - _BEHIND if is_last else end
        between = [y for y in along if start + 0.1 < y < end - 0.1]
        tops = [(float(y), float(np.interp(y, along, high))) for y in (start, *between, end)]
        outline = [(start, _FOOT), (end, _FOOT), *reversed(tops)]
        soft = [0, 0, *(_BAND_SOFT for _ in tops)]
        name = "Band"
        mouths = right_openings.MOUTHS if side is Side.RIGHT else ()
        inside = small.mouth_holes([mouth for mouth in mouths if start < mouth.along < end])
        shape = wall(name, side, own.BAND, outline, _BAND_INSIDE, inside, soft=soft, cell=_CELL)
        if is_last:
            out = sign * (float(own.BAND.at(end, 1.8)) - _BESIDE)
            back = _sorted([(x, z) for x in (_BAND_END * sign, out) for z in (_FOOT, high[-1])])
            flat = Face(-12.0, 0.0, (24.0, 3.0), [[round(own.BAND_BACK * 1000)] * 2] * 2)
            soft = [0, 0, _BAND_SOFT, _BAND_SOFT]
            turned = wall(name, Side.BACK, flat, back, own.BAND_BACK - 0.3, soft=soft, cell=_CELL)
            around = upright(turned, Side.BACK, Material.RED_PLASTER)
        things.append(upright(shape, side, Material.RED_PLASTER))
    return things, around


def _sorted(box: Sequence[Pair]) -> list[Pair]:
    """Four corners from the lower left one on, against the clock."""
    (x0, z0), (x1, z1) = np.min(box, axis=0).tolist(), np.max(box, axis=0).tolist()
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
