import json
from pathlib import Path

import pytest
import scene

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError, export
from lidar_to_3d.export import Model, ModelFormat


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("church.glb", ModelFormat.GLB),
        ("church.GLB", ModelFormat.GLB),
        ("church.fbx", ModelFormat.FBX),
        ("church.FBX", ModelFormat.FBX),
        ("church.Fbx", ModelFormat.FBX),
        ("church.obj", ModelFormat.OBJ),
        ("church.v2.Obj", ModelFormat.OBJ),
    ],
)
def test_the_extension_chooses_the_format(name: str, expected: ModelFormat) -> None:
    assert ModelFormat.of(Path(name)) is expected


@pytest.mark.parametrize("name", ["church.stl", "church", ".glb"])
def test_another_extension_is_refused(name: str) -> None:
    with pytest.raises(InputError, match=r"\.glb, \.fbx or \.obj") as refusal:
        ModelFormat.of(Path("models") / name)

    assert f"models/{name}" in str(refusal.value)


@pytest.mark.parametrize(
    ("name", "textured", "move_to_origin", "files"),
    [
        ("church.glb", True, False, ["church.glb"]),
        ("church.GLB", True, False, ["church.GLB"]),
        ("church.glb", False, False, ["church.glb"]),
        ("church.glb", True, True, ["church.offset.json", "church.glb"]),
        ("church.glb", False, True, ["church.offset.json", "church.glb"]),
        ("church.fbx", True, False, ["church.fbx"]),
        ("church.fbx", False, False, ["church.fbx"]),
        ("church.fbx", True, True, ["church.offset.json", "church.fbx"]),
        ("church.fbx", False, True, ["church.offset.json", "church.fbx"]),
        *(
            case
            for move in (False, True)
            for case in (
                (
                    "church.v2.obj",
                    True,
                    move,
                    ["church.v2.mtl", "church.v2.jpg", "church.v2.offset.json", "church.v2.obj"],
                ),
                ("church.obj", False, move, ["church.mtl", "church.offset.json", "church.obj"]),
            )
        ),
    ],
)
def test_the_files_of_a_model_with_the_main_file_last(
    tmp_path: Path, name: str, textured: bool, move_to_origin: bool, files: list[str]
) -> None:
    model = scene.model(tmp_path, name, textured, move_to_origin)

    folder = tmp_path / "model"
    assert model.path == folder / name
    assert model.files == [folder / file for file in files]
    offset_files = [folder / file for file in files if file.endswith(".offset.json")]
    assert [model.offset_file] == (offset_files or [None])
    assert set(folder.iterdir()) == set(model.files)
    model.check()


@pytest.mark.parametrize("name", ["church.mtl", "church.jpg", "church.offset.json", "church.obj"])
def test_a_missing_or_empty_file_is_named(tmp_path: Path, name: str) -> None:
    model = scene.model(tmp_path, "church.obj")
    file = tmp_path / "model" / name

    file.write_bytes(b"")
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is empty"):
        model.check()

    file.unlink()
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is missing"):
        model.check()


@pytest.mark.parametrize(
    ("name", "move_to_origin"), [("church.obj", False), ("church.glb", True), ("church.fbx", True)]
)
@pytest.mark.parametrize(
    ("shift", "offset", "sums"),
    [
        (
            (500040.0, 4100030.0, 812.0),
            "[500040.0, 4100030.0, 812.0]",
            "scan x = model x + 500040, scan y = 4100030 - model z, scan z = model y + 812",
        ),
        (
            (-4.0, -7.0, -54.0),
            "[-4.0, -7.0, -54.0]",
            "scan x = model x - 4, scan y = -7 - model z, scan z = model y - 54",
        ),
    ],
)
def test_the_offset_file(
    tmp_path: Path, name: str, move_to_origin: bool, shift: scene.Shift, offset: str, sums: str
) -> None:
    Model(tmp_path / name, textured=True, move_to_origin=move_to_origin).write_offset(shift)

    text = (tmp_path / "church.offset.json").read_text()
    assert text == (
        "{\n"
        f'  "offset": {offset},\n'
        '  "note": "In metres. The offset is along the scan\'s axes, with Z up. '
        f"The model file has Y up: {sums}. In a program that turns the model so that Z is up, "
        'such as Blender: scan position = shown position + offset."\n'
        "}\n"
    )
    assert json.loads(text)["offset"] == list(shift)


def test_a_model_that_stands_at_the_scans_coordinates_gets_no_offset_file(tmp_path: Path) -> None:
    model = Model(tmp_path / "church.glb", textured=True, move_to_origin=False)

    with pytest.raises(ValueError, match="no offset file"):
        model.write_offset(scene.NO_SHIFT)

    assert list(tmp_path.iterdir()) == []


def test_a_model_is_also_the_files_at_the_output() -> None:
    model = Model(Path("out/church.obj"), textured=True, move_to_origin=False)

    assert model.files[0] == Path("out/church.mtl")


def test_the_stage_is_not_built(tmp_path: Path) -> None:
    for surface in (scene.textured_mesh(tmp_path), scene.mesh(tmp_path)):
        with pytest.raises(StageNotBuiltError):
            export.run(surface, scene.NO_SHIFT, False, tmp_path, "church.glb")
