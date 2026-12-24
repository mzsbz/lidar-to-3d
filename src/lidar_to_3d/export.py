"""Export: from the mesh to the model the user gets.

The rules are in docs/arcs/closed/2026-12-24-scan-to-model/design-export.md.
"""

import json
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Self

import numpy as np

from lidar_to_3d import (
    InputError,
    LidarTo3dError,
    blender,
    explained,
    glb,
    images,
    normals,
    obj,
    workers,
)
from lidar_to_3d.ingest import Position
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.texturing import TexturedMesh

_FOR_BLENDER = Path(__file__).with_name("for_blender") / "export_fbx.py"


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


def check_blender(output: Path) -> None:
    """Refuse an FBX that could not be written at the end, after all the other work."""
    if ModelFormat.of(output) is ModelFormat.FBX and not blender.is_found():
        raise InputError(
            f"An FBX is written with Blender, which was not found. {blender.WHERE_IT_COMES_FROM} "
            "A GLB or OBJ does not need it."
        )


def point_out_distance(output: Path, shift: Position, move_to_origin: bool, detail: float) -> None:
    """Say so when programs that compute in single precision will not show the model properly."""
    if move_to_origin or not ModelFormat.of(output).has_transform:
        return
    farthest = max(map(abs, shift))
    if np.spacing(np.float32(farthest)) > detail:
        print(
            f"The scan lies up to {farthest:,.0f} m from zero. Some programs, such as Blender, "
            "show a model there jagged or not at all. With --move-to-origin the model stays near "
            "zero, and a file next to it says where it belongs.",
            flush=True,
        )


def _added(value: float) -> str:
    """The end of a sum: `+ 812` or `- 4`."""
    return f"{'-' if value < 0 else '+'} {abs(value):.15g}"


def run(
    surface: TexturedMesh | Mesh, shift: Position, move_to_origin: bool, work: Path, name: str
) -> Model:
    """A mesh without a texture becomes a plain grey model."""
    model = Model.at(
        work, name, textured=isinstance(surface, TexturedMesh), move_to_origin=move_to_origin
    )
    with _temporary_folder(work) as folder:
        # It becomes visible in the working folder only when it is complete.
        unfinished = replace(model, path=Path(folder) / "model" / name)
        with explained(f"{unfinished.path.parent} could not be made"):
            unfinished.path.parent.mkdir()
        moved_by = shift if model.offset_file is None else None
        workers.alone(build, surface, moved_by, unfinished)
        if ModelFormat.of(model.path) is ModelFormat.FBX:
            _write_fbx(moved_by, unfinished)
        if unfinished.offset_file is not None:
            unfinished.write_offset(shift)
        with explained(f"{model.path.parent} could not be made"):
            unfinished.path.parent.rename(model.path.parent)
    if model.offset_file is not None:
        print(
            f"The model lies near zero. {model.offset_file.name} says where it belongs.",
            flush=True,
        )
    return model


def build(surface: TexturedMesh | Mesh, moved_by: Position | None, model: Model) -> None:
    """Write everything but the offset file, and for an FBX what Blender makes it from.

    Runs in a process of its own, because Ctrl-C cannot stop Open3D.
    """
    has_format = ModelFormat.of(model.path)
    picture = None
    if isinstance(surface, TexturedMesh):
        vertices, triangles, uvs = surface.read()
        *_, colours = surface.files
        is_companion = has_format is ModelFormat.OBJ
        picture = model.path.with_suffix(".jpg") if is_companion else _picture(model)
        images.write(picture, images.read_png(colours))
    else:
        vertices, triangles = surface.read()
        uvs = None
    smooth = normals.smooth(vertices, triangles)
    match has_format:
        case ModelFormat.GLB:
            jpeg = None
            if picture is not None:
                with explained(f"{picture} could not be read"):
                    jpeg = picture.read_bytes()
            glb.write(model.path, vertices, triangles, uvs, jpeg, smooth, moved_by)
        case ModelFormat.OBJ:
            material = model.path.with_suffix(".mtl")
            grey_or_white = "Kd 0.8 0.8 0.8" if picture is None else "Kd 1 1 1"
            image = [] if picture is None else [f"map_Kd {picture.name}"]
            obj.write_material(material, grey_or_white, "Ks 0 0 0", "illum 1", *image)
            up = glb.y_up
            obj.write(model.path, material, up(vertices), triangles, uvs, up(smooth))
        case ModelFormat.FBX:
            arrays = {"vertices": vertices, "triangles": triangles, "normals": smooth}
            if uvs is not None:
                arrays["uvs"] = uvs
            path = _arrays(model)
            with explained(f"{path} could not be written"), path.open("wb") as file:
                np.savez(file, allow_pickle=False, **arrays)


def _write_fbx(moved_by: Position | None, model: Model) -> None:
    """Blender writes under a fixed name, and the renaming gives it the user's, as it is."""
    written = model.path.parent.with_name("model.fbx")
    picture = str(_picture(model)) if model.textured else ""
    place = [repr(value) for value in moved_by or (0.0, 0.0, 0.0)]
    blender.run_script(_FOR_BLENDER, str(_arrays(model)), picture, str(written), *place)
    with explained(f"{model.path} could not be written"):
        written.rename(model.path)


def _picture(model: Model) -> Path:
    """The image on its way into a file."""
    return model.path.parent.with_name("colour.jpg")


def _arrays(model: Model) -> Path:
    """The surface on its way to Blender."""
    return model.path.parent.with_name("surface.npz")


def _temporary_folder(work: Path) -> TemporaryDirectory[str]:
    with explained(f"{work} cannot be written to"):
        return TemporaryDirectory(dir=work, prefix="export-", ignore_cleanup_errors=True)
