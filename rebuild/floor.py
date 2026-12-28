"""The neutral floor on which a building stands in its film pictures.

It is no part of the church. It is one plane, as high as it goes below the lower edge of the side of
the ground, and that side reaches down to it. for_blender/pictures.py lights it as if it were level
and lets it fade into the horizon.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.assembly import Church
from rebuild.building import Building, Floor
from rebuild.parts import PartsList
from rebuild.surface import Surface

_UPRIGHT = 0.1  # the most that the normal of an upright face points up or down
_SAME = 1e-4  # metres: corners of two triangles that are this near are one
_BEYOND = 1.05  # it ends a little behind the place where it can no longer be seen
_INTO = 0.01  # metres that the side of the ground goes on below it, so that no light gets through
_FAR, _HIGH = 1e3, 1e6  # metres: where the search for the plane begins
_BELOW = 1e-9  # metres: how far a corner has to lie below a plane to count


@dataclass(frozen=True)
class Sheet:
    """The floor as Blender gets it. All faces have four corners."""

    recorded: Floor
    middle: tuple[float, float]  # from here its distances are counted
    corners: np.ndarray  # 4 x 3, seen from above against the clock
    strip: np.ndarray  # n x 4 x 3: the side of the ground from its lower edge down to the floor
    like: str  # the part whose material the strip gets

    def for_blender(self) -> dict[str, Any]:
        return {
            "corners": self.corners.tolist(),
            "strip": self.strip.tolist(),
            "like": self.like,
            "middle": self.middle,
            "colour": self.recorded.colour,
            "bounce": self.recorded.bounce,
            "fade": self.recorded.fade,
        }


def of(building: Building, church: Church) -> Sheet | None:
    """The floor of a building, or None while its ground is rough and if it has none."""
    if building.floor is None:
        return None
    number = building.floor.entry
    who = f"{building.file}: the floor lies below entry {number}"
    entry = PartsList.read(building.parts).find(number)
    if entry is None:
        raise LidarTo3dError(f"{who}, which is not on the parts list")
    if entry.region in church.rough:
        return None
    side = [i for i, part in enumerate(church.parts) if part.entry == number]
    triangles = church.surface.triangles[np.isin(church.part_of, side)]
    if not len(triangles):
        raise LidarTo3dError(f"{who}, '{entry.name}', and the church has no part of it")
    edge = lower_edge(Surface(church.surface.vertices, triangles))
    if edge is None:
        raise LidarTo3dError(
            f"{who}, '{entry.name}', whose upright faces have no closed lower edge around the "
            "ground. Its faces have to share their corners"
        )
    return below(edge, building.floor, church.parts[side[0]].name)


def lower_edge(side: Surface) -> np.ndarray | None:
    """The lower one of the outermost closed lines that border the upright faces, n x 3."""
    upright = side.corners[(side.areas > 0) & (np.abs(side.normals[:, 2]) < _UPRIGHT)]
    if not len(upright):
        return None
    rounded = np.round(upright.reshape(-1, 3) / _SAME).astype(np.int64)
    _, first, number = np.unique(rounded, axis=0, return_index=True, return_inverse=True)
    places, corners = upright.reshape(-1, 3)[first], number.reshape(-1, 3)
    edges = np.sort(corners[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    edges, count = np.unique(edges, axis=0, return_counts=True)
    lines = [places[line] for line in _closed(edges[count == 1])]
    if not lines:
        return None
    # Straight down, so the upper and the lower edge take in the same area.
    areas = np.array([abs(_area(line)) for line in lines])
    outer = [line for line, area in zip(lines, areas, strict=True) if area > 0.99 * areas.max() > 0]
    if not outer:
        return None
    lowest = min(outer, key=lambda line: line[:, 2].mean())
    return lowest if _area(lowest) > 0 else lowest[::-1]


def _closed(edges: np.ndarray) -> list[list[int]]:
    """Every line of edges that comes back to its start and meets no other."""
    beside: dict[int, list[int]] = {}
    for one, other in edges.tolist():
        beside.setdefault(one, []).append(other)
        beside.setdefault(other, []).append(one)
    result, left = [], set(beside)
    while left:
        line = [left.pop()]
        while ahead := [place for place in beside[line[-1]] if place in left]:
            line.append(ahead[0])
            left.remove(ahead[0])
        is_simple = all(len(beside[place]) == 2 for place in line)
        if is_simple and len(line) > 2 and line[0] in beside[line[-1]]:
            result.append(line)
    return result


def _area(line: np.ndarray) -> float:
    """As seen from above. Below zero it runs with the clock."""
    x, y = line[:, 0] - line[0, 0], line[:, 1] - line[0, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) / 2)


def below(edge: np.ndarray, recorded: Floor, like: str) -> Sheet:
    """The floor below a closed line, and the upright faces from the line down to it."""
    a, b, c = highest_below(edge)

    def on_it(places: np.ndarray) -> np.ndarray:
        return np.column_stack([places, a + places @ (b, c)])

    middle = (edge[:, :2].min(axis=0) + edge[:, :2].max(axis=0)) / 2
    square = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    corners = on_it(middle + square * recorded.fade[1] * _BEYOND)
    foot = on_it(edge[:, :2]) - (0, 0, _INTO)
    strip = np.stack([foot, np.roll(foot, -1, axis=0), np.roll(edge, -1, axis=0), edge], axis=1)
    x, y = middle.tolist()
    return Sheet(recorded, (x, y), corners, strip, like)


def highest_below(line: np.ndarray) -> np.ndarray:
    """The plane that is nowhere above a closed line, and highest in the mean along it.

    It comes as a, b and c of z = a + b x + c y. It lies on three corners of the line that have the
    middle of the line between them. The search begins on three made-up ones, far away and high
    up. While a corner is below the plane, the lowest one takes the place of one of the three, so
    that the middle stays between them. So the plane sinks there with each step.
    """
    after = np.roll(line, -1, axis=0)
    long = np.linalg.norm(after - line, axis=1)
    middle = long @ (line + after)[:, :2] / 2 / long.sum()
    turn = np.radians([90, 210, 330])
    far = np.column_stack([_FAR * np.cos(turn), _FAR * np.sin(turn), np.full(3, _HIGH)])
    places = np.concatenate([far, line - (*middle, 0)])
    at, height = np.column_stack([np.ones(len(places)), places[:, :2]]), places[:, 2]
    three = np.arange(3)
    while True:
        plane = np.linalg.solve(at[three], height[three])
        over = height - at @ plane
        lowest = over.argmin()
        if over[lowest] > -_BELOW:
            break
        # The shares of the three in the middle, and how the new one changes them. The first that
        # would fall below 0 has to go.
        share = np.linalg.solve(at[three].T, (1, 0, 0))
        less = np.linalg.solve(at[three].T, at[lowest])
        until = np.divide(share, less, out=np.full(3, np.inf), where=less > 1e-12)
        three[until.argmin()] = lowest
    a, b, c = plane
    return np.array([a - middle @ (b, c), b, c])
