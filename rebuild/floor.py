"""The neutral floor on which a building stands in its film pictures.

It is no part of the church. It begins at the lower edge of the side of the ground and runs on level
from `LEVEL_FROM` metres further out. for_blender/pictures.py lets it fade into the horizon.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.assembly import Church
from rebuild.building import Building, Floor
from rebuild.parts import PartsList
from rebuild.surface import Surface

LEVEL_FROM = 10.0  # metres from the edge
_RINGS = 20  # up to there
_STEP = 0.5  # metres along the edge
_UPRIGHT = 0.1  # the most that the normal of an upright face points up or down
_SAME = 1e-4  # metres: corners of two triangles that are this near are one
_BEYOND = 1.05  # it ends a little behind the place where it can no longer be seen


@dataclass(frozen=True)
class Sheet:
    """The floor as Blender gets it."""

    recorded: Floor
    middle: tuple[float, float]  # from here its distances are counted
    vertices: np.ndarray
    faces: np.ndarray  # with four corners each, seen from above against the clock

    def for_blender(self) -> dict[str, Any]:
        return {
            "vertices": self.vertices.tolist(),
            "faces": self.faces.tolist(),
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
    who = f"{building.file}: the floor begins at entry {number}"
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
    return around(edge, building.floor)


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


def around(edge: np.ndarray, recorded: Floor) -> Sheet:
    """The floor from a closed line outwards, away from the middle of what it takes in."""
    middle = (edge[:, :2].min(axis=0) + edge[:, :2].max(axis=0)) / 2
    edge = _in_steps(edge)
    out = edge[:, :2] - middle
    after = np.roll(out, -1, axis=0)
    if (out[:, 0] * after[:, 1] - after[:, 0] * out[:, 1] <= 0).any():
        raise LidarTo3dError(
            "the edge of the ground turns back on itself, seen from its middle, so no floor can "
            "run outwards from it"
        )
    away = np.linalg.norm(out, axis=1)
    out /= away[:, None]
    # Farther out the floor only leans as the ground does, without the folds of its edge. One level
    # for all lost: behind the church it lies 3.8 m above the lowest place, and that looked like a
    # dune.
    lean = np.column_stack([np.ones(len(edge)), out])
    level = lean @ np.linalg.lstsq(lean, edge[:, 2], rcond=None)[0]
    end = max(recorded.fade[1] * _BEYOND, away.max() + LEVEL_FROM + 1)
    rings = []
    for share in np.linspace(0, 1, _RINGS + 1):
        # Level at both ends, so that neither shows as a line.
        fallen = share**3 * (share * (share * 6 - 15) + 10)
        height = edge[:, 2] + (level - edge[:, 2]) * fallen
        rings.append(np.column_stack([edge[:, :2] + out * share * LEVEL_FROM, height]))
    rings.append(np.column_stack([middle + out * end, level]))
    here = np.arange(len(edge))
    beside = np.roll(here, -1)
    faces = [
        np.column_stack([here, here + len(edge), beside + len(edge), beside]) + i * len(edge)
        for i in range(len(rings) - 1)
    ]
    x, y = middle.tolist()
    return Sheet(recorded, (x, y), np.concatenate(rings), np.concatenate(faces))


def _in_steps(line: np.ndarray) -> np.ndarray:
    """A closed line with more places between its corners."""
    result = []
    for start, end in zip(line, np.roll(line, -1, axis=0), strict=True):
        count = max(1, int(np.ceil(np.linalg.norm(end - start) / _STEP)))
        result.append(start + (end - start) * (np.arange(count) / count)[:, None])
    return np.concatenate(result)
