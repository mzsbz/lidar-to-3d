"""The barred windows in the lower walls of the rear wing. Runs in Blender only.

Entries 128 to 130 of the parts list. All six are of one kind: a frame of white boards that lies
flush with the wall, a fixed cross in it, two leaves with glazing bars behind the cross, and before
them a grille of ten round irons, which four flat ones hold. Each window has its own measures in
`left_openings.py` and `right_openings.py`.

What the scan does not show is a guess: how deep the frame reaches into the wall, the backs of the
leaves, and the ends of the irons inside the boards.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.glass import TONE
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.relief import Layer, relief
from rebuild.church.kit.shaping import Place, fine
from rebuild.church.kit.windows import WOOD, single_panes
from rebuild.church.rear_wing.openings import Pair, Window, around, inside, leaning, out_of
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape

_DEPTH = 0.30  # how far a frame reaches into the wall
# Inside the wall the frame is wider than its hole, so that no light comes through the groove.
_HIDDEN = (0.04, 0.10)  # by how much, and from how deep on
_BEHIND = 0.008  # how far the cross reaches behind the boards
_SOFT = 0.003
_JOINT = 0.004  # how deep the paint lies in the joints between the boards
_HELD = 0.006  # how far the leaves reach into the frame
_BAR = 0.030  # how wide a glazing bar is
_PANE = 0.006
_UPRIGHT = 0.006  # the radius of the round irons
_FLAT = (0.026, 0.004)  # how deep and how high the flat ones are
_IN_WOOD = 0.012  # how far the irons reach into the boards
_SHEET = 0.002  # how far the light sheet behind two panes stands before the others
# The slanting board at the foot of the leaves, which keeps the rain out: how far before them, in
# millimetres, and how far above the sill. Measured at the third window on the left, and the same
# within 5 mm at the others.
_DRIP = (
    (-20, 0.116), (-2, 0.100), (12, 0.086), (29, 0.071), (38, 0.061), (34, 0.055), (14, 0.049),
    (-20, 0.047),
)  # fmt: skip


def build(site: Site, side: Side, face: Face, windows: Sequence[Window]) -> tuple[list, list]:
    """The frames and the leaves."""
    frames, leaves = [], []
    for it in windows:
        name = f"{it.name.lower()} barred window on the {side}"
        # The second one on the right has points on its edges alone.
        seen = "partly seen" if (it.name, side) == ("Second", Side.RIGHT) else "seen"
        place = Place(side, it.middle[0])
        frame = _frame(place, face, it)
        site.add(frame, f"Frame of the {name}", entry=128, seen="seen")
        leaf = _leaves(site, place, face, it, name, seen)
        bars = made(_grille(place, face, it), Material.PAINTED_WOOD, place.spot)
        site.add(bars, f"Bars of the {name}", entry=130, seen="seen")
        frames.append(frame)
        leaves.append(leaf)
    return frames, leaves


def _field(place: Place, it: Window, low: Pair, high: Pair) -> list[Pair]:
    """A rectangle of the straight drawing, as it leans and rises."""
    (a, b), (c, d) = low, high
    return place.flat([leaning(it, *corner) for corner in ((a, b), (c, b), (c, d), (a, d))])


def _frame(place: Place, face: Face, it: Window) -> Any:
    """Four boards, and behind their edges one piece with the stop and the cross."""
    grown, deep = _HIDDEN
    wide, stop = it.stop
    foot, far, head, near = (
        low + sign * _BEHIND
        for low, sign in (
            (min(z for _, z in it.inside[:2]), -1), (max(y for y, _ in it.inside[1:3]), 1),
            (max(z for _, z in it.inside[2:]), 1), (min(it.inside[0][0], it.inside[3][0]), -1),
        )
    )  # fmt: skip
    y0, y1, across = it.mullion
    z0, z1, over = it.transom
    layers = [
        Layer(place.flat(fine(around(it, grown))), deep),
        Layer(place.flat(fine(around(it, -0.001))), _JOINT),
        Layer(place.flat(inside(it, 0.002)), -stop / 1000),
        Layer(place.flat(inside(it, -wide)), None),
        Layer(_field(place, it, (y0, foot), (y1, head)), -across / 1000),
        Layer(_field(place, it, (near, z0), (far, z1)), -over / 1000),
    ]
    pieces = [relief("Stop", layers, _DEPTH)]
    for outline in _boards(it):
        pieces.append(relief("Board", [Layer(place.flat(fine(outline)), 0.0)], deep + 0.05))
    thing = made(joined("Frame", pieces), Material.PAINTED_WOOD, soft=_SOFT)
    place.stand(thing, lambda y, z: out_of(face, it.face, it.middle, y, z))
    return thing


def _boards(it: Window) -> list[list[Pair]]:
    """The sill and the top board are as wide as the frame. The two at the sides stand between them,
    with gaps."""
    a, b, c, d = it.around
    e, f, g, h = it.inside

    def edge(low: Pair, high: Pair, up: float) -> Pair:
        share = (up - low[1]) / (high[1] - low[1])
        return low[0] + share * (high[0] - low[0]), up

    (z0, gap0), (z1, gap1), (z2, gap2), (z3, gap3) = (
        (z, gap / 2000) for z, gap in (it.joints[0], it.joints[1], it.joints[2], it.joints[3])
    )
    return [
        [a, b, edge(b, c, z1 - gap1), f, e, edge(a, d, z0 - gap0)],
        [edge(a, d, z3 + gap3), h, g, edge(b, c, z2 + gap2), c, d],
        [edge(a, d, z0 + gap0), (e[0], e[1] + 2 * gap0), (h[0], h[1] - 2 * gap3),
         edge(a, d, z3 - gap3)],
        [(f[0], f[1] + 2 * gap1), edge(b, c, z1 + gap1), edge(b, c, z2 - gap2),
         (g[0], g[1] - 2 * gap2)],
    ]  # fmt: skip


def _leaves(site: Site, place: Place, face: Face, it: Window, name: str, seen: str) -> Any:
    layers = [Layer(place.flat(inside(it, _HELD - it.stop[0])), 0.0)]
    half = _BAR / 2
    foot, *bars, top = it.rails
    edges = [foot, *(z for bar in bars for z in (bar - half, bar + half)), top]
    edges[-3:-3] = it.behind  # between the last two bars is the transom
    columns = zip(it.panes[::2], it.panes[1::2], strict=True)
    rows = list(zip(edges[::2], edges[1::2], strict=True))
    for left, right in columns:
        layers += [Layer(_field(place, it, (left, a), (right, b)), None) for a, b in rows]
    thing = made(relief("Leaves", layers, WOOD), Material.PAINTED_WOOD, soft=_SOFT)
    tones = np.random.default_rng(it.seed)

    def look(_: Pair) -> tuple[str, float]:
        return Material.DARK_GLASS, float(tones.uniform(-1, 1))

    deep = it.glass / 1000
    glass = Layer(place.flat(inside(it, 0.004 - it.stop[0])), deep)
    panes = single_panes(glass, layers, look)
    drip = made(_drip(place, it), Material.PAINTED_WOOD, soft=0.002)
    parts = {"Panes": panes, "Drip boards": drip}
    if it.light is not None:
        y0, z0, y1, z1, tone = it.light
        front = [Layer(_field(place, it, (y0, z0), (y1, z1)), deep - _SHEET)]
        light = made(relief("Sheet", front, deep + _SHEET), Material.LIGHT_GLASS)
        attributes.write(light.data, TONE, "FLOAT", "FACE", np.full(len(light.data.polygons), tone))
        parts["Light sheet"] = light
    for part in (thing, *parts.values()):
        place.stand(part, lambda y, z: out_of(face, it.leaves, it.middle, y, z))
    site.add(thing, f"The {name}", entry=129, seen=seen)
    for what, part in parts.items():
        site.add(part, f"{what} of the {name}", parent=thing)
    return thing


def _drip(place: Place, it: Window) -> Shape:
    """One on each side of the mullion."""
    foot, wide = min(it.inside[0][1], it.inside[1][1]), it.stop[0] - 0.002
    first, last = it.inside[0][0] + wide, it.inside[1][0] - wide
    halves = (first, it.mullion[0] + 0.004), (it.mullion[1] - 0.004, last)
    pieces = []
    for ends in halves:
        rings = []
        for y in sorted(ends, key=place.x):
            along, up = leaning(it, y, foot)
            rings.append(np.array([(place.x(along), -out / 1000, up + z) for out, z in _DRIP]))
        pieces.append(lofted("Drip board", rings))
    return joined("Drip boards", pieces)


def _grille(place: Place, face: Face, it: Window) -> Shape:
    def there(y: float, z: float) -> tuple[float, float, float]:
        along, up = leaning(it, y, z)
        return place.x(along), -float(face.at(along, up)) - it.irons / 1000, up

    foot, head = (
        (it.inside[a][1] + it.inside[b][1]) / 2 + sign * _IN_WOOD
        for a, b, sign in ((0, 1, -1), (2, 3, 1))
    )
    _, _, below, above = it.levels
    pieces = [
        tube("Upright", [there(y, a), there(y, b)], _UPRIGHT, 8)
        for y in it.uprights
        for a, b in ((foot, below), (above, head))
    ]
    deep, high = (size / 2 for size in _FLAT)
    ends = it.inside[0][0] - _IN_WOOD, it.inside[1][0] + _IN_WOOD
    section = np.array([(0, -deep, -high), (0, deep, -high), (0, deep, high), (0, -deep, high)])
    for z in it.levels:
        rings = [np.array(there(y, z)) + section for y in sorted(ends, key=place.x)]
        pieces.append(lofted("Flat iron", rings))
    return joined("Bars", pieces)
