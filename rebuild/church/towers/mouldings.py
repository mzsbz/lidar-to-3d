"""What runs around the towers: the plinths' edges, the narrow mouldings, the large cornices.

Runs in Blender only. Entries 40, 45, 47, 48, 50 and 55 of the parts list. Each goes around all four
sides of its tower. Towards the nave one sees a few centimetres of it beside the front wall, and of
the large cornice what returns over that of the front.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church import kit
from rebuild.church.kit import stone
from rebuild.church.kit.mouldings import (
    Broken,
    bared,
    crumbled,
    crumbling,
    paint_the_core,
    stations,
)
from rebuild.church.kit.objects import finish, made, together
from rebuild.church.kit.relief import Pair
from rebuild.church.towers.measures import MORTAR_AT, ROUND, Measures, Moulding, Uneven
from rebuild.church.towers.walls import ends, run
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site, mesh_object
from rebuild.views import Side
from rebuild.volumes import Shape

_EVERY = 0.2  # metres from one section to the next
_ROOM = 0.04  # so much more than it stands out, or in, is free between a corner and a section
_DEEP = 0.42  # how far the top of the large cornice reaches inwards, below the bell chamber
_LIME = 0.05, 0.012  # how wide the white layer on top of its lip is, and how thick
# The mortar begins behind that layer, a little above it, and its border strays by so much. It ends
# in the wall of the bell chamber.
_BEGINS, _STRAYS, _ENDS = 0.375, 0.015, -0.36
_RAGGED = 0.07  # from one section of the mortar to the next
_DUST_FADES = 7.5, 9.0  # metres from the middle of the church: from which place on to which
_SEED = 48
_IN = 0.05  # how far what runs around a bell chamber begins inside its wall


def build(site: Site, tower: Measures) -> None:
    name, shaft = tower.name, tower.shaft
    walls = Uneven(tower.shared.shaft, shaft.by)
    frieze = Uneven(tower.shared.shaft, shaft.frieze)
    # The corners of each section that nobody sees. The white edge begins in the plinth, and behind
    # its lip the top of the large cornice lies below the mortar, down into the bell chamber.
    edge = _around("Edge", tower.plinth.walls, tower.plinth.edge, [(-0.205, -0.012)])
    string = _around("Narrow moulding", walls, shaft.string, [(-0.050, 0.0)])
    inner = [(-_DEEP, 0.450), (-_DEEP, 0.35), (-0.05, 0.35), (-0.05, 0.0)]
    cornice = _around("Cornice", frieze, tower.cornice, inner)
    for thing, what, entry in (
        (edge, "White edge of the {} plinth", 40),
        (string, "Narrow moulding of the {} tower", 45),
        (cornice, "Large cornice of the {} tower", 47),
    ):
        site.add(thing, what.format(name), entry=entry, seen="seen")
    _around_the_chamber(site, tower)
    thing = made(_mortar(frieze, tower), kit.Material.CEMENT)
    across = np.abs([corner.co.x for corner in thing.data.vertices])
    dust = np.interp(across, _DUST_FADES, tower.mortar.dust)
    attributes.write(thing.data, stone.DUST, "FLOAT", "POINT", dust)
    site.add(thing, f"Mortar on the {name} tower's cornice", entry=48, seen="partly seen")


def _around_the_chamber(site: Site, tower: Measures) -> None:
    """The foot of the bell chamber, white above and blue below, and the narrow moulding."""
    name, belfry = tower.name, tower.belfry
    walls = Uneven(tower.shared.belfry, belfry.by)
    high = max(up for profile in belfry.edge.profile.values() for _, up in profile)
    # Its lower end goes 2 cm down into the blue body, and all of them begin in the wall.
    edge = _around("Edge", walls, belfry.edge, [(-_IN, high), (-_IN, -0.02), (0.05, -0.02)])
    height = _below(belfry.edge)
    places = {}
    for side in ROUND:
        start, stop = (float(end[0]) for end in ends(walls, side, np.array([height])))
        count = round((stop - start - 0.3) / _EVERY) + 1
        places[side] = np.linspace(start + 0.15, stop - 0.15, count).tolist()

    def face(side: Side, x: float) -> list[Pair]:
        out, top = belfry.stands_out, _foot(belfry.edge, side, x)
        return [(-_IN, belfry.foot), (out, belfry.foot), (out, top), (-_IN, top)]

    blue = made(run("Face", walls, height, places, face), kit.Material.BLUE_PLASTER)
    foot = together(edge, blue)
    site.add(foot, f"Foot of the {name} bell chamber", entry=50, seen="seen")
    tops = max(up for profile in belfry.string.profile.values() for _, up in profile)
    string = _around("Moulding", walls, belfry.string, [(-_IN, tops), (-_IN, 0.0)])
    site.add(string, f"Narrow moulding of the {name} bell chamber", entry=55, seen="seen")


def _around(name: str, walls: Uneven, moulding: Moulding, inner: Sequence[Pair]) -> Any:
    """A white body along all four sides. `inner` are the corners of its section nobody sees.

    Where the white layer on top of its lip is gone, it shows its mortar.
    """
    broken = {
        side: [Broken(at, length, *_LIME) for at, length in moulding.bare.get(side, ())]
        for side in ROUND
    }
    # Sides with a profile of their own have equally many corners, and none of them is bare.
    every = [place for places in broken.values() for place in places]
    profiles = {side: crumbling(p, every) for side, p in moulding.profile.items()}
    height = _below(moulding)
    clear = max(abs(out) for p in (inner, *profiles.values()) for out, _ in p) + _ROOM
    places = {}
    for side in ROUND:
        start, stop = (float(end[0]) for end in ends(walls, side, np.array([height])))
        count = round((stop - start - 2 * clear) / _EVERY) + 1
        regular = np.linspace(start + clear, stop - clear, count).tolist()
        places[side] = sorted({*regular, *stations(broken[side])})

    def whole(side: Side, x: float) -> list[Pair]:
        profile = profiles.get(side, profiles[Side.FRONT])
        return _section(moulding, side, x, profile)

    def gone(side: Side, x: float) -> np.ndarray:
        """How far each corner of the section falls back."""
        return np.append(crumbled(whole(side, x), x, broken[side], _SEED), np.zeros(len(inner)))

    def section(side: Side, x: float) -> list[Pair]:
        out, up = np.array([*whole(side, x), *inner]).T
        return _pairs(out - gone(side, x), up + _foot(moulding, side, x))

    shape = run(name, walls, height, places, section)
    if not every:
        return made(shape, kit.Material.WHITE_PLASTER)
    thing = mesh_object(shape)
    rows = []
    for side in ROUND:
        for x in places[side]:
            rows.append(bared([*whole(side, x), *inner], gone(side, x)))
        rows.append(np.zeros(len(rows[0]), bool))  # the corner after it
    paint_the_core(thing, rows)
    finish(thing, kit.Material.WHITE_PLASTER, kit.Material.CEMENT)
    return thing


def _section(moulding: Moulding, side: Side, x: float, profile: Sequence[Pair]) -> list[Pair]:
    """Its outline at a place: how far it stands out, and up from its own lower edge."""
    if side not in moulding.lip:
        return list(profile)
    out, up = np.array(profile).T
    at, outs, ups = _columns(moulding.lip[side])
    further, higher = (float(np.interp(x, at, row)) / 1000 for row in (outs, ups))
    # What the lip strays by, the upright face below it does not.
    share = np.interp(out, moulding.loose, (0, 1))
    return _pairs(out + share * further, up + share * higher)


def _mortar(walls: Uneven, tower: Measures) -> Shape:
    """A flat body on the large cornice, from behind its white layer to the bell chamber."""
    cornice, mortar = tower.cornice, tower.mortar
    height = _below(cornice)
    places, strays = {}, {}
    for number, side in enumerate(ROUND):
        start, stop = (float(end[0]) for end in ends(walls, side, np.array([height])))
        clear = _BEGINS + _ROOM
        count = round((stop - start - 2 * clear) / _RAGGED) + 1
        places[side] = np.linspace(start + clear, stop - clear, count).tolist()
        random = np.random.default_rng((_SEED, number)).uniform(-_STRAYS, _STRAYS, count)
        strays[side] = places[side], random

    def section(side: Side, x: float) -> list[Pair]:
        at, *rows = _columns([(x, *heights) for x, heights in mortar.tops[side]])
        tops = [float(np.interp(x, at, row)) / 1000 for row in rows]
        begins = _BEGINS + float(np.interp(x, *strays[side]))
        lip = max(up for _, up in _section(cornice, side, x, cornice.profile[Side.FRONT]))
        tops[0] = max(tops[0], lip + 0.004)  # the points from the air are not that exact
        points = [
            (begins + 0.001, lip - 0.012), (begins, lip), (begins - 0.006, lip + 0.003),
            *zip(MORTAR_AT, tops, strict=True),
            (_ENDS, tops[-1]), (_ENDS, 0.42), (MORTAR_AT[0], 0.44),
        ]  # fmt: skip
        foot = _foot(cornice, side, x)
        return [(out, foot + up) for out, up in points]

    return run("Mortar", walls, height, places, section)


def _below(moulding: Moulding) -> float:
    """The height at which the wall counts from which it stands out."""
    return min(z for places in moulding.foot.values() for _, z in places) - 0.05


def _foot(moulding: Moulding, side: Side, x: float) -> float:
    """The height of its lower edge there."""
    places, heights = _columns(moulding.foot[side])
    return float(np.interp(x, places, heights))


def _pairs(out: np.ndarray, up: np.ndarray) -> list[Pair]:
    return list(zip(out.tolist(), up.tolist(), strict=True))


def _columns(rows: Sequence[Sequence[float]]) -> list[tuple[float, ...]]:
    return list(zip(*rows, strict=True))
