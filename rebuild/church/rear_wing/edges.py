"""The mouldings, cornices and low walls of the rear wing, low and high. Runs in Blender only.

Entries 123 to 127, 144 to 147, 154, 155 and 231 of the parts list. On the back wall the low cornice
rises with the roofs, and the upper one runs around it level.
"""

from collections.abc import Sequence
from types import ModuleType
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.cuts import cut_out
from rebuild.church.kit.dirt import Panels, along, by_height, on_a_pier, on_top, panels, shares
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.runs import Edge, block, bodies, pier, places, starts, turned
from rebuild.church.kit.walls import coated
from rebuild.church.rear_wing import dirt, left, middle, right
from rebuild.church.rear_wing.walls import SIDES, START
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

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
_FOOT = -0.6  # of the piers, from their top
_WHITE, _CEMENT = Material.WHITE_PLASTER, Material.CEMENT
# Where the narrow moulding was knocked off, as places along and up from its lip: around the third
# pipe on the left, and a piece of its lower edge before the third one on the right.
_BROKEN: dict[Side, Sequence[tuple[float, float]]] = {
    Side.LEFT: (
        (41.752, -0.13), (42.052, -0.13), (42.058, -0.09), (42.046, -0.065), (42.022, -0.045),
        (42.010, -0.02), (42.008, 0.02), (41.770, 0.02), (41.768, -0.03), (41.757, -0.07),
        (41.744, -0.10),
    ),
    Side.RIGHT: (
        (41.618, -0.13), (41.752, -0.13), (41.744, -0.085), (41.722, -0.060), (41.700, -0.052),
        (41.672, -0.068), (41.640, -0.084),
    ),
}  # fmt: skip
_LEFT_OVER = 0.0025  # what still sticks to the wall there


def build(site: Site) -> None:
    for side, own, sign in SIDES:
        _low(site, side, own, sign)
    _high(site)


def _low(site: Site, side: Side, own: ModuleType, sign: int) -> None:
    _narrow_moulding(site, side, own)

    edges = [Edge(side, own.CORNICE, own.CORNICE_TOP, _BELOW)]
    edges.append(Edge(Side.BACK, own.RAKE, own.RAKE_TOP, _BELOW))
    ends = places(own.RAKE, sign * _CORNER, own.RAKE_END)
    level, rising = bodies("Cornice", edges, [places(own.CORNICE, START, _AROUND), ends])
    thing = _white(level, edges)
    points = shares(edges[0], dirt.CORNICE[side], dirt.CORNICE_TOP[side], 0.14, edges)
    along(thing, points, 1, 124, dirt.CORNICE_ALONG[side])
    site.add(thing, f"Cornice of the rear wing, {side}", entry=124, seen="seen")
    face = float(middle.FACE.at(own.RAKE_END, 8.6))
    parts = turned(rising, starts(edges)[-1], Side.BACK, own.RAKE_END, face, _INSIDE)
    thing = _white(joined("Cornice", parts), edges)
    along(thing, shares(edges[1], dirt.RAKE[side], dirt.RAKE_TOP, 0.14, edges), 0, 154)
    site.add(thing, f"Moulding of the low back wall, {side}", entry=154, seen="seen")

    edge = Edge(side, own.LOW_WALL, own.LOW_WALL_TOP, own.LOW_WALL_FOOT)
    thing = _low_wall(edge, [places(own.LOW_WALL, START, _LOW_WALL_END, also=_also(side))])
    points = shares(edge, dirt.LOW_WALL[side], _top(edge, dirt.LOW_WALL_TOP[side]))
    along(thing, points, 1, 125, dirt.LOW_WALL_ALONG[side])
    on_top(thing, points, _is_top(edge), 1, 1250)
    _panels(thing, edge, dirt.PANELS[side])
    site.add(thing, f"Low wall of the rear wing, {side}", entry=125, seen="seen")
    flat = dirt.LOW_WALL_TOP[side][1]
    for i, (start, end, proud) in enumerate(own.PIERS, 1):
        thing = _pier(edge, start, end, proud)
        on_a_pier(thing, dirt.PIERS[side][i - 1], dirt.LOW_WALL[side], flat, _FOOT)
        site.add(thing, f"Pier of the rear wing, {side} {i}", entry=126, seen="seen")
    shape = block("Block", own.BLOCK, own.BLOCK_LEVELS, own.BLOCK_HOLLOW)
    thing = coated(shape, 6, (_WHITE, 0), above=_CEMENT)
    hollow = (1, 2, 3) if sign < 0 else (0, 4, 5)
    by_height(thing, dirt.BLOCK[side], np.isin(np.arange(6), hollow) + 1.0, flat)
    site.add(thing, f"Corner block of the rear wing, {side}", entry=127, seen="seen")

    # The block at the upper end does not touch the upper wall, and mortar closes the gap.
    inner, outer = sorted((own.END_BLOCK[0], own.END_BLOCK[2]), key=abs)
    shape = block("Block", own.END_BLOCK, own.END_BLOCK_LEVELS)
    thing = coated(shape, 4, (_WHITE, 0), above=_CEMENT)
    by_height(thing, dirt.END_BLOCK, np.array([1.6, 1.0, 1.0, 1.6]), flat)
    name = f"Block at the upper end of the low back wall, {side}"
    site.add(thing, name, entry=231, seen="seen")
    wall = min(float(own.UPPER_FACE.at(47.5, z)) for z in (8.4, 8.8, 9.2))
    first, last = sorted((sign * (wall - _INTO_WALL), inner + sign * _INTO_WALL))
    plan = first, own.END_BLOCK[1] + _INTO_WALL, last, face - 0.015
    gap = made(block("Mortar", plan, _GAP), _CEMENT)
    by_height(gap, ((0.0, dirt.INNER),), np.ones(4), dirt.INNER)
    site.add(gap, f"{name}, mortar beside it", parent=thing)

    edge = Edge(Side.BACK, own.COVER, own.COVER_TOP, _DOWN)
    # It ends just inside both blocks.
    ends = min(own.BLOCK[0], own.BLOCK[2], key=abs) + sign * 0.01, outer - sign * 0.01
    at = places(own.COVER, *ends, also=dirt.COVERS[side].places)
    thing = _low_wall(edge, [at], "Cover")
    points = shares(edge, dirt.COVER[side], _top(edge, dirt.COVER_TOP[side]))
    along(thing, points, 0, 155)
    on_top(thing, points, _is_top(edge), 0, 1550)
    _panels(thing, edge, dirt.COVERS[side], axis=0)
    site.add(thing, f"Cover of the low back wall, {side}", entry=155, seen="seen")


def _narrow_moulding(site: Site, side: Side, own: ModuleType) -> None:
    edges = [Edge(side, own.STRING, _INTO, _BELOW)]
    also = [y for y, _ in dirt.STRING_ALONG[side]]
    at = [places(own.STRING, START, _STRING_END, also=also)]
    if side is Side.RIGHT:
        edges.append(Edge(Side.BACK, own.STRING_BACK, _INTO, _BELOW))
        at = [places(own.STRING, START, _AROUND, also=also), [_CORNER, 9.07]]
    thing = made(joined("Moulding", bodies("Moulding", edges, at)), _WHITE)
    points = shares(edges[0], dirt.STRING[side], (0.4, 0.4), 0.06, edges)
    along(thing, points, 1, 123, dirt.STRING_ALONG[side])
    cut_out(thing, [_broken(side, own)])
    site.add(thing, f"Narrow moulding of the rear wing, {side}", entry=123, seen="seen")


def _broken(side: Side, own: ModuleType) -> Shape:
    """What has to be cut away from the narrow moulding."""
    sense = round(sum(side.right))
    way = np.array(_BROKEN[side])[::sense]
    y = way[:, 0]
    z = own.STRING.corners(y.tolist())[:, -1, 1] + way[:, 1]
    rings = []
    for out in (_LEFT_OVER, 0.2):
        x = side.outwards[0] * (own.FACE.at(y, z) + out)
        rings.append(np.column_stack([x, y, z]))
    return lofted("Broken", rings)


def _high(site: Site) -> None:
    around = [(Side.RIGHT, right), (Side.BACK, middle), (Side.LEFT, left)]
    axes = {Side.RIGHT: 1, Side.BACK: 0, Side.LEFT: 1}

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
    for (side, _), edge, shape in zip(
        around, edges, bodies("Moulding", edges, at("STRING")), strict=True
    ):
        thing = made(shape, _WHITE)
        points = shares(edge, dirt.UPPER_STRING[side], dirt.UPPER_STRING_TOP, 0.06, edges)
        along(thing, points, axes[side], 144, dirt.UPPER_ALONG[side])
        # In front of y 41 the right one was seen from the air alone.
        seen = "partly seen" if side is Side.RIGHT else "seen"
        site.add(thing, f"Upper narrow moulding of the rear wing, {side}", entry=144, seen=seen)

    tops = runs("CORNICE_TOP")
    edges = [
        Edge(s, r, top, _BELOW)
        for (s, _), r, top in zip(around, runs("CORNICE"), tops, strict=True)
    ]
    for (side, _), edge, shape in zip(
        around, edges, bodies("Cornice", edges, at("CORNICE")), strict=True
    ):
        thing = _white(shape, edges)
        levels, top = dirt.UPPER_CORNICE[side], dirt.UPPER_CORNICE_TOP[side]
        points = shares(edge, levels, top, 0.12, edges)
        along(thing, points, axes[side], 145, dirt.UPPER_ALONG[side])
        seen = "partly seen" if side is Side.RIGHT else "seen"
        site.add(thing, f"Upper cornice of the rear wing, {side}", entry=145, seen=seen)

    for side, own, _ in SIDES:
        seen = "partly seen" if side is Side.RIGHT else "seen"
        edge = Edge(side, own.UPPER_LOW_WALL, own.UPPER_LOW_WALL_TOP, own.UPPER_LOW_WALL_FOOT)
        also = [*dirt.UPPER_PANELS[side].places, *(y for y, _ in dirt.UPPER_ALONG[side])]
        thing = _low_wall(edge, [places(edge.run, START, _LOW_WALL_END, also=also)])
        levels = dirt.UPPER_LOW_WALL[side]
        points = shares(edge, levels, _top(edge, dirt.UPPER_LOW_WALL_TOP[side]))
        along(thing, points, 1, 146, dirt.UPPER_ALONG[side])
        on_top(thing, points, _is_top(edge), 1, 1460)
        _panels(thing, edge, dirt.UPPER_PANELS[side])
        site.add(thing, f"Upper low wall of the rear wing, {side}", entry=146, seen=seen)
        flat = dirt.UPPER_LOW_WALL_TOP[side][1]
        for i, (start, end, proud) in enumerate(own.UPPER_PIERS, 1):
            thing = _pier(edge, start, end, proud)
            on_a_pier(thing, dirt.UPPER_PIERS[side][i - 1], levels, flat, _FOOT)
            name = f"Upper pier of the rear wing, {side} {i}"
            site.add(thing, name, entry=147, seen="partly seen")


def _also(side: Side) -> list[float]:
    return [*dirt.PANELS[side].places, *(y for y, _ in dirt.LOW_WALL_ALONG[side])]


def _top(edge: Edge, flat: Sequence[float]) -> tuple[float, ...]:
    """What looks up has its own shares, and everything behind it is black."""
    return (*flat, *(dirt.INNER,) * (len(edge.top) - len(flat)))


def _is_top(edge: Edge) -> list[bool]:
    *_, top, foot, count = starts([edge])
    return [top <= i < foot for i in range(count)]


def _panels(thing: Any, edge: Edge, own: Panels, axis: int = 1) -> None:
    """The growth and the red on what lies below the moulding of a low wall."""
    _, second, *_, _, foot, count = starts([edge])
    is_panel = [i <= second or i >= foot for i in range(count)]
    panels(thing, edge.run, own, is_panel, axis)


def _white(shape: Shape, edges: Sequence[Edge]) -> Any:
    """A cornice: white, with mortar on what faces up."""
    *_, top, foot, count = starts(edges)
    return coated(shape, count, (_WHITE, 0), (_CEMENT, top - 1), (_WHITE, foot))


def _pier(edge: Edge, start: float, end: float, proud: float) -> Any:
    return coated(pier("Pier", edge, start, end, proud), 4, (_WHITE, 0), above=_CEMENT)


def _low_wall(edge: Edge, at: Sequence[Sequence[float]], name: str = "Low wall") -> Any:
    """All of it is the white one. How much of a red coat lies on its panels comes with the dirt."""
    (shape,) = bodies(name, [edge], at)
    *_, top, foot, count = starts([edge])
    coats = (_WHITE, 0), (_CEMENT, top - 1), (_WHITE, foot)
    # Where the back one ends over the cap of a corner block, one sees it as a step of the top.
    return coated(shape, count, *coats, ends=_CEMENT)
