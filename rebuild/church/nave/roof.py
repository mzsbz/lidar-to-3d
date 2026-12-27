"""The tiled roof of the nave and its ridge. Runs in Blender only.

Entries 108 and 109 of the parts list. Behind the towers each slope goes down to the low wall.
Between the bell chambers it is shorter and ends inside their walls, so it is a slope of its own
there, whose courses go on.
"""

import numpy as np

from rebuild.church.kit.faces import Face
from rebuild.church.kit.roofs import LONG, tiled_roof
from rebuild.church.nave import roof_heights
from rebuild.church.volumes import NAVE_RIDGE, NAVE_RIDGE_AT
from rebuild.for_blender.site import Site
from rebuild.views import Side

type Place = tuple[float, float, float]

EAVES = {Side.LEFT: -10.545, Side.RIGHT: 10.53}  # where the lowest tiles end
_START, _CHAMBERS, _END = 0.84, 4.0, 31.80  # at the gable, behind the bell chambers, at the back
_SHORTER = 8  # courses that the bell chambers take away
_OVER = 0.03  # the ridge tiles rise so far over the line where the slopes meet


def build(site: Site) -> None:
    heights = {Side.LEFT: roof_heights.LEFT, Side.RIGHT: roof_heights.RIGHT}
    slopes = [slope for side, face in heights.items() for slope in _slopes(EAVES[side], face)]
    sagging = [face for face in heights.values() for _ in range(2)]
    along = [_START, *(y for y, _ in NAVE_RIDGE if _START + 0.1 < y < _END - 0.1), _END]
    rows = np.array(NAVE_RIDGE)
    tops = np.interp(along, rows[:, 0], rows[:, 1]) - _OVER
    line = [(NAVE_RIDGE_AT, y, z) for y, z in zip(along, tops.tolist(), strict=True)]
    roof = tiled_roof(slopes, line, seed=108, heights=sagging)

    first, *others = roof.slopes
    site.add(first, "Roof of the nave, left", entry=108, seen="seen")
    for name, slope in zip(("left front", "right", "right front"), others, strict=True):
        site.add(slope, f"Roof of the nave, {name}", parent=first)
    assert roof.ridge is not None
    assert roof.mortar is not None
    site.add(roof.ridge, "Ridge of the nave's roof", entry=109, seen="seen")
    site.add(roof.mortar, "Ridge of the nave's roof, mortar", parent=roof.ridge)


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
