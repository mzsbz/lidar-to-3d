"""Texturing: from the mesh and the colour cloud to the textured mesh."""

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Self

from lidar_to_3d import LidarTo3dError, StageNotBuiltError
from lidar_to_3d.ingest import ColourCloud
from lidar_to_3d.meshing import Mesh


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


def run(mesh: Mesh, colours: ColourCloud, work: Path) -> TexturedMesh:
    raise StageNotBuiltError
