"""What runs along the top of the nave's long walls. Runs in Blender only.

Entries 103 to 107 and 110 of the parts list: the narrow moulding and the cornice, which both go
around the corner at the back, the low wall over them with its piers and corner blocks, and the
gutter behind it.
"""

from typing import Any

from rebuild.church.kit import Material
from rebuild.church.kit.gutters import gutter
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.runs import Edge, block, bodies, pier, places, starts
from rebuild.church.kit.walls import bleached, coated
from rebuild.church.nave import roof_heights
from rebuild.church.nave.roof import EAVES
from rebuild.church.nave.walls import SIDES, START
from rebuild.for_blender.site import Site
from rebuild.views import Side

# How a moulding goes on inside the wall, behind its lip and below its first corner.
_INTO = ((80, 10), (170, 10))
_BELOW = ((90, 0),)
_AROUND = 33.0  # beyond the back wall, so that the mitre decides where a side ends
_CORNER = 12.0
_PIER_DEEP = 150  # millimetres, half as deep as the low wall
_ENDS = {Side.LEFT: (-10.55, -10.55), Side.RIGHT: (10.64, 10.55)}  # of what goes around the corner
_LOW_WALL_END = 31.65  # inside the corner blocks
_ROOF_END = 31.80  # inside the back wall
_BLEACHED = 0.9  # how much of the red paint of the low walls is gone


def build(site: Site) -> dict[Side, Any]:
    """The narrow moulding of each side."""
    strings = {}
    for side, own, sign in SIDES:
        string, cornice = _ENDS[side]
        edges = [Edge(s, r, _INTO, _BELOW) for s, r in _around(side, own.STRING, own.STRING_BACK)]
        at = [places(own.STRING, START, _AROUND), [sign * _CORNER, string]]
        shape = joined("Moulding", bodies("Moulding", edges, at))
        thing = made(shape, Material.WHITE_PLASTER)
        site.add(thing, f"Narrow moulding of the nave, {side}", entry=103, seen="seen")
        strings[side] = thing

        around = _around(side, own.CORNICE, own.CORNICE_BACK)
        edges = [Edge(s, r, own.CORNICE_TOP, _BELOW) for s, r in around]
        at = [places(own.CORNICE, START, _AROUND), [sign * _CORNER, cornice]]
        shape = joined("Cornice", bodies("Cornice", edges, at))
        *_, top, foot, count = starts(edges)
        white, red, cement = Material.WHITE_PLASTER, Material.RED_PLASTER, Material.CEMENT
        thing = coated(shape, count, (white, 0), (cement, top - 1), (white, foot))
        site.add(thing, f"Cornice of the nave, {side}", entry=104, seen="seen")

        edge = Edge(side, own.LOW_WALL, own.LOW_WALL_TOP, own.LOW_WALL_FOOT)
        last = Edge(side, own.LOW_WALL, own.LOW_WALL_LAST_TOP, own.LOW_WALL_FOOT)
        seam = sum(own.PIERS[-1][:2]) / 2  # hidden by the last pier
        pieces = (edge, START, seam), (last, seam, _LOW_WALL_END)
        shape = joined(
            "Low wall",
            [
                body
                for piece, start, end in pieces
                for body in bodies("Low wall", [piece], [places(own.LOW_WALL, start, end)])
            ],
        )
        # Its panels were red. The sun has bleached them, and the moulding over them is white.
        _, second, *_, top, foot, count = starts([edge])
        coats = (red, 0), (white, second), (cement, top - 1), (red, foot)
        thing = coated(shape, count, *coats)
        bleached(thing, _BLEACHED)
        site.add(thing, f"Low wall of the nave, {side}", entry=105, seen="seen")
        for i, (start, end, proud) in enumerate(own.PIERS, 1):
            shape = pier("Pier", edge, start, end, proud, _PIER_DEEP)
            thing = coated(shape, 4, (white, 0), above=cement)
            site.add(thing, f"Pier of the nave, {side} {i}", entry=106, seen="seen")
        shape = block("Block", own.BLOCK, own.BLOCK_LEVELS, own.BLOCK_HOLLOW)
        thing = coated(shape, 6, (white, 0), above=cement)
        site.add(thing, f"Corner block of the nave, {side}", entry=107, seen="seen")

        heights = roof_heights.LEFT if side is Side.LEFT else roof_heights.RIGHT
        ends = (START, _ROOF_END)
        shape = gutter(EAVES[side], heights, own.GUTTER, own.LOW_WALL, ends)
        thing = made(shape, cement)
        site.add(thing, f"Gutter of the nave, {side}", entry=110, seen="seen")
    return strings


def _around(side: Side, run: object, back: object) -> tuple:
    return (side, run), (Side.BACK, back)
