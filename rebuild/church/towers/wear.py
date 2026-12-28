"""The marks that were traced from the scan, on the faces of both towers. Runs in Blender only.

Entry 80 of the parts list, and the marks without a number of their own. Each file of
outlines/ has those of one side. What gathers in corners and under lips has no border and is laid on
where a thing is built.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from rebuild.church.kit import traced
from rebuild.church.kit.wear import apart
from rebuild.church.towers.measures import Measures
from rebuild.for_blender.site import Site
from rebuild.views import Side

# The things that can carry marks, by their numbers of the parts list.
_THINGS: Mapping[int, Sequence[str]] = {
    39: ["Plinth of the {tower} tower"],
    41: ["Shaft of the {tower} tower"],
    47: ["Large cornice of the {tower} tower"],
    48: ["Mortar on the {tower} tower's cornice"],
    49: ["Bell chamber of the {tower} tower"],
    61: ["{tower} spire"],
    80: ["Plaster below the opening of the {tower} tower, {side}"],
}
_AROUND = {39, 41, 47, 49}  # what goes around a tower, so that more than one side has marks
# The front comes last: the faces of the other sides are taken off what goes around the tower.
_FILES = {
    "left": ("tower-side", "cornice-top", "tower-front", "belfry-front", "spire-front"),
    "right": ("tower-side", "belfry-side", "cornice-top", "tower-front", "belfry-front"),
}


def build(site: Site, tower: Measures) -> None:
    parts = {thing.name: thing for thing in site.parts}
    for file in _FILES[tower.name]:
        wall = site.outlines(f"{tower.name}-{file}")
        things: dict[int, list[Any]] = {}
        for entry in sorted({mark.entry for mark in wall.outlines if mark.entry is not None}):
            found = [parts[_named(name, tower, wall.side)] for name in _THINGS[entry]]
            if entry in _AROUND and wall.side is not Side.FRONT:
                found = [
                    site.add(apart(thing, wall.side), f"{thing.name}, {wall.side}", parent=thing)
                    for thing in found
                ]
            things[entry] = found
        everything = [thing for found in things.values() for thing in found]
        cell = 0.05 if wall.side is Side.TOP else 0.02
        traced.put(site, everything, [f"{tower.name}-{file}"], things, cell=cell)


def _named(name: str, tower: Measures, side: Side) -> str:
    shown = name.format(tower=tower.name, side=side)
    return shown[0].upper() + shown[1:]
