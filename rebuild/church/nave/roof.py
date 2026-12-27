"""The tiled roof of the nave, its ridge and what lies on it. Runs in Blender only.

Entries 108, 109, 112 and 113 of the parts list. Behind the towers each slope goes down to the low
wall. Between the bell chambers it is shorter and ends inside their walls, so it is a slope of its
own there, whose courses go on.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.roofs import LONG, Single, tiled_roof
from rebuild.church.nave import roof_heights
from rebuild.church.volumes import NAVE_RIDGE, NAVE_RIDGE_AT
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Place = tuple[float, float, float]
type Pair = tuple[float, float]

EAVES = {Side.LEFT: -10.545, Side.RIGHT: 10.53}  # where the lowest tiles end
_START, _CHAMBERS, _END = 0.84, 4.0, 31.86  # at the gable, behind the bell chambers, at the back
_SHORTER = 8  # courses that the bell chambers take away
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
# Bluish white tiles, and how far each stands out of the roof. The two on the right lie one above
# the other.
_PANES = (-5.84, 1.75, 0.0), (-4.57, 3.17, 0.035), (4.77, 3.25, 0.0), (5.09, 3.25, 0.02)

# The white strip along the back wall: where its front edge lies at x and y, and how high each point
# of its section is over the mean of the tiles, by its distance from that edge. It goes on into the
# wall and into the tiles. Beyond a gap the last hollow before the wall is filled with the same
# white, up to the low wall.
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
)  # fmt: skip
_STRIP_BACK = 31.85  # inside the wall
_STRIP_STEP = 0.25


def build(site: Site) -> Any:
    """Its tiles, below which others may hang."""
    heights = {Side.LEFT: roof_heights.LEFT, Side.RIGHT: roof_heights.RIGHT}
    slopes = [slope for side, face in heights.items() for slope in _slopes(EAVES[side], face)]
    sagging = [face for face in heights.values() for _ in range(2)]
    along = [_START, *(y for y, _ in NAVE_RIDGE if _START + 0.1 < y < _END - 0.1), _END]
    rows = np.array(NAVE_RIDGE)
    tops = np.interp(along, rows[:, 0], rows[:, 1]) - _OVER
    line = [(NAVE_RIDGE_AT, y, z) for y, z in zip(along, tops.tolist(), strict=True)]
    roof = tiled_roof(slopes, line, 108, sagging, _SINGLES, _PANES)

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
    strips = [made(_strip(*of), Material.WHITE_PLASTER, soft=0.006) for of in _STRIPS]
    site.add(strips[0], "White strip at the back of the nave's roof", entry=113, seen="seen")
    site.add(strips[1], "White strip at the back of the nave's roof, end", parent=strips[0])
    return first


def _strip(front: Sequence[Pair], section: Sequence[Pair]) -> Shape:
    at, edge = np.array(front).T
    behind, over = np.array([*section, (0, section[-1][1] + 0.01), (0, section[0][1])]).T
    chance = np.random.default_rng(113)
    count = round((at[-1] - at[0]) / _STRIP_STEP) + 1
    rings = []
    for x in np.linspace(at[0], at[-1], count):
        y = np.interp(x, at, edge) + behind
        y[:4] += chance.normal(0, 0.003)
        y[-2:] = _STRIP_BACK
        up = over + chance.normal(0, 0.003, len(y))
        z = roof_heights.LEFT.at(np.full(len(y), x), y) + up
        rings.append(np.stack([np.full(len(y), x), y, z], axis=1))
    return lofted("Strip", rings)


def _slopes(eaves: float, face: Face) -> tuple[list[Place], list[Place]]:
    """The long one and the short one between the chambers, both in one plane."""
    y = np.linspace(_CHAMBERS, _END, 30)
    low, high = (float(face.at(np.full(30, x), y).mean()) for x in (eaves, NAVE_RIDGE_AT))
    courses = round(np.hypot(NAVE_RIDGE_AT - eaves, high - low) / LONG)
    share = _SHORTER / courses
    inner = eaves + share * (NAVE_RIDGE_AT - eaves), low + share * (high - low)
    ends = (_CHAMBERS, _END) if eaves > 0 else (_END, _CHAMBERS)  # the left one from outside first
    front = (_START, _CHAMBERS) if eaves > 0 else (_CHAMBERS, _START)
    top = (NAVE_RIDGE_AT, high)
    return _slope((eaves, low), top, ends), _slope(inner, top, front)


def _slope(foot: tuple[float, float], top: tuple[float, float], ends: tuple[float, float]):
    (x0, z0), (x1, z1), (first, last) = foot, top, ends
    return [(x0, first, z0), (x0, last, z0), (x1, last, z1), (x1, first, z1)]
