"""The bell chambers: walls, corner stones, openings, rooms and ceilings. Runs in Blender only.

Entries 49, 51 to 54 and 217 of the parts list. mouldings.py has what runs around the chambers, and
bells.py what hangs and lies in them.
"""

from collections.abc import Callable
from functools import partial
from itertools import pairwise
from typing import Any

import numpy as np

from rebuild.church import kit
from rebuild.church.kit.bodies import inset, nearest
from rebuild.church.kit.objects import joined, made, together
from rebuild.church.kit.relief import Layer, Pair, relief
from rebuild.church.kit.wear import soil
from rebuild.church.towers import gables
from rebuild.church.towers.measures import (
    ROUND,
    Groove,
    Measures,
    Opening,
    Room,
    Stones,
    Uneven,
)
from rebuild.church.towers.walls import Ends, behind, ends, hollow, plate, ring, square, turned
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape, box

_SOFT = 0.006  # the radius of the corners
_LINING = 0.035  # how thick the plaster in an opening is
_ARRIS = 0.008  # the radius of its worn edge
_ROOM = 0.10  # how thick the plaster of the room is, which begins inside the wall
_SHELL = 0.05  # how thick a ceiling is
_COUNT = 16  # pieces of a quarter circle
_SMALL = 0.18  # how large the faces of a room are, so that they can carry its dirt
# The corner stones stand 1.5 mm out, and a blue ground 1 mm behind them fills the grooves between
# them. It stands out by the rest, so that it does not lie in one plane with the wall.
_STONE, _GROUND = 0.0015, 0.0005
# The joints that no point shows are fainter than the others: how wide, how much darker than the
# stones, and how much they rise. Which one has what is invented. The ends of the stones against the
# white show as a thin darker line on all of them.
_FAINT = (3.0, 7.0), (0.02, 0.07), (-5.0, 5.0)
_END, _ENDS = 0.0045, (0.08, 0.24)
_PATCHY = 0.6, 1.25  # how much a joint changes along its way
_RAINED = 0.6  # how much of the dirt on a sill is left at its outer edge
_ROUND = 0.35  # and how much there is where the sill bends up into the jambs
_NAIL, _LONG = 0.005, 0.028  # half as thick as a nail, and how far it stands out
_SEED = 53


def build(site: Site, tower: Measures) -> None:
    name, belfry, room = tower.name, tower.belfry, tower.belfry.room
    walls = Uneven(tower.shared.belfry, belfry.by)
    outlines = {side: _outline(opening) for side, opening in belfry.openings.items()}
    holes = {side: [inset(outline, -_LINING)] for side, outline in outlines.items()}

    tops, peaks = gables.tops(tower)
    inside = square(room.walls, _ROOM - 0.03)
    shape = ring("Walls", walls, inside, belfry.foot, tops, peaks, holes, soft=_SOFT)
    thing = hollow(shape, kit.Material.WHITE_PLASTER, inside)
    site.add(thing, f"Bell chamber of the {name} tower", entry=49, seen="seen")

    for side, outline in outlines.items():
        shape = _lining(walls, side, outline, room.walls)
        # Those towards the nave are seen from the air alone.
        seen = "partly seen" if side == _nave_side(tower) else "seen"
        thing = made(shape, kit.Material.WHITE_PLASTER)
        _dust(thing, side, belfry.openings[side])
        site.add(thing, f"Opening of the {name} tower, {side}", entry=52, seen=seen)

    for side, stones in belfry.corners.items():
        after = ROUND[(ROUND.index(side) + 1) % 4]
        thing = _stones(name, walls, side, stones)
        site.add(thing, f"Corner of the {name} tower, {side} and {after}", entry=51, seen="seen")

    # Towards the void the walls of the room have small faces, which carry its dirt.
    inner = hollow(_room(room, holes), kit.Material.WHITE_PLASTER, square(room.walls, _ROOM))
    _soil(inner, room, 0)
    thing = together(inner, made(_floor(room), kit.Material.CEMENT))
    site.add(thing, f"Room of the {name} bell chamber", entry=53, seen="partly seen")
    thing = made(_vault(room), kit.Material.WHITE_PLASTER)
    _soil(thing, room, 1)
    site.add(thing, f"Ceiling of the {name} bell chamber", entry=54, seen="partly seen")

    number = 0
    for side, nails in belfry.nails.items():
        for right, up in nails:
            number += 1
            into = float(behind(walls, side, right, up))
            path = [turned(side, right, into + out, up) for out in (0.03, -_LONG)]
            shape = tube("Nail", [tuple(place.tolist()) for place in path], _NAIL, 8)
            thing = made(shape, kit.Material.BARE_METAL)
            site.add(thing, f"Nail {number} in the {name} tower", entry=217, seen="partly seen")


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
    left, right = opening.foot
    places = [
        *_rounded(right, lambda up: c + (d - c) * (up - foot) / (spring - foot), -1, up),
        *zip(x, z, strict=True),
        *reversed(_rounded(left, lambda up: a + (b - a) * (up - foot) / (spring - foot), 1, up)),
    ]
    return [(float(x), float(z)) for x, z in places]


def _rounded(radius: float, jamb: Callable[[Any], Any], way: int, up: np.ndarray) -> list[Pair]:
    """A jamb from the sill up, with a quarter circle at its foot. `way` goes into the opening."""
    angles = np.radians((0, 22.5, 45, 67.5))
    z = up[0] + radius * (1 - np.cos(angles))
    x = jamb(z) + way * radius * (1 - np.sin(angles))
    straight = np.concatenate([[up[0] + radius], up[up > up[0] + radius + 0.02]])
    return [*zip(x, z, strict=True), *zip(jamb(straight), straight, strict=True)]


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


def _dust(thing: Any, side: Side, opening: Opening) -> None:
    """Dirt on the sill of an opening. At its outer edge the rain takes some of it away."""
    places = np.array([corner.co[:] for corner in thing.data.vertices])
    into = -places @ side.outwards
    inside = np.interp(into, (into.min(), into.max()), (_RAINED, 1))
    # At the sill all of it, where that bends up into the jambs a part, and none above and below.
    up = (places[:, 2] - opening.sill) / min(opening.foot)
    lies = np.interp(up, (-0.03, 0, 0.1, 0.3, 1), (0, 1, _ROUND, _ROUND / 2, 0))
    soil(thing, opening.dirt * inside * lies)


def _stones(name: str, walls: Uneven, side: Side, stones: Stones) -> Any:
    """The stones of one corner as thin blue plates, with grooves around each of them."""
    random = np.random.default_rng((_SEED, name == "left", ROUND.index(side)))
    none = Groove(0, 0.0, 0.0, 0.0)
    grooves = [none, *_grooves(stones, random), none]
    plates, grounds, light = [], [], []
    for number, (foot, top) in enumerate(pairwise(stones.joints)):
        middle = (foot + top) / 2
        here, there = stones.reach(number)
        up = np.array([middle])
        after = ROUND[(ROUND.index(side) + 1) % 4]
        corner = {
            side: float(ends(walls, side, up)[1][0]),
            after: float(ends(walls, after, up)[0][0]),
        }
        run = corner[side] - here, corner[after] + there
        low, high = grooves[number], grooves[number + 1]
        borders = partial(_borders, corner, (foot, low), (top, high))
        grounds.append(plate("Stone", walls, side, *run, borders, _SOFT, _GROUND))
        inside = run[0] + _END, run[1] - _END
        borders = partial(borders, share=1.0)
        plates.append(plate("Stone", walls, side, *inside, borders, _SOFT, _STONE))
        # In its upper half the ground is as dark as the joint above, and at its ends as they are.
        places = grounds[-1].vertices
        dark = np.where(places[:, 2] > middle, high.dark, low.dark)
        dark = dark * random.uniform(*_PATCHY, len(dark))
        for on, way, end in ((side, -1, run[0]), (after, 1, run[1])):
            out = places @ on.outwards
            beyond = way * (places @ on.right - end) > -0.02
            dark[beyond & (out > out.max() - 0.03)] = random.uniform(*_ENDS)
        light.append(dark)
    ground = made(joined("Ground", grounds), kit.Material.BLUE_PLASTER)
    # What lies in the grooves is dark with dirt, and dark paint is deeper in colour.
    dark = np.concatenate(light)
    soil(ground, np.interp(dark, (0.05, 0.45), (0.0, 0.75)))
    for key, value in (("light", -7.0), ("dust", 0.0), ("hue", 0.0), ("rough", 0.0)):
        attributes.write(ground.data, f"tint_{key}", "FLOAT", "POINT", value * dark)
    return together(ground, made(joined("Stones", plates), kit.Material.BLUE_PLASTER))


def _borders(
    corner: dict[Side, float],
    foot: tuple[float, Groove],
    top: tuple[float, Groove],
    on: Side,
    right: float,
    share: float = 0.0,
) -> Pair:
    """Where a stone begins and ends there, inside its grooves by a share of their width."""
    along = (right - corner[on]) / 0.4
    (low, below), (high, above) = foot, top
    return (
        low + (below.rises * along + share * below.wide / 2) / 1000,
        high + (above.rises * along - share * above.wide / 2) / 1000,
    )


def _grooves(stones: Stones, random: np.random.Generator) -> list[Groove]:
    """All joints between the stones of a corner, from the lowest on."""
    seen = {groove.number: groove for groove in stones.grooves}
    result = []
    for number in range(1, len(stones.joints) - 1):
        faint = Groove(number, *(random.uniform(*between) for between in _FAINT))
        result.append(seen.get(number, faint))
    return result


def _room(room: Room, holes: dict[Side, list[list[Pair]]]) -> Shape:
    """Its walls, which begin inside those of the chamber."""
    foot, top = room.floor - 0.1, max(room.springs) + 0.16
    inner, outer = square(room.walls), square(room.walls, _ROOM)
    return ring("Room", outer, inner, foot, [top] * 4, None, holes, _SMALL, fade=0.3)


def _floor(room: Room) -> Shape:
    x0, y0, x1, y1 = room.walls
    edge = _ROOM - 0.02
    ground = (x0 - edge, y0 - edge, room.floor - 0.08, x1 + edge, y1 + edge, room.floor)
    return box("Floor", ground)


def _soil(thing: Any, room: Room, number: int) -> None:
    """Old white plaster that was never painted again: brown with dirt in large soft patches.

    Where each patch lies is invented.
    """
    places = np.array([corner.co[:] for corner in thing.data.vertices])
    random = np.random.default_rng((_SEED, number, round(1000 * abs(room.walls[0]))))
    fields = []
    for _ in range(3):
        ways = random.normal(size=(6, 3)) * (1.5, 1.5, 1.0)
        waves = np.sin(places @ ways.T + random.uniform(0, 2 * np.pi, 6))
        fields.append(waves.sum(axis=1) / 3)
    deep, dust, rough = fields
    soil(thing, room.dirt * np.clip(1 + 0.6 * dust, 0.3, 1.7))
    for key, values in (
        ("hue", np.full(len(places), -0.25)),
        ("light", np.clip(0.35 * deep, -1.0, 0.4)),
        ("rough", np.clip(0.12 + 0.25 * rough, 0, 0.6)),
    ):
        attributes.write(thing.data, f"tint_{key}", "FLOAT", "POINT", values)


def _vault(room: Room) -> Shape:
    """Four curved sides that lean against each other. Each is a quarter of an ellipse.

    They begin at different heights and meet at the top. The vault begins 8 mm behind the
    walls, and comes out of them 13 cm higher, so that it never lies in one plane with them.
    """
    x0, y0, x1, y1 = room.walls
    halves = (y1 - y0) / 2, (x1 - x0) / 2, (y1 - y0) / 2, (x1 - x0) / 2
    springs, foot = np.array(room.springs), min(room.springs)
    rings = []
    for angle in np.linspace(0, np.pi / 2, _COUNT + 1):
        z = foot + (room.top - foot) * np.sin(angle)
        up = np.clip((z - springs) / (room.top - springs), 0, 1)
        # At the top it is 4 cm wide, so that no face is without a size.
        away = np.minimum(halves * (1 - np.sqrt(1 - up**2)), np.subtract(halves, 0.02)) - 0.008
        rings.append(_square(room.walls, away, z))
        rings.insert(0, _square(room.walls, away - _SHELL, z + _SHELL * np.sin(angle)))
    return lofted("Ceiling", rings)


def _square(ends: Ends, away: np.ndarray, z: float) -> np.ndarray:
    """A square at one height, so far inside the front, right, back and left end."""
    x0, y0, x1, y1 = ends[0] + away[3], ends[1] + away[0], ends[2] - away[1], ends[3] - away[2]
    corners = np.array([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
    count = round((ends[2] - ends[0]) / _SMALL)
    shares = np.linspace(0, 1, count, endpoint=False)[:, None]
    sides = zip(corners, np.roll(corners, -1, axis=0), strict=True)
    return np.concatenate([a + shares * (b - a) for a, b in sides])
