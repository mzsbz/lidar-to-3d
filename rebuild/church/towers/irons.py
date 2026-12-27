"""The lightning conductors of the towers, and the irons in their walls. Runs in Blender only.

Entries 73 to 75, 77, 78, 80, 211 and 223 of the parts list. A conductor is one wire from the rod
down to the corner beside the nave. It is made in four pieces that meet, because the scan shows some
of them better than the others.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.kit.faces import curve
from rebuild.church.kit.objects import joined, made, together
from rebuild.church.towers.crown import roof_top
from rebuild.church.towers.measures import Iron, Ledge, Measures, Patch, Place, Uneven
from rebuild.church.towers.walls import behind, turned
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape

type Path = np.ndarray  # x, y and z of the church, one row for each place

_WIRE, _IRON = 0.0045, 0.005  # the radius of a conductor and of an iron
_STEP = 0.05  # metres from one place of a wire to the next
_ON = 0.013  # how far the middle of a wire lies above the roof
_EYE, _EYE_LONG = 0.0095, 0.022  # the end of a clamp around its wire: the radius, and how long
_LONG = 0.09  # how long an added clamp is, with what lies in the wall
# From which height on the walls of the frieze and of the bell chamber count.
_SHAFT, _FRIEZE = 10.45, 12.05
_COLLAR = ((0.022, -0.004), (0.016, 0.006), (0.0095, 0.016), (0.0065, 0.026))  # radius, and out
_BACK = 0.02  # how far a ledge begins inside the wall
_WORN = 0.003  # the radius of its edges
_CORD = 0.004  # the radius of the cord
# A patch of plaster is made of so many lines each way, and its edge rises by so much for a metre.
_GRAINS, _GRAIN, _STEEP = 33, 0.002, 1.2


def build(site: Site, tower: Measures) -> None:
    name, wire = tower.name, tower.conductor
    pieces = _pieces(tower)
    extra = {where: [] for where in pieces}
    extra["shaft"] += [_eye(_at(pieces["shaft"], up)) for up in wire.knots]
    if wire.joint:
        where = "bell chamber" if wire.joint[0][1] > _FRIEZE else "shaft"
        extra[where].append(_wire(_by_the_back_wall(tower, wire.joint)))
    for where, path in pieces.items():
        thing = made(joined("Wire", [_wire(path), *extra[where]]), kit.Material.BARE_METAL)
        seen = "seen" if where in ("bell chamber", "shaft") else "partly seen"
        shown = f"Lightning conductor of the {name} tower, {where}"
        site.add(thing, shown, entry=73 if name == "left" else 74, seen=seen)

    for number, iron in enumerate(wire.clamps, 1):
        thing = made(_clamp(tower, iron), kit.Material.BARE_METAL)
        site.add(thing, f"Clamp {number} of the {name} tower", entry=75, seen=iron.seen)
    for number, up in enumerate(wire.added, 1):
        path = pieces["spire" if up > tower.drum_edge.foot[0] else "drum"]
        thing = made(_added(tower, path, up), kit.Material.BARE_METAL)
        site.add(thing, f"Added clamp {number} of the {name} tower", entry=211, seen="invented")

    for number, iron in enumerate(tower.irons, 1):
        bar = made(_clamp(tower, iron), kit.Material.BARE_METAL)
        thing = together(bar, made(_collar(tower, iron), kit.Material.WHITE_PLASTER))
        site.add(thing, f"Short iron {number} of the {name} tower", entry=77, seen=iron.seen)
    for number, ledge in enumerate(tower.ledges, 1):
        thing = made(_ledge(tower, ledge), kit.Material.WHITE_PLASTER)
        shown = f"Edge of plaster {number} on the {name} tower"
        site.add(thing, shown, entry=78, seen="partly seen")
    for patch in tower.patches:
        thing = made(_patch(tower, patch), kit.Material.WHITE_PLASTER)
        shown = f"Plaster below the opening of the {name} tower, {patch.side}"
        site.add(thing, shown, entry=80, seen="seen")
    if tower.cord:
        path = [tuple(place) for place in _by_a_wall(tower, Side.LEFT, tower.cord).tolist()]
        thing = made(tube("Cord", path, _CORD, 8), kit.Material.PAINTED_METAL)
        shown = f"Cord out of the left opening of the {name} tower"
        site.add(thing, shown, entry=223, seen="partly seen")


def _pieces(tower: Measures) -> dict[str, Path]:
    """The way of the wire, in pieces from the top on. Each begins where the one before ends."""
    wire = tower.conductor
    spire = _around_the_axis(tower, wire.spire)
    drum = _around_the_axis(tower, wire.drum)
    chamber = _by_the_back_wall(tower, wire.chamber)
    shaft = _by_the_back_wall(tower, wire.shaft)
    top = roof_top(tower)
    share = np.linspace(0, 1, 14)[1:-1, None]
    x, y, _ = (drum[-1] * (1 - share) + chamber[0] * share).T
    roof = np.column_stack([x, y, top(x, y) + _ON])
    result = {}
    last: list[Path] = []
    for where, path in (
        ("spire", spire),
        ("drum", np.concatenate([drum, roof, chamber[:1]])),
        ("bell chamber", chamber[1:]),
        ("shaft", shaft),
    ):
        result[where] = _smooth(np.concatenate([*last, path]))
        last = [path[-1:]]
    return result


def _around_the_axis(tower: Measures, places: Sequence[Place]) -> Path:
    """Places along one of the eight sides, up, and away from the axis."""
    angle, shared = np.radians(45 * tower.conductor.side), tower.shared
    along, up, away = np.array(places, float).T
    middle = np.array(shared.axis) + np.outer(up - volumes.AXIS_AT, shared.axis_lean)
    out = np.outer(away, (np.cos(angle), np.sin(angle)))
    return np.column_stack([middle + out + np.outer(along, (-np.sin(angle), np.cos(angle))), up])


def _by_the_back_wall(tower: Measures, places: Sequence[Place]) -> Path:
    return _by_a_wall(tower, Side.BACK, places)


def _by_a_wall(tower: Measures, side: Side, places: Sequence[Place]) -> Path:
    """Places to the right, up, and out from the wall, which is another one at each height."""
    shaft, belfry = tower.shaft, tower.belfry
    right, up, out = np.array(places, float).T
    result = []
    for r, z, away in zip(right, up, out, strict=True):
        by = shaft.by if z < _SHAFT else shaft.frieze
        walls = Uneven(tower.shared.shaft, by)
        if z > _FRIEZE:
            walls = Uneven(tower.shared.belfry, belfry.by)
        result.append(turned(side, r, float(behind(walls, side, r, z)) - away, z))
    return np.array(result)


def _smooth(path: Path) -> Path:
    """The same way without a bend, with places that are close to each other."""
    far = np.concatenate([[0], np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()])
    count = max(2, round(far[-1] / _STEP) + 1)
    return curve(np.linspace(0, far[-1], count), far, path)


def _wire(path: Path) -> Shape:
    return tube("Wire", [tuple(place) for place in path.tolist()], _WIRE, 8)


def _at(path: Path, up: float) -> np.ndarray:
    """Where the wire is at this height."""
    rising = path[np.argsort(path[:, 2])]
    return np.array([*(np.interp(up, rising[:, 2], rising[:, i]) for i in (0, 1)), up])


def _eye(middle: np.ndarray) -> Shape:
    """What holds a wire: a short sleeve around it."""
    x, y, z = middle.tolist()
    ends = [(x, y, z - _EYE_LONG / 2), (x, y, z + _EYE_LONG / 2)]
    return tube("Eye", ends, _EYE, 10)


def _bar(path: Path) -> Shape:
    return tube("Bar", [tuple(place) for place in path.tolist()], _IRON, 8)


def _clamp(tower: Measures, iron: Iron) -> Shape:
    """A bar out of the wall, with an eye where it holds the wire."""
    shapes = [_bar(_by_a_wall(tower, iron.side, iron.way))]
    if iron.holds is not None:
        shapes.append(_eye(_by_a_wall(tower, iron.side, [iron.holds])[0]))
    return joined("Iron", shapes)


def _added(tower: Measures, path: Path, up: float) -> Shape:
    """A clamp on the spire or on the drum, straight from the wall to the wire."""
    angle, wire = np.radians(45 * tower.conductor.side), _at(path, up)
    inwards = -np.array([np.cos(angle), np.sin(angle), 0.0])
    return joined("Iron", [_bar(np.array([wire + inwards * _LONG, wire])), _eye(wire)])


def _collar(tower: Measures, iron: Iron) -> Shape:
    """The plaster around the foot of an iron."""
    right, up, _ = iron.way[-1]
    foot = _by_a_wall(tower, iron.side, [(right, up, 0.0)])[0]
    angles = 2 * np.pi * np.arange(12) / 12
    across = np.outer(np.cos(angles), iron.side.right) + np.outer(np.sin(angles), (0, 0, 1))
    outwards = np.array(iron.side.outwards)
    return lofted("Collar", [foot + radius * across + out * outwards for radius, out in _COLLAR])


def _ledge(tower: Measures, ledge: Ledge) -> Shape:
    """Thickest at its lower right corner, and nothing at the top and on the left."""

    def section(right: float, share: float, lower: float) -> np.ndarray:
        """Its foot is a little rounded, and so is its right end, by `lower`."""
        foot = ledge.foot + lower
        ups = np.array([foot, foot, foot + _WORN, *np.linspace(foot + 3 * _WORN, ledge.top, 4)])
        out = ledge.out * share * (ledge.top - ups) / (ledge.top - ledge.foot) - lower
        out[:2] = -_BACK, out[1] - _WORN
        places = [(right, up, away) for up, away in zip(ups, out, strict=True)]
        return _by_a_wall(tower, ledge.side, [*places, (right, ledge.top, -_BACK)])

    shares = np.linspace(0, 1, 6)
    rights = ledge.left + shares * (ledge.right - _WORN - ledge.left)
    rings = [section(right, share, 0.0) for right, share in zip(rights, shares, strict=True)]
    return lofted("Ledge", [*rings, section(ledge.right, 1.0, _WORN)])


def _patch(tower: Measures, patch: Patch) -> Shape:
    """The measured heights, less towards the outline. Outside of it all lies inside the wall.

    Its lines follow the outline, so that no edge has steps.
    """
    (z0, begins), (z1, ends) = (np.array(edge).T for edge in (patch.begins, patch.ends))
    along, foot = np.array(patch.foot).T
    rows, shares = np.array(patch.out, float) / 1000, np.linspace(0, 1, _GRAINS)
    rings = []
    for share in shares:
        lowest = float(np.interp(begins[0] + share * (ends[0] - begins[0]), along, foot))
        ups = lowest - _GRAIN + shares * (patch.top - lowest + 2 * _GRAIN)
        left, right = np.interp(ups, z0, begins), np.interp(ups, z1, ends)
        places = left - _GRAIN + share * (right - left + 2 * _GRAIN)
        columns = np.array([np.interp(places, patch.across, row) for row in rows])
        out = [np.interp(up, patch.up, column) for up, column in zip(ups, columns.T, strict=True)]
        inside = [places - left, right - places, ups - lowest, patch.top - ups]
        out = np.clip(_STEEP * np.min(inside, axis=0), -_WORN, out)
        front = list(zip(places, ups, out, strict=True))
        ring = [(places[0], ups[0], -_BACK), *front, (places[-1], ups[-1], -_BACK)]
        rings.append(_by_a_wall(tower, patch.side, ring))
    return lofted("Patch", rings)
