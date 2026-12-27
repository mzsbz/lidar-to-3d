"""The walls of the rear wing with their openings, and the raised strip at their foot.

Entries 119 to 122 of the parts list. Each side has its own numbers in `left.py` and `right.py`,
and `middle.py` those of the back. Runs in Blender only.
"""

from types import ModuleType

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Pair
from rebuild.church.kit.runs import Edge, Run, bodies, places
from rebuild.church.kit.walls import behind, upright, wall
from rebuild.church.rear_wing import left, middle, right
from rebuild.for_blender.site import Site
from rebuild.views import Side

SIDES: tuple[tuple[Side, ModuleType, int], ...] = ((Side.LEFT, left, -1), (Side.RIGHT, right, 1))
START = 31.85  # inside the back wall of the nave, whose face lies between 31.89 and 32.16

_FOOT, _UPPER_FOOT = 1.0, 7.9  # below the ground, and below the low roofs
_INSIDE, _UPPER_INSIDE = 8.85, 4.05  # how far from the middle the inner sides are
_BACK_INSIDE = 47.2
_BEHIND, _BESIDE, _SOFT = 0.003, 0.012, 0.006  # as at the corners of the nave
_CELL = 0.2
_FAR = 60.0  # beyond the corner, so that the mitre decides where a side of the strip ends
_ROOFS = (4.47, 4.60)  # where the low back walls end, inside the upper ones, and are measured


def build(site: Site) -> None:
    for side, own, sign in SIDES:
        low = _side_wall(side, own.FACE, own.CORNICE, 9.35 * sign, own.WINDOWS)
        thing = upright(low, side, Material.RED_PLASTER)
        site.add(thing, f"Side wall of the rear wing, {side}", entry=119, seen="seen")
        high = _side_wall(
            side, own.UPPER_FACE, own.UPPER_CORNICE, 4.44 * sign, own.UPPER_WINDOWS, is_upper=True
        )
        thing = upright(high, side, Material.RED_PLASTER)
        seen = "seen" if side is Side.LEFT else "partly seen"  # the right one has few points
        site.add(thing, f"Upper wall of the rear wing, {side}", entry=121, seen=seen)
    thing = upright(_back_wall(), Side.BACK, Material.RED_PLASTER)
    site.add(thing, "Back wall of the rear wing", entry=120, seen="seen")

    edges = [Edge(Side.RIGHT, right.STRIP), Edge(Side.BACK, middle.STRIP)]
    edges = [
        Edge(each.side, each.run, foot=((700, 0),))
        for each in (*edges, Edge(Side.LEFT, left.STRIP))
    ]
    at = [
        places(right.STRIP, START, _FAR),
        places(middle.STRIP, _FAR, -_FAR, every=2 * _FAR),
        places(left.STRIP, _FAR, START),
    ]
    for edge, shape in zip(edges, bodies("Strip", edges, at), strict=True):
        thing = made(shape, Material.CEMENT)
        site.add(thing, f"Raised strip of the rear wing, {edge.side}", entry=122, seen="seen")


def inside(run: Run, at: float) -> float:
    """A height in the middle of a moulding, where a wall can end inside of it."""
    return float(run.corners([at])[0, [0, -1], 1].mean())


def _side_wall(side, face, cornice: Run, x: float, windows, is_upper: bool = False):
    foot = _UPPER_FOOT if is_upper else _FOOT
    end = float(middle.FACE.at(x, 9.0))
    tops = [(y, inside(cornice, y)) for y in np.linspace(START, end, 8).tolist()]
    levels = [*np.arange(foot, tops[-1][1] - 0.4, 0.75).tolist(), tops[-1][1]]
    edge = [(float(middle.FACE.at(x, z)) - _BEHIND, z) for z in levels]
    outline = [(START, foot), *edge, *reversed(tops[:-1])]
    soft = [0, *(_SOFT for _ in edge), *(0 for _ in tops[:-1])]
    holes = [[(a, z0), (b, z0), (b, z1), (a, z1)] for a, b, z0, z1 in windows]
    back = _UPPER_INSIDE if is_upper else _INSIDE
    shape = wall("Wall", side, face, outline, back, holes, soft=soft, cell=_CELL)
    return behind(shape, Side.BACK, middle.FACE, _BEHIND)


def _back_wall():
    """From the ground over both low slopes to the ridge, inside of all mouldings."""
    halves = [_half(own, sign) for _, own, sign in SIDES]
    ridge = (0.015, inside(middle.GABLE, 0.015))
    (lefts, left_soft), (rights, right_soft) = halves
    outline = [*rights, ridge, *reversed(lefts)]
    soft = [*right_soft, 0, *reversed(left_soft)]
    at, z, radius = middle.ROUND_WINDOW
    angle = np.linspace(0, 2 * np.pi, 49)[:-1]
    ring = [(float(at + radius * np.cos(a)), float(z + radius * np.sin(a))) for a in angle]
    return wall("Wall", Side.BACK, middle.FACE, outline, _BACK_INSIDE, [ring], soft=soft, cell=0.2)


def _half(own: ModuleType, sign: int) -> tuple[list[Pair], list[float]]:
    def edge(face, x: float, z: float) -> float:
        return sign * (float(face.at(float(middle.FACE.at(sign * x, z)), z)) - _BESIDE)

    level, kink = sorted(own.RAKE.rows, key=lambda row: -abs(row[0]))[:2]
    top = inside(own.RAKE, level[0])
    corner = [(edge(own.FACE, 9.35, z), z) for z in (_FOOT, 2.5, 4.0, 5.5, top)]
    slope = [(x, inside(own.RAKE, x)) for x in (kink[0], sign * _ROOFS[1])]
    slope[1] = (sign * _ROOFS[0], slope[1][1])
    level, kink = sorted(
        (row for row in middle.GABLE.rows if row[0] * sign > 0), key=lambda row: -abs(row[0])
    )[:2]
    top = inside(middle.GABLE, level[0])
    upper = [(edge(own.UPPER_FACE, 4.44, z), z) for z in (slope[1][1], 9.0, 10.0, 11.0, top)]
    points = [*corner, *slope, *upper, (kink[0], top)]
    soft = [*(_SOFT for _ in corner), 0, 0, *(_SOFT for _ in upper), 0]
    return points, soft
