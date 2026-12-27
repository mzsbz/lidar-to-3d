"""The mouldings, cornices and low walls of the rear wing, low and high. Runs in Blender only.

Entries 123 to 127, 144 to 147, 154, 155 and 267 of the parts list. On the back wall the low cornice
rises with the roofs, and the upper one runs around it level.
"""

from rebuild.church.kit import Material
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.runs import Edge, block, bodies, pier, places, starts, turned
from rebuild.church.kit.walls import bleached, coated
from rebuild.church.rear_wing import left, middle, right
from rebuild.church.rear_wing.walls import SIDES, START
from rebuild.for_blender.site import Site
from rebuild.views import Side

# How a moulding goes on inside the wall, behind its lip and below its first corner.
_INTO = ((60, 10), (150, 10))
_BELOW = ((90, 0),)
_DOWN = ((0, -350),)  # how a low back wall goes on below its first corner, into the moulding
_AROUND = 49.0  # beyond the back wall, so that the mitre decides where a side ends
_CORNER = 10.5
_LOW_WALL_END = 47.2  # inside the corner blocks
_INSIDE = 47.42  # behind the face of the back wall
_INTO_WALL = 0.02
_GAP = ((0, 8350), (0, 9190))  # from inside the moulding to inside the cap of the block over it
_STRING_END = 46.51  # on the left it is broken off here, and corner.py goes on
_BLEACHED = 0.8  # how much of the red paint of the upper low walls is gone
_WHITE, _RED, _CEMENT = Material.WHITE_PLASTER, Material.RED_PLASTER, Material.CEMENT


def build(site: Site) -> None:
    for side, own, sign in SIDES:
        _low(site, side, own, sign)
    _high(site)


def _low(site: Site, side: Side, own, sign: int) -> None:
    edges = [Edge(side, own.STRING, _INTO, _BELOW)]
    at = [places(own.STRING, START, _STRING_END)]
    if side is Side.RIGHT:
        edges.append(Edge(Side.BACK, own.STRING_BACK, _INTO, _BELOW))
        at = [places(own.STRING, START, _AROUND), [_CORNER, 9.07]]
        pieces = bodies("Moulding", edges, at)
    else:  # it was cut away for three of the drain pipes
        ends = [START, *(y for gap in own.STRING_GAPS for y in gap), _STRING_END]
        pieces = [
            body
            for a, b in zip(ends[::2], ends[1::2], strict=True)
            for body in bodies("Moulding", edges, [places(own.STRING, a, b)])
        ]
    thing = made(joined("Moulding", pieces), _WHITE)
    site.add(thing, f"Narrow moulding of the rear wing, {side}", entry=123, seen="seen")

    edges = [Edge(side, own.CORNICE, own.CORNICE_TOP, _BELOW)]
    edges.append(Edge(Side.BACK, own.RAKE, own.RAKE_TOP, _BELOW))
    ends = places(own.RAKE, sign * _CORNER, own.RAKE_END)
    along, rising = bodies("Cornice", edges, [places(own.CORNICE, START, _AROUND), ends])
    thing = _white(along, edges)
    site.add(thing, f"Cornice of the rear wing, {side}", entry=124, seen="seen")
    face = float(middle.FACE.at(own.RAKE_END, 8.6))
    parts = turned(rising, starts(edges)[-1], Side.BACK, own.RAKE_END, face, _INSIDE)
    thing = _white(joined("Cornice", parts), edges)
    site.add(thing, f"Moulding of the low back wall, {side}", entry=154, seen="seen")

    edge = Edge(side, own.LOW_WALL, own.LOW_WALL_TOP, own.LOW_WALL_FOOT)
    thing = _low_wall(edge)
    site.add(thing, f"Low wall of the rear wing, {side}", entry=125, seen="seen")
    for i, (start, end, proud) in enumerate(own.PIERS, 1):
        thing = _pier(edge, start, end, proud)
        site.add(thing, f"Pier of the rear wing, {side} {i}", entry=126, seen="seen")
    shape = block("Block", own.BLOCK, own.BLOCK_LEVELS, own.BLOCK_HOLLOW)
    thing = coated(shape, 6, (_WHITE, 0), above=_CEMENT)
    site.add(thing, f"Corner block of the rear wing, {side}", entry=127, seen="seen")

    # The block at the upper end does not touch the upper wall, and mortar closes the gap.
    inner, outer = sorted((own.END_BLOCK[0], own.END_BLOCK[2]), key=abs)
    shape = block("Block", own.END_BLOCK, own.END_BLOCK_LEVELS)
    thing = coated(shape, 4, (_WHITE, 0), above=_CEMENT)
    name = f"Block at the upper end of the low back wall, {side}"
    site.add(thing, name, entry=267, seen="seen")
    wall = min(float(own.UPPER_FACE.at(47.5, z)) for z in (8.4, 8.8, 9.2))
    first, last = sorted((sign * (wall - _INTO_WALL), inner + sign * _INTO_WALL))
    plan = first, own.END_BLOCK[1] + _INTO_WALL, last, face - 0.015
    gap = made(block("Mortar", plan, _GAP), _RED)
    site.add(gap, f"{name}, mortar beside it", parent=thing)

    edge = Edge(Side.BACK, own.COVER, own.COVER_TOP, _DOWN)
    # It ends just inside both blocks.
    ends = min(own.BLOCK[0], own.BLOCK[2], key=abs) + sign * 0.01, outer - sign * 0.01
    (shape,) = bodies("Cover", [edge], [places(own.COVER, *ends)])
    _, second, *_, top, foot, count = starts([edge])
    thing = coated(shape, count, (_RED, 0), (_WHITE, second), (_CEMENT, top - 1), (_RED, foot))
    site.add(thing, f"Cover of the low back wall, {side}", entry=155, seen="seen")


def _high(site: Site) -> None:
    around = [(Side.RIGHT, right), (Side.BACK, middle), (Side.LEFT, left)]

    def runs(name: str) -> list:
        return [getattr(own, name if own is middle else f"UPPER_{name}") for _, own in around]

    def at(name: str) -> list[list[float]]:
        first, back, last = runs(name)
        return [
            places(first, START, _AROUND),
            places(back, _CORNER, -_CORNER),
            places(last, _AROUND, START),
        ]

    tops = runs("STRING_TOP")
    edges = [
        Edge(s, r, top, _BELOW) for (s, _), r, top in zip(around, runs("STRING"), tops, strict=True)
    ]
    for (side, _), shape in zip(around, bodies("Moulding", edges, at("STRING")), strict=True):
        thing = made(shape, _WHITE)
        # In front of y 41 the right one was seen from the air alone.
        seen = "partly seen" if side is Side.RIGHT else "seen"
        site.add(thing, f"Upper narrow moulding of the rear wing, {side}", entry=144, seen=seen)

    tops = runs("CORNICE_TOP")
    edges = [
        Edge(s, r, top, _BELOW)
        for (s, _), r, top in zip(around, runs("CORNICE"), tops, strict=True)
    ]
    for (side, _), shape in zip(around, bodies("Cornice", edges, at("CORNICE")), strict=True):
        thing = _white(shape, edges)
        seen = "partly seen" if side is Side.RIGHT else "seen"
        site.add(thing, f"Upper cornice of the rear wing, {side}", entry=145, seen=seen)

    for side, own, _ in SIDES:
        seen = "partly seen" if side is Side.RIGHT else "seen"
        edge = Edge(side, own.UPPER_LOW_WALL, own.UPPER_LOW_WALL_TOP, own.UPPER_LOW_WALL_FOOT)
        thing = _low_wall(edge)
        bleached(thing, _BLEACHED)
        site.add(thing, f"Upper low wall of the rear wing, {side}", entry=146, seen=seen)
        for i, (start, end, proud) in enumerate(own.UPPER_PIERS, 1):
            thing = _pier(edge, start, end, proud)
            name = f"Upper pier of the rear wing, {side} {i}"
            site.add(thing, name, entry=147, seen="partly seen")


def _white(shape, edges):
    """A cornice: white, with mortar on what faces up."""
    *_, top, foot, count = starts(edges)
    return coated(shape, count, (_WHITE, 0), (_CEMENT, top - 1), (_WHITE, foot))


def _pier(edge: Edge, start: float, end: float, proud: float):
    return coated(pier("Pier", edge, start, end, proud), 4, (_WHITE, 0), above=_CEMENT)


def _low_wall(edge: Edge):
    """Red, with a white moulding along its top."""
    (shape,) = bodies("Low wall", [edge], [places(edge.run, START, _LOW_WALL_END)])
    _, second, *_, top, foot, count = starts([edge])
    coats = (_RED, 0), (_WHITE, second), (_CEMENT, top - 1), (_RED, foot)
    # Where the back one ends over the cap of a corner block, one sees it as a step of the top.
    return coated(shape, count, *coats, ends=_CEMENT)
