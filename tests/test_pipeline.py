"""The run as a whole, with the stages replaced by functions that write the scene."""

import contextlib
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
import scene

from lidar_to_3d import (
    InputError,
    LidarTo3dError,
    StageNotBuiltError,
    export,
    ingest,
    meshing,
    pipeline,
    texturing,
)
from lidar_to_3d.ingest import CropBox

BOX = CropBox((-10, -10, 0), (10, 10, 5))


@pytest.fixture
def scan(tmp_path: Path) -> Path:
    folder = tmp_path / "scans"
    folder.mkdir()
    return scene.scan(folder)


@pytest.fixture
def out(tmp_path: Path) -> Path:
    folder = tmp_path / "out"
    folder.mkdir()
    return folder


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """Replace every stage with a working one and record what each receives."""
    received = []

    def run_ingest(scan, crop, work):
        received.append(("ingest", scan, crop, work))
        return scene.working_cloud(work), scene.colour_cloud(work)

    def run_meshing(cloud, work):
        received.append(("meshing", cloud, work))
        return scene.mesh(work)

    def run_texturing(mesh, colours, work):
        received.append(("texturing", mesh, colours, work))
        return scene.textured_mesh(work)

    def run_export(textured, work, name):
        received.append(("export", textured, work, name))
        return scene.model(work, name)

    monkeypatch.setattr(ingest, "run", run_ingest)
    monkeypatch.setattr(meshing, "run", run_meshing)
    monkeypatch.setattr(texturing, "run", run_texturing)
    monkeypatch.setattr(export, "run", run_export)
    return received


def names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def raising(error: BaseException) -> Callable:
    def stage(*_):
        raise error

    return stage


def test_every_stage_gets_what_the_one_before_it_wrote(scan: Path, out: Path, calls, capsys):
    pipeline.run(scan, out / "church.glb", crop=BOX)

    work = calls[0][-1]
    assert work.parent == out
    assert calls == [
        ("ingest", scan, BOX, work),
        ("meshing", ingest.WorkingCloud.at(work), work),
        ("texturing", meshing.Mesh.at(work), ingest.ColourCloud.at(work), work),
        ("export", texturing.TexturedMesh.at(work), work, "church.glb"),
    ]
    printed = capsys.readouterr().out.lower()
    positions = [printed.index(stage) for stage in pipeline.Stage]
    assert positions == sorted(positions)


def test_without_a_box_the_whole_scan_is_used(scan: Path, out: Path, calls):
    pipeline.run(scan, out / "church.glb")

    assert calls[0][2] is None


@pytest.mark.parametrize(
    ("name", "files"),
    [
        ("church.glb", ["church.glb"]),
        ("church.GLB", ["church.GLB"]),
        ("church.obj", ["church.mtl", "church.obj", "church.png"]),
    ],
)
def test_a_finished_model_is_all_that_is_left(scan: Path, out: Path, calls, name, files):
    pipeline.run(scan, out / name)

    assert names(out) == files
    assert all((out / file).stat().st_size > 0 for file in files)


@pytest.mark.usefixtures("calls")
def test_an_output_in_the_current_folder(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(out)

    pipeline.run(scan, Path("church.glb"))

    assert names(out) == ["church.glb"]


def test_a_bad_scan_is_refused(out: Path, calls, tmp_path: Path):
    with pytest.raises(InputError, match=r"absent\.ply"):
        pipeline.run(tmp_path / "absent.ply", out / "church.glb")

    assert calls == []
    assert names(out) == []


def test_an_unknown_extension_is_refused(scan: Path, out: Path, calls):
    with pytest.raises(InputError, match=r"church\.fbx.*\.glb or \.obj"):
        pipeline.run(scan, out / "church.fbx")

    assert calls == []
    assert names(out) == []


def test_a_missing_output_folder_is_refused_and_not_created(scan: Path, tmp_path: Path, calls):
    with pytest.raises(InputError, match=f"{tmp_path / 'absent'} "):
        pipeline.run(scan, tmp_path / "absent" / "church.glb")

    assert calls == []
    assert not (tmp_path / "absent").exists()


def test_an_output_folder_without_write_permission_is_refused(scan: Path, out: Path, calls):
    out.chmod(0o555)

    with pytest.raises(InputError, match=f"{out} "):
        pipeline.run(scan, out / "church.glb")

    out.chmod(0o755)
    assert calls == []
    assert names(out) == []


@pytest.mark.parametrize(
    ("output", "existing"),
    [
        ("church.glb", "church.glb"),
        ("church.obj", "church.obj"),
        ("church.obj", "church.mtl"),
        ("church.obj", "church.png"),
    ],
)
def test_an_existing_file_is_refused_and_unchanged(
    scan: Path, out: Path, calls, output: str, existing: str
):
    (out / existing).write_text("mine")

    with pytest.raises(InputError, match=f"{out / existing} already exists"):
        pipeline.run(scan, out / output)

    assert calls == []
    assert names(out) == [existing]
    assert (out / existing).read_text() == "mine"


def test_a_link_to_nothing_counts_as_an_existing_file(scan: Path, out: Path, calls):
    (out / "church.glb").symlink_to(out / "nowhere")

    with pytest.raises(InputError, match="already exists"):
        pipeline.run(scan, out / "church.glb")

    assert calls == []


def break_a_stage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(meshing, "run", raising(LidarTo3dError("the roof fell in")))


def press_ctrl_c(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(meshing, "run", raising(KeyboardInterrupt()))


def hit_a_bug(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(meshing, "run", raising(ZeroDivisionError()))


def leave_the_textured_mesh_without_its_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_texturing(mesh, colours, work):
        textured = scene.textured_mesh(work)
        textured.path.with_name("colour.png").unlink()
        return textured

    monkeypatch.setattr(texturing, "run", run_texturing)


def leave_the_model_without_its_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_export(textured, work, name):
        model = scene.model(work, name)
        model.path.with_suffix(".png").unlink()
        return model

    monkeypatch.setattr(export, "run", run_export)


def leave_the_model_with_an_empty_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_export(textured, work, name):
        model = scene.model(work, name)
        model.path.with_suffix(".png").write_bytes(b"")
        return model

    monkeypatch.setattr(export, "run", run_export)


def fail_the_second_rename(monkeypatch: pytest.MonkeyPatch) -> None:
    rename = Path.rename

    def failing(self: Path, target: Path) -> Path:
        if self.suffix == ".png":
            raise OSError(5, "Input/output error")
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", failing)


def press_ctrl_c_during_the_second_rename(monkeypatch: pytest.MonkeyPatch) -> None:
    rename = Path.rename

    def interrupted(self: Path, target: Path) -> Path:
        result = rename(self, target)
        if self.suffix == ".png":
            raise KeyboardInterrupt
        return result

    monkeypatch.setattr(Path, "rename", interrupted)


@pytest.mark.parametrize(
    ("break_it", "error", "message"),
    [
        (break_a_stage, LidarTo3dError, "meshing.*the roof fell in"),
        (press_ctrl_c, KeyboardInterrupt, None),
        (hit_a_bug, ZeroDivisionError, None),
        (leave_the_textured_mesh_without_its_image, LidarTo3dError, r"texturing.*colour\.png"),
        (leave_the_model_without_its_image, LidarTo3dError, r"export.*church\.png.*missing"),
        (leave_the_model_with_an_empty_image, LidarTo3dError, r"export.*church\.png.*empty"),
        (fail_the_second_rename, LidarTo3dError, r"export.*church\.png.*Input/output error"),
        (press_ctrl_c_during_the_second_rename, KeyboardInterrupt, None),
    ],
)
@pytest.mark.parametrize("keep_work", [False, True])
@pytest.mark.usefixtures("calls")
def test_a_run_that_does_not_finish_leaves_no_model(
    scan: Path,
    out: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    break_it: Callable[[pytest.MonkeyPatch], None],
    error: type[BaseException],
    message: str | None,
    keep_work: bool,
) -> None:
    break_it(monkeypatch)

    with pytest.raises(error, match=message):
        pipeline.run(scan, out / "church.obj", keep_work=keep_work)

    if keep_work:
        (work,) = out.iterdir()
        assert work.name.startswith("church-work-")
        assert {"working-cloud.ply", "colour-cloud.ply"} <= set(names(work))
        assert str(work) in capsys.readouterr().out
    else:
        assert names(out) == []


def fail_the_first_deletion(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    """Break off the first deletion of a folder halfway. Later ones work."""
    rmtree = shutil.rmtree

    def failing(path, *args, **kwargs):
        monkeypatch.setattr(shutil, "rmtree", rmtree)
        (Path(path) / "mesh.ply").unlink()
        raise error

    monkeypatch.setattr(shutil, "rmtree", failing)


@pytest.mark.parametrize("name", ["church.glb", "church.obj"])
@pytest.mark.usefixtures("calls")
def test_ctrl_c_while_the_working_folder_is_deleted_leaves_nothing(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    fail_the_first_deletion(monkeypatch, KeyboardInterrupt())

    with pytest.raises(KeyboardInterrupt):
        pipeline.run(scan, out / name)

    assert names(out) == []


@pytest.mark.parametrize(
    ("name", "files"),
    [("church.glb", ["church.glb"]), ("church.obj", ["church.mtl", "church.obj", "church.png"])],
)
@pytest.mark.usefixtures("calls")
def test_a_finished_model_stays_when_the_working_folder_cannot_be_deleted(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, name: str, files: list[str]
) -> None:
    fail_the_first_deletion(monkeypatch, OSError(5, "Input/output error"))

    with contextlib.suppress(OSError):
        pipeline.run(scan, out / name)

    assert [path.name for path in sorted(out.iterdir()) if path.is_file()] == files


@pytest.mark.usefixtures("calls")
def test_a_file_that_appears_during_the_run_is_not_overwritten(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def run_export(textured, work, name):
        (out / "church.png").write_text("mine")
        return scene.model(work, name)

    monkeypatch.setattr(export, "run", run_export)

    with pytest.raises(LidarTo3dError, match=r"export.*church\.png already exists"):
        pipeline.run(scan, out / "church.obj")

    assert names(out) == ["church.png"]
    assert (out / "church.png").read_text() == "mine"


@pytest.mark.usefixtures("calls")
def test_two_kept_runs_have_their_own_folders(scan: Path, out: Path, capsys) -> None:
    pipeline.run(scan, out / "church.glb", keep_work=True)
    (out / "church.glb").unlink()
    pipeline.run(scan, out / "church.glb", keep_work=True)

    folders = [path for path in out.iterdir() if path.is_dir()]
    assert len(folders) == 2
    assert all((folder / "mesh.ply").is_file() for folder in folders)
    printed = capsys.readouterr().out
    assert all(str(folder) in printed for folder in folders)


def test_a_stage_that_is_not_built_is_named(scan: Path, out: Path) -> None:
    with pytest.raises(LidarTo3dError, match=r"ingest stage is not built yet.*no model"):
        pipeline.run(scan, out / "church.glb")

    assert names(out) == []


@pytest.mark.usefixtures("calls")
def test_a_run_goes_as_far_as_the_built_stages(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(texturing, "run", raising(StageNotBuiltError()))

    with pytest.raises(LidarTo3dError, match="texturing stage is not built"):
        pipeline.run(scan, out / "church.glb", keep_work=True)

    (work,) = out.iterdir()
    assert names(work) == ["colour-cloud.ply", "mesh.ply", "working-cloud.ply"]
