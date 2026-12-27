"""The round windows of the shafts. Runs in Blender only.

Entry 43 of the parts list. Their holes are those of the panels, which reach through the wall and
are white all the way. shaft.py builds them.
"""

from math import atan

import numpy as np
from mathutils import Matrix  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.builders import Bar, Spot, hand_over, round_window
from rebuild.church.kit.relief import Pair
from rebuild.church.towers.measures import Measures, Uneven, Window
from rebuild.church.towers.walls import behind, turned
from rebuild.for_blender.site import Site

_BAR = 0.03  # how wide a bar is
_BORDER = 0.03  # and the round one of the leaf, on the average, because no hole is quite round
_ENDS = -0.4, 0.4  # where the places of the bars were measured
_REACH = 0.5  # so far a bar goes from the middle, into the round border


def build(site: Site, tower: Measures) -> None:
    planes = Uneven(tower.shared.shaft, {})
    for side, window in tower.shaft.windows.items():
        right, up, wide, high = tower.shaft.panels[side].window
        into = float(behind(planes, side, right, up))
        x, y, z = turned(side, right, into, up).tolist()
        bars = [Bar((x0, -_REACH), (x1, _REACH), _BAR) for x0, x1 in map(_longer, window.upright)]
        bars += [Bar((-_REACH, z0), (_REACH, z1), _BAR) for z0, z1 in map(_longer, window.level)]
        radius = max(wide, high)
        made = round_window(
            Spot(side, (x, y, z)), 2 * radius, window.leaf + 0.05, window.leaf,
            border=_BORDER + radius - (wide + high) / 2, bars=bars,
            look=lambda place, window=window: _pane(window, place),
        )  # fmt: skip
        made.leaf.matrix_world @= Matrix.Rotation(atan(window.turned), 4, "Z")
        name = f"Round window of the {tower.name} tower, {side}"
        hand_over(site, made.leaf, name, entry=43, seen=window.seen)


def _longer(ends: Pair) -> Pair:
    """Where a bar ends if it goes on to `_REACH`."""
    middle, half = sum(ends) / 2, (ends[1] - ends[0]) / 2 * _REACH / _ENDS[1]
    return middle - half, middle + half


def _pane(window: Window, place: Pair) -> tuple[str, float]:
    """The glass of the pane around a place, and its tone."""
    x, z = place
    column = sum(x > float(np.interp(z, _ENDS, bar)) for bar in window.upright)
    row = 2 - sum(z > float(np.interp(x, _ENDS, bar)) for bar in window.level)
    glass, tone = window.panes[3 * row + column]
    return glass, tone
