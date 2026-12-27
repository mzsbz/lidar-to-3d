"""The back wall of the nave over the rear wing, with its cover and the slatted opening. Runs in
Blender only.

Entries 83, 114 and 115 of the parts list, and the marks on them: 118, 203, 212 and 213.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, cracks, stone, traced, worn_plaster
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.runs import Edge, bodies, places, starts
from rebuild.church.kit.walls import coated, upright, wall
from rebuild.church.nave import dirt, middle
from rebuild.church.nave.walls import corner
from rebuild.for_blender import attributes
from rebuild.for_blender.nodes import srgb
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

_FOOT = 0.5  # below the ground
_INSIDE = 31.84  # its inner side, hidden in the cover
_LEVELS = (0.5, 2.0, 4.0, 6.0, 8.0, 9.5, 10.7)  # the last one is inside the corner blocks
_UP = 0.06  # how far the wall goes up inside its cover
_ENDS = (-10.54, 10.65)  # of the cover, inside the corner blocks
_SOFT = 0.004
_CELL = 0.13  # small enough for soft tones
_BEHIND = ((45, 0),)  # how the cover goes on inside the wall, below its first corner

# How much dirt lies on the cover, from 0 to 1, as in `dirt.shares`: metres below its lip, and the
# share there. Its moulding has 0.17 to 0.55 times the light of the clean corner blocks beside it.
# Its top is pale. Its inner side is black where the sun reaches it, and only its upper rim is grey.
_DIRT = ((-0.18, 0.55), (-0.14, 0.54), (-0.10, 0.52), (-0.05, 0.48), (0.0, 0.42))
_GROOVE = 0.08  # its grooves are hardly darker than the rest
_TOP_DIRT = (0.25, 0.22, 0.3, 0.34, 0.42, 0.5)
_INNER = 0.97
# More at the end beside the left corner block, and in the middle of the right half.
_ALONG = (
    (-10.5, 0.02),
    (-7, 0.0),
    (-3, 0.08),
    (0, 0.0),
    (4, 0.06),
    (8, 0.1),
    (9.6, 0.25),
    (10.6, 0.3),
)

# The slats: the height of the outer lower edge of each. From there they rise inwards.
_SLATS = (13.965, 14.24, 14.515, 14.77)
_SLAT = 0.31  # how high each reaches, behind the foot of the next one
_OUT, _IN = 31.903, 31.855  # its lower edge and its upper one, along y
_THICK = 0.018
_BOX = (31.70, 31.845)  # the dark box behind them
_BOARD = 0.03
_WEATHERED = {"tint_hue": 1.0, "tint_light": -1.5}  # a dark grey, as in plaster.Tint


def build(site: Site) -> Any:
    """The wall. Its cover gets its marks here."""
    left = [(corner(-1, z), z) for z in _LEVELS]
    right = [(corner(1, z), z) for z in _LEVELS]
    rows = [row[0] for row in middle.COVER.rows if _ENDS[0] < row[0] < _ENDS[1]]
    tops = [
        (x, float(middle.COVER.corners([x])[0, 0, 1]) + _UP) for x in (_ENDS[0], *rows, _ENDS[1])
    ]
    outline = [*right, *reversed(tops), *reversed(left)]
    soft = [*(_SOFT for _ in right), *(0 for _ in tops), *(_SOFT for _ in left)]
    x0, x1, z0, z1 = middle.OPENING
    hole = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    shape = wall("Wall", Side.BACK, middle.FACE, outline, _INSIDE, [hole], soft=soft, cell=_CELL)
    thing = upright(shape, Side.BACK, Material.RED_PLASTER)
    site.add(thing, "Back wall of the nave", entry=83, seen="seen")
    _slats(site)
    _cover(site)
    return thing


def _cover(site: Site) -> None:
    edge = Edge(Side.BACK, middle.COVER, middle.COVER_TOP, _BEHIND)
    (shape,) = bodies(
        "Cover",
        [edge],
        [places(middle.COVER, *_ENDS, also=[row[0] for row in middle.COVER_TOP.rows])],
    )
    *_, top, foot, count = starts([edge])
    white = Material.WHITE_PLASTER
    cover = coated(shape, count, (white, 0), (Material.CEMENT, top - 1), (white, foot))
    inner = (_INNER,) * (len(edge.top) - len(_TOP_DIRT))
    dirt.along(cover, dirt.shares(edge, _DIRT, (*_TOP_DIRT, *inner), _GROOVE), 0, 114, _ALONG)
    site.add(cover, "Cover of the nave's back wall", entry=114, seen="seen")
    files = ["nave-back-cover", "nave-back-cover-inside"]
    dark = cracks.material("Joint in the cover", srgb(86, 77, 72))
    traced.put(site, [cover], files, {114: [cover]}, dark)


def _slats(site: Site) -> None:
    """Grey boards, or thin slabs, that lie over each other, and behind them a dark box."""
    x0, x1, z0, z1 = middle.OPENING
    x0, x1 = x0 - 0.01, x1 + 0.01
    slats = []
    for z in _SLATS:
        lean = np.array([_IN - _OUT, _SLAT])
        across = np.array([-lean[1], lean[0]]) / np.linalg.norm(lean) * _THICK
        foot = np.array([_OUT, z])
        slats.append(
            _board("Slat", x0, x1, [foot, foot + lean, foot + lean + across, foot + across])
        )
    thing = made(joined("Slats", slats), Material.CEMENT)
    thing.data.materials[0] = worn_plaster.bare()
    for name, value in _WEATHERED.items():
        values = np.full(len(thing.data.vertices), value)
        attributes.write(thing.data, name, "FLOAT", "POINT", values)
    site.add(thing, "Slats in the opening of the back wall", entry=115, seen="partly seen")

    inner, outer = _BOX
    x0, x1, z0, z1 = x0 - _BOARD, x1 + _BOARD, z0 - 0.01, z1 + 0.01
    deep = [(inner, outer), (inner, outer), (inner, outer), (inner, outer), (inner, inner + _BOARD)]
    flat = [
        (x0, x1, z0 - _BOARD, z0), (x0, x1, z1, z1 + _BOARD), (x0, x0 + _BOARD, z0, z1),
        (x1 - _BOARD, x1, z0, z1), (x0 + _BOARD, x1 - _BOARD, z0, z1),
    ]  # fmt: skip
    boards = [
        _board("Board", a, b, [(near, low), (near, high), (far, high), (far, low)])
        for (a, b, low, high), (near, far) in zip(flat, deep, strict=True)
    ]
    box = made(joined("Box", boards), Material.CEMENT)
    shares = np.ones(len(box.data.vertices))
    attributes.write(box.data, stone.GROWTH, "FLOAT", "POINT", shares)
    site.add(box, "Dark box behind the slats", entry=115, parent=thing, seen="invented")


def _board(name: str, start: float, end: float, corners: Sequence[Any]) -> Shape:
    """A straight piece along x. Its `corners` are y and z."""
    return lofted(name, [np.array([(x, *corner) for corner in corners]) for x in (start, end)])
