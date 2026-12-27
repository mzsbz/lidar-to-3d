"""Dirt and black growth on what runs along the top of the nave. Runs in Blender only.

How much there is goes from 0 to 1. How it looks is up to the material: `stone.cement` turns black,
and white plaster becomes `worn_plaster.sooty`, where the dirt ran down in streaks.

What looks outside was read in the photos from the ground, against the clean mouldings beside it.
The lower half of the low walls is hidden from there, and the photos from the air show it. In these
the moulding shades the upper half and the sun reaches the lower one, as the white piers show. Both
halves of a panel are equally dark there, so in truth they get darker downwards: from a third of
what a clean pier gives back to a sixth. The same photos show what looks up and in: the tops of the
left side are a light grey and those of the right one a dark grey, and all inner sides are black,
also where the sun reaches them.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, materials, plaster, stone, worn_plaster
from rebuild.church.kit.runs import Edge
from rebuild.church.kit.walls import grown
from rebuild.for_blender import attributes
from rebuild.views import Side

type Levels = Sequence[tuple[float, float]]  # heights below the lip, and how much dirt is there
type Along = Sequence[tuple[float, float]]  # places of y, and how much is there

STRING: Levels = ((-0.3, 0.0), (-0.05, 0.0), (0.0, 0.12))
CORNICE: dict[Side, Levels] = {
    Side.LEFT: ((-0.34, 0.0), (-0.17, 0.0), (-0.15, 0.16), (-0.08, 0.26), (0.0, 0.34)),
    Side.RIGHT: ((-0.34, 0.0), (-0.17, 0.0), (-0.155, 0.44), (-0.08, 0.46), (0.0, 0.5)),
}
LOW_WALL: dict[Side, Levels] = {
    Side.LEFT: ((-0.9, 0.34), (-0.7, 0.26), (-0.17, 0.02), (-0.08, 0.14), (0.0, 0.36)),
    Side.RIGHT: ((-0.9, 0.3), (-0.7, 0.2), (-0.16, 0.02), (-0.10, 0.24), (0.0, 0.44)),
}
BLOCK: Levels = ((-0.9, 0.4), (-0.75, 0.15), (-0.3, 0.05), (-0.06, 0.18), (0.0, 0.4))
# From the outer lip to the inner one.
CORNICE_TOP = {
    Side.LEFT: (0.2, 0.12, 0.12, 0.16, 0.3),
    Side.RIGHT: (0.28, 0.2, 0.42, 0.55, 0.62),
}
LOW_WALL_TOP = {Side.LEFT: (0.2, 0.08, 0.3), Side.RIGHT: (0.38, 0.26, 0.45)}
INNER = 0.8
GUTTER = {Side.LEFT: 0.62, Side.RIGHT: 0.5}
# By how much there is more or less on the mouldings.
ALONG: dict[Side, Along] = {
    Side.LEFT: ((4, 0.15), (11, 0.1), (15, 0.0), (32, 0.0)),
    Side.RIGHT: ((4, 0.0), (14, 0.0), (15.5, -0.06), (20, 0.0), (22, 0.12), (24, 0.08), (32, 0.0)),
}
# The piers from the front to the back: how much there is below their moulding, and at their foot.
PIERS = {
    Side.LEFT: ((0.1, 0.3), (0.03, 0.42), (0.02, 0.5), (0.03, 0.18), (0.0, 0.12)),
    Side.RIGHT: ((0.1, 0.4), (0.08, 0.3), (0.34, 0.46), (0.04, 0.24), (0.2, 0.36)),
}
# The panels of the low walls between them, against the piers in the same photos. Broad dark
# dabs stand on those of the right side, and the last one there is almost clean.
PANELS: dict[Side, Along] = {
    Side.LEFT: (
        (4.4, 0.14), (6.25, 0.16), (6.35, 0.0), (6.65, 0.0), (6.8, 0.18), (9.7, 0.22),
        (10.45, 0.2), (12.0, 0.32), (18.0, 0.28), (19.2, 0.22), (19.4, 0.36), (20.6, 0.36),
        (21.3, 0.08), (21.75, 0.1), (21.95, 0.38), (22.9, 0.36), (23.0, 0.1), (23.1, 0.36),
        (25.6, 0.36), (25.85, 0.02), (27.2, 0.02), (27.5, 0.36), (29.1, 0.36), (30.3, 0.24),
        (30.5, 0.34), (31.2, 0.32), (31.4, 0.02),
    ),
    Side.RIGHT: (
        (4.4, 0.5), (9.4, 0.46), (10.3, 0.36), (14.6, 0.38), (15.7, 0.46), (16.4, 0.48),
        (16.55, 0.56), (17.0, 0.58), (17.15, 0.44), (17.4, 0.46), (17.6, 0.58), (18.2, 0.56),
        (18.3, 0.38), (18.4, 0.52), (18.75, 0.48), (19.0, 0.6), (19.9, 0.56), (20.1, 0.34),
        (20.6, 0.32), (21.2, 0.32), (21.5, 0.34), (21.65, 0.52), (21.8, 0.48), (21.95, 0.32),
        (22.0, 0.52), (22.2, 0.52), (22.35, 0.36), (22.8, 0.34), (23.25, 0.34), (23.5, 0.5),
        (23.95, 0.56), (24.15, 0.32), (24.45, 0.34), (24.6, 0.46), (24.9, 0.46), (25.0, 0.32),
        (25.3, 0.48), (25.8, 0.44), (26.0, 0.26), (26.5, 0.26), (32, 0.26),
    ),
}  # fmt: skip
# How much of the red coat of these panels is left there.
RED: dict[Side, Along] = {
    Side.LEFT: (
        (4.4, 0.15), (5.55, 0.2), (5.65, 0.5), (6.25, 0.5), (6.35, 0.0), (6.65, 0.05),
        (6.8, 0.42), (7.35, 0.4), (7.5, 0.6), (8.5, 0.62), (8.65, 0.5), (9.7, 0.55),
        (10.45, 0.3), (10.6, 0.55), (11.5, 0.45), (13.0, 0.35), (18.0, 0.3), (18.3, 0.12),
        (19.2, 0.14), (19.4, 0.5), (20.6, 0.45), (21.3, 0.1), (21.75, 0.15), (21.95, 0.55),
        (22.9, 0.5), (23.0, 0.15), (23.1, 0.52), (24.3, 0.58), (25.6, 0.5), (25.85, 0.0),
        (27.2, 0.0), (27.5, 0.45), (29.1, 0.45), (29.35, 0.2), (30.3, 0.2), (30.5, 0.4),
        (31.2, 0.4), (31.4, 0.0),
    ),
    Side.RIGHT: (
        (4.4, 0.3), (9.7, 0.35), (10.4, 0.5), (15.1, 0.5), (15.8, 0.3), (18.15, 0.2),
        (18.3, 0.5), (18.45, 0.2), (20.05, 0.2), (20.2, 0.6), (20.55, 0.6), (21.2, 0.2),
        (25.7, 0.25), (26.5, 0.4), (28.4, 0.48), (32, 0.48),
    ),
}  # fmt: skip

_GROOVE = 0.3  # how much more there is in a groove


def shares(
    edge: Edge, levels: Levels, top: Sequence[float], groove: float = _GROOVE
) -> list[float]:
    """How much dirt lies at each point of the outline of an edge.

    `top` is for the points behind its lip, as far as it goes. The hidden ones after them have the
    share of their height. `groove` is how much more there is in every groove.
    """
    section = edge.sections([edge.run.rows[len(edge.run.rows) // 2][0]], edge.run.shares)[0]
    count = len(section) - len(edge.top) - len(edge.foot)
    usual = np.interp(section[:, 1] - section[count - 1, 1], *np.array(levels).T)
    way = np.diff(section[:count], axis=0)
    turns = way[:-1, 0] * way[1:, 1] - way[:-1, 1] * way[1:, 0]
    # Where the outline goes up and then out there is a groove below what stands out.
    is_groove = np.zeros(len(section), bool)
    is_groove[1 : count - 1] = turns < 0
    result = np.minimum(usual + groove * is_groove, 1)
    result[count : count + len(top)] = top
    return result.tolist()


def along(
    thing: Any, points: Sequence[float], axis: int, seed: int, more: Along = ((0, 0),)
) -> None:
    """For bodies from `kit/runs.py`, as in `grown`: a share for each point of their outline."""
    grown(thing, points, axis, seed, along=more)
    show(thing)


def panels(thing: Any, side: Side, is_panel: Sequence[bool]) -> None:
    """The dirt and the red on the panels of a low wall, which already has its other dirt.
    `is_panel` says which points of its outline belong to them."""
    y = np.array([corner.co.y for corner in thing.data.vertices])
    there = np.tile(is_panel, len(y) // len(is_panel))
    growth = thing.data.attributes[stone.GROWTH]
    found = attributes.read(growth)[:, 0]
    found = np.where(there, np.clip(found + _at(y, PANELS[side]), 0, 1), found)
    growth.data.foreach_set("value", found.astype(np.float32))
    red = there * _at(y, RED[side])
    attributes.write(thing.data, worn_plaster.RED_LEFT, "FLOAT", "POINT", red)


def pier(thing: Any, side: Side, index: int) -> None:
    """One of the piers, counted from the front. Its ends lie deep in the wall, so that the joints
    beside it are dark."""
    upper, foot = PIERS[side][index]
    lip = [level for level in LOW_WALL[side] if level[0] > -0.15]
    levels = (-0.9, min(1.0, foot + 0.1)), (-0.75, foot), (-0.3, upper), (-0.17, upper), *lip
    by_height(thing, levels, np.array([2.4, 0.7, 0.7, 2.4]), LOW_WALL_TOP[side][1])


def by_height(thing: Any, levels: Levels, more: np.ndarray, top: float) -> None:
    """For a body of level rings. `more` is a factor for each point of a ring, and `top` the share
    on its upper end."""
    up = np.array([corner.co.z for corner in thing.data.vertices])
    found = np.interp(up - up.max(), *np.array(levels).T) * np.tile(more, len(up) // len(more))
    found[-len(more) :] = top
    attributes.write(thing.data, stone.GROWTH, "FLOAT", "POINT", found)
    show(thing)


def show(thing: Any) -> None:
    """Give it the same white, but one that shows the dirt."""
    for i, material in enumerate(thing.data.materials):
        if material == materials.get(Material.WHITE_PLASTER):
            thing.data.materials[i] = worn_plaster.sooty(plaster.WHITE)


def _at(y: np.ndarray, table: Along) -> np.ndarray:
    return np.interp(y, *np.array(table, float).T)
