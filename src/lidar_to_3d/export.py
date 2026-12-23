"""Export: from the mesh to the model the user gets."""

import json
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Self

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError, explained
from lidar_to_3d.ingest import Position
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.texturing import TexturedMesh


class ModelFormat(StrEnum):
    """The formats a model can have. Each value is the file extension without its dot."""

    GLB = "glb"
    FBX = "fbx"
    OBJ = "obj"

    @classmethod
    def of(cls, path: Path) -> Self:
        """The format that the extension of `path` asks for, in upper or lower case."""
        try:
            return cls(path.suffix.lower().removeprefix("."))
        except ValueError:
            raise InputError(f"The output {path} must end in {cls.extensions()}.") from None

    @classmethod
    def extensions(cls) -> str:
        """Every extension, for a message."""
        *others, last = (f".{member}" for member in cls)
        return f"{', '.join(others)} or {last}"

    @property
    def has_transform(self) -> bool:
        """Whether a file of this format can say where the model stands."""
        return self is not ModelFormat.OBJ


@dataclass(frozen=True)
class Model:
    """The main file of a model and the files that belong to it, which share its name."""

    path: Path
    textured: bool
    move_to_origin: bool

    @classmethod
    def at(cls, work: Path, name: str, textured: bool, move_to_origin: bool) -> Self:
        """The model in the working folder, under the file name the user chose."""
        return cls(work / "model" / name, textured, move_to_origin)

    @property
    def offset_file(self) -> Path | None:
        """The file with the shift, or None when the main file moves the model back itself."""
        if ModelFormat.of(self.path).has_transform and not self.move_to_origin:
            return None
        return self.path.with_suffix(".offset.json")

    @property
    def files(self) -> list[Path]:
        """Every file of the model, the main file last."""
        companions = []
        if ModelFormat.of(self.path) is ModelFormat.OBJ:
            companions.append(self.path.with_suffix(".mtl"))
            if self.textured:
                companions.append(self.path.with_suffix(".jpg"))
        if self.offset_file is not None:
            companions.append(self.offset_file)
        return [*companions, self.path]

    def write_offset(self, shift: Position) -> None:
        """Write the offset file. Only for a model that has one."""
        if self.offset_file is None:
            raise ValueError(f"{self.path.name} has no offset file")
        offset = json.dumps([float(value) for value in shift])
        x, y, z = shift
        note = json.dumps(
            "In metres. The offset is along the scan's axes, with Z up. The model file has Y up: "
            f"scan x = model x {_added(x)}, scan y = {y:.15g} - model z, "
            f"scan z = model y {_added(z)}. In a program that turns the model so that Z is up, "
            "such as Blender: scan position = shown position + offset."
        )
        with explained(f"{self.offset_file} could not be written"):
            self.offset_file.write_text(f'{{\n  "offset": {offset},\n  "note": {note}\n}}\n')

    def check(self) -> None:
        """Raise unless every file is there and has content."""
        for file in self.files:
            if not file.exists():
                raise LidarTo3dError(f"{file.name} of the model is missing")
            if file.stat().st_size == 0:
                raise LidarTo3dError(f"{file.name} of the model is empty")


def _added(value: float) -> str:
    """The end of a sum: `+ 812` or `- 4`."""
    return f"{'-' if value < 0 else '+'} {abs(value):.15g}"


def run(
    surface: TexturedMesh | Mesh, shift: Position, move_to_origin: bool, work: Path, name: str
) -> Model:
    """A mesh without a texture becomes a plain grey model."""
    raise StageNotBuiltError
