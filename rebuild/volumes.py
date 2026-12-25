"""What a building's volumes.py holds: zones and rough shapes, without Blender.

The file defines two names, and any shared dimension besides:

- `ZONES`: for each region the boxes whose points of the scan belong to it
- `rough()`: for each region the shapes that stand in for it until it is built
"""

import importlib.util
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import numpy as np

from lidar_to_3d import LidarTo3dError, explained
from rebuild.box import Box
from rebuild.parts import Region
from rebuild.views import Axis


@dataclass(frozen=True)
class Shape:
    """A body with flat faces. Each face lists its corners counter-clockwise from outside."""

    name: str
    vertices: np.ndarray
    faces: list[tuple[int, ...]]

    @property
    def triangles(self) -> np.ndarray:
        """Fans, whose signed areas add up to each face, also where it is not convex."""
        return np.array([(f[0], f[i], f[i + 1]) for f in self.faces for i in range(1, len(f) - 1)])

    @property
    def volume(self) -> float:
        """Below zero when the faces look inwards."""
        a, b, c = np.moveaxis(self.vertices[self.triangles], 1, 0)
        return float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6)

    @property
    def is_closed(self) -> bool:
        """Whether every edge belongs to two faces that agree on which side is outside."""
        edges = Counter((f[i], f[(i + 1) % len(f)]) for f in self.faces for i in range(len(f)))
        return all(count == 1 and edges[b, a] == 1 for (a, b), count in list(edges.items()))


def box(name: str, numbers: Sequence[float]) -> Shape:
    """An upright box, from x, y, z of its lower corner and of its upper one."""
    x0, y0, z0, x1, y1, z1 = Box.of(numbers).numbers
    return extruded(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], Axis.Z, z0, z1)


def extruded(
    name: str, outline: Sequence[tuple[float, float]], along: Axis, start: float, end: float
) -> Shape:
    """An outline stretched along an axis.

    Its points have the other two coordinates, in the order x, y, z: a gable that is stretched
    along y is drawn in x and z.
    """
    count = len(outline)
    flat = np.array(outline, dtype=float)
    vertices = np.concatenate([np.insert(flat, along.number, at, axis=1) for at in (start, end)])
    sides = [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count)]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count)), *sides]
    result = Shape(name, vertices, faces)
    if result.volume < 0:  # drawn clockwise, or along y, which turns left and right around
        return Shape(name, vertices, [tuple(reversed(face)) for face in faces])
    return result


@dataclass(frozen=True)
class Volumes:
    """A building's volumes.py, checked."""

    module: ModuleType  # with the shared dimensions
    zones: dict[Region, list[Box]]
    rough: dict[Region, list[Shape]]

    @classmethod
    def read(cls, path: Path) -> "Volumes":
        module = load(path)
        for name in ("ZONES", "rough"):
            if not hasattr(module, name):
                raise LidarTo3dError(f"{path} does not define '{name}'")
        zones = {
            region: [Box.of(numbers) for numbers in boxes]
            for region, boxes in _by_region(path, "ZONES", module.ZONES).items()
        }
        rough = _by_region(path, "rough()", module.rough())
        result = cls(module, zones, rough)
        result._check(path)
        return result

    def _check(self, path: Path) -> None:
        zones = [(region, zone) for region, zones in self.zones.items() for zone in zones]
        for i, (region, zone) in enumerate(zones):
            if not zone.is_solid:
                raise LidarTo3dError(f"{path}: a zone of '{region}' has no size: {zone.numbers}")
            for other_region, other in zones[:i]:
                if zone.overlaps(other):
                    raise LidarTo3dError(
                        f"{path}: a zone of '{other_region}' and one of '{region}' overlap: "
                        f"{other.numbers} and {zone.numbers}"
                    )
        shapes = [(region, shape) for region, shapes in self.rough.items() for shape in shapes]
        names = [shape.name for _, shape in shapes]
        for region, shape in shapes:
            where = f"{path}: the rough shape '{shape.name}' of '{region}'"
            if names.count(shape.name) > 1:
                raise LidarTo3dError(f"{where} has a name that is used twice")
            if not shape.is_closed:
                raise LidarTo3dError(f"{where} is not a closed body")
            if shape.volume <= 0:
                raise LidarTo3dError(f"{where} faces inwards")


def _by_region[Item](
    path: Path, name: str, found: dict[str, list[Item]]
) -> dict[Region, list[Item]]:
    """With the vocabulary's words as keys. Every region has to have something."""
    known = [str(region) for region in Region]
    for key in found:
        if str(key) not in known:
            raise LidarTo3dError(f"{path}: {name} has the unknown region '{key}'")
    result = {region: list(found.get(region, [])) for region in Region}
    for region, items in result.items():
        if not items:
            raise LidarTo3dError(f"{path}: {name} has nothing for the region '{region}'")
    return result


def load(path: Path) -> ModuleType:
    """Run a Python file of a building's folder, wherever the folder is."""
    with explained(f"{path} could not be read"), path.open("rb"):
        pass
    spec = importlib.util.spec_from_file_location(f"{path.parent.name}_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
