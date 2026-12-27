"""The plinths and shafts with their sunk panels. Runs in Blender only.

Entries 39, 41 and 42 of the parts list. Everything is hollow: nobody sees the inside.
"""

import numpy as np

from rebuild.church import kit
from rebuild.church.kit.bodies import inset, plain, strips
from rebuild.church.kit.relief import Layer, Pair, relief
from rebuild.church.towers.measures import Measures, Panel, Uneven
from rebuild.church.towers.walls import behind, hollow, ring, square, turned
from rebuild.for_blender.site import Site
from rebuild.views import Side
from rebuild.volumes import Shape

type Circle = tuple[float, float, float, float]  # x and z of its middle, half its width and height

_SOFT = 0.006  # the radius of the corners
_HIDDEN = 0.05  # how far a wall goes on behind the moulding at its end
_THICK = 0.60  # of the walls: so deep one sees into the round windows of both fronts
_FRIEZE_TOP = 0.31  # how far the frieze goes up inside the large cornice, from its lower edge
_RIM = 0.03  # how far a panel reaches into the wall around it


def build(site: Site, tower: Measures) -> None:
    name = tower.name
    plinth = tower.plinth
    inside = square(_inner(tower.plinth.walls), 0.0)
    shape = ring("Plinth", plinth.walls, inside, plinth.foot, plinth.tops, soft=_SOFT)
    thing = hollow(shape, kit.Material.BLUE_PLASTER, inside)
    site.add(thing, f"Plinth of the {name} tower", entry=39, seen="seen")

    shaft = tower.shaft
    walls = Uneven(tower.shared.shaft, shaft.by)
    inside = square(_inner(walls), 0.0)
    holes = {side: [_outline(panel, 0.001, True)] for side, panel in shaft.panels.items()}
    tops = [top + _HIDDEN for top in shaft.tops]
    shape = ring("Shaft", walls, inside, min(plinth.tops) - _HIDDEN, tops, {}, holes, soft=_SOFT)
    shaft_thing = hollow(shape, kit.Material.BLUE_PLASTER, inside)
    site.add(shaft_thing, f"Shaft of the {name} tower", entry=41, seen="seen")
    # It lies 1 to 3 cm behind the shaft, and so inside it below its top.
    frieze = Uneven(tower.shared.shaft, shaft.frieze)
    tops = [min(z for run in tower.cornice.foot.values() for _, z in run) + _FRIEZE_TOP] * 4
    deeper = square(_inner(walls), 0.005)  # so that their inner faces do not lie in one plane
    shape = ring("Frieze", frieze, deeper, min(shaft.tops) - _HIDDEN, tops, soft=_SOFT)
    thing = hollow(shape, kit.Material.WHITE_PLASTER, deeper)
    site.add(thing, f"Shaft of the {name} tower, white top", parent=shaft_thing)

    for side, panel in shaft.panels.items():
        x, y, z = (-side.outwards).tolist()  # where the back looks
        thing = plain(_panel(walls, side, panel), kit.Material.WHITE_PLASTER, (x, y, z))
        site.add(thing, f"Sunk panel of the {name} tower, {side}", entry=42, seen="seen")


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

    The rim begins 2 mm behind the wall, so that the blue ends at the edge.
    """
    edge, rim = _outline(panel), inset(_outline(panel), -_RIM)
    x, z, wide, high = panel.window
    # A hair smaller than the one in the wall above, so that no two faces lie in one place.
    hole = _arc((x, z, wide - 0.001, high - 0.001), np.radians(np.arange(0, 360, 4)))
    layers = [Layer(rim, 0.0), *(Layer(strip, 0.0) for strip in strips(rim, 0.1))]
    layers += [Layer(edge, 0.5), Layer(hole, None)]
    flat = relief("Panel", layers, 1.0)
    right, level, up = flat.vertices.T
    face = behind(walls, side, right, up)
    plane = behind(Uneven(walls.planes, {}), side, right, up)
    floor = plane + panel.floor.at(right, up)
    # As deep as the wall, and a hair out of its inner face, so that they never lie in one plane.
    back = behind(square(_inner(walls)), side, right, up) + 0.005
    into = np.select([level == 0.0, level == 0.5], [face + 0.002, floor], back)
    return Shape("Panel", turned(side, right, into, up), flat.faces)
