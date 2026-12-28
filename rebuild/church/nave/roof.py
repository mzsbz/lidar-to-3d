"""The tiled roof of the nave, its ridge and what lies on it. Runs in Blender only.

Entries 108, 109, 112 and 113 of the parts list. Behind the towers each slope goes down to the low
wall. Between the bell chambers it is shorter and ends inside their walls, so it is a slope of its
own there, whose courses go on.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.roofs import LONG, WIDE, Courses, Single, tiled_roof
from rebuild.church.nave import dirt, roof_heights
from rebuild.church.volumes import NAVE_RIDGE, NAVE_RIDGE_AT
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Place = tuple[float, float, float]
type Pair = tuple[float, float]

EAVES = {Side.LEFT: -10.545, Side.RIGHT: 10.53}  # where the lowest tiles end
_START, _CHAMBERS, _END = 0.84, 4.0, 31.86  # at the gable, behind the bell chambers, at the back
# The right slope begins and ends a little further to the front, so that its rows lie where the
# photos show them. There the sunny side of a row lies 4.5 cm before its top.
_ASIDE = {Side.LEFT: 0.0, Side.RIGHT: -0.06}
_SIDES = Side.LEFT, Side.LEFT, Side.RIGHT, Side.RIGHT  # of the four slopes
_SHORTER = 8  # courses that the bell chambers take away
# How far the courses lie apart, along x, and the x of the one next to the ridge at places of y.
# The scan's points show no end of a tile. But their mean falls by 1 cm along each tile, and in
# stripes of 1.6 m, with some 20,000 points each, the outer and the inner half of a slope place the
# ends within 2 cm of each other.
_COURSES = {
    Side.LEFT: (
        0.3295,
        (
            (1.45, -0.077), (2.65, -0.091), (3.85, -0.1), (4.45, -0.125), (5.05, -0.154),
            (6, -0.167), (7.3, -0.19), (10, -0.198), (12.5, -0.207), (15, -0.23), (19, -0.238),
            (22, -0.257), (26, -0.258), (28, -0.266), (30.6, -0.278),
        ),
    ),
    Side.RIGHT: (
        0.325,
        (
            (1.45, 0.017), (2.65, 0.023), (3.85, 0.034), (5.05, 0.042), (6, 0.052), (7.3, 0.082),
            (8.6, 0.096), (10, 0.112), (11.5, 0.121), (14, 0.118), (16, 0.125), (19.5, 0.132),
            (24, 0.124), (27, 0.131), (28.7, 0.126), (30.6, 0.131),
        ),
    ),
}  # fmt: skip
_OVER = 0.02  # how far below the ridge's line the slopes meet. Its tiles rise 3 cm over that

# Tiles that differ from those around them in the photos of the sun, by x and y. The black ones lie
# beside the left tower.
_SINGLES = (
    *(
        Single(x, y, 0.65)
        for x, y in (
            (-8.99, 29.8), (-6.34, 25.75), (8.36, 9.0), (10.01, 11.8), (10.01, 10.2), (10.01, 9.8),
            (10.06, 19.5),
        )
    ),
    *(
        Single(x, y, -0.4)
        for x, y in (
            (-7.24, 8.16), (-8.25, 7.94), (-7.05, 6.72), (-7.2, 7.0), (-9.0, 5.8), (-7.2, 5.75),
            (-5.89, 5.35),
        )
    ),
)  # fmt: skip
# Between these y most of the lowest tiles on the right are dark with growth.
_DARK_EAVES = 26.4, 30.7
# Bluish white tiles, and how far each stands out of the roof. The two on the right lie one above
# the other.
_PANES = (-5.85, 1.75, 0.0), (-4.55, 3.17, 0.04), (4.75, 3.25, 0.0), (5.07, 3.25, 0.026)

# The white strip along the back wall: where its front edge lies at x and y, and how high each point
# of its section is over the mean of the tiles, by its distance from that edge. It goes on into the
# wall and into the tiles. Beyond a gap the last hollow before the wall is filled with the same
# white, up to the low wall. On the right the mortar is dark with growth.
_STRIPS = (
    (
        (
            (-6.79, 31.48), (-6.2, 31.455), (-5.6, 31.46), (-5.2, 31.43), (-4.4, 31.41),
            (-3.8, 31.40), (-3.4, 31.43), (-2.2, 31.425), (-1.0, 31.405), (-0.05, 31.42),
        ),
        (
            (0, -0.03), (0, -0.002), (0.04, 0.003), (0.08, 0.014), (0.12, 0.038), (0.16, 0.085),
            (0.20, 0.115), (0.24, 0.125),
        ),
    ),
    (
        ((-10.52, 31.69), (-9.4, 31.675), (-8.3, 31.655), (-7.33, 31.64)),
        ((0, -0.05), (0, -0.005), (0.02, 0.01), (0.05, 0.024), (0.09, 0.046)),
    ),
    (
        (
            (0.13, 31.51), (2.9, 31.505), (4.6, 31.50), (5.4, 31.515), (6.1, 31.52), (7.0, 31.53),
            (7.8, 31.54), (8.6, 31.54), (9.4, 31.53), (10.5, 31.47),
        ),
        (
            (0, -0.03), (0, -0.002), (0.04, 0.008), (0.08, 0.026), (0.12, 0.038), (0.16, 0.055),
            (0.20, 0.10), (0.24, 0.13),
        ),
    ),
)  # fmt: skip
_GROWN = 0.5  # how black the one on the right is
_STRIP_BACK = 31.85  # inside the wall
_STRIP_STEP = 0.25


def build(site: Site) -> Any:
    """Its tiles, below which others may hang."""
    heights = {Side.LEFT: roof_heights.LEFT, Side.RIGHT: roof_heights.RIGHT}
    slopes = [
        slope
        for side, face in heights.items()
        for slope in _slopes(EAVES[side], face, _ASIDE[side])
    ]
    courses = [_courses(slope, *_COURSES[side]) for side, slope in zip(_SIDES, slopes, strict=True)]
    sagging = [heights[side] for side in _SIDES]
    along = [_START, *(y for y, _ in NAVE_RIDGE if _START + 0.1 < y < _END - 0.1), _END]
    rows = np.array(NAVE_RIDGE)
    tops = np.interp(along, rows[:, 0], rows[:, 1]) - _OVER
    line = [(NAVE_RIDGE_AT, y, z) for y, z in zip(along, tops.tolist(), strict=True)]
    chance = np.random.default_rng(108)
    eaves = [
        Single(EAVES[Side.RIGHT] - 0.1, y, light)
        for y in np.arange(*_DARK_EAVES, WIDE).tolist()
        if (light := chance.uniform(-0.6, 0.1)) < -0.1
    ]
    singles = [*_SINGLES, *eaves]
    dark = [dirt.DARK_TILES[side] for side in _SIDES]
    roof = tiled_roof(slopes, line, 108, sagging, singles, _PANES, courses, dark)

    first, *others = roof.slopes
    site.add(first, "Roof of the nave, left", entry=108, seen="seen")
    for name, slope in zip(("left front", "right", "right front"), others, strict=True):
        site.add(slope, f"Roof of the nave, {name}", parent=first)
    assert roof.ridge is not None
    assert roof.mortar is not None
    site.add(roof.ridge, "Ridge of the nave's roof", entry=109, seen="seen")
    site.add(roof.mortar, "Ridge of the nave's roof, mortar", parent=roof.ridge)
    for i, pane in enumerate(roof.panes, 1):
        site.add(pane, f"Light tile of the nave's roof {i}", entry=112, seen="partly seen")
    white, end = (made(_strip(*of), Material.WHITE_PLASTER, soft=0.006) for of in _STRIPS[:2])
    site.add(white, "White strip at the back of the nave's roof", entry=113, seen="seen")
    site.add(end, "White strip at the back of the nave's roof, end", parent=white)
    dark = made(_strip(*_STRIPS[2]), Material.CEMENT, soft=0.006)
    growth = np.full(len(dark.data.vertices), _GROWN)
    attributes.write(dark.data, stone.GROWTH, "FLOAT", "POINT", growth)
    site.add(dark, "Dark mortar at the back of the nave's roof", parent=first)
    return first


def _strip(front: Sequence[Pair], section: Sequence[Pair]) -> Shape:
    at, edge = np.array(front).T
    behind, over = np.array([*section, (0, section[-1][1] + 0.01), (0, section[0][1])]).T
    chance = np.random.default_rng(113)
    count = round((at[-1] - at[0]) / _STRIP_STEP) + 1
    face = roof_heights.LEFT if at[0] < NAVE_RIDGE_AT else roof_heights.RIGHT
    rings = []
    for x in np.linspace(at[0], at[-1], count):
        y = np.interp(x, at, edge) + behind
        y[:4] += chance.normal(0, 0.003)
        y[-2:] = _STRIP_BACK
        up = over + chance.normal(0, 0.003, len(y))
        z = face.at(np.full(len(y), x), y) + up
        rings.append(np.stack([np.full(len(y), x), y, z], axis=1))
    return lofted("Strip", rings)


def _slopes(eaves: float, face: Face, aside: float) -> tuple[list[Place], list[Place]]:
    """The long one and the short one between the chambers, both in one plane."""
    start, chambers, end = (y + aside for y in (_START, _CHAMBERS, _END))
    y = np.linspace(chambers, end, 30)
    low, high = (float(face.at(np.full(30, x), y).mean()) for x in (eaves, NAVE_RIDGE_AT))
    courses = round(np.hypot(NAVE_RIDGE_AT - eaves, high - low) / LONG)
    share = _SHORTER / courses
    inner = eaves + share * (NAVE_RIDGE_AT - eaves), low + share * (high - low)
    ends = (chambers, end) if eaves > 0 else (end, chambers)  # the left one from outside first
    front = (start, chambers) if eaves > 0 else (chambers, start)
    top = (NAVE_RIDGE_AT, high)
    return _slope((eaves, low), top, ends), _slope(inner, top, front)


def _courses(slope: Sequence[Place], long: float, near: Sequence[Pair]) -> Courses:
    """The measured ones of a slope whose eaves run along y. `near` is their x beside the ridge."""
    left, right, top = (np.array(corner) for corner in slope[:3])
    slant = np.linalg.norm(top - right) / abs(top[0] - right[0])
    y, x = np.array(near).T
    down = np.sign(left[0])
    # From the eaves up to the second course, but no less than half a tile.
    second = down * (left[0] - x)
    second -= long * np.floor(second.min() / long - 0.5)
    along = (y - left[1]) * np.sign(right[1] - left[1])
    turn = np.argsort(along)
    return Courses(long * slant, list(zip(along[turn], (second * slant)[turn], strict=True)))


def _slope(foot: tuple[float, float], top: tuple[float, float], ends: tuple[float, float]):
    (x0, z0), (x1, z1), (first, last) = foot, top, ends
    return [(x0, first, z0), (x0, last, z0), (x1, last, z1), (x1, first, z1)]
