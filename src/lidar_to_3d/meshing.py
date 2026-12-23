"""Meshing: from the working cloud to the mesh."""

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Self

import numpy as np

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError, explained
from lidar_to_3d.ingest import WorkingCloud

DEFAULT_TRIANGLES = 1_000_000
LEAST_TRIANGLES = 100  # a ball is still a ball


@dataclass(frozen=True)
class Mesh:
    """Triangles in the same shifted positions as the clouds. No colours, no UVs."""

    path: Path
    NAME: ClassVar = "mesh.ply"

    @classmethod
    def at(cls, work: Path) -> Self:
        return cls(work / cls.NAME)

    @classmethod
    def write(cls, work: Path, vertices: np.ndarray, triangles: np.ndarray) -> Self:
        """Write a binary PLY. Each triangle is three indices into `vertices`."""
        if vertices.ndim != 2 or vertices.shape[1] != 3:
            raise ValueError(f"vertices must be n x 3, not {vertices.shape}")
        if triangles.ndim != 2 or triangles.shape[1] != 3:
            raise ValueError(f"triangles must be n x 3, not {triangles.shape}")
        if not np.issubdtype(triangles.dtype, np.integer):
            raise ValueError(f"triangles must be whole numbers, not {triangles.dtype}")
        if len(triangles) == 0:
            raise LidarTo3dError(f"there are no triangles to write to {cls.NAME}")
        if triangles.min() < 0 or triangles.max() >= len(vertices):
            raise ValueError(f"triangles must be indices into the {len(vertices)} vertices")

        faces = np.empty(len(triangles), dtype=[("corners", "u1"), ("indices", "<i4", 3)])
        faces["corners"] = 3
        faces["indices"] = triangles
        header = [
            "ply",
            "format binary_little_endian 1.0",
            f"element vertex {len(vertices)}",
            "property float x",
            "property float y",
            "property float z",
            f"element face {len(faces)}",
            "property list uchar int vertex_indices",
            "end_header",
        ]
        mesh = cls.at(work)
        with explained(f"{mesh.path} could not be written"), mesh.path.open("wb") as file:
            file.write(("\n".join(header) + "\n").encode())
            file.write(np.ascontiguousarray(vertices, dtype="<f4"))
            file.write(faces)
        return mesh


def check_triangles(triangles: int) -> None:
    """Refuse a number of triangles that leaves nothing of most shapes."""
    if triangles < LEAST_TRIANGLES:
        raise InputError(
            f"The number of triangles must be at least {LEAST_TRIANGLES}, not {triangles}."
        )


def run(cloud: WorkingCloud, triangles: int, work: Path) -> Mesh:
    raise StageNotBuiltError
