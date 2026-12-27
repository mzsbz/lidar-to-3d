"""The small things on the long walls of the nave: the round mouths at the foot, the two bent irons,
the nails, and the hooks on the frames of the windows. Runs in Blender only.

Entries 87, 90, 260 and 261 of the parts list. The scan has a few points of each. How the hooks are
bent is a guess, and so is the upper half of the slope of earth in the mouths.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import joined, made
from rebuild.church.nave.openings import WINDOW_AT, Mouth, Pair, Window, out_of
from rebuild.church.nave.shaping import Place
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape, box

type Way = Sequence[tuple[float, float, float]]

_PIPE = 0.006  # the wall of a pipe
_DEEP = 0.14
_TURN = np.linspace(0, 2 * np.pi, 25)[:-1]
_NAIL = 0.004


def mouth_holes(mouths: Sequence[Mouth]) -> list[list[Pair]]:
    """What they need in the wall and in the band before it."""
    return [
        [
            (float(it.along + it.radius * np.cos(a)), float(it.up + it.radius * np.sin(a)))
            for a in _TURN
        ]
        for it in mouths
    ]


def mouths(site: Site, side: Side, face: Face, places: Sequence[Mouth]) -> None:
    """Pieces of pipe whose ends are flush with the band."""
    for i, it in enumerate(places, 1):
        place = Place(side, it.along)
        out = float(face.at(it.along, it.up)) - 0.002
        ways = (
            (it.radius + 0.002, 0.0), (it.radius + 0.002, _DEEP),
            (it.radius - _PIPE, _DEEP), (it.radius - _PIPE, 0.0),
        )  # fmt: skip
        rings = [
            np.column_stack(
                [r * np.cos(_TURN), np.full(len(_TURN), deep - out), it.up + r * np.sin(_TURN)]
            )
            for r, deep in ways
        ]
        pipe = made(lofted("Pipe", rings, is_closed=True), Material.ROOF_TILE, place.spot)
        site.add(pipe, f"Round mouth {i} at the foot of the nave, {side}", entry=87, seen="seen")
        earth = made(_earth(it, out), Material.EARTH, place.spot)
        site.add(earth, f"Earth in round mouth {i}, {side}", seen="partly seen", parent=pipe)


def _earth(it: Mouth, out: float) -> Shape:
    """It slopes back into the pipe, and fills it behind that."""
    radius = it.radius - _PIPE / 2
    levels = it.up - radius * np.cos(np.linspace(0.12, np.pi - 0.12, 13))
    heights, depths = np.array(it.earth).T
    begins = np.interp(levels, heights, np.maximum(depths, 0.004))
    rings = []
    for z, front in zip(levels, begins, strict=True):
        half = np.sqrt(radius**2 - (z - it.up) ** 2)
        way = [(-half, _DEEP - 0.002), (-half, front), (half, front), (half, _DEEP - 0.002)]
        rings.append(np.array([(x, deep - out, z) for x, deep in way]))
    return lofted("Earth", rings)


def irons(site: Site, side: Side, face: Face, ways: Sequence[Way], thick: float) -> None:
    """Two loops as thick as a finger."""
    for i, way in enumerate(ways, 1):
        thing = _on_the_wall("Iron", side, face, way, thick, Material.RUSTY_METAL)
        site.add(thing, f"Bent iron {i} on the nave, {side}", entry=90, seen="partly seen")


def nails(site: Site, side: Side, face: Face, ways: Sequence[Way]) -> None:
    for i, way in enumerate(ways, 1):
        thing = _on_the_wall("Nail", side, face, way, _NAIL, Material.BARE_METAL)
        site.add(thing, f"Nail {i} on the nave, {side}", entry=261, seen="partly seen")


def _on_the_wall(name: str, side: Side, face: Face, way: Way, thick: float, material: str) -> Any:
    place = Place(side, way[0][0])
    path = [(place.x(y), -float(face.at(y, z)) - before, z) for y, before, z in way]
    return made(tube(name, path, thick, 10), material, place.spot)


def hooks(
    site: Site, side: Side, places: Sequence[tuple[float, float, int]], windows: Sequence[Window]
) -> None:
    """Each on the frame of its window: a flat iron, and on it a round one that is bent up."""
    for i, (y, z, number) in enumerate(places, 1):
        it, place = windows[number], Place(side, y)
        out = float(out_of(it.face, np.array(y), np.array(z), it.middle, WINDOW_AT))
        way = [(0, 0.002, -0.004), (0, -0.018, -0.005), (0, -0.024, 0.000), (0, -0.026, 0.026)]
        shape = joined(
            "Hook",
            [box("Iron", (-0.005, -0.003, -0.018, 0.005, 0.004, 0.018)), tube("Pin", way, 0.004)],
        )
        lifted = Shape(shape.name, shape.vertices + np.array([0, -out, z]), shape.faces)
        thing = made(lifted, Material.RUSTY_METAL, place.spot)
        name = f"Hook {i} beside the windows of the nave, {side}"
        site.add(thing, name, entry=260, seen="partly seen")
