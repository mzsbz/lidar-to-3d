"""The bell chambers: their walls, openings, rooms and ceilings. Runs in Blender only.

Entries 49 and 52 to 54 of the parts list.
"""

import numpy as np

from rebuild.church import kit
from rebuild.church.kit.bodies import inset, nearest
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.relief import Layer, Pair, relief
from rebuild.church.towers.measures import Measures, Opening, Room, Uneven
from rebuild.church.towers.walls import Ends, behind, hollow, ring, square, turned
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape, box

_SOFT = 0.006  # the radius of the corners
_LINING = 0.035  # how thick the plaster in an opening is
_ARRIS = 0.008  # the radius of its worn edge
_UNDER = 0.03  # how far the walls end below the upper edge of the gables, inside the roof
_ROOM = 0.10  # how thick the plaster of the room is, which begins inside the wall
_SHELL = 0.05  # how thick a ceiling is
_COUNT = 16  # pieces of a quarter circle


def build(site: Site, tower: Measures) -> None:
    name, belfry, room = tower.name, tower.belfry, tower.belfry.room
    walls = Uneven(tower.shared.belfry, belfry.by)
    outlines = {side: _outline(opening) for side, opening in belfry.openings.items()}
    holes = {side: [inset(outline, -_LINING)] for side, outline in outlines.items()}

    lips = {
        side: [(x, z - _UNDER) for x, _, z in places] for side, places in tower.roof.lips.items()
    }
    tops = [places[0][1] for places in lips.values()]
    peaks = {side: places[1:-1] for side, places in lips.items()}
    inside = square(room.walls, _ROOM - 0.03)
    shape = ring("Walls", walls, inside, belfry.foot, tops, peaks, holes, soft=_SOFT)
    thing = hollow(shape, kit.Material.WHITE_PLASTER, inside)
    site.add(thing, f"Bell chamber of the {name} tower", entry=49, seen="seen")

    for side, outline in outlines.items():
        shape = _lining(walls, side, outline, room.walls)
        # Those towards the nave are seen from the air alone.
        seen = "partly seen" if side == _nave_side(tower) else "seen"
        thing = made(shape, kit.Material.WHITE_PLASTER)
        site.add(thing, f"Opening of the {name} tower, {side}", entry=52, seen=seen)

    sides = square(room.walls), square(room.walls, _ROOM)
    thing = hollow(_room(room, holes), kit.Material.WHITE_PLASTER, *sides)
    site.add(thing, f"Room of the {name} bell chamber", entry=53, seen="partly seen")
    thing = made(_vault(room), kit.Material.WHITE_PLASTER)
    site.add(thing, f"Ceiling of the {name} bell chamber", entry=54, seen="partly seen")


def _nave_side(tower: Measures) -> Side:
    return Side.RIGHT if tower.name == "left" else Side.LEFT


def _outline(opening: Opening) -> list[Pair]:
    """Its edge, against the clock from the left end of the sill."""
    (a, b), (c, d) = opening.left, opening.right
    foot, spring = opening.sill, opening.spring
    up = np.linspace(foot, spring, 21)
    angles = np.radians(np.arange(5, 180, 5))
    away = np.interp(np.degrees(angles), np.linspace(0, 180, len(opening.arch)), opening.arch)
    middle = (b + d) / 2
    x, z = middle + away / 1000 * np.cos(angles), spring + away / 1000 * np.sin(angles)
    places = [
        *zip(np.linspace(c, d, len(up)), up, strict=True),
        *zip(x, z, strict=True),
        *reversed(list(zip(np.linspace(a, b, len(up)), up, strict=True))),
    ]
    return [(float(x), float(z)) for x, z in places]


def _lining(walls: Uneven, side: Side, outline: list[Pair], room: Ends) -> Shape:
    """The plaster around an opening, flush with the wall and with the room behind it."""
    outer = inset(outline, -_LINING)
    rings = [inset(outline, -_ARRIS * away) for away in (0.076, 0.293, 0.617, 1.0, 2.5)]
    layers = [Layer(outer, 0.0), *(Layer(ring, 0.0) for ring in rings), Layer(outline, None)]
    flat = relief("Opening", layers, 1.0)
    right, level, up = flat.vertices.T
    away, _ = nearest(outline, right, up, np.zeros(len(outline)))
    drop = _ARRIS - np.sqrt(_ARRIS**2 - np.maximum(_ARRIS - away, 0) ** 2)
    front = behind(walls, side, right, up) + drop
    back = behind(square(room), side, right, up)
    return Shape("Opening", turned(side, right, np.where(level == 0, front, back), up), flat.faces)


def _room(room: Room, holes: dict[Side, list[list[Pair]]]) -> Shape:
    """Its walls, which begin inside those of the chamber, and its floor."""
    foot, top = room.floor - 0.1, max(room.springs) + 0.1
    inner, outer = square(room.walls), square(room.walls, _ROOM)
    walls = ring("Room", outer, inner, foot, [top] * 4, None, holes, 10.0, fade=0.3)
    x0, y0, x1, y1 = room.walls
    edge = _ROOM - 0.02
    ground = (x0 - edge, y0 - edge, room.floor - 0.08, x1 + edge, y1 + edge, room.floor)
    return joined("Room", [walls, box("Floor", ground)])


def _vault(room: Room) -> Shape:
    """Four curved sides that lean against each other. Each is a quarter of an ellipse.

    They begin at different heights and meet at the top. The vault begins 2 mm behind the
    walls, and comes out of them 7 cm higher, so that it never lies in one plane with them.
    """
    x0, y0, x1, y1 = room.walls
    halves = (y1 - y0) / 2, (x1 - x0) / 2, (y1 - y0) / 2, (x1 - x0) / 2
    springs, foot = np.array(room.springs), min(room.springs)
    rings = []
    for angle in np.linspace(0, np.pi / 2, _COUNT + 1):
        z = foot + (room.top - foot) * np.sin(angle)
        up = np.clip((z - springs) / (room.top - springs), 0, 1)
        # At the top it is 4 mm wide, so that no face is without a size.
        away = np.minimum(halves * (1 - np.sqrt(1 - up**2)), np.subtract(halves, 0.004)) - 0.002
        rings.append(_square(room.walls, away, z))
        rings.insert(0, _square(room.walls, away - _SHELL, z + _SHELL * np.sin(angle)))
    return lofted("Ceiling", rings)


def _square(ends: Ends, away: np.ndarray, z: float) -> np.ndarray:
    """Four corners at one height, so far inside the front, right, back and left end."""
    x0, y0, x1, y1 = ends[0] + away[3], ends[1] + away[0], ends[2] - away[1], ends[3] - away[2]
    return np.array([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
