"""Dirt and black growth on what runs along the top of a wall. Runs in Blender only.

How much there is goes from 0 to 1. How it looks is up to the material: `stone.cement` turns black,
and paint becomes `worn_plaster.sooty`, where the dirt ran down in streaks. Each region has its own
tables, which were read from the scan.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rebuild.church.kit import Material, materials, plaster, stone, worn_plaster
from rebuild.church.kit.plaster import Paint
from rebuild.church.kit.runs import Edge
from rebuild.church.kit.walls import grown
from rebuild.for_blender import attributes

type Levels = Sequence[tuple[float, float]]  # heights below the lip, and how much dirt is there
type Along = Sequence[tuple[float, float]]  # places along the wall, and how much is there

_GROOVE = 0.3  # how much more there is in a groove
_WHITE = {Material.WHITE_PLASTER: plaster.WHITE}


@dataclass(frozen=True)
class Panels:
    """What lies on the panels of a low wall. Dirt climbs up from the ledge at their foot, so there
    is much more of it below than above.

    `rows` are places along the wall. Each has how much growth there is above and below, and how
    much is left of a red coat above and below. `climbs` are two heights below the lip in metres:
    where the lower half begins to show, and where it covers all.
    """

    rows: Sequence[tuple[float, float, float, float, float]]
    climbs: tuple[float, float]

    @property
    def places(self) -> list[float]:
        return [row[0] for row in self.rows]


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


def panels(thing: Any, lips: np.ndarray, own: Panels, is_panel: Sequence[bool]) -> None:
    """The growth and the red on the panels of a low wall on a long side, which already has its
    other dirt.

    `lips` is how high the lip of the wall is at each of its corners, and `is_panel` says which
    points of its outline belong to the panels.
    """
    places = np.array([corner.co[:] for corner in thing.data.vertices])
    there = np.tile(is_panel, len(places) // len(is_panel))
    above, below, red, red_below = _at(places[:, 1], own.rows)
    growth = thing.data.attributes[stone.GROWTH]
    found = np.where(there, above, attributes.read(growth)[:, 0])
    growth.data.foreach_set("value", found.astype(np.float32))
    start, end = own.climbs
    climbed = (places[:, 2] - lips - start) / (end - start)
    for name, values in (
        (worn_plaster.RED_LEFT, red),
        (worn_plaster.RED_BELOW, red_below),
        (worn_plaster.GROWTH_BELOW, below),
        (worn_plaster.CLIMBED, climbed),
    ):
        attributes.write(thing.data, name, "FLOAT", "POINT", there * values)


def by_height(thing: Any, levels: Levels, more: np.ndarray, top: float) -> None:
    """For a body of level rings. `more` is a factor for each point of a ring, and `top` the share
    on its upper end."""
    up = np.array([corner.co.z for corner in thing.data.vertices])
    found = np.interp(up - up.max(), *np.array(levels).T) * np.tile(more, len(up) // len(more))
    found[-len(more) :] = top
    attributes.write(thing.data, stone.GROWTH, "FLOAT", "POINT", found)
    show(thing)


def show(thing: Any, paints: Mapping[Material, Paint] = _WHITE) -> None:
    """Give it the same paint, but one that shows the dirt."""
    for i, material in enumerate(thing.data.materials):
        for usual, paint in paints.items():
            if material == materials.get(usual):
                thing.data.materials[i] = worn_plaster.sooty(paint)


def _at(along: np.ndarray, rows: Sequence[Sequence[float]]) -> list[np.ndarray]:
    places, *columns = np.array(rows, float).T
    return [np.interp(along, places, column) for column in columns]
