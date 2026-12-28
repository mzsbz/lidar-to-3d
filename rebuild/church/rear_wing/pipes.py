"""The drain pipes on the lower walls of the rear wing, with their clamps, their ends in the raised
strip, and the holes in this strip. Runs in Blender only.

Entries 134 to 136, 139 and 140 of the parts list. The pipes are of plastic, 10 cm wide: a bend
brings each out of the wall, sockets join its pieces, three irons hold it, and it goes down into
the strip and comes out of its edge.

What lies inside the wall and inside the strip is a guess, and so is the side of some clamps that
the scanners did not see.
"""

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from rebuild.church.kit import Material, metals, worn_plaster
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.shaping import Place
from rebuild.church.rear_wing.openings import Clamp, End, Hole, Pipe
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape

_SIDES = 24
_TURN = np.linspace(0, 2 * np.pi, _SIDES + 1)[:-1]
_BEND = 0.075  # the radius of a bend, along the middle of the pipe
_IN_STRIP = 0.06  # how far a pipe goes on into the strip
_IN_WALL = 0.10
_BEAD = 0.007  # half as high as a ring is
_STEP = 0.25
_ROD = 0.0045  # half as thick as a clamp's iron is
_HIGH = 0.007  # half as high
_RIM = 0.0505  # the radius of the ends in the strip
_WALL = 0.004  # how thick their wall is
_END_DEEP = 0.14
_CLEAR = 0.001
_LIP = 0.015  # how far behind the face of the strip the lining of a hole begins


def build(
    site: Site,
    side: Side,
    face: Face,
    pipes: Sequence[Pipe],
    ends: Sequence[End],
    holes: Sequence[Hole],
) -> tuple[list[Any], list[Any]]:
    """The pipes and their clamps."""
    things, clamps = [], []
    for number, it in enumerate(pipes, 1):
        place = Place(side, it.way[0][1])
        name = f"drain pipe {number} on the {side} of the rear wing"
        thing = made(_pipe(place, face, it), Material.PAINTED_WOOD, place.spot)
        site.add(thing, f"Lower {name}", entry=134, seen="seen")
        things.append(thing)
        for i, clamp in enumerate(it.clamps, 1):
            iron = made(_clamp(place, face, it, clamp), Material.RUSTY_METAL, place.spot)
            if not clamp.is_painted:
                iron.data.materials[0] = metals.rust()
            site.add(iron, f"Clamp {i} on {name}", entry=135, seen="seen")
            clamps.append(iron)
    for number, it in enumerate(ends, 1):
        place = Place(side, it.along)
        name = f"End of drain pipe {number} in the raised strip, {side}"
        rim = made(_rim(it), Material.PAINTED_WOOD, place.spot)
        site.add(rim, name, entry=136, seen="seen")
        dirt = made(_dirt(it), Material.CEMENT, place.spot)
        dirt.data.materials[0] = worn_plaster.slab()
        site.add(dirt, f"{name}, dirt in it", seen="partly seen", parent=rim)
    for number, it in enumerate(holes, 1):
        place = Place(side, it.outline[0][0])
        lining = made(_lining(place, it), Material.CEMENT, place.spot)
        lining.data.materials[0] = worn_plaster.kerb()
        seen = "seen" if it.entry == 139 else "partly seen"
        site.add(lining, f"Hole {number} in the raised strip, {side}", entry=it.entry, seen=seen)
    return things, clamps


def cuts(side: Side, ends: Sequence[End], holes: Sequence[Hole]) -> list[Shape]:
    """What has to be cut out of the raised strip: up to the middle of the wall of each pipe, and to
    just inside the walls of each lining."""
    result = []
    for it in ends:
        radius = _RIM - _WALL / 2
        rings = [_ring(it, radius, out) for out in (it.rim - _END_DEEP - 0.01, it.strip + 0.1)]
        result.append(_in_the_church(Place(side, it.along), rings))
    for it in holes:
        place = Place(side, it.outline[0][0])
        corners = np.array(place.flat(it.outline))
        ring = corners + _CLEAR * np.sign(corners - corners.mean(axis=0))
        rings = [
            np.column_stack([ring[:, 0], np.full(len(ring), -out), ring[:, 1]])
            for out in (it.strip - it.deep - _CLEAR, it.strip + 0.1)
        ]
        result.append(_in_the_church(place, rings))
    return result


def _in_the_church(place: Place, rings: Sequence[np.ndarray]) -> Shape:
    """A body between two rings that count from their place on the wall."""
    side = place.side
    middle = np.array([0.0, place.middle, 0.0])
    turned = [
        x * side.right - y * side.outwards + z * side.up + middle
        for x, y, z in (ring.T[..., None] for ring in rings)
    ]
    return lofted("Cut", turned)


def middle_of(it: Pipe, z: Any) -> tuple[np.ndarray, np.ndarray]:
    """Along and out, in metres before the face of the wall."""
    up, along, out = np.array(it.way, float).T
    return np.interp(z, up, along), np.interp(z, up, out) / 1000


def _pipe(place: Place, face: Face, it: Pipe) -> Shape:
    foot = it.foot - _IN_STRIP
    # Two places close to each other for each edge of a socket, and five for each ring.
    levels = {foot, it.bend, *np.arange(foot + _STEP, it.bend - 0.05, _STEP).tolist()}
    for start, end, *_ in it.swells:
        levels |= {start - _CLEAR, start, end, end + _CLEAR}
    for z, _ in it.beads:
        levels |= {z + share * _BEAD for share in (-1, -0.6, 0, 0.6, 1)}
    z = np.array(sorted(level for level in levels if foot <= level <= it.bend))
    along, out = middle_of(it, z)
    wall = face.at(along, z)
    rings = []
    round_ = np.column_stack([np.cos(_TURN), np.sin(_TURN)])
    for y, o, w, up, radius in zip(along, out, wall, z, it.radius + _swell(it, z), strict=True):
        rings.append(
            np.column_stack(
                [place.x(y) + radius * round_[:, 0], -(w + o) + radius * round_[:, 1],
                 np.full(_SIDES, up)]
            )
        )  # fmt: skip
    # The bend: it turns around a line that lies in the wall or near it.
    y, o, w = along[-1], out[-1], wall[-1]
    radius = it.radius + float(_swell(it, np.array([it.bend]))[0])
    turns = np.linspace(0, np.pi / 2, 9)[1:]
    ways = [(_BEND * (1 - np.cos(a)), it.bend + _BEND * np.sin(a), a) for a in turns]
    ways.append((_BEND + max(0.0, o - _BEND) + _IN_WALL, ways[-1][1], np.pi / 2))
    for back, up, a in ways:
        # Around the way, one direction is along the wall and the other turns from out to up.
        across = radius * round_[:, 1]
        rings.append(
            np.column_stack(
                [place.x(y) + radius * round_[:, 0], -(w + o - back) + across * np.cos(a),
                 up - across * np.sin(a)]
            )
        )  # fmt: skip
    return lofted("Pipe", rings)


def _swell(it: Pipe, z: np.ndarray) -> np.ndarray:
    """How much thicker the pipe is, in metres."""
    more = np.zeros(len(z))
    for start, end, first, last in it.swells:
        within = (z >= start - _CLEAR / 2) & (z <= end + _CLEAR / 2)
        more = np.maximum(more, np.where(within, np.interp(z, (start, end), (first, last)), 0))
    for at, thick in it.beads:
        share = np.clip(1 - ((z - at) / _BEAD) ** 2, 0, None)
        more = np.maximum(more, thick * np.sqrt(share))
    return more / 1000


def _clamp(place: Place, face: Face, it: Pipe, clamp: Clamp) -> Shape:
    along, out = (float(value) for value in middle_of(it, clamp.z))
    wide = it.radius + _ROD + clamp.loose / 1000
    at_near, near, front, far, at_far = (up / 1000 for up in clamp.up)
    first, last = (ear / 1000 + _ROD for ear in clamp.ears)
    # From the end of one ear over the wall, around the pipe and back: beside the middle of the
    # pipe, out from the wall, and up.
    turns = np.linspace(-np.pi / 2, np.pi / 2, 13)
    ups = np.interp(turns, (turns[0], 0, turns[-1]), (near, front, far))
    way = [
        (-wide - first, _ROD - 0.002, at_near), (-wide - 0.004, _ROD, at_near),
        (-wide, _ROD + 0.006, at_near + (near - at_near) * 0.2),
        *((wide * np.sin(a), out + wide * np.cos(a), up)
          for a, up in zip(turns, ups, strict=True)),
        (wide, _ROD + 0.006, at_far + (far - at_far) * 0.2),
        (wide + 0.004, _ROD, at_far), (wide + last, _ROD - 0.002, at_far),
    ]  # fmt: skip
    path = [
        (place.x(along + y), -float(face.at(along + y, clamp.z + up)) - o, clamp.z + up)
        for y, o, up in way
    ]
    iron = tube("Clamp", path, _ROD, 8)
    middles = np.repeat([z for _, _, z in path], 8)
    points = iron.vertices.copy()
    points[:, 2] = middles + (points[:, 2] - middles) * (_HIGH / _ROD)
    return replace(iron, vertices=points)


def _rim(it: End) -> Shape:
    """A piece of pipe that stands out of the edge of the strip, open in front."""
    ways = (
        (_RIM, it.rim - _END_DEEP), (_RIM, it.rim - 0.001), (_RIM - 0.001, it.rim),
        (_RIM - _WALL + 0.001, it.rim), (_RIM - _WALL, it.rim - 0.001),
        (_RIM - _WALL, it.rim - _END_DEEP),
    )  # fmt: skip
    return lofted("Rim", [_ring(it, radius, out) for radius, out in ways], is_closed=True)


def _dirt(it: End) -> Shape:
    """What closes it behind, so dark that one sees only that it is deep."""
    behind = it.rim - _END_DEEP
    radius = _RIM - _WALL / 2
    return lofted("Dirt", [_ring(it, radius, behind + 0.004), _ring(it, radius, behind + 0.03)])


def _ring(it: End, radius: float, out: float) -> np.ndarray:
    return np.column_stack(
        [radius * np.cos(_TURN), np.full(_SIDES, -out), it.up + radius * np.sin(_TURN)]
    )


def _lining(place: Place, it: Hole) -> Shape:
    """A box without a front, a little larger than the hole that is cut into the strip for it, so
    that only its inner sides are seen."""
    corners = np.array(place.flat(it.outline))
    middle = corners.mean(axis=0)
    rings = []
    front, back = it.strip - _LIP, it.strip - it.deep
    for grown, out in ((0.012, front), (0.012, back - 0.012), (0.0, back), (0.0, front)):
        ring = corners + grown * np.sign(corners - middle)
        rings.append(np.column_stack([ring[:, 0], np.full(len(ring), -out), ring[:, 1]]))
    outer_front, outer_back, inner_back, inner_front = rings
    return lofted("Lining", [inner_back, inner_front, outer_front, outer_back])
