"""The gabled cornices: their line, and where the walls and the roof meet them.

Runs in Blender only. Entry 56 of the parts list, which crown.py adds.

One mould was drawn along all four sides, so its outline is the same everywhere. It is counted
square to the run, and the runs meet in one mitre at each corner of the tower, in each valley and
at each tip.
"""

from collections.abc import Callable
from itertools import pairwise

import numpy as np

from rebuild.church.kit.relief import Pair
from rebuild.church.towers.measures import ROUND, Measures, Uneven
from rebuild.church.towers.walls import behind, corner, ends, turned
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

_EVERY = 0.2  # metres from one section to the next
_ROOM = 0.03  # so much is free between a mitre and a section
_IN = 0.05  # how far it begins inside the wall
_HIDDEN = 6  # corners of its section that nobody sees
_BORDER = 0.235  # how far out the roof reaches, behind the white edge of the lip
_UNDER = 0.01  # how far the walls end below its line, inside the roof
_LEANS = 0.38  # how far the face of the lip goes on outwards for each metre up
_BELOW_LIP = -30, -2  # millimetres from the line: what looks down there


def walls_of(tower: Measures) -> Uneven:
    return Uneven(tower.shared.belfry, tower.belfry.by)


def line(tower: Measures, side: Side) -> list[Pair]:
    """Its bends, to the right and up: a corner, a valley, the tip, a valley, the next corner."""
    number = ROUND.index(side)
    heights = tower.gables.corners[number], tower.gables.corners[(number + 1) % 4]
    start, stop = (
        float(end[0]) for end in ends(walls_of(tower), side, np.array([sum(heights) / 2]))
    )
    return [(start, heights[0]), *tower.gables.lines[side], (stop, heights[1])]


def tops(tower: Measures) -> tuple[list[float], dict[Side, list[Pair]]]:
    """Where the walls below it end: at the corners, and between them."""
    corners = [height - _UNDER for height in tower.gables.corners]
    return corners, {
        side: [(right, up - _UNDER) for right, up in tower.gables.lines[side]] for side in ROUND
    }


def cornice(tower: Measures) -> Shape:
    """All four sides as one body. Its upper side lies below the roof."""

    def outline(side: Side, right: float) -> np.ndarray:
        """How far it stands out from the wall, and how far it is from its line."""
        out, further, higher, top = _strays(tower, side, right)
        under, above = (np.array(part, float) / 1000 for part in tower.gables.outline)
        above = ended(above + np.array([further, higher]), top)
        edge = above[-1, 0]
        # Behind the edge of the roof it drops, for the roof may fall away from the lip there.
        inner = [(edge - 0.008, top + 0.002), (_BORDER - 0.003, top + 0.002),
                 (_BORDER - 0.013, top - 0.014), (0.18, top - 0.05),
                 (-_IN, top - 0.05), (-_IN, under[0, 1])]  # fmt: skip
        points = np.concatenate([under, above, inner])
        points[: len(under) + len(above), 0] += out
        return points

    return lofted("Gabled cornice", _rings(tower, outline), is_closed=True)


def below_the_lip(tower: Measures, count: int) -> np.ndarray:
    """For each of the corners of `cornice` 1 if it is on the lower side of the lip, else 0."""
    under, above = (np.array(part)[:, 1] for part in tower.gables.outline)
    first, last = _BELOW_LIP
    looks_down = (above > first) & (above < last)
    section = np.concatenate([np.zeros(len(under)), looks_down, np.zeros(_HIDDEN)])
    return np.tile(section, count // len(section))


def ended(outline: np.ndarray, top: float) -> np.ndarray:
    """The same outline, but the upright face of its lip ends where the scan last shows it there."""
    out, up = outline[-3:].T
    here = up[0] + (up - up[0]) * (top - up[0]) / (up[-1] - up[0])
    beyond = np.maximum(here - up[-1], 0) * _LEANS
    lip = np.stack([np.interp(here, up, out) + beyond, here], axis=1)
    return np.concatenate([outline[:-3], lip])


def border(tower: Measures) -> dict[Side, np.ndarray]:
    """Where the roof begins behind the lip on each side, as places of the church.

    They go to the right as one sees that side, from a corner to the next one.
    """

    def edge(side: Side, right: float) -> np.ndarray:
        return np.array([(_BORDER, _strays(tower, side, right)[3] + 0.004)])

    rings = [ring[0] for ring in _rings(tower, edge)]
    each = len(rings) // 4
    result = {}
    for number, side in enumerate(ROUND):
        here = rings[number * each : (number + 1) * each]
        result[side] = np.array([rings[number * each - 1], *here])
    return result


def bends(tower: Measures, side: Side) -> list[int]:
    """Which places of its border are the valleys and the tip."""
    count = [len(places) + 1 for places in _stations(tower, side)]
    return np.cumsum(count).tolist()[:3]


def _strays(tower: Measures, side: Side, right: float) -> tuple[float, float, float, float]:
    """What differs from place to place, in metres."""
    rows = np.array(tower.gables.strays[side], float)
    out, further, higher, top = (
        float(np.interp(right, rows[:, 0], column)) / 1000 for column in rows.T[1:]
    )
    return out, further, higher, top


def _stations(tower: Measures, side: Side) -> list[np.ndarray]:
    """For each of its four runs, how far along it the sections are."""
    places = np.array(line(tower, side))
    runs = np.diff(places, axis=0)
    lengths = np.hypot(*runs.T)
    ways = runs / lengths[:, None]
    deep = -min(up for part in tower.gables.outline for _, up in part[1:]) / 1000
    lip = max(out for out, _ in tower.gables.outline[1]) / 1000
    # Half the turn at each bend. At a corner of the tower the sections stay clear of the mitre.
    turns = [np.arccos(np.clip(a @ b, -1, 1)) / 2 for a, b in pairwise(ways)]
    clear = [lip, *(deep * np.tan(turn) for turn in turns), lip]
    result = []
    for i, length in enumerate(lengths):
        start, stop = clear[i] + _ROOM, length - clear[i + 1] - _ROOM
        result.append(np.linspace(start, stop, max(2, round((stop - start) / _EVERY) + 1)))
    return result


def _rings(tower: Measures, outline: Callable[[Side, float], np.ndarray]) -> list[np.ndarray]:
    """Its sections around the tower, from the first one of the front on."""
    walls, result = walls_of(tower), []
    for side in ROUND:
        places = np.array(line(tower, side))
        runs = np.diff(places, axis=0)
        ways = runs / np.hypot(*runs.T)[:, None]
        square = np.stack([-ways[:, 1], ways[:, 0]], axis=1)  # from its line to its upper edge
        for i, stations in enumerate(_stations(tower, side)):
            on = [(places[i] + along * ways[i], square[i]) for along in stations]
            if i < 3:
                both = square[i] + square[i + 1]
                on.append((places[i + 1], both / (1 + square[i] @ square[i + 1])))
            for middle, way in on:
                points = outline(side, middle[0])
                right, up = (middle + points[:, 1:] * way).T
                into = behind(walls, side, right, up) - points[:, 0]
                result.append(turned(side, right, into, up))
        after = ROUND[(ROUND.index(side) + 1) % 4]
        here, there = outline(side, places[-1][0]), outline(after, line(tower, after)[0][0])
        up = places[-1][1] + (here[:, 1] + there[:, 1]) / 2
        right, into = corner(walls, side, up, here[:, 0], there[:, 0])
        result.append(turned(side, right, into, up))
    return result
