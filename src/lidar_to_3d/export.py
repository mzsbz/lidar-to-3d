"""Export: from the textured mesh to the model the user gets."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Self

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError
from lidar_to_3d.texturing import TexturedMesh


class ModelFormat(StrEnum):
    """The formats a model can have. Each value is the file extension without its dot."""

    GLB = "glb"
    OBJ = "obj"

    @classmethod
    def of(cls, path: Path) -> Self:
        """The format that the extension of `path` asks for, in upper or lower case."""
        try:
            return cls(path.suffix.lower().removeprefix("."))
        except ValueError:
            accepted = " or ".join(f".{member}" for member in cls)
            raise InputError(f"The output {path} must end in {accepted}.") from None


@dataclass(frozen=True)
class Model:
    """The main file of a model and the files it refers to, which share its name."""

    path: Path

    @classmethod
    def at(cls, work: Path, name: str) -> Self:
        """The model in the working folder, under the file name the user chose."""
        return cls(work / "model" / name)

    @property
    def files(self) -> list[Path]:
        """Every file of the model, the main file last."""
        match ModelFormat.of(self.path):
            case ModelFormat.GLB:
                companions = []
            case ModelFormat.OBJ:
                companions = [self.path.with_suffix(".mtl"), self.path.with_suffix(".png")]
        return [*companions, self.path]

    def check(self) -> None:
        """Raise unless every file is there and has content."""
        for file in self.files:
            if not file.exists():
                raise LidarTo3dError(f"{file.name} of the model is missing")
            if file.stat().st_size == 0:
                raise LidarTo3dError(f"{file.name} of the model is empty")


def run(textured: TexturedMesh, work: Path, name: str) -> Model:
    raise StageNotBuiltError
