"""The run as a whole, with the stages replaced by functions that write the scene."""

import math
import re
import shutil
import signal
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
import scene

from lidar_to_3d import (
    InputError,
    LidarTo3dError,
    blender,
    export,
    ingest,
    meshing,
    pipeline,
    texturing,
)
from lidar_to_3d.ingest import CropBox

BOX = CropBox((-10, -10, 0), (10, 10, 5))
SHIFT = (500040.0, 4100030.0, 812.0)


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
def lock(out: Path) -> Iterator[Callable[[], None]]:
    """Take the write permission from the output folder, so that nothing in it can be deleted."""
    yield lambda: out.chmod(0o555)
    out.chmod(0o755)


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """Replace every stage with a working one and record what each receives."""
    received = []

    def run_ingest(scan, crop, detail, work):
        received.append(("ingest", scan, crop, detail, work))
        return scene.working_cloud(work, SHIFT), scene.colour_cloud(work, SHIFT)

    def run_meshing(cloud, triangles, work):
        received.append(("meshing", cloud, triangles, work))
        return scene.mesh(work)

    def run_texturing(mesh, colours, size, work):
        received.append(("texturing", mesh, colours, size, work))
        return scene.textured_mesh(work)

    def run_export(surface, shift, move_to_origin, work, name):
        received.append(("export", surface, shift, move_to_origin, work, name))
        textured = isinstance(surface, texturing.TexturedMesh)
        return scene.model(work, name, textured, move_to_origin, shift)

    monkeypatch.setattr(ingest, "run", run_ingest)
    monkeypatch.setattr(meshing, "run", run_meshing)
    monkeypatch.setattr(texturing, "run", run_texturing)
    monkeypatch.setattr(export, "run", run_export)
    monkeypatch.setattr(blender, "is_found", lambda: True)  # CI has no Blender
    return received


@pytest.fixture
def no_colours(calls, monkeypatch: pytest.MonkeyPatch) -> None:
    """Let the scan have no colours, so that ingest writes no colour cloud."""
    run_ingest = ingest.run

    def run(scan, crop, detail, work):
        working_cloud, colour_cloud = run_ingest(scan, crop, detail, work)
        assert colour_cloud is not None
        colour_cloud.path.unlink()
        return working_cloud, None

    monkeypatch.setattr(ingest, "run", run)


def names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def raising(error: BaseException) -> Callable:
    def stage(*_):
        raise error

    return stage


def test_every_stage_gets_what_the_one_before_it_wrote(scan: Path, out: Path, calls, capsys):
    pipeline.run(
        scan,
        out / "church.glb",
        crop=BOX,
        detail=0.05,
        triangles=200_000,
        texture_size=4096,
        move_to_origin=True,
    )

    work = calls[0][-1]
    assert work.parent == out
    assert calls == [
        ("ingest", scan, BOX, 0.05, work),
        ("meshing", ingest.WorkingCloud.at(work), 200_000, work),
        ("texturing", meshing.Mesh.at(work), ingest.ColourCloud.at(work), 4096, work),
        ("export", texturing.TexturedMesh.at(work), SHIFT, True, work, "church.glb"),
    ]
    printed = capsys.readouterr().out.lower()
    positions = [printed.index(stage) for stage in pipeline.Stage]
    assert positions == sorted(positions)


def test_without_options_the_whole_scan_is_used_and_the_model_keeps_its_place(
    scan: Path, out: Path, calls
):
    pipeline.run(scan, out / "church.glb")

    _, _, crop, detail, _ = calls[0]
    assert crop is None
    assert detail is None
    _, _, _, move_to_origin, _, _ = calls[-1]
    assert move_to_origin is False
    (size,) = (call[3] for call in calls if call[0] == "texturing")
    assert size == 8192


@pytest.mark.usefixtures("no_colours")
@pytest.mark.parametrize("options", [{}, {"texture_size": 4096}])
def test_without_colours_texturing_is_skipped(scan: Path, out: Path, calls, capsys, options):
    pipeline.run(scan, out / "church.glb", **options)

    work = calls[0][-1]
    assert calls[1:] == [
        ("meshing", ingest.WorkingCloud.at(work), 1_000_000, work),
        ("export", meshing.Mesh.at(work), SHIFT, False, work, "church.glb"),
    ]
    printed = capsys.readouterr().out
    assert "Running texturing" not in printed
    assert "Skipping texturing" in printed
    assert "plain grey" in printed


MODELS = [
    ("church.glb", False, ["church.glb"]),
    ("church.GLB", False, ["church.GLB"]),
    ("church.glb", True, ["church.glb", "church.offset.json"]),
    ("church.fbx", False, ["church.fbx"]),
    ("church.fbx", True, ["church.fbx", "church.offset.json"]),
    ("church.obj", False, ["church.jpg", "church.mtl", "church.obj", "church.offset.json"]),
    ("church.obj", True, ["church.jpg", "church.mtl", "church.obj", "church.offset.json"]),
]


@pytest.mark.parametrize(("name", "move_to_origin", "files"), MODELS)
@pytest.mark.usefixtures("calls")
def test_a_finished_model_is_all_that_is_left(
    scan: Path, out: Path, name: str, move_to_origin: bool, files: list[str]
):
    pipeline.run(scan, out / name, move_to_origin=move_to_origin)

    assert names(out) == files
    assert all((out / file).stat().st_size > 0 for file in files)
    if "church.offset.json" in files:
        assert "[500040.0, 4100030.0, 812.0]" in (out / "church.offset.json").read_text()


@pytest.mark.parametrize(("name", "move_to_origin", "files"), MODELS)
@pytest.mark.usefixtures("no_colours")
def test_a_finished_model_without_colours_has_no_image(
    scan: Path, out: Path, name: str, move_to_origin: bool, files: list[str]
):
    pipeline.run(scan, out / name, move_to_origin=move_to_origin)

    assert names(out) == [file for file in files if file != "church.jpg"]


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
    with pytest.raises(InputError, match=r"church\.stl.*\.glb, \.fbx or \.obj"):
        pipeline.run(scan, out / "church.stl")

    assert calls == []
    assert names(out) == []


@pytest.mark.parametrize("detail", [0, -1, math.nan, math.inf])
def test_a_detail_that_cannot_be_used_is_refused(scan: Path, out: Path, calls, detail: float):
    with pytest.raises(InputError, match=f"detail.*{detail}"):
        pipeline.run(scan, out / "church.glb", detail=detail)

    assert calls == []
    assert names(out) == []


@pytest.mark.parametrize("triangles", [99, 0, -1])
def test_too_few_triangles_are_refused(scan: Path, out: Path, calls, triangles: int):
    with pytest.raises(InputError, match=f"triangles.*100, not {triangles}"):
        pipeline.run(scan, out / "church.glb", triangles=triangles)

    assert calls == []
    assert names(out) == []


@pytest.mark.parametrize("size", [511, 16385, 0, -1])
def test_an_image_size_that_cannot_be_used_is_refused(scan: Path, out: Path, calls, size: int):
    with pytest.raises(InputError, match=f"512 to 16384 pixels wide, not {size}"):
        pipeline.run(scan, out / "church.glb", texture_size=size)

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
    ("output", "move_to_origin", "existing"),
    [
        ("church.glb", False, "church.glb"),
        ("church.glb", True, "church.offset.json"),
        ("church.fbx", False, "church.fbx"),
        ("church.fbx", True, "church.offset.json"),
        ("church.obj", False, "church.obj"),
        ("church.obj", False, "church.mtl"),
        ("church.obj", False, "church.jpg"),
        ("church.obj", False, "church.offset.json"),
        ("church.obj", True, "church.offset.json"),
    ],
)
def test_an_existing_file_is_refused_and_unchanged(
    scan: Path, out: Path, calls, output: str, move_to_origin: bool, existing: str
):
    (out / existing).write_text("mine")

    with pytest.raises(InputError, match=f"{out / existing} already exists"):
        pipeline.run(scan, out / output, move_to_origin=move_to_origin)

    assert calls == []
    assert names(out) == [existing]
    assert (out / existing).read_text() == "mine"


@pytest.mark.parametrize("output", ["church.glb", "church.fbx"])
@pytest.mark.usefixtures("calls")
def test_an_offset_file_the_model_does_not_have_is_left_alone(scan: Path, out: Path, output: str):
    (out / "church.offset.json").write_text("mine")

    pipeline.run(scan, out / output)

    assert names(out) == [output, "church.offset.json"]
    assert (out / "church.offset.json").read_text() == "mine"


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
    def run_texturing(mesh, colours, size, work):
        textured = scene.textured_mesh(work)
        textured.path.with_name("colour.png").unlink()
        return textured

    monkeypatch.setattr(texturing, "run", run_texturing)


def leave_the_model_without_its_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_export(surface, shift, move_to_origin, work, name):
        model = scene.model(work, name)
        model.path.with_suffix(".jpg").unlink()
        return model

    monkeypatch.setattr(export, "run", run_export)


def leave_the_model_with_an_empty_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_export(surface, shift, move_to_origin, work, name):
        model = scene.model(work, name)
        model.path.with_suffix(".jpg").write_bytes(b"")
        return model

    monkeypatch.setattr(export, "run", run_export)


def fail_the_second_rename(monkeypatch: pytest.MonkeyPatch) -> None:
    rename = Path.rename

    def failing(self: Path, target: Path) -> Path:
        if self.suffix == ".jpg":
            raise OSError(5, "Input/output error")
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", failing)


def press_ctrl_c_during_the_second_rename(monkeypatch: pytest.MonkeyPatch) -> None:
    rename = Path.rename

    def interrupted(self: Path, target: Path) -> Path:
        result = rename(self, target)
        if self.suffix == ".jpg":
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
        (leave_the_model_without_its_image, LidarTo3dError, r"export.*church\.jpg.*missing"),
        (leave_the_model_with_an_empty_image, LidarTo3dError, r"export.*church\.jpg.*empty"),
        (fail_the_second_rename, LidarTo3dError, r"export.*church\.jpg.*Input/output error"),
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


def test_ctrl_c_while_the_working_folder_is_made_leaves_nothing(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    make = pipeline.mkdtemp

    def make_and_press(**kwargs) -> str:
        folder = make(**kwargs)
        signal.raise_signal(signal.SIGINT)
        return folder

    monkeypatch.setattr(pipeline, "mkdtemp", make_and_press)

    with pytest.raises(KeyboardInterrupt):
        pipeline.run(scan, out / "church.glb")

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
    [
        ("church.glb", ["church.glb"]),
        ("church.obj", ["church.jpg", "church.mtl", "church.obj", "church.offset.json"]),
    ],
)
@pytest.mark.usefixtures("calls")
def test_a_finished_model_stays_when_the_working_folder_cannot_be_deleted(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys, name: str, files: list[str]
) -> None:
    fail_the_first_deletion(monkeypatch, OSError(5, "Input/output error"))

    pipeline.run(scan, out / name)

    assert [path.name for path in sorted(out.iterdir()) if path.is_file()] == files
    (work,) = (path for path in out.iterdir() if path.is_dir())
    message = capsys.readouterr().err
    assert str(work) in message
    assert "Input/output error" in message


def lock_after_placing(monkeypatch: pytest.MonkeyPatch, lock: Callable[[], None]) -> None:
    rename = Path.rename

    def last(self: Path, target: Path) -> Path:
        result = rename(self, target)
        lock()
        return result

    monkeypatch.setattr(Path, "rename", last)


@pytest.mark.usefixtures("calls")
def test_a_working_folder_that_cannot_be_deleted_does_not_fail_a_finished_run(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys, lock
) -> None:
    lock_after_placing(monkeypatch, lock)

    pipeline.run(scan, out / "church.glb")

    model, work = sorted(out.iterdir(), key=Path.is_dir)
    assert model.name == "church.glb"
    message = capsys.readouterr().err
    assert str(work) in message
    assert "Permission denied" in message


@pytest.mark.parametrize(
    "error", [LidarTo3dError("the roof fell in"), KeyboardInterrupt(), OSError(7, "a bug")]
)
@pytest.mark.usefixtures("calls")
def test_a_working_folder_that_cannot_be_deleted_does_not_hide_the_failure(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys, lock, error: BaseException
) -> None:
    def run_meshing(cloud, triangles, work):
        lock()
        raise error

    monkeypatch.setattr(meshing, "run", run_meshing)

    with pytest.raises(type(error), match=re.escape(str(error)) or None):
        pipeline.run(scan, out / "church.glb")

    (work,) = out.iterdir()
    message = capsys.readouterr().err
    assert message.count(str(work)) == 1
    assert "Permission denied" in message


@pytest.mark.usefixtures("calls")
def test_a_file_that_appears_during_the_run_is_not_overwritten(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def run_export(surface, shift, move_to_origin, work, name):
        (out / "church.jpg").write_text("mine")
        return scene.model(work, name)

    monkeypatch.setattr(export, "run", run_export)

    with pytest.raises(LidarTo3dError, match=r"export.*church\.jpg already exists"):
        pipeline.run(scan, out / "church.obj")

    assert names(out) == ["church.jpg"]
    assert (out / "church.jpg").read_text() == "mine"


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


@pytest.mark.parametrize("has_colours", [True, False])
def test_a_folder_kept_after_a_success_holds_what_the_stages_handed_over(
    scan: Path, out: Path, request: pytest.FixtureRequest, has_colours: bool
) -> None:
    request.getfixturevalue("calls" if has_colours else "no_colours")

    pipeline.run(scan, out / "church.obj", keep_work=True)

    (work,) = (path for path in out.iterdir() if path.is_dir())
    of_the_colours = ["colour-cloud.ply", "textured-mesh"] if has_colours else []
    assert names(work) == sorted([*of_the_colours, "mesh.ply", "working-cloud.ply"])


def test_an_fbx_without_blender_is_refused(
    scan: Path, out: Path, calls, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blender, "is_found", lambda: False)

    with pytest.raises(InputError) as refusal:
        pipeline.run(scan, out / "church.fbx")

    assert str(refusal.value) == (
        "An FBX is written with Blender, which was not found. The project's development shell "
        "provides it: run the command inside `nix develop`. A GLB or OBJ does not need it."
    )
    assert calls == []
    assert names(out) == []
    for name in ("church.glb", "church.obj"):
        pipeline.run(scan, out / name)
        assert (out / name).exists()


@pytest.mark.parametrize(
    ("name", "place", "move_to_origin", "is_pointed_out"),
    [
        ("church.glb", 4_100_030, False, True),
        ("church.fbx", 4_100_030, False, True),
        ("church.glb", -4_100_030, False, True),
        ("church.glb", 100_000, False, False),
        ("church.obj", 4_100_030, False, False),
        ("church.glb", 4_100_030, True, False),
        ("church.fbx", 4_100_030, True, False),
    ],
)
@pytest.mark.usefixtures("calls")
def test_a_scan_far_from_zero_is_pointed_out_before_the_long_stages(
    scan: Path,
    out: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys,
    name: str,
    place: int,
    move_to_origin: bool,
    is_pointed_out: bool,
) -> None:
    def run_ingest(scan, crop, detail, work):
        shift = (-40.0, float(place), 812.0)
        cloud = ingest.WorkingCloud.write(work, scene.points(), shift, 0.018)
        return cloud, scene.colour_cloud(work, shift)

    monkeypatch.setattr(ingest, "run", run_ingest)

    pipeline.run(scan, out / name, move_to_origin=move_to_origin)

    before_meshing, _ = capsys.readouterr().out.split("Running meshing\n")
    remark = (
        "The scan lies up to 4,100,030 m from zero. Some programs, such as Blender, show a model "
        "there jagged or not at all. With --move-to-origin the model stays near zero, and a file "
        "next to it says where it belongs.\n"
    )
    assert before_meshing == "Running ingest\n" + (remark if is_pointed_out else "")
