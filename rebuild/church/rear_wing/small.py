"""The irons for a cable on the back wall of the rear wing. Runs in Blender only.

Entry 264 of the parts list. The scan has some 500 points of them, enough for where they are and how
far they reach. What the thing at the end of the upper iron is, is a guess: a small insulator. The
cable itself hangs free and is left out.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, metals
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.volumes import Shape

# How far to the right, how far out from the wall, and how high.
type Way = Sequence[tuple[float, float, float]]

_IN_WALL = -0.04
_UPPER: Way = ((-3.258, _IN_WALL, 7.660), (-3.258, 0.128, 7.664))
_LOWER: Way = (
    (-3.235, _IN_WALL, 7.310), (-3.235, 0.150, 7.312), (-3.236, 0.166, 7.318),
    (-3.236, 0.170, 7.332),
)  # fmt: skip
_IRON, _WIRE = 0.006, 0.0028
# From the insulator down to the lower iron, and from there two loose ends.
_WIRES: tuple[Way, ...] = (
    ((-3.262, 0.112, 7.622), (-3.283, 0.140, 7.56), (-3.299, 0.153, 7.48), (-3.292, 0.146, 7.40),
     (-3.262, 0.150, 7.340), (-3.240, 0.156, 7.318)),
    ((-3.237, 0.156, 7.322), (-3.243, 0.155, 7.25), (-3.242, 0.166, 7.15), (-3.226, 0.165, 7.08),
     (-3.208, 0.160, 7.01), (-3.192, 0.151, 6.94), (-3.184, 0.134, 6.895)),
    ((-3.237, 0.150, 7.322), (-3.290, 0.140, 7.29), (-3.312, 0.134, 7.20), (-3.334, 0.126, 7.11),
     (-3.343, 0.122, 7.05), (-3.352, 0.112, 6.985)),
)  # fmt: skip
_INSULATOR = (-3.258, 0.103, 7.614)
# Its shape from the foot to the top: how high, and how wide.
_TURNED = (
    (0.000, 0.010), (0.004, 0.019), (0.026, 0.020), (0.034, 0.013), (0.046, 0.013), (0.054, 0.020),
    (0.080, 0.020), (0.092, 0.014), (0.098, 0.004),
)  # fmt: skip


def build(site: Site, face: Face) -> None:
    first = _rusty(_on_the_wall("Iron", face, _UPPER, _IRON, 10))
    site.add(first, "Upper iron for cables on the back wall", entry=264, seen="partly seen")
    second = _rusty(_on_the_wall("Iron", face, _LOWER, _IRON, 10))
    site.add(second, "Lower iron for cables on the back wall", entry=264, seen="partly seen")
    x, out, up = _INSULATOR
    angle = np.linspace(0, 2 * np.pi, 17)[:-1]
    middle = float(face.at(x, up)) + out
    rings = [
        np.column_stack(
            [x + wide * np.cos(angle), middle + wide * np.sin(angle), np.full(16, up + high)]
        )
        for high, wide in _TURNED
    ]
    thing = made(lofted("Insulator", rings), Material.BARE_METAL)
    site.add(thing, "Insulator on the back wall", seen="partly seen", parent=first)
    for number, way in enumerate(_WIRES, 1):
        thing = _rusty(_on_the_wall("Wire", face, way, _WIRE, 6))
        name = f"Wire {number} at the irons on the back wall"
        site.add(thing, name, seen="partly seen", parent=second)


def _rusty(shape: Shape) -> Any:
    thing = made(shape, Material.RUSTY_METAL)
    thing.data.materials[0] = metals.rust()
    return thing


def _on_the_wall(name: str, face: Face, way: Way, thick: float, sides: int) -> Shape:
    path = [(x, float(face.at(x, z)) + out, z) for x, out, z in _bent(way)]
    return tube(name, path, thick, sides)


def _bent(way: Way) -> Way:
    """Without its corners: each is cut off twice."""
    for _ in range(2):
        places = np.array(way)
        first, last = places[:-1], places[1:]
        cut = np.stack([0.75 * first + 0.25 * last, 0.25 * first + 0.75 * last], axis=1)
        way = [way[0], *cut.reshape(-1, 3)[1:-1].tolist(), way[-1]]
    return way
