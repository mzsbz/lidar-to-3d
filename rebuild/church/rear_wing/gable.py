"""The top of the back wall: its moulding, its cover, the upper corner blocks, and the piece with
two scrolls that carries the cross.

Entries 148, 152 and 153 of the parts list. The moulding goes around both blocks as their cap, and
then rises to the ridge. Runs in Blender only.

The scan from the air saw the cover and the piece on top all around, and that from the ground their
back. Both agree in x and z, but in y the air is 10 cm behind. So the thickness is from the air, and
the place from the ground. The growth on it is so dark that no lines of the scrolls can be seen, and
none are made.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit.dirt import along, by_height, shares
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Pair
from rebuild.church.kit.runs import Edge, Run, block, bodies, places, starts
from rebuild.church.kit.walls import coated, wall
from rebuild.church.rear_wing import dirt, left, middle, right
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

_CUT = 4  # the corner of the profile where the moulding ends and the cover on it begins
_INTO = ((250, 0),)
_BELOW = ((120, 0),)
_UNDER, _SIDE_UNDER = ((400, -20),), ((252, -20),)  # the cover's underside, inside the moulding
_START = {Side.RIGHT: 47.140, Side.LEFT: 47.134}  # the front of the caps, as the ground saw it
_AROUND, _CORNER = 49.0, 5.5
_BLOCK = (11300, 11400, 11500, 11650, 11800, 11950)  # from inside the cornice to inside the cap
_PROUD = 0.01  # The scan does not show how far a block stands out of the wall at the back.
# The mortar around the foot of a block: how far it reaches out, and how high over the cornice.
_MORTAR = ((60, 0), (36, 45), (0, 115))

# The upper line of each scroll, from its foot to the middle: x and z. Points from the ground lie on
# the steep part of the left one, and all others come from the air.
_SCROLLS: tuple[Sequence[Pair], ...] = (
    (
        (-1.225, 13.505), (-1.205, 13.548), (-1.160, 13.590), (-1.115, 13.635), (-1.060, 13.680),
        (-0.985, 13.710), (-0.910, 13.740), (-0.835, 13.783), (-0.775, 13.832), (-0.725, 13.885),
        (-0.680, 13.938), (-0.646, 13.988), (-0.612, 14.040), (-0.574, 14.092), (-0.530, 14.143),
        (-0.485, 14.188), (-0.435, 14.222), (-0.375, 14.242), (-0.310, 14.242), (-0.250, 14.228),
        (-0.200, 14.215), (-0.080, 14.205),
    ),
    (
        (1.240, 13.505), (1.218, 13.550), (1.175, 13.590), (1.125, 13.635), (1.065, 13.680),
        (0.990, 13.708), (0.930, 13.732), (0.875, 13.770), (0.825, 13.818), (0.778, 13.872),
        (0.735, 13.932), (0.698, 13.988), (0.660, 14.046), (0.615, 14.105), (0.565, 14.160),
        (0.510, 14.204), (0.455, 14.232), (0.390, 14.238), (0.320, 14.230), (0.270, 14.222),
        (0.225, 14.212), (0.120, 14.205),
    ),
)  # fmt: skip
_BACK, _FRONT = 47.600, 47.268  # of the scrolls
_IN_COVER = 0.05  # how far below the lip of the cover they begin
# The block between them, with a cap: half as wide, and how high. The ground saw the hollow below
# the edge of the cap from behind, and the air that its top slopes to all four sides.
_MIDDLE = (0.022, 47.440)
_POST = (
    (0.152, 13.90), (0.152, 14.075), (0.156, 14.110), (0.166, 14.150), (0.181, 14.190),
    (0.193, 14.220), (0.199, 14.232), (0.197, 14.246), (0.184, 14.256), (0.132, 14.290),
    (0.066, 14.364), (0.050, 14.384),
)  # fmt: skip
_ROUND = 0.030  # how far its corners are cut off
_CELL, _SOFT = 0.06, 0.022


def build(site: Site) -> None:
    white, cement = Material.WHITE_PLASTER, Material.CEMENT
    runs = [_side(right), middle.GABLE, _side(left)]
    sides = (Side.RIGHT, Side.BACK, Side.LEFT)
    also = [row[0] for row in dirt.GABLE_ROWS]
    rising = places(middle.GABLE, _CORNER, -_CORNER, also=also)
    at = [[_START[Side.RIGHT], _AROUND], rising, [_AROUND, _START[Side.LEFT]]]
    last = len(middle.GABLE.pieces) - 1
    edges = [Edge(s, r.part(0, _CUT), _INTO, _BELOW) for s, r in zip(sides, runs, strict=True)]
    mouldings = [made(shape, white) for shape in bodies("Moulding", edges, at)]
    axes = {Side.RIGHT: 1, Side.BACK: 0, Side.LEFT: 1}
    *_, top, _, _ = starts(edges)
    for i, (side, thing) in enumerate(zip(sides, mouldings, strict=True)):
        points = shares(edges[i], dirt.GABLE[side], (0.5,), 0.05, edges)
        if side is Side.BACK:
            points = _as_read(thing, points, top - 1, (3, 4))
        along(thing, points, axes[side], 1520 + i)
    tops = middle.GABLE_SIDE_TOP, middle.GABLE_TOP, middle.GABLE_SIDE_TOP
    unders = _SIDE_UNDER, _UNDER, _SIDE_UNDER
    edges = [
        Edge(s, r.part(_CUT, last), top, under)
        for s, r, top, under in zip(sides, runs, tops, unders, strict=True)
    ]
    *_, top, _, count = starts(edges)
    covers = [
        coated(shape, count, (white, 0), (cement, top - 1)) for shape in bodies("Cover", edges, at)
    ]
    for i, (side, thing) in enumerate(zip(sides, covers, strict=True)):
        points = shares(edges[i], dirt.GABLE_COVER[side], dirt.GABLE_TOP, 0.05, edges)
        if side is Side.BACK:
            points = _as_read(thing, points, top - 1, (1, 2))
        along(thing, points, axes[side], 1530 + i)

    for side, own, moulding, cover in (
        (Side.RIGHT, right, mouldings[0], covers[0]),
        (Side.LEFT, left, mouldings[2], covers[2]),
    ):
        name = f"Upper corner block of the rear wing, {side}"
        x0, y0, x1, _ = own.UPPER_BLOCK
        back = float(middle.FACE.at((x0 + x1) / 2, 11.5)) + _PROUD
        plan = (x0, y0, x1, back)
        thing = made(block("Block", plan, [(0, z) for z in _BLOCK]), white)
        by_height(thing, dirt.UPPER_BLOCK, np.ones(4), 0.3)
        site.add(thing, name, entry=148, seen="seen")
        site.add(moulding, f"{name}, moulding", parent=thing)
        site.add(cover, f"{name}, cover", parent=thing)
        lip = float(middle.CORNICE.corners([(x0 + x1) / 2])[0, -1, 1]) * 1000
        foot = made(block("Mortar", plan, [(out, lip + up) for out, up in _MORTAR]), cement)
        by_height(foot, ((-1, dirt.UPPER_MORTAR), (0, dirt.UPPER_MORTAR)), np.ones(4), 0.5)
        site.add(foot, f"{name}, mortar at its foot", parent=thing)

    site.add(mouldings[1], "Moulding of the back gable", entry=152, seen="seen")
    site.add(covers[1], "Cover of the back gable", entry=153, seen="seen")
    for i, name in enumerate(("left", "right")):
        thing = made(_scroll(_SCROLLS[i]), cement)
        _darken(thing, _SCROLLS[i][0][0])
        site.add(thing, f"Scroll on the back gable, {name}", seen="partly seen", parent=covers[1])
    thing = made(_post(), cement, soft=0.006)
    _darken(thing)
    name = "Block for the cross on the back gable"
    site.add(thing, name, seen="partly seen", parent=covers[1])


def _as_read(
    thing: Any, points: Sequence[float], lip: int, columns: tuple[int, int]
) -> Sequence[float]:
    """The dirt at every corner, where it was read along the slopes: on the lip and below it."""
    x = np.array([corner.co.x for corner in thing.data.vertices])
    rows = np.array(dirt.GABLE_ROWS).T
    edge, below = (np.interp(x, rows[0], rows[column]) for column in columns)
    point = np.tile(np.arange(len(points)), len(x) // len(points))
    found = np.where(point < lip - 1, below, np.array(points)[point])
    return np.where((point == lip - 1) | (point == lip), edge, found).tolist()


def _scroll(line: Sequence[Pair]) -> Shape:
    """An upright piece whose upper edge follows this line, and which begins inside the cover."""
    ends = [line[0][0], *(x for x, _ in line[4::4]), line[-1][0]]
    lips = middle.GABLE.corners(ends)[:, -1, 1] - _IN_COVER
    foot = list(zip(ends, lips.tolist(), strict=True))
    outline = [*foot, *reversed(line)] if line[0][0] < 0 else [*reversed(foot), *line]
    soft = [*(0.0 for _ in foot), *(_SOFT for _ in line)]
    flat = Face(-2.0, 13.0, (4.0, 2.0), [[round(_BACK * 1000)] * 2] * 2)
    return wall("Scroll", Side.BACK, flat, outline, _FRONT, soft=soft, cell=_CELL)


def _post() -> Shape:
    """Square, with its corners cut off."""
    x, y = _MIDDLE
    rings = []
    for half, z in _POST:
        cut = min(_ROUND, half * 0.35)
        ends = [(half, half - cut), (half - cut, half), (cut - half, half), (-half, half - cut)]
        ends += [(-a, -b) for a, b in ends]
        rings.append(np.array([(x + a, y + b, z) for a, b in ends]))
    return lofted("Post", rings)


def _darken(thing: Any, foot: float = 0.0) -> None:
    """Black at its sides and at both ends, and bare only where rain washes its highest places."""
    mesh = thing.data
    found = np.zeros(len(mesh.vertices))
    for i, corner in enumerate(mesh.vertices):
        x, _, z = corner.co
        up = max(0.0, corner.normal.z)
        crest = np.clip((z - 14.17) / 0.06, 0, 1) if foot else np.clip((z - 14.25) / 0.1, 0, 1)
        share = 0.88 - (0.30 + (0.24 if foot else 0.05) * crest) * up
        share += 0.35 * np.clip(1 - abs(x - foot) / 0.09, 0, 1) if foot else 0.0  # the joint
        share += 0.35 * np.clip(1 - abs(abs(x - _MIDDLE[0]) - 0.21) / 0.05, 0, 1)
        found[i] = np.clip(share, 0, 1)
    attributes.write(mesh, stone.GROWTH, "FLOAT", "POINT", found)


def _side(own) -> Run:
    """The same moulding on the side of a block, where it is level."""
    return Run(middle.GABLE.pieces, ((47.3, *(v for point in own.GABLE_SIDE for v in point)),))
