"""The plinths and shafts with their panels and blue fields. Runs in Blender only.

Entries 39, 41, 42, 44 and 46 of the parts list. Walls are hollow: nobody sees the inside.
"""

from typing import Any

import numpy as np

from rebuild.church import kit
from rebuild.church.kit import plaster
from rebuild.church.kit.bodies import inset, plain, strips
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, relief
from rebuild.church.kit.wear import soil, uneven
from rebuild.church.towers.measures import ROUND, Field, Lump, Measures, Moulding, Panel, Uneven
from rebuild.church.towers.walls import (
    around,
    behind,
    hollow,
    plate,
    ring,
    rounded,
    square,
    turned,
)
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Circle = tuple[float, float, float, float]  # x and z of its middle, half its width and height

_SOFT = 0.006  # the radius of the corners
_HIDDEN = 0.05  # how far a wall goes on behind the moulding at its end
_THICK = 0.60  # of the walls: so deep one sees into the round windows of both fronts
_FRIEZE_TOP = 0.31  # how far the frieze goes up inside the large cornice, from its lower edge
_RIM = 0.03  # how far a panel reaches into the wall around it
_ARRIS = 0.006  # the radius of the edge of a panel: the blue ends inside of it
_FILLET = 0.008  # and of the corner between its sides and its floor
_WHITE = 0.008  # where its white begins, behind the wall
_BESIDE = 0.004  # how far the scored line at the border of a blue field lies inside it
_FAINT = 0.75  # how clear that line is
_SPLASHED = 0.6  # how much dirt lies at the foot of a plinth
_SEED = 39


def build(site: Site, tower: Measures) -> None:
    name = tower.name
    plinth = tower.plinth
    inside = square(_inner(tower.plinth.walls), 0.0)
    shape = ring("Plinth", plinth.walls, inside, plinth.foot, plinth.tops, soft=_SOFT)
    thing = hollow(shape, kit.Material.BLUE_PLASTER, inside)
    # What splashes up from the ground: a film at its foot that thins out within one face.
    up = np.array([corner.co.z for corner in thing.data.vertices])
    splashed = np.where(up < up.min() + 0.01, _SPLASHED, 0)
    soil(thing, splashed * (0.35 + 0.65 * uneven(thing, (_SEED, name == "left"), 0.4)))
    site.add(thing, f"Plinth of the {name} tower", entry=39, seen="seen")

    shaft = tower.shaft
    walls = Uneven(tower.shared.shaft, shaft.by)
    inside = square(_inner(walls), 0.0)
    holes = {side: [_outline(panel, 0.001, True)] for side, panel in shaft.panels.items()}
    tops = [top + _HIDDEN for top in shaft.tops]
    foot = min(plinth.tops) - _HIDDEN
    shape = ring("Shaft", walls, inside, foot, tops, {}, holes, soft=_SOFT, arris=_ARRIS)
    shaft_thing = hollow(shape, kit.Material.BLUE_PLASTER, inside)
    site.add(shaft_thing, f"Shaft of the {name} tower", entry=41, seen="seen")
    # It lies 1 to 3 cm behind the shaft, and so inside it below its top.
    frieze = Uneven(tower.shared.shaft, shaft.frieze)
    tops = [min(z for run in tower.cornice.foot.values() for _, z in run) + _FRIEZE_TOP] * 4
    deeper = square(_inner(walls), 0.005)  # so that their inner faces do not lie in one plane
    shape = ring("Frieze", frieze, deeper, min(shaft.tops) - _HIDDEN, tops, soft=_SOFT)
    white = hollow(shape, kit.Material.WHITE_PLASTER, deeper)
    site.add(white, f"Shaft of the {name} tower, white top", parent=shaft_thing)
    for i, field in enumerate(shaft.fields, 1):
        thing = made(_field(frieze, field, tower), kit.Material.BLUE_PLASTER)
        site.add(thing, f"Blue field {i} of the {name} tower", entry=46, seen="seen")
        for line, side in _borders([white, thing], field, tower):
            site.add(line, f"Blue field {i} of the {name} tower, border {side}", parent=thing)

    for side, panel in shaft.panels.items():
        x, y, z = (-side.outwards).tolist()  # where the back looks
        thing = plain(_panel(walls, side, panel), kit.Material.WHITE_PLASTER, (x, y, z))
        site.add(thing, f"Sunk panel of the {name} tower, {side}", entry=42, seen="seen")
    for side, lump in shaft.lumps.items():
        shape = _lump(walls, side, shaft.panels[side], lump)
        thing = made(shape, kit.Material.WHITE_PLASTER)
        site.add(thing, f"Lump on the {name} tower's panel, {side}", entry=44, seen="partly seen")


def _inner(walls: Uneven) -> tuple[float, float, float, float]:
    """The box of the void: so far behind each plane at its middle."""
    front, right, back, left = (plane.at for plane in walls.planes[1:])
    return left + _THICK, front + _THICK, right - _THICK, back - _THICK


def _outline(panel: Panel, wider: float = 0.0, with_window: bool = False) -> list[Pair]:
    """Its edge, against the clock: the foot with its half circle, and the top.

    With the window it goes on around the upper half of that, which is above the panel.
    """
    (a, b), (c, d) = panel.left, panel.right
    x, z, radius = panel.round_foot
    result = [a, *_beyond((x, z, radius, radius), (a, c), 180), c, d]
    if with_window:
        result += _beyond(panel.window, (b, d), 0)
    return inset([*result, b], -wider)


def _beyond(circle: Circle, edge: tuple[Pair, Pair], start: float) -> list[Pair]:
    """The half of a circle on the other side of an edge, against the clock.

    `start` is the angle where the edge would cross it if it ran level through its middle.
    """
    x, z, wide, high = circle
    (x0, z0), (x1, z1) = edge

    def crossing(angle: float) -> float:
        way = np.cos(np.radians(angle))
        at = z0 + (x + way * wide - x0) / (x1 - x0) * (z1 - z0)
        return float(np.radians(angle) + way * np.arcsin((at - z) / high))

    return _arc(circle, np.linspace(crossing(start), crossing(start + 180), 41))


def _arc(circle: Circle, angles: np.ndarray) -> list[Pair]:
    x, z, wide, high = circle
    places = zip(x + wide * np.cos(angles), z + high * np.sin(angles), strict=True)
    return [(float(right), float(up)) for right, up in places]


def _panel(walls: Uneven, side: Side, panel: Panel) -> Shape:
    """A flat tray in the wall: its floor, the sides up to the wall, and a rim in the wall.

    The rim goes on around the window above it, so that the hole of that is white all the way.
    """
    edge, rim = _outline(panel), inset(_outline(panel, 0.0, True), -_RIM)
    hole = _arc(panel.window, np.radians(np.arange(0, 360, 4)))
    layers = [Layer(rim, 0.0), *(Layer(strip, 0.0) for strip in strips(rim, 0.1))]
    layers += [Layer(edge, 0.5), *(Layer(line, 0.5) for line in around(edge, -_FILLET))]
    layers += [*(Layer(line, 0.5) for line in around(hole, _ARRIS)), Layer(hole, None)]
    flat = relief("Panel", layers, 1.0)
    right, level, up = flat.vertices.T
    face = behind(walls, side, right, up)
    floor = _floor(walls, side, panel, right, up) + rounded(hole, right, up, _ARRIS)
    # As deep as the wall, and a hair out of its inner face, so that they never lie in one plane.
    back = behind(square(_inner(walls)), side, right, up) + 0.005
    into = np.select(
        [level == 0.0, level == 0.5],
        [face + _WHITE, floor - rounded(edge, right, up, _FILLET)],
        back,
    )
    return Shape("Panel", turned(side, right, into, up), flat.faces)


def _floor(
    walls: Uneven, side: Side, panel: Panel, right: np.ndarray, up: np.ndarray
) -> np.ndarray:
    """How far into the wall the floor of a panel lies."""
    return behind(Uneven(walls.planes, {}), side, right, up) + panel.floor.at(right, up)


def _lump(walls: Uneven, side: Side, panel: Panel, lump: Lump) -> Shape:
    """Outlines one above the other, which close towards the tip. The first one is in the panel."""
    middle, half, tip = (np.array(pair) for pair in (lump.middle, lump.half, lump.tip))
    angles = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    # Like a drop it is narrow above and broad below.
    way = np.stack([np.cos(angles) * (1 - 0.4 * np.sin(angles)), np.sin(angles)], axis=1)
    # Never quite round, and always the same.
    wave = np.random.default_rng(44).uniform(-1, 1, (3, 2))
    stray = sum(
        a * np.cos(i * angles) + b * np.sin(i * angles) for i, (a, b) in enumerate(wave, start=2)
    )
    rings = []
    for share in (-0.3, 0.0, 0.12, 0.28, 0.46, 0.64, 0.8, 0.92, 0.985):
        out = max(share, 0.0)
        ring_ = middle + (tip - middle) * out**1.5
        ring_ = ring_ + way * half * ((1 + 0.08 * stray) * (1 - out) ** 0.7)[:, None]
        right, up = ring_.T
        into = _floor(walls, side, panel, right, up) - share * lump.out
        rings.append(turned(side, right, into, up))
    return lofted("Lump", rings)


def _field(frieze: Uneven, field: Field, tower: Measures) -> Shape:
    """Paint, built as a thin body that stands 1 mm out. Its ends are inside both mouldings."""

    def borders(side: Side, right: float) -> Pair:
        low, high = (_foot(m, side, right) for m in (tower.shaft.string, tower.cornice))
        return low + 0.10, high + 0.01

    return plate("Field", frieze, field.side, field.start, field.stop, borders, _SOFT)


def _borders(walls: list[Any], field: Field, tower: Measures) -> list[tuple[Any, Side]]:
    """The scored lines at the ends of a field, as far as they are seen."""
    after = ROUND[(ROUND.index(field.side) + 1) % 4]
    result = []
    for side, right, way in ((field.side, field.start, 1), (after, field.stop, -1)):
        if side not in tower.shaft.panels:
            continue
        middle = right + way * _BESIDE
        low, high = (_foot(m, side, right) for m in (tower.shaft.string, tower.cornice))
        heights = np.linspace(low + 0.12, high - 0.004, 7)
        across = side.flat(turned(side, middle, 0.0, heights))
        points = tuple((float(a), float(z), _FAINT) for a, z in across)
        line = plaster.score(walls, side, [plaster.Scored(points)], "Border", plaster.BLUE)
        result.append((line, side))
    return result


def _foot(moulding: Moulding, side: Side, right: float) -> float:
    """The height of its lower edge there."""
    places, heights = zip(*moulding.foot[side], strict=True)
    return float(np.interp(right, places, heights))
