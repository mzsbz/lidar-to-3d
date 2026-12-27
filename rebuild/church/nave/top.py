"""What runs along the top of the nave's long walls. Runs in Blender only.

Entries 103 to 107 and 110 of the parts list: the narrow moulding and the cornice, which both go
around the corner at the back, the low wall over them with its piers and corner blocks, and the
gutter behind it.
"""

from types import ModuleType
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.dirt import along, by_height, panels, shares
from rebuild.church.kit.gutters import gutter
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.runs import Edge, block, bodies, pier, pier_behind, places, starts
from rebuild.church.kit.walls import coated, grown
from rebuild.church.nave import dirt, roof_heights
from rebuild.church.nave.roof import EAVES
from rebuild.church.nave.walls import SIDES, START
from rebuild.for_blender.site import Site
from rebuild.views import Side

type Tops = dict[int, list[Any]]  # things by their number in the parts list

_WHITE, _CEMENT = Material.WHITE_PLASTER, Material.CEMENT
# How a moulding goes on inside the wall, behind its lip and below its first corner.
_INTO = ((80, 10), (170, 10))
_BELOW = ((90, 0),)
_AROUND = 33.0  # beyond the back wall, so that the mitre decides where a side ends
_CORNER = 12.0
_PIER_DEEP = 150  # millimetres, half as deep as the low wall
_BEHIND = (100, 960)  # millimetres below the lip, where the inner sides of the piers begin and end
_ENDS = {Side.LEFT: (-10.55, -10.55), Side.RIGHT: (10.64, 10.55)}  # of what goes around the corner
_LOW_WALL_END = 31.65  # inside the corner blocks
_ROOF_END = 31.86  # inside the cover of the back wall


def build(site: Site) -> dict[Side, Tops]:
    """What has to be marked on each side."""
    built = {}
    for side, own, sign in SIDES:
        string, cornice = _mouldings(site, side, own, sign)
        low_wall, piers = _low_wall(site, side, own)
        built[side] = {103: [string], 104: [cornice], 105: [low_wall], 106: piers}

        shape = block("Block", own.BLOCK, own.BLOCK_LEVELS, own.BLOCK_HOLLOW)
        thing = coated(shape, 6, (_WHITE, 0), above=_CEMENT)
        hollow = (1, 2, 3) if sign < 0 else (0, 4, 5)
        flat = dirt.LOW_WALL_TOP[side][1]
        by_height(thing, dirt.BLOCK, np.isin(np.arange(6), hollow) + 1.0, flat)
        site.add(thing, f"Corner block of the nave, {side}", entry=107, seen="seen")

        heights = roof_heights.LEFT if side is Side.LEFT else roof_heights.RIGHT
        ends = (START, _ROOF_END)
        thing = made(gutter(EAVES[side], heights, own.GUTTER, own.LOW_WALL, ends), _CEMENT)
        grown(thing, (dirt.GUTTER[side],), 1, 110)
        site.add(thing, f"Gutter of the nave, {side}", entry=110, seen="seen")
    return built


def _mouldings(site: Site, side: Side, own: ModuleType, sign: int) -> tuple[Any, Any]:
    """The narrow one and the cornice. Both go around the corner."""
    string, cornice = _ENDS[side]
    edges = [Edge(s, r, _INTO, _BELOW) for s, r in _around(side, own.STRING, own.STRING_BACK)]
    at = [places(own.STRING, START, _AROUND), [sign * _CORNER, string]]
    narrow = made(joined("Moulding", bodies("Moulding", edges, at)), _WHITE)
    along(narrow, shares(edges[0], dirt.STRING, (0.2, 0.3), 0.08), 1, 103)
    site.add(narrow, f"Narrow moulding of the nave, {side}", entry=103, seen="seen")

    around = _around(side, own.CORNICE, own.CORNICE_BACK)
    edges = [Edge(s, r, own.CORNICE_TOP, _BELOW) for s, r in around]
    at = [places(own.CORNICE, START, _AROUND), [sign * _CORNER, cornice]]
    shape = joined("Cornice", bodies("Cornice", edges, at))
    *_, top, foot, count = starts(edges)
    broad = coated(shape, count, (_WHITE, 0), (_CEMENT, top - 1), (_WHITE, foot))
    points = shares(edges[0], dirt.CORNICE[side], dirt.CORNICE_TOP[side], 0.14)
    along(broad, points, 1, 104, dirt.ALONG[side])
    site.add(broad, f"Cornice of the nave, {side}", entry=104, seen="seen")
    return narrow, broad


def _low_wall(site: Site, side: Side, own: ModuleType) -> tuple[Any, list[Any]]:
    """The low wall, and the outer sides of its piers."""
    edge = Edge(side, own.LOW_WALL, own.LOW_WALL_TOP, own.LOW_WALL_FOOT)
    also = [*(row[0] for row in own.LOW_WALL_TOP.rows), *dirt.PANELS[side].places]
    (shape,) = bodies("Low wall", [edge], [places(own.LOW_WALL, START, _LOW_WALL_END, also=also)])
    # Its panels were red. The sun has bleached them, and the moulding over them is white.
    _, second, *_, top, foot, count = starts([edge])
    wall = coated(shape, count, (_WHITE, 0), (_CEMENT, top - 1), (_WHITE, foot))
    flat = dirt.LOW_WALL_TOP[side]
    inner = (dirt.INNER,) * (len(own.LOW_WALL_TOP) - len(flat))
    points = shares(edge, dirt.LOW_WALL[side], (*flat, *inner))
    along(wall, points, 1, 105, dirt.ALONG[side])
    lips = own.LOW_WALL.corners([corner.co.y for corner in wall.data.vertices])[:, -1, 1]
    panels(wall, lips, dirt.PANELS[side], [i <= second or i >= foot for i in range(count)])
    site.add(wall, f"Low wall of the nave, {side}", entry=105, seen="seen")

    piers = []
    for i, (start, end, proud) in enumerate(own.PIERS, 1):
        thing = coated(
            pier("Pier", edge, start, end, proud, _PIER_DEEP), 4, (_WHITE, 0), above=_CEMENT
        )
        _dirt_on_a_pier(thing, side, i - 1)
        site.add(thing, f"Pier of the nave, {side} {i}", entry=106, seen="seen")
        piers.append(thing)
    outer = {start: thing for (start, *_), thing in zip(own.PIERS, piers, strict=True)}
    for i, (start, end, *inwards) in enumerate(own.PIERS_BEHIND, 1):
        thing = made(pier_behind("Pier", edge, start, end, inwards, _BEHIND), _CEMENT)
        by_height(thing, ((0.0, dirt.INNER),), np.ones(4), dirt.INNER)
        name = f"Pier of the nave, {side} {i}, inner side"
        site.add(thing, name, parent=outer[start], seen="seen")
    return wall, piers


def _dirt_on_a_pier(thing: Any, side: Side, index: int) -> None:
    """They are counted from the front. Their ends lie deep in the wall, so that the joints beside
    them are dark."""
    upper, foot = dirt.PIERS[side][index]
    lip = [level for level in dirt.LOW_WALL[side] if level[0] > -0.15]
    levels = (-0.9, min(1.0, foot + 0.1)), (-0.75, foot), (-0.3, upper), (-0.17, upper), *lip
    by_height(thing, levels, np.array([2.4, 0.7, 0.7, 2.4]), dirt.LOW_WALL_TOP[side][1])


def _around(side: Side, run: object, back: object) -> tuple:
    return (side, run), (Side.BACK, back)
