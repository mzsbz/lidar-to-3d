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
        ("church.obj", ModelFormat.OBJ),
        ("church.v2.Obj", ModelFormat.OBJ),
    ],
)
def test_the_extension_chooses_the_format(name: str, expected: ModelFormat) -> None:
    assert ModelFormat.of(Path(name)) is expected


@pytest.mark.parametrize("name", ["church.fbx", "church", ".glb"])
def test_another_extension_is_refused(name: str) -> None:
    with pytest.raises(InputError, match=r"\.glb or \.obj") as refusal:
        ModelFormat.of(Path("models") / name)

    assert f"models/{name}" in str(refusal.value)


@pytest.mark.parametrize(
    ("name", "files"),
    [
        ("church.glb", ["church.glb"]),
        ("church.GLB", ["church.GLB"]),
        ("church.obj", ["church.mtl", "church.png", "church.obj"]),
        ("church.v2.obj", ["church.v2.mtl", "church.v2.png", "church.v2.obj"]),
    ],
)
def test_the_files_of_a_model_with_the_main_file_last(
    tmp_path: Path, name: str, files: list[str]
) -> None:
    model = scene.model(tmp_path, name)

    assert model.path == tmp_path / "model" / name
    assert model.files == [tmp_path / "model" / file for file in files]
    model.check()


@pytest.mark.parametrize("name", ["church.mtl", "church.png", "church.obj"])
def test_a_missing_or_empty_file_is_named(tmp_path: Path, name: str) -> None:
    model = scene.model(tmp_path, "church.obj")
    file = tmp_path / "model" / name

    file.write_bytes(b"")
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is empty"):
        model.check()

    file.unlink()
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is missing"):
        model.check()


def test_the_stage_is_not_built(tmp_path: Path) -> None:
    with pytest.raises(StageNotBuiltError):
        export.run(scene.textured_mesh(tmp_path), tmp_path, "church.glb")


def test_a_model_is_also_the_files_at_the_output() -> None:
    assert Model(Path("out/church.obj")).files[0] == Path("out/church.mtl")
