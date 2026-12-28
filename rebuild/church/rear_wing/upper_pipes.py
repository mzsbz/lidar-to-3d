"""The drain pipes on the upper walls of the rear wing, which carry the water of the upper roof
across the low ones. Runs in Blender only.

Entries 137 and 138 of the parts list. They are of plastic like those below, but 7.5 cm wide. One
elbow brings each out of the wall, and another one lays it on the tiles. It ends in the gutter.

The scan shows where they run. The sleeves of the elbows, the hollow ends and what lies inside the
wall are guesses.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import joined, made
from rebuild.church.rear_wing.upper_openings import PIPES, UpperPipe
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape

_RADIUS, _SIDES = 0.0375, 16
_BENDS = (0.06, 0.09)  # the radius of the elbow at the wall and of the one at the roof
_IN_WALL = 0.10
_SLEEVE = (0.045, 0.0035)  # how long and how much thicker the ends of an elbow are
_WALL, _HOLLOW = 0.003, 0.08  # how thick the pipe's wall is, and how deep one looks into its end


def build(site: Site, side: Side, face: Face) -> None:
    for number, it in enumerate(PIPES[side], 1):
        upper, lower = _pipe(side, face, it)
        name = f"drain pipe {number}, {side}"
        thing = made(upper, Material.PAINTED_WOOD)
        site.add(thing, f"Upper {name}", entry=137, seen="seen")
        thing = made(lower, Material.PAINTED_WOOD)
        site.add(thing, f"On the low roof, {name}", entry=138, seen="seen")


def _pipe(side: Side, face: Face, it: UpperPipe) -> tuple[Shape, Shape]:
    """What is before the wall, with both elbows, and what lies on the roof."""
    sign = float(side.outwards[0])
    way = [(sign * (float(face.at(y, z)) + out / 1000), y, z) for z, y, out in it.way]
    roof = [np.array(place) for place in it.roof]
    x, y, _ = way[-1]
    # The elbow at the roof turns where both lines meet, straight below the last place.
    slope = (roof[0] - roof[1]) / (roof[0] - roof[1])[0]
    meet = roof[0] + slope * (x - roof[0][0])
    meet[1] = (meet[1] + y) / 2
    start = np.array([sign * (float(face.at(way[0][1], way[0][2])) - _IN_WALL), *way[0][1:]])
    head = _elbow(start, np.array(way[0]), np.array(way[1]), _BENDS[0])
    foot = _elbow(np.array(way[-1]), meet, roof[0], _BENDS[1])
    upper = [start, *head, *(np.array(place) for place in way[1:]), *foot]
    after = _on(foot[-1], roof[0], _SLEEVE[0])
    lower = [_on(foot[-1], roof[0], _SLEEVE[0] / 2), *roof]
    pieces = [tube("Pipe", [_place(p) for p in [*upper, after]], _RADIUS, _SIDES)]
    ends = (head[-1], np.array(way[1])), (foot[0], np.array(way[-1])), (foot[-1], roof[0])
    for at, towards in ends:
        sleeve = [_place(_on(at, towards, share * _SLEEVE[0])) for share in (-0.1, 1.0)]
        pieces.append(tube("Sleeve", sleeve, _RADIUS + _SLEEVE[1], _SIDES))
    return joined("Pipe", pieces), _open_end(
        tube("Pipe", [_place(p) for p in lower], _RADIUS, _SIDES)
    )


def _elbow(before: np.ndarray, corner: np.ndarray, after: np.ndarray, radius: float) -> list:
    """Places on a round bend that touches both lines."""
    a, b = (before - corner), (after - corner)
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    turn = np.pi - np.arccos(np.clip(a @ b, -1, 1))
    reach = radius * np.tan(turn / 2)
    middle = corner + (a + b) / np.linalg.norm(a + b) * radius / np.cos(turn / 2)
    first, last = corner + a * reach - middle, corner + b * reach - middle
    shares = np.linspace(0, 1, 7)
    return [
        middle + (np.sin((1 - s) * turn) * first + np.sin(s * turn) * last) / np.sin(turn)
        for s in shares
    ]


def _on(start: np.ndarray, end: np.ndarray, far: float) -> np.ndarray:
    return start + (end - start) / np.linalg.norm(end - start) * far


def _open_end(pipe: Shape) -> Shape:
    rings = pipe.vertices.reshape(-1, _SIDES, 3)
    last, before = rings[-1], rings[-2]
    middle = last.mean(axis=0)
    inner = middle + (last - middle) * (1 - _WALL / _RADIUS)
    way = _on(middle, before.mean(axis=0), _HOLLOW) - middle
    return lofted(pipe.name, [*rings, inner, inner + way])


def _place(point: Sequence[float] | np.ndarray) -> tuple[float, float, float]:
    x, y, z = (float(value) for value in point)
    return x, y, z
