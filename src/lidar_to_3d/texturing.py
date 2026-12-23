"""Texturing: from the mesh and the colour cloud to the textured mesh."""

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Self

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError
from lidar_to_3d.ingest import ColourCloud
from lidar_to_3d.meshing import Mesh

DEFAULT_SIZE = 8192  # pixels
# Below, the patches of a large mesh lie less than a pixel apart. Above, many graphics cards
# do not show the image.
SMALLEST_SIZE = 512
LARGEST_SIZE = 16384


@dataclass(frozen=True)
class TexturedMesh:
    """The mesh with UVs, as an OBJ with Z up, its material and its colour image."""

    path: Path
    NAME: ClassVar = "textured-mesh/mesh.obj"

    @classmethod
    def at(cls, work: Path) -> Self:
        return cls(work / cls.NAME)

    @property
    def files(self) -> list[Path]:
        return [self.path, self.path.with_suffix(".mtl"), self.path.with_name("colour.png")]

    def check(self) -> None:
        """Raise unless every file is there and has content."""
        for file in self.files:
            if not file.exists():
                raise LidarTo3dError(f"{file.name} of the textured mesh is missing")
            if file.stat().st_size == 0:
                raise LidarTo3dError(f"{file.name} of the textured mesh is empty")


def check_size(size: int) -> None:
    """Refuse a width of the colour image that cannot be used."""
    if not SMALLEST_SIZE <= size <= LARGEST_SIZE:
        raise InputError(
            f"The colour image must be from {SMALLEST_SIZE} to {LARGEST_SIZE} pixels wide, "
            f"not {size}."
        )


def run(mesh: Mesh, colours: ColourCloud, size: int, work: Path) -> TexturedMesh:
    raise StageNotBuiltError
