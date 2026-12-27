"""The windows of the nave: frames, leaves with diagonal bars, balconies with their spouts and
railings, and the round window. Runs in Blender only.

Entries 91 to 95 and 102 of the parts list. The windows of one side are of one kind, but each leans
and sits in the wall in its own way, so each has its own measures in `left_openings.py` and
`right_openings.py`.

What nobody sees from below is a guess: the floor behind each slab, the foot of the leaves, and the
back edge and the upper side of the handrails. The irons are 1 cm thick, as on the front.
"""

from collections.abc import Sequence
from itertools import pairwise
from typing import Any

import numpy as np

from rebuild.church.kit import Material, builders, metals
from rebuild.church.kit.builders import Bar, chords
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, disc, rectangle, relief
from rebuild.church.kit.windows import GLASS, HELD, WOOD, single_panes
from rebuild.church.nave.openings import (
    SLAB,
    WINDOW_AT,
    Pair,
    Round,
    Window,
    around_window,
    at,
    inside_window,
    out_of,
)
from rebuild.church.nave.shaping import Place, move
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

_DEPTH = 0.30  # how far a frame reaches into the wall
_SOFT = 0.004
_JOINT = (0.004, 0.003)  # where the top board lies on the jambs: how wide and how deep
_BEYOND = 0.006
_BAR = 0.022
_COVER = 0.015  # how far the strip on the stile stands out
_SUNK = 0.005  # the boards behind the rail over them
_BOARD = 0.008  # the same of a board in a pane
_NEAR = 0.13  # a pane belongs to the light one whose place is so near

_BARS = 13  # of every railing
_HANDRAIL = (0.045, 0.024)  # how deep and how high
_SPOUT_TOP = 0.118  # above the foot of the slab
_IN_WALL = 0.040  # how far the slabs reach into it, so that none gapes where the wall is turned

_RING_DEPTH = 0.25
_IRON = 0.010  # how thick the bars of the round window are


def build(
    site: Site, side: Side, windows: Sequence[Window]
) -> tuple[list[Any], list[Any], list[Any]]:
    """The frames, their leaves and the slabs."""
    frames, leaves, slabs = [], [], []
    for it in windows:
        frame, leaf = _window(site, side, it)
        frames.append(frame)
        leaves.append(leaf)
        slabs.append(_balcony(site, side, it))
    return frames, leaves, slabs


def _window(site: Site, side: Side, it: Window) -> tuple[Any, Any]:
    place, name = Place(side, it.middle), f"{it.name} window on the {side}"
    around, inside = around_window(it), inside_window(it, foot=it.foot - 1)
    # The top board lies on both jambs. Each joint goes on a little into the free wall and into the
    # opening, so that it ends at their edges and not in a corner.
    joints = []
    for (a, _), (b, _), into in ((around[-1], inside[3], 1), (around[-2], inside[2], -1)):
        start, end = (
            (place.x(y), at(it.head, y, it.middle) - _JOINT[0] / 2)
            for y in (a - into * _BEYOND, b + into * _BEYOND)
        )
        joints.append(Bar(start, end, _JOINT[0], out=-_JOINT[1]).layer(0))
    layers = [Layer(place.flat(around), 0.0), *joints, Layer(place.flat(inside), None)]
    frame = made(relief("Frame", layers, _DEPTH), Material.WHITE_PLASTER, soft=_SOFT)
    place.stand(frame, lambda y, z: out_of(it.face, y, z, it.middle, WINDOW_AT))
    site.add(frame, f"Frame of the {name}", entry=91, seen="seen")

    layers = _leaves(place, it)
    thing = made(relief("Leaves", layers, WOOD), Material.PAINTED_WOOD)
    sheet = Layer(place.flat(inside_window(it, 0.004)), GLASS)
    tones = np.random.default_rng(it.seed)

    def look(middle: Pair) -> tuple[str, float]:
        along, up = place.along(middle[0]), middle[1]
        away = [(float(np.hypot(y - along, z - up)), tone) for y, z, tone in it.light]
        near = min(away, default=(1.0, 0.0))
        if near[0] < _NEAR:
            return Material.LIGHT_GLASS, near[1]
        return Material.DARK_GLASS, float(tones.uniform(-1, 1))

    panes = single_panes(sheet, layers, look)
    for part in (thing, panes):
        place.stand(part, lambda y, z: out_of(it.leaves, y, z, it.middle, WINDOW_AT))
    site.add(thing, f"The {name}", entry=92, seen="seen")
    site.add(panes, f"Panes of the {name}", parent=thing)
    return frame, thing


def _leaves(place: Place, it: Window) -> list[Layer]:
    foot, top = it.rail
    layers = [Layer(place.flat(inside_window(it, HELD)), 0.0)]
    fields = [
        (min(ends), max(ends))
        for (left, _, right), _ in it.lattices
        for ends in [(place.x(left), place.x(right))]
    ]
    layers += [Layer(rectangle(a, top, b, it.glass_to), None) for a, b in fields]
    layers += [Layer(place.flat(outline), _BOARD) for outline in it.boarded]
    for (left, middle, right), heights in it.lattices:
        layers += [bar.layer(0.0) for bar in _lattice(place, left, middle, right, heights)]
    layers += [Layer(rectangle(a, it.foot + 0.1, b, foot), _SUNK) for a, b in fields]
    (left, right), high = it.cover, it.glass_to
    x = place.x((left + right) / 2)
    return [*layers, Bar((x, it.foot), (x, high), right - left, out=_COVER).layer(0.0)]


def _lattice(
    place: Place, left: float, middle: float, right: float, heights: Sequence[float]
) -> list[Bar]:
    """Two bars that cross from side to side and meet at these heights."""
    result = []
    for near, far in ((left, right), (right, left)):
        ways = [middle, near, middle, far, middle, near, middle]
        corners = [(place.x(y), z) for y, z in zip(ways, heights, strict=True)]
        result += [Bar(a, b, _BAR) for a, b in pairwise(corners)]
    return result


def _balcony(site: Site, side: Side, window: Window) -> Any:
    it, place = window.balcony, Place(side, window.balcony.middle)
    profile = [(inset / 1000, z) for inset, z in zip(it.insets, SLAB, strict=True)]
    thing = builders.balcony(
        place.spot,
        it.wide,
        it.out,
        it.rail.top - it.foot,
        slab=profile,
        shoulder=[out / 1000 for out in it.shoulders],
        bow=it.bow,
        rail_width=it.rail.wide,
        rail_out=it.rail.out,
        bars=_BARS,
        bulge=it.bulge,
        rings_at=it.rings - it.foot,
        railing_material=Material.RUSTY_METAL,
        handrail=_HANDRAIL,
        is_far=True,
    )
    top = max(z for _, _, z in _corners(thing.spout))

    def hanging(aside: float = 0.0, up: float = 0.0) -> Any:
        def moved(at: np.ndarray) -> np.ndarray:
            x, y, z = at.T
            x = x + aside
            along = place.along(x) - it.middle
            wall = it.wall[0] + it.wall[1] * along
            deep = y - wall + np.where(y > 0, _IN_WALL, 0)
            return np.stack([x, deep, z + it.foot + up + it.rises * along], axis=1)

        return moved

    def standing(at: np.ndarray) -> np.ndarray:
        x, y, z = at.T
        x = x + place.x(it.rail.middle)
        along = place.along(x)
        level = np.full(len(x), it.rail.top - 0.02)
        face = out_of(window.face, along, level, window.middle, WINDOW_AT)
        rise = it.rail.rises * (along - it.rail.middle)
        return np.stack([x, y - face, z + it.foot + rise], axis=1)

    move(thing.slab, hanging())
    move(thing.spout, hanging(place.x(it.spout), _SPOUT_TOP - top))
    move(thing.railing, standing)
    name = f"{window.name} window on the {side}"
    site.add(thing.slab, f"Balcony slab of the {name}", entry=93, seen="seen")
    site.add(thing.spout, f"Spout below the {name}", entry=94, seen="seen")
    site.add(thing.railing, f"Railing of the {name}", entry=95, seen="seen")
    before = Place(side, window.middle)
    floor = made(_floor(before, window, SLAB[-1]), Material.WHITE_PLASTER, before.spot)
    site.add(floor, f"Floor before the {name}", seen="invented", parent=thing.slab)
    return thing.slab


def _corners(thing: Any) -> np.ndarray:
    return np.array([corner.co[:] for corner in thing.data.vertices])


def _floor(place: Place, it: Window, high: float) -> Shape:
    """Between the jambs, from the top of the slab up to the leaves."""
    zero = it.balcony.foot + high
    wall, middle = it.balcony.wall[0], np.array(it.middle)
    leaf = float(out_of(it.leaves, middle, np.array(zero), it.middle, WINDOW_AT))
    way = [
        (wall + 0.045, zero - 0.006), (wall - 0.030, zero + 0.010), (leaf + 0.050, zero + 0.030),
        (leaf - 0.025, zero + 0.045), (leaf - 0.025, zero - 0.030), (wall + 0.045, zero - 0.030),
    ]  # fmt: skip
    out, z = np.array(way).T
    ends = sorted(place.x(y) for y, _ in inside_window(it, 0.01)[:2])
    return lofted("Floor", [np.column_stack([np.full(len(z), x), -out, z]) for x in ends])


def round_window(site: Site, side: Side, it: Round) -> Any:
    """The ring, and in it two layers of bars that cross."""
    (y0, z0, wide), (y1, z1, free) = it.outer, it.inner
    place = Place(side, y1)

    def face(along: np.ndarray, up: np.ndarray) -> np.ndarray:
        return out_of(it.face, along, up, y1, z1)

    layers = [Layer(disc((place.x(y0), z0), wide), 0.0), Layer(disc((0.0, z1), free), None)]
    ring = made(relief("Ring", layers, _RING_DEPTH), Material.WHITE_PLASTER, soft=_SOFT)
    x, z = place.x(it.crossing[0]), it.crossing[1]
    # The crossing is not quite the middle of the ring, so all bars reach a little into it.
    bars = [
        Bar((a[0] + x, a[1] + z), (b[0] + x, b[1] + z), wide)
        for bar in chords(free + HELD, it.spacing, 45, max(it.bars))
        for a, b in [(bar.start, bar.end)]
        for wide in [it.bars[0 if (b[0] - a[0]) * (b[1] - a[1]) * place.sense < 0 else 1]]
    ]
    layers = [Layer(disc((0.0, z1), free + HELD), it.bars_at)]
    layers += [
        Layer(disc((0.0, z1), free + 2 * HELD), None),
        *(bar.layer(it.bars_at) for bar in bars),
    ]
    irons = made(relief("Bars", layers, it.bars_at + _IRON), Material.BARE_METAL)
    irons.data.materials[0] = metals.grey()
    tones = np.random.default_rng(921)
    sheet = Layer(disc((0.0, z1), free + 0.004), it.bars_at + _IRON + 0.006)
    panes = single_panes(
        sheet, layers, lambda _: (Material.DARK_GLASS, float(tones.uniform(-1, 1)))
    )
    for part in (ring, irons, panes):
        place.stand(part, face)
    site.add(ring, f"Round window on the {side}", entry=102, seen="seen")
    site.add(irons, f"Bars of the round window on the {side}", parent=ring)
    site.add(panes, f"Panes of the round window on the {side}", parent=ring)
    return ring
