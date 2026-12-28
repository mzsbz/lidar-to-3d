"""The small irons of the rear wing, with insulators and wires. Runs in Blender only.

Entries 158, 228 and 229 of the parts list.

- The irons for a cable on the back wall (228): some 500 points, enough for where they are and how
  far they reach. What the thing at the end of the upper iron is, is a guess: a small insulator.
- Four insulators around the round window (229). Three are white bells, whose dark lower rim the
  scanner on the ground saw well, on irons that bend down and into the wall. The fourth hangs
  lower, is darker, and has black points all around it in a ring of 15 cm: a coil of cable, I
  think. A loose end of wire hangs below it.
- The wire around the back left corner block (158), with a loop that stands up, its nail, and the
  insulator behind the block.

The cables themselves hang free and are left out.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, metals
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import joined, made
from rebuild.for_blender.site import Site
from rebuild.shapes import Place, lofted, tube
from rebuild.volumes import Shape

# How far to the right, how far out from the wall, and how high.
type Way = Sequence[tuple[float, float, float]]
type Turned = Sequence[tuple[float, float]]  # heights over the foot, and how wide it is there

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
_SPOOL: Turned = (
    (0.000, 0.010), (0.004, 0.019), (0.026, 0.020), (0.034, 0.013), (0.046, 0.013), (0.054, 0.020),
    (0.080, 0.020), (0.092, 0.014), (0.098, 0.004),
)  # fmt: skip

# The bells around the round window: the middle of their lower rim, and how far the top leans to
# the right. Then how large they are against the first one.
_BELLS = (
    ("right", (0.645, 0.081, 12.438), 0.011, 1.0), ("left", (-0.663, 0.083, 12.441), 0.010, 1.0),
    ("below", (-0.083, 0.081, 11.915), -0.010, 1.0),
    ("lowest", (0.326, 0.119, 11.785), -0.002, 0.8),
)  # fmt: skip
_BELL: Turned = (
    (0.012, 0.012), (0.002, 0.024), (0.000, 0.028), (0.006, 0.0285), (0.022, 0.026),
    (0.042, 0.0205), (0.060, 0.016), (0.069, 0.0125), (0.073, 0.006),
)  # fmt: skip
_PIN = 0.0055
_LOOSE: Way = (
    (0.322, 0.116, 11.800),
    (0.300, 0.150, 11.70),
    (0.277, 0.170, 11.605),
    (0.271, 0.178, 11.552),
)
_COIL = (0.306, 0.045, 11.768, 0.071)  # its middle, how far out, and its radius
_LOOPS, _CABLE = 4, 0.0042

# The wire on the back left corner block, as x, y and z. Its loop and both ends beside the corner
# were seen from the ground, and on the side of the block its shadow.
_WIRE_WAYS: tuple[Sequence[Place], ...] = (
    (
        (-9.374, 47.812, 7.188), (-9.438, 47.746, 7.186), (-9.478, 47.716, 7.196),
        (-9.512, 47.702, 7.224), (-9.532, 47.686, 7.238), (-9.533, 47.640, 7.222),
        (-9.537, 47.580, 7.234), (-9.540, 47.530, 7.258), (-9.545, 47.485, 7.240),
        (-9.552, 47.466, 7.227),
    ),
    (
        (-9.514, 47.704, 7.216), (-9.538, 47.722, 7.236), (-9.553, 47.730, 7.262),
        (-9.576, 47.736, 7.302), (-9.590, 47.740, 7.342), (-9.582, 47.744, 7.370),
        (-9.560, 47.747, 7.370), (-9.530, 47.750, 7.340), (-9.495, 47.758, 7.302),
        (-9.460, 47.764, 7.272),
    ),
    ((-9.516, 47.700, 7.244), (-9.540, 47.708, 7.226), (-9.562, 47.716, 7.236)),
)  # fmt: skip
_KNOT = ((-9.519, 47.700, 7.198), (-9.523, 47.698, 7.226), (-9.519, 47.700, 7.252))
_NAIL = ((-9.47, 47.462, 7.222), (-9.566, 47.464, 7.226))
_ON_CORNICE = (-9.356, 47.822, 7.128)  # the foot of the insulator behind the block
_CERAMIC: Turned = (
    (0.000, 0.010), (0.002, 0.024), (0.022, 0.027), (0.036, 0.021), (0.044, 0.021), (0.052, 0.026),
    (0.064, 0.023), (0.070, 0.008),
)  # fmt: skip


def build(site: Site, face: Face) -> None:
    _cable_irons(site, face)
    _around_the_window(site, face)
    _on_the_corner(site)


def _cable_irons(site: Site, face: Face) -> None:
    first = _rusty(_on_the_wall("Iron", face, _UPPER, _IRON, 10))
    site.add(first, "Upper iron for cables on the back wall", entry=228, seen="partly seen")
    second = _rusty(_on_the_wall("Iron", face, _LOWER, _IRON, 10))
    site.add(second, "Lower iron for cables on the back wall", entry=228, seen="partly seen")
    x, out, up = _INSULATOR
    shape = _turned("Insulator", (x, float(face.at(x, up)) + out, up), _SPOOL)
    thing = made(shape, Material.BARE_METAL)
    site.add(thing, "Insulator on the back wall", seen="partly seen", parent=first)
    for number, way in enumerate(_WIRES, 1):
        thing = _rusty(_on_the_wall("Wire", face, way, _WIRE, 6))
        name = f"Wire {number} at the irons on the back wall"
        site.add(thing, name, seen="partly seen", parent=second)


def _around_the_window(site: Site, face: Face) -> None:
    irons: dict[str, Any] = {}
    for name, (x, out, up), lean, size in _BELLS:
        low = up - 0.056 * size
        way = ((x, _IN_WALL, low), (x, out - 0.02, low - 0.003), (x, out, low + 0.012),
               (x, out, up + 0.03 * size))  # fmt: skip
        iron = _rusty(_on_the_wall("Iron", face, way, _PIN, 8))
        site.add(iron, f"Iron at the round window, {name}", entry=229, seen="partly seen")
        irons[name] = iron
        wide = [(high * size, radius * size) for high, radius in _BELL]
        shape = _turned("Insulator", (x, float(face.at(x, up)) + out, up), wide, lean)
        bell = made(shape, Material.PAINTED_WOOD)
        if name == "lowest":
            bell.data.materials[0] = metals.grey()
        site.add(bell, f"Insulator at the round window, {name}", parent=iron)
    wire = _rusty(_on_the_wall("Wire", face, _LOOSE, _WIRE, 6))
    site.add(wire, "Loose wire at the lowest insulator", parent=irons["lowest"])
    x, out, up, radius = _COIL
    turn = np.linspace(0, 2 * np.pi, 25)[:-1]
    middle = float(face.at(x, up)) + out
    rounds = []
    for i in range(_LOOPS):  # no two of them lie alike
        wide, high = radius * (1 - 0.05 * i), radius * (0.92 + 0.05 * i)
        away = 0.011 * (i - 1.5)
        rounds.append(
            _ring(
                np.column_stack(
                    [x + 0.004 * i + wide * np.cos(turn),
                     middle + away + 0.012 * np.sin(turn + 1.3 * i),
                     up - 0.003 * i + high * np.sin(turn)]
                ),
                _CABLE,
            )
        )  # fmt: skip
    coil = made(joined("Coil", rounds), Material.PAINTED_METAL)
    coil.data.materials[0] = metals.black()
    name = "Coil of cable at the lowest insulator"
    site.add(coil, name, seen="partly seen", parent=irons["lowest"])


def _on_the_corner(site: Site) -> None:
    ways = [tube("Wire", _bent(way), 0.0035, 8) for way in _WIRE_WAYS]
    ways.append(tube("Knot", _bent(_KNOT), 0.0075, 8))
    wire = made(joined("Wire", ways), Material.PAINTED_WOOD)
    site.add(wire, "Wire around the back left corner block", entry=158, seen="seen")
    nail = _rusty(tube("Nail", _NAIL, 0.003, 8))
    site.add(nail, "Nail of the wire on the corner block", seen="partly seen", parent=wire)
    x, y, z = _ON_CORNICE
    pin = _rusty(tube("Pin", [(x, y + 0.004, z - 0.12), (x, y, z + 0.02)], _PIN, 8))
    site.add(pin, "Iron behind the corner block", seen="partly seen", parent=wire)
    shape = _turned("Insulator", _ON_CORNICE, _CERAMIC)
    thing = made(shape, Material.BRONZE)
    thing.data.materials[0] = metals.black()
    site.add(thing, "Insulator behind the corner block", seen="seen", parent=wire)


def _turned(name: str, foot: Place, wide: Turned, lean: float = 0.0) -> Shape:
    """A round body whose top leans so far to the right."""
    x, y, z = foot
    angle = np.linspace(0, 2 * np.pi, 17)[:-1]
    top = max(high for high, _ in wide)
    rings = [
        np.column_stack(
            [x + lean * high / top + radius * np.cos(angle), y + radius * np.sin(angle),
             np.full(16, z + high)]
        )
        for high, radius in wide
    ]  # fmt: skip
    return lofted(name, rings)


def _ring(middle: np.ndarray, thick: float) -> Shape:
    """A closed round bar along these places."""
    ways = np.roll(middle, -1, axis=0) - np.roll(middle, 1, axis=0)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    across = np.cross(ways, (0.0, 1.0, 0.0))
    across /= np.linalg.norm(across, axis=1)[:, None]
    other = np.cross(ways, across)
    angle = np.linspace(0, 2 * np.pi, 7)[:-1]
    rings = [
        place + thick * (np.cos(angle)[:, None] * a + np.sin(angle)[:, None] * b)
        for place, a, b in zip(middle, across, other, strict=True)
    ]
    return lofted("Loop", rings, is_closed=True)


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
