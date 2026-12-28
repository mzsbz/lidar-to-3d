"""The white railings of the ramp and the blue handrails of the stairs behind the church.

Entries 177 and 186 of the parts list. Runs in Blender only. Measured in the scan's points with 600
and 1000 pixels for each metre.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.objects import joined, made
from rebuild.church.surroundings import levels
from rebuild.for_blender.site import Site
from rebuild.shapes import Place, lofted, tube
from rebuild.volumes import Shape

type Line = Sequence[tuple[float, float]]  # y and z

_RAIL, _POST = 0.0165, 0.0145
# Of each railing: the x of its upper rail along y, its two rails, and its posts as y, z where the
# concrete is, and x there.
_RAILINGS = (
    (
        ((3.76, 12.930), (4.4, 12.924), (5.4, 12.912), (6.2, 12.897), (6.81, 12.876)),
        ((3.762, 1.692), (3.93, 1.757), (4.06, 1.803), (4.17, 1.828), (4.30, 1.838), (5.20, 1.841),
         (6.20, 1.842), (6.33, 1.832), (6.48, 1.797), (6.64, 1.745), (6.805, 1.687)),
        ((3.757, 1.295), (3.93, 1.352), (4.06, 1.392), (4.17, 1.405), (4.30, 1.407), (5.20, 1.408),
         (6.20, 1.408), (6.32, 1.392), (6.46, 1.342), (6.62, 1.268), (6.78, 1.188)),
        ((4.35, 0.937, 12.905), (6.22, 0.953, 12.886)),
    ),
    (
        ((6.90, 11.932), (7.9, 11.928), (9.0, 11.923), (9.97, 11.916)),
        ((6.908, 1.932), (7.117, 1.983), (7.283, 2.028), (7.383, 2.055), (7.503, 2.063),
         (8.367, 2.068), (9.117, 2.080), (9.367, 2.083), (9.533, 2.070), (9.633, 2.045),
         (9.783, 1.985), (9.970, 1.905)),
        ((6.872, 1.510), (7.117, 1.567), (7.283, 1.608), (7.40, 1.623), (7.51, 1.625),
         (8.367, 1.630), (9.117, 1.640), (9.367, 1.643), (9.50, 1.630), (9.60, 1.600),
         (9.783, 1.525), (9.942, 1.462)),
        ((7.507, 1.200, 11.921), (9.368, 1.212, 11.914)),
    ),
)  # fmt: skip

# The left handrail. Seen are its front post, both rails up to 25 cm behind it, and a row of points
# along the front of its back post, whose top lies on the line on which the upper rail rises.
_HAND, _LOWER, _STANDS = 0.0205, 0.015, 0.0215  # the radii of its rails and posts
_BLUE_X = -11.558
_FRONT, _BEHIND = (51.826, 51.778), 54.95  # y: the front post at its foot and top, and the back one
_START = 51.573
_OVER = 0.20  # how far its upper rail reaches beyond the back post. As in front, and not seen
_RISES = 0.2333  # for each metre
_AT, _UPPER, _UNDER = 51.80, 3.4527, 2.974  # how high both rails are at this y
_SUNK = 0.05


def build(site: Site) -> None:
    for number, (across, upper, lower, posts) in enumerate(_RAILINGS, 1):
        y, x = np.array(across).T
        # Its posts lean out a little, so the lower rail is 1 cm further in.
        bars = [
            _bar([(float(np.interp(at, y, x)) - inwards, at, z) for at, z in rail], _RAIL)
            for rail, inwards in ((upper, 0.0), (lower, 0.01))
        ]
        for at, foot, there in posts:
            top = float(np.interp(at, *np.array(upper).T))
            line = [(there, at, foot - _SUNK), (float(np.interp(at, y, x)), at, top)]
            bars.append(_bar(line, _POST))
        railing = made(joined("Railing", bars), Material.PAINTED_METAL)
        site.add(railing, f"White railing {number} of the ramp", entry=177, seen="seen")
    mortar = []
    for name, treads, move, seen in (
        ("left", levels.TREADS_LEFT, (0.0, 0.0), "seen"),
        # The right one is seen in a few points only, so it is the left one, moved as its stairs.
        ("right", levels.TREADS_RIGHT, (23.06, 0.09), "partly seen"),
    ):
        bars, collars = _handrail(treads, move)
        rail = made(joined("Handrail", bars), Material.BLUE_METAL)
        site.add(rail, f"Blue handrail of the {name} stairs", entry=186, seen=seen)
        mortar.append((name, made(joined("Mortar", collars), Material.CEMENT), rail))
    for name, collars, rail in mortar:
        site.add(collars, f"Mortar of the {name} handrail", seen="invented", parent=rail)


def _handrail(treads: levels.Treads, move: tuple[float, float]) -> tuple[list[Shape], list[Shape]]:
    """Its bars, and the mortar at the feet of its two posts."""
    aside, back = move
    up = treads[0][1] - levels.TREADS_LEFT[0][1]
    x = _BLUE_X + aside

    def rail(start: float, end: float, at: float, radius: float) -> Shape:
        return _bar([(x, y + back, at + up + _RISES * (y - _AT)) for y in (start, end)], radius)

    foot_y, top_y = _FRONT
    bars = [
        rail(_START, _BEHIND + _OVER, _UPPER, _HAND),
        rail(top_y + 0.02, _BEHIND, _UNDER, _LOWER),
    ]
    collars = []
    for foot, top in ((foot_y, top_y), (_BEHIND, _BEHIND)):
        high = float(levels.tread(treads, np.array([foot + back]))[0])
        line = [
            (x - 0.006, foot + back, high - _SUNK),
            (x, top + back, _UPPER + up + _RISES * (top - _AT)),
        ]
        bars.append(_bar(line, _STANDS))
        collars.append(_collar(x - 0.006, foot + back, high))
    return bars, collars


def _bar(line: Sequence[Place], radius: float) -> Shape:
    return tube("Bar", line, radius, 16)


def _collar(x: float, y: float, z: float) -> Shape:
    """The mortar with which a post was set. It is seen as some crumbs around the front one."""
    turn = 2 * np.pi * np.arange(16) / 16
    uneven = 1 + 0.18 * np.sin(2 * turn + 40 * y) + 0.10 * np.sin(5 * turn + 7 * x)
    rings = [
        np.column_stack([x + wide * uneven * np.cos(turn), y + wide * uneven * np.sin(turn),
                         np.full(16, z + high)])
        for wide, high in ((0.048, -0.02), (0.044, 0.004), (0.033, 0.011), (0.020, 0.013))
    ]  # fmt: skip
    return lofted("Collar", rings)
