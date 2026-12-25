"""Surfaces made of triangles: reading today's model, cutting, and finding what is near."""

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.building import Frame

if TYPE_CHECKING:
    import open3d as o3d


@dataclass(frozen=True)
class Surface:
    """Triangles by the numbers of their corners, counter-clockwise from outside."""

    vertices: np.ndarray
    triangles: np.ndarray

    @cached_property
    def corners(self) -> np.ndarray:
        """n x 3 x 3, in double precision."""
        return self.vertices[self.triangles].astype(np.float64)

    @cached_property
    def _facing(self) -> np.ndarray:
        """As long as twice the area."""
        a, b, c = np.moveaxis(self.corners, 1, 0)
        return np.cross(b - a, c - a)

    @cached_property
    def areas(self) -> np.ndarray:
        return np.linalg.norm(self._facing, axis=1) / 2

    @cached_property
    def normals(self) -> np.ndarray:
        """Of length 1, or 0 for a triangle without an area."""
        return self._facing / np.maximum(2 * self.areas, 1e-30)[:, None]


def read_model(path: Path) -> Surface:
    """A finished GLB of the pipeline, at the scan's coordinates and with Z up."""
    import trimesh

    if not path.is_file():
        raise LidarTo3dError(f"The model {path} does not exist. Check the path.")
    try:
        scene = trimesh.load_scene(path, process=False)
        parts = [part for part in scene.dump() if isinstance(part, trimesh.Trimesh)]
    except Exception as error:  # trimesh raises whatever its parsers do
        raise LidarTo3dError(f"The model {path} cannot be read as a GLB: {error}") from error
    if not parts or not sum(len(part.faces) for part in parts):
        raise LidarTo3dError(f"The model {path} has no triangles.")
    starts = np.cumsum([0, *(len(part.vertices) for part in parts)])
    x, y, z = np.concatenate([np.asarray(part.vertices, dtype=np.float64) for part in parts]).T
    triangles = [np.asarray(p.faces) + start for p, start in zip(parts, starts, strict=False)]
    return Surface(np.column_stack([x, -z, y]), np.concatenate(triangles).astype(np.int32))


def in_frame(model: Surface, frame: Frame) -> Surface:
    return Surface(frame.place(model.vertices).astype(np.float32), model.triangles)


def cut(surface: Surface, axis: int, at: float) -> np.ndarray:
    """The lines in which a plane across an axis cuts the triangles: n x 2 x 3."""
    height = surface.vertices[:, axis].astype(np.float64)[surface.triangles] - at
    # A corner in the plane counts as above it, so every triangle has two sides or none.
    above = height >= 0
    crossed = above.any(axis=1) & ~above.all(axis=1)
    corners = surface.vertices[surface.triangles[crossed]].astype(np.float64)
    height, above = height[crossed], above[crossed]
    # The corner that is alone on its side of the plane, and the two others.
    alone = np.where(above.sum(axis=1) == 1, above.argmax(axis=1), above.argmin(axis=1))
    rows = np.arange(len(corners))
    ends = []
    for step in (1, 2):
        other = (alone + step) % 3
        start, end = corners[rows, alone], corners[rows, other]
        share = height[rows, alone] / (height[rows, alone] - height[rows, other])
        place = start + (end - start) * share[:, None]
        place[:, axis] = at
        ends.append(place)
    return np.stack(ends, axis=1)


class Solid:
    """Finds what is near to a place or in the way of a ray."""

    NOTHING = 0xFFFFFFFF  # Open3D's number for a ray that hits no triangle

    def __init__(self, surface: Surface) -> None:
        import open3d as o3d

        self._scene = o3d.t.geometry.RaycastingScene()
        self._scene.add_triangles(
            _tensor(surface.vertices.astype(np.float32)),
            _tensor(surface.triangles.astype(np.uint32)),
        )

    def nearest(self, places: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The nearest place on the surface, its triangle, and how far away it is."""
        found = self._scene.compute_closest_points(_tensor(places.astype(np.float32)))
        there = found["points"].numpy()
        return (
            there,
            found["primitive_ids"].numpy().astype(np.int64),
            np.linalg.norm(places - there, axis=1),
        )

    def first_hit(self, places: np.ndarray, direction: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """For a ray from each place: the distance, infinite for none, and the triangle."""
        rays = np.empty((len(places), 6), dtype=np.float32)
        rays[:, :3], rays[:, 3:] = places, direction
        found = self._scene.cast_rays(_tensor(rays))
        return found["t_hit"].numpy(), found["primitive_ids"].numpy().astype(np.int64)


def _tensor(values: np.ndarray) -> "o3d.core.Tensor":
    import open3d as o3d

    return o3d.core.Tensor.from_numpy(np.ascontiguousarray(values))
