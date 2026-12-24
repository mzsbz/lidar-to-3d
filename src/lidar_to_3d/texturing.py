"""Texturing: from the mesh and the colour cloud to the textured mesh.

The rules are in docs/arcs/closed/2026-12-24-scan-to-model/design-texturing.md.
"""

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar, Self

import numpy as np

from lidar_to_3d import (
    InputError,
    LidarTo3dError,
    colouring,
    explained,
    obj,
    unwrapping,
    workers,
)
from lidar_to_3d.ingest import ColourCloud
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.messages import three_digits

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

    def read(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The vertices, the triangles, and two UVs for each corner of each triangle."""
        vertices, triangles, uvs = obj.read(self.path)
        if uvs is None:
            raise LidarTo3dError(f"{self.path} is damaged: it has no UVs")
        return vertices, triangles, uvs


def check_size(size: int) -> None:
    """Refuse a width of the colour image that cannot be used."""
    if not SMALLEST_SIZE <= size <= LARGEST_SIZE:
        raise InputError(
            f"The colour image must be from {SMALLEST_SIZE} to {LARGEST_SIZE} pixels wide, "
            f"not {size}."
        )


def run(mesh: Mesh, colours: ColourCloud, size: int, work: Path) -> TexturedMesh:
    """The slow steps run in processes of their own, because Ctrl-C cannot stop them."""
    with _temporary_folder(work) as name:
        folder = Path(name)
        print("Unwrapping the surface", flush=True)
        unwrapped = unwrapping.run(mesh, size, folder)

        print("Colouring the pixels", flush=True)
        uvs = folder / "uvs.npy"
        with explained(f"{uvs} could not be written"), uvs.open("wb") as file:
            np.save(file, unwrapped.uvs)
        # It becomes visible in the working folder only when it is complete.
        unfinished, textured = TexturedMesh.at(folder), TexturedMesh.at(work)
        with explained(f"{unfinished.path.parent} could not be made"):
            unfinished.path.parent.mkdir()
        width = workers.alone(colouring.build, mesh, colours, uvs, size, unfinished)
        with explained(f"{textured.path.parent} could not be made"):
            unfinished.path.parent.rename(textured.path.parent)
    print(
        f"The colour image has {size:,} x {size:,} pixels. "
        f"One pixel covers about {three_digits(width)} m.",
        flush=True,
    )
    if unwrapped.is_tight:
        print(
            "The image is small for this surface, so colours of neighbouring patches can run "
            "together. A larger --texture-size or a smaller --triangles helps.",
            flush=True,
        )
    return textured


def _temporary_folder(work: Path) -> TemporaryDirectory[str]:
    with explained(f"{work} cannot be written to"):
        return TemporaryDirectory(dir=work, prefix="texturing-", ignore_cleanup_errors=True)
