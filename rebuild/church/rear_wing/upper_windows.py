"""The windows in the upper walls of the rear wing, with their sills. Runs in Blender only.

Entries 131 to 133 of the parts list. Three flat white boards lie flush with the wall around each,
and one leaf with small panes stands behind them. Each window has its own measures in
`upper_openings.py`.

What the scan does not show is a guess: how deep the frame reaches into the wall, and the back of
the leaf. Behind the third window on the left, whose uppermost panes are gone, a black board stands
for the dark room.
"""

from dataclasses import replace
from typing import Any

import numpy as np

from rebuild.church.kit import Material, metals, plaster, stone, worn_plaster
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.relief import Layer, bar, rectangle, relief
from rebuild.church.kit.shaping import Place, fine
from rebuild.church.kit.windows import WOOD, single_panes
from rebuild.church.rear_wing.openings import GROOVE
from rebuild.church.rear_wing.upper_openings import SILLS, WINDOWS, Pair, Sill, UpperWindow
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

_DEPTH = 0.30  # how far a frame reaches into the wall
_HIDDEN = (0.04, 0.10)  # how much wider it is inside the wall, and from how deep on
_JOINT = 0.004  # how deep the paint lies between two boards
_GAP = 0.0035  # half of what is between them
_ROUND = 0.03  # the lower outer corners of the jambs
_SOFT = 0.003
_BORDER, _PROUD = 0.040, 0.005  # the border of the larger pane: how wide, and how far it stands out
_DARK = 0.02
_SILL_STEP, _SILL_DEEP = 0.12, 0.12
_BELOW = 0.02  # how far the hole in the wall goes on below the leaf and the jambs, behind the sill


def build(site: Site, side: Side, face: Face) -> list[Any]:
    """The frames, on which marks may be put."""
    frames = []
    for it in WINDOWS[side]:
        place = Place(side, (it.hole[0] + it.hole[1]) / 2)
        name = f"{it.name.lower()} upper window, {side}"
        frame = _frame(place, face, it)
        site.add(frame, f"Frame of the {name}", entry=131, seen=it.seen)
        frames.append(frame)
        leaf, others = _leaf(place, face, it)
        site.add(leaf, f"The {name}", entry=132, seen=it.seen)
        for what, part in others.items():
            site.add(part, f"{what} of the {name}", parent=leaf)
    for it, window in zip(SILLS[side], WINDOWS[side], strict=True):
        sill = made(_sill(side, face, it), Material.WHITE_PLASTER, soft=0.004)
        sill.data.materials[0] = worn_plaster.sooty(plaster.WHITE)
        growth = np.full(len(sill.data.vertices), it.dirt)
        attributes.write(sill.data, stone.GROWTH, "FLOAT", "POINT", growth)
        name = f"Sill of the {window.name.lower()} upper window, {side}"
        site.add(sill, name, entry=133, seen=it.seen)
    return frames


def holes(side: Side) -> list[list[Pair]]:
    """What has to be left out of the wall for the boards, the leaves and the sills."""
    result = []
    for it in WINDOWS[side]:
        a, b, foot, top = it.hole
        below = min(foot, *it.feet) - _BELOW
        result.append(_around(replace(it, hole=(a, b, below, top)), GROOVE))
    return result


def _around(it: UpperWindow, grown: float = 0.0) -> list[Pair]:
    """The outline of the boards with what is between them. The lower outer corners are round."""
    a, b, foot, _ = it.hole
    near, far, top = it.outer
    first, last = it.feet
    near, far, top = near - grown, far + grown, top + grown
    first, last, foot = first - grown, last - grown, foot - grown
    r = _ROUND
    return [
        (near + r, first), (a, first), (a, foot), (b, foot), (b, last), (far - r, last),
        (far - 0.3 * r, last + 0.3 * r), (far, last + r), (far, top), (near, top),
        (near, first + r), (near + 0.3 * r, first + 0.3 * r),
    ]  # fmt: skip


def _boards(it: UpperWindow) -> list[list[Pair]]:
    a, b, _, top = it.hole
    near, far, upper = it.outer
    start, end, under = it.head
    r = _ROUND
    jambs = []
    for inner, outer, foot, is_below in (
        (a, near, it.feet[0], start < a), (b, far, it.feet[1], end > b),
    ):  # fmt: skip
        way = np.sign(outer - inner)
        high = under - _GAP if is_below else upper
        jambs.append(
            [(inner, foot), (outer - way * r, foot), (outer - way * 0.3 * r, foot + 0.3 * r),
             (outer, foot + r), (outer, high), (inner, high)][:: round(way)]
        )  # fmt: skip
    first = start if start < a else a + 2 * _GAP
    last = end if end > b else b - 2 * _GAP
    # Between the jambs the head comes down to the opening. Beside them it ends above the joint.
    head = [(a, top), (b, top)]
    if end > b:
        head += [(b, under + _GAP), (last, under + _GAP)]
    head += [(last, upper), (first, upper)]
    if start < a:
        head += [(first, under + _GAP), (a, under + _GAP)]
    return [*jambs, head]


def _frame(place: Place, face: Face, it: UpperWindow) -> Any:
    grown, deep = _HIDDEN
    layers = [
        Layer(place.flat(fine(_around(it, grown))), deep),
        Layer(place.flat(fine(_around(it, -0.001))), _JOINT),
        Layer(place.flat(_corners(it.hole)), None),
    ]
    pieces = [relief("Lining", layers, _DEPTH)]
    for outline in _boards(it):
        pieces.append(relief("Board", [Layer(place.flat(fine(outline)), 0.0)], deep + 0.05))
    thing = made(joined("Frame", pieces), Material.PAINTED_WOOD, soft=_SOFT)
    place.stand(thing, lambda y, z: face.at(y, z) + it.out[0] / 1000)
    return thing


def _corners(hole: tuple[float, float, float, float], grown: float = 0.0) -> list[Pair]:
    a, b, foot, top = hole
    return rectangle(a - grown, foot - grown, b + grown, top + grown)


def _leaf(place: Place, face: Face, it: UpperWindow) -> tuple[Any, dict[str, Any]]:
    a, b, foot, top = it.hole
    layers = [
        Layer(place.flat(_corners(it.hole, 0.02)), 0.0),
        Layer(place.flat(_corners(it.hole, -it.stile)), None),
    ]
    lines = [((y, foot), (y, top)) for y in it.uprights] + [((a, z), (b, z)) for z in it.levels]
    layers += [Layer(place.flat(bar(*ends, it.bar)), 0.0) for ends in lines]
    if it.large is not None:
        y0, z0, y1, z1 = it.large
        half = _BORDER / 2
        layers += [
            Layer(place.flat(_corners((y0, y1, z0, z1), half)), -_PROUD),
            Layer(place.flat(_corners((y0, y1, z0, z1), -half)), None),
        ]
    leaf = made(relief("Leaf", layers, WOOD), Material.PAINTED_WOOD, soft=_SOFT)
    tones = np.random.default_rng(it.seed)

    def look(middle: Pair) -> tuple[str, float]:
        tone = float(tones.uniform(-1, 1))
        if it.large is not None:
            y0, z0, y1, z1 = it.large
            along = float(place.along(middle[0]))
            if y0 < along < y1 and z0 < middle[1] < z1:
                return Material.CLEAR_GLASS if it.tone == 1 else Material.DARK_GLASS, it.tone
        return Material.DARK_GLASS, tone

    glazed = a, b, foot, top if it.broken is None else it.broken - 0.012
    sheet = Layer(place.flat(_corners(glazed, 0.01)), (it.out[1] - it.out[2]) / 1000)
    parts = {"Panes": single_panes(sheet, layers, look)}
    for part in (leaf, *parts.values()):
        place.stand(part, lambda y, z: face.at(y, z) + it.out[1] / 1000)
    if it.broken is not None:
        board = Layer(place.flat(_corners(it.hole, 0.035)), 0.0)
        dark = made(relief("Dark", [board], _DARK), Material.RUSTY_METAL)
        dark.data.materials[0] = metals.black()
        place.stand(dark, lambda y, z: face.at(y, z) - _DEPTH + it.out[0] / 1000)
        parts["Dark behind the missing panes"] = dark
    return leaf, parts


def _sill(side: Side, face: Face, it: Sill) -> Shape:
    out, top = np.array(it.top, float).T
    foot = top.min() - _SILL_DEEP
    out, top = np.append(out, [out[-1], out[0]]), np.append(top, [foot, foot])
    count = round((it.along[1] - it.along[0]) / _SILL_STEP) + 1
    sign = round(side.outwards[0])
    rings = []
    for y in np.linspace(*it.along, count):
        x = sign * (face.at(np.full(len(out), y), np.full(len(out), top[0])) + out / 1000)
        rings.append(np.column_stack([x, np.full(len(out), y), top]))
    return lofted("Sill", rings)
