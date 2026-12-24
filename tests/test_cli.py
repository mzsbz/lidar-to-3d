"""The command as the user meets it: options, messages and exit codes."""

import io
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import IO

import flat
import gltf
import models
import numpy as np
import open3d as o3d
import processes
import pytest
import scans
import scene
import shapes
import worker_tasks

from lidar_to_3d import (
    LidarTo3dError,
    blender,
    cli,
    export,
    ingest,
    meshing,
    pipeline,
    ply,
    texturing,
    unwrapping,
)
from lidar_to_3d.ingest import CropBox


@pytest.fixture
def scan(tmp_path: Path) -> Path:
    return scene.scan(tmp_path)


@pytest.fixture
def out(tmp_path: Path) -> Path:
    folder = tmp_path / "out"
    folder.mkdir()
    return folder


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """Record what reaches the pipeline instead of running it."""
    received = []

    def run(
        scan,
        output,
        crop=None,
        detail=None,
        triangles=None,
        texture_size=None,
        move_to_origin=False,
        keep_work=False,
    ):
        received.append(
            (scan, output, crop, detail, triangles, texture_size, move_to_origin, keep_work)
        )

    monkeypatch.setattr(pipeline, "run", run)
    return received


def fail_ingest(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    def run(scan, crop, detail, work):
        raise error

    monkeypatch.setattr(ingest, "run", run)


def test_the_defaults(runs, capsys) -> None:
    assert cli.main(["scan.ply", "-o", "out/church.glb"]) == 0

    assert runs == [
        (Path("scan.ply"), Path("out/church.glb"), None, None, 1_000_000, 8192, False, False)
    ]
    assert "out/church.glb" in capsys.readouterr().out


def test_every_option_reaches_the_pipeline(runs) -> None:
    box = ["--crop", "-10", "-10", "0", "10", "10", "5.5"]

    numbers = ["--detail", "0.05", "--triangles", "200000", "--texture-size", "4096"]
    options = [*box, *numbers, "--move-to-origin", "--keep-work"]
    assert cli.main(["scan.ply", "-o", "church.obj", *options]) == 0

    crop = CropBox((-10, -10, 0), (10, 10, 5.5))
    assert runs == [(Path("scan.ply"), Path("church.obj"), crop, 0.05, 200_000, 4096, True, True)]


@pytest.mark.parametrize(
    ("options", "expected"),
    [([], 1_000_000), (["--triangles", "200000"], 200_000), (["--triangles", "100"], 100)],
)
def test_the_number_of_triangles_reaches_meshing(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, options: list[str], expected: int
) -> None:
    build_every_stage(monkeypatch)
    received = []

    def run(cloud, triangles, work):
        received.append(triangles)
        return scene.mesh(work)

    monkeypatch.setattr(meshing, "run", run)

    assert cli.main([str(scan), "-o", str(out / "church.glb"), *options]) == 0

    assert received == [expected]


@pytest.mark.parametrize(
    ("options", "expected"),
    [([], 8192), *((["--texture-size", str(size)], size) for size in (512, 4096, 16384))],
)
def test_the_size_of_the_image_reaches_texturing(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, options: list[str], expected: int
) -> None:
    build_every_stage(monkeypatch)
    received = []

    def run(mesh, colours, size, work):
        received.append(size)
        return scene.textured_mesh(work)

    monkeypatch.setattr(texturing, "run", run)

    assert cli.main([str(scan), "-o", str(out / "church.glb"), *options]) == 0

    assert received == [expected]


def test_the_size_of_the_image_changes_nothing_without_colours(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    build_every_stage(monkeypatch)
    monkeypatch.setattr(
        ingest, "run", lambda scan, crop, detail, work: (scene.working_cloud(work), None)
    )
    printed = []
    for options in ([], ["--texture-size", "4096"]):
        assert cli.main([str(scan), "-o", str(out / "church.glb"), *options]) == 0
        printed.append(capsys.readouterr())
        (out / "church.glb").unlink()

    assert "Skipping texturing" in printed[0].out
    assert printed[0] == printed[1]


def build_every_stage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ingest,
        "run",
        lambda scan, crop, detail, work: (scene.working_cloud(work), scene.colour_cloud(work)),
    )
    monkeypatch.setattr(meshing, "run", lambda cloud, triangles, work: scene.mesh(work))
    monkeypatch.setattr(texturing, "run", lambda *arguments: scene.textured_mesh(arguments[-1]))
    monkeypatch.setattr(
        export,
        "run",
        lambda surface, shift, move_to_origin, work, name: scene.model(work, name),
    )


def test_a_whole_run(scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    build_every_stage(monkeypatch)

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 0

    assert [path.name for path in out.iterdir()] == ["church.glb"]
    assert str(out / "church.glb") in capsys.readouterr().out.splitlines()[-1]


def test_a_working_folder_that_cannot_be_deleted_after_a_success(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    build_every_stage(monkeypatch)
    rename = Path.rename

    def rename_and_lock(self: Path, target: Path) -> Path:
        result = rename(self, target)
        out.chmod(0o555)
        return result

    monkeypatch.setattr(Path, "rename", rename_and_lock)

    code = cli.main([str(scan), "-o", str(out / "church.glb")])

    out.chmod(0o755)
    assert code == 0
    model, work = sorted(out.iterdir(), key=Path.is_dir)
    assert model.name == "church.glb"
    printed = capsys.readouterr()
    assert f"The working folder {work} could not be deleted: Permission denied" in printed.err
    assert "Traceback" not in printed.err
    assert "The model is ready" in printed.out


def test_a_working_folder_that_cannot_be_deleted_after_a_failure(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    def run(scan, crop, detail, work):
        out.chmod(0o555)
        raise LidarTo3dError("the scan ends early")

    monkeypatch.setattr(ingest, "run", run)

    code = cli.main([str(scan), "-o", str(out / "church.glb")])

    out.chmod(0o755)
    assert code == 1
    (work,) = out.iterdir()
    message = capsys.readouterr().err
    assert f"The working folder {work} could not be deleted: Permission denied" in message
    assert "ingest stage failed: the scan ends early" in message
    assert "Traceback" not in message


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["absent.ply", "-o", "church.glb"], "absent.ply does not exist"),
        (["{scan}", "-o", "church.stl"], ".glb, .fbx or .obj"),
        (["{scan}", "-o", "absent/church.glb"], "absent does not exist"),
        (["{scan}", "-o", "church.glb", "--crop", "1", "2", "3", "4", "5"], "6 arguments"),
        (["{scan}", "-o", "church.glb", "--crop", *"12345", "x"], "invalid float value: 'x'"),
        (["{scan}", "-o", "church.glb", "--crop", *"12345", "nan"], "ZMAX is nan"),
        (["{scan}", "-o", "church.glb", "--crop", *"123456"[::-1]], "XMIN (6) must be below"),
        *(
            (["{scan}", "-o", "church.glb", "--detail", value], f"detail must be {rest}")
            for value, rest in [
                ("0", "a finite number above zero, not 0.0"),
                ("-1", "a finite number above zero, not -1.0"),
                ("nan", "a finite number above zero, not nan"),
                ("inf", "a finite number above zero, not inf"),
            ]
        ),
        (["{scan}", "-o", "church.glb", "--detail", "x"], "invalid float value: 'x'"),
        *(
            (["{scan}", "-o", "church.glb", "--triangles", value], message)
            for value, message in [
                ("99", "The number of triangles must be at least 100, not 99"),
                ("0", "The number of triangles must be at least 100, not 0"),
                ("-1", "The number of triangles must be at least 100, not -1"),
                ("1.5", "invalid int value: '1.5'"),
                ("x", "invalid int value: 'x'"),
            ]
        ),
        *(
            (["{scan}", "-o", "church.glb", "--texture-size", value], message)
            for value, message in [
                *(
                    (size, f"The colour image must be from 512 to 16384 pixels wide, not {size}")
                    for size in ("511", "16385", "0", "-1")
                ),
                ("1.5", "invalid int value: '1.5'"),
                ("x", "invalid int value: 'x'"),
            ]
        ),
        (["{scan}"], "-o"),
    ],
)
def test_a_refusal_exits_2_and_leaves_no_trace(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys, arguments, message
) -> None:
    monkeypatch.chdir(out)

    with pytest.raises(SystemExit) as exit:
        cli.main([argument.format(scan=scan) for argument in arguments])

    assert exit.value.code == 2
    printed = capsys.readouterr()
    assert message in printed.err
    assert "Traceback" not in printed.err
    assert list(out.iterdir()) == []


def test_a_failure_exits_1(scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    fail_ingest(monkeypatch, LidarTo3dError("the scan ends early"))

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 1

    message = capsys.readouterr().err
    assert "ingest stage failed: the scan ends early" in message
    assert "Traceback" not in message


@pytest.mark.parametrize("has_blender", [True, False])
def test_a_blender_failure_shows_the_stage_and_what_blender_said(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, tmp_path, capsys, has_blender
) -> None:
    commands = tmp_path / "bin"
    commands.mkdir()
    if has_blender:
        (commands / "blender").write_text("#!/bin/sh\necho 'no active UV map'\nexit 1\n")
        (commands / "blender").chmod(0o755)
    monkeypatch.setenv("PATH", str(commands))
    monkeypatch.setattr(
        ingest, "run", lambda scan, crop, detail, work: blender.run_script(Path("unwrap.py"))
    )

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 1

    message = capsys.readouterr().err
    assert "ingest stage failed" in message
    assert ("no active UV map" if has_blender else "Blender was not found") in message
    assert "Traceback" not in message


def test_ctrl_c_exits_130(scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    fail_ingest(monkeypatch, KeyboardInterrupt())

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 130

    assert "Interrupted" in capsys.readouterr().err
    assert list(out.iterdir()) == []


def test_help_explains_every_option(capsys) -> None:
    with pytest.raises(SystemExit) as exit:
        cli.main(["--help"])

    assert exit.value.code == 0
    printed = " ".join(capsys.readouterr().out.split())
    for expected in (
        "scan.ply the scan",
        "-o, --output MODEL",
        ".glb, .fbx or .obj",
        "--crop XMIN YMIN ZMIN XMAX YMAX ZMAX use only",
        "--detail METRES",
        "--triangles COUNT about how many triangles the mesh has, at least 100; by default "
        "1000000. A surface with fewer stays as it is",
        "--texture-size PIXELS the width and height of the colour image, from 512 to 16384; by "
        "default 8192. More pixels show more only where the scan has points for them",
        "--move-to-origin leave the model near zero",
        "A GLB or FBX then gets",
        "An OBJ always stays near zero and always gets that file",
        "Some programs cannot show a model far from zero properly",
        "--keep-work keep",
    ):
        assert expected in printed
    assert "textured" not in printed


@pytest.mark.parametrize("name", ["open3d", "xatlas"])
def test_the_libraries_are_not_loaded_before_they_are_needed(name: str) -> None:
    # Every process that ingest starts imports the command's modules again, and Open3D
    # would cost each of them about a second and 220 MB.
    program = f"import sys, lidar_to_3d.cli; sys.exit('{name}' in sys.modules)"

    assert subprocess.run([sys.executable, "-c", program]).returncode == 0


def open_instead(monkeypatch: pytest.MonkeyPatch, name: str, chosen_mode: str, file: IO) -> None:
    """Open `file` in place of the one with this name, when it is opened in this mode."""
    path_open = Path.open

    def opened(self: Path, mode: str = "r", *args, **kwargs):
        if self.name == name and mode == chosen_mode:
            return file
        return path_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", opened)


def test_a_full_disk_is_explained(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    with open("/dev/full", "wb") as full:
        open_instead(monkeypatch, "colour-cloud.ply", "wb", full)

        assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 1

    message = capsys.readouterr().err
    assert "The ingest stage failed: " in message
    assert "colour-cloud.ply could not be written: No space left on device" in message
    assert "Traceback" not in message
    assert list(out.iterdir()) == []


def test_a_scan_that_cannot_be_read_any_more_is_explained(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    class Broken(io.BytesIO):
        """A file on a disk that fails after the header."""

        def seek(self, *_) -> int:
            raise OSError(5, "Input/output error")

        def close(self) -> None:
            """Opened again for every read."""

    header = ply.read_header(scan)
    monkeypatch.setattr(ply, "read_header", lambda _: header)
    open_instead(monkeypatch, scan.name, "rb", Broken())

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 1

    message = capsys.readouterr().err
    assert f"The ingest stage failed: {scan} could not be read: Input/output error" in message
    assert "Traceback" not in message
    assert list(out.iterdir()) == []


WITH_COLOURS, WITHOUT_COLOURS, BLACK = "colours", "no colours", "every point black"


@pytest.mark.parametrize(
    ("name", "kind", "keep_work"),
    [
        ("church.glb", WITH_COLOURS, False),
        ("church.obj", WITH_COLOURS, True),
        ("church.glb", WITHOUT_COLOURS, True),
        ("church.obj", WITHOUT_COLOURS, False),
        ("church.glb", BLACK, False),
    ],
)
def test_the_installed_command_without_blender(
    scan: Path, out: Path, name: str, kind: str, keep_work: bool
) -> None:
    points = scene.points()
    if kind == WITHOUT_COLOURS:
        scans.write(scan, scans.columns(points))
    if kind == BLACK:
        scans.write(scan, scans.columns(points, np.zeros((len(points), 3), dtype=int)))
    options = ["--keep-work", "--texture-size", "512"] if keep_work else []
    command = shutil.which("lidar-to-3d")
    assert command is not None
    result = subprocess.run(
        [command, scan, "-o", out / name, *options],
        capture_output=True,
        text=True,
        env=os.environ | {"PATH": str(out)},  # without Blender
    )

    assert result.stderr == ""
    assert result.returncode == 0
    assert "Running ingest\n" in result.stdout
    assert "Kept 651 points for the shape" in result.stdout
    assert "Running meshing\nThe points are 0.102 m apart" in result.stdout
    assert "The mesh has" in result.stdout
    has_colours = kind == WITH_COLOURS
    size = "512 x 512" if keep_work else "8,192 x 8,192"
    texturing_said = f"Colouring the pixels\nThe colour image has {size} pixels."
    assert (texturing_said in result.stdout) is has_colours
    skipped = "Skipping texturing: without colours the model will be plain grey"
    assert (skipped in result.stdout) is not has_colours
    assert ("Every point used is exactly black" in result.stdout) is (kind == BLACK)
    assert result.stdout.endswith(f"The model is ready: {out / name}\n")

    files = {name}
    if name == "church.obj":
        files |= {"church.mtl", "church.offset.json"} | ({"church.jpg"} if has_colours else set())
        assert "church.offset.json says where it belongs" in result.stdout
    assert {path.name for path in out.iterdir() if path.is_file()} == files
    works = [path for path in out.iterdir() if path.is_dir()]
    assert len(works) == keep_work
    for work in works:
        colours = {"colour-cloud.ply", "textured-mesh"} if has_colours else set()
        assert {file.name for file in work.iterdir()} == {"working-cloud.ply", "mesh.ply"} | colours
        assert str(work) in result.stdout
        if has_colours:
            texturing.TexturedMesh.at(work).check()
            assert len(list((work / "textured-mesh").iterdir())) == 3

    seen = models.read(out / name)
    assert (seen.image is not None) is has_colours
    if name == "church.glb":
        gltf.assert_valid(out / name)
    assert_covers_the_rectangle(models.to_scan(seen.positions + seen.moved_by) + offset(out))


def offset(folder: Path) -> tuple[float, ...]:
    """What the offset file next to a model says, if there is one."""
    file = folder / "church.offset.json"
    return tuple(json.loads(file.read_text())["offset"]) if file.exists() else (0, 0, 0)


def assert_covers_the_rectangle(corners: np.ndarray) -> None:
    low, high = corners.min(axis=(0, 1)), corners.max(axis=(0, 1))
    # The surface ends within 1.65 measures, 0.17 m, of the outermost points.
    np.testing.assert_allclose(low, [scene.LEFT, scene.DEPTH, scene.BOTTOM], atol=0.2)
    np.testing.assert_allclose(high, [scene.RIGHT, scene.DEPTH, scene.TOP], atol=0.2)
    assert 2 * 3 <= flat.areas(corners).sum() <= 2.33 * 3.33


@pytest.mark.parametrize("move_to_origin", [False, True])
def test_a_scan_far_from_zero_comes_out_at_its_place(
    scan: Path, out: Path, capsys, move_to_origin: bool
) -> None:
    """A ball around a place with a zone number, where single precision has steps of 2 m."""
    centre = np.array([32_500_041.4, 5_800_031.0, 812.3])
    ball, _ = shapes.ball((0, 0, 0), 1, density=2500)
    scans.write(scan, scans.columns(ball + centre), "binary_little_endian")
    options = ["--move-to-origin"] if move_to_origin else []

    assert cli.main([str(scan), "-o", str(out / "church.glb"), "--detail", "0.02", *options]) == 0

    seen = models.read(out / "church.glb")
    places = models.to_scan(seen.positions) + models.to_scan(np.array(seen.moved_by)) + offset(out)
    radii = np.linalg.norm(places - centre, axis=2)
    assert np.abs(radii - 1).max() < 0.01
    printed = capsys.readouterr().out
    assert ("The scan lies up to 32,500,042 m from zero" in printed) is not move_to_origin


def test_an_fbx_without_blender_exits_2(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setenv("PATH", str(out))

    with pytest.raises(SystemExit) as exit:
        cli.main([str(scan), "-o", str(out / "church.fbx")])

    assert exit.value.code == 2
    assert "A GLB or OBJ does not need it." in capsys.readouterr().err
    assert list(out.iterdir()) == []


def test_places_without_a_colour_take_their_neighbours(scan: Path, out: Path) -> None:
    """A fifth of the points is black."""
    points = scene.points()
    x, _, z = points.T
    colours = np.column_stack([np.where(x > 11, 200, 90), np.where(z > 2.5, 180, 60), x * 0 + 130])
    colours[::5] = 0
    scans.write(scan, scans.columns(points, colours.astype(int)))

    result = subprocess.run(
        ["lidar-to-3d", scan, "-o", out / "church.glb", "--keep-work", "--texture-size", "512"],
        capture_output=True,
        text=True,
    )

    assert "which counts as no colour: 131 points" in result.stdout
    (work,) = out.glob("church-work-*")
    image = np.asarray(o3d.io.read_image(work / "textured-mesh" / "colour.png"))
    shown = np.unique(image[:, :, :3].reshape(-1, 3), axis=0)
    # The four colours of the scan, and the average in the pixels that show nothing.
    assert len(shown) == 5
    assert (shown.min(axis=0) >= (90, 60, 130)).all()


def start_thinning(folder: Path) -> subprocess.Popen[str]:
    """Start the command on a scan it reads in many small pieces, and wait for the last pass."""
    points = np.random.default_rng(1).uniform(0, 10, (20_000, 3))
    large = scans.write(folder / "large.ply", scans.columns(points, np.zeros((20_000, 3), int)))
    program = (
        "import sys; from lidar_to_3d import cli, ply; "
        "ply.PIECE_BYTES = 1000; sys.exit(cli.command())"
    )
    command = processes.start(
        sys.executable, "-c", program, large, "-o", folder / "out" / "church.glb"
    )
    assert command.stdout is not None
    for line in command.stdout:
        if line.startswith("Thinning the scan"):
            return command
    pytest.fail(f"ingest ended early: {command.communicate()[1]}")


@pytest.mark.parametrize("times", [1, 3])
def test_ctrl_c_during_ingest(out: Path, times: int) -> None:
    command = start_thinning(out.parent)

    for _ in range(times):
        os.killpg(command.pid, signal.SIGINT)
        time.sleep(0.03)
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 130
    assert errors == "Interrupted, so no model was written.\n"
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, 1)


def test_ctrl_c_pressed_until_the_command_is_gone(out: Path) -> None:
    command = start_thinning(out.parent)

    while command.poll() is None:
        os.killpg(command.pid, signal.SIGINT)
        time.sleep(0.0005)
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 130
    assert errors == "Interrupted, so no model was written.\n"
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, 1)


@pytest.mark.parametrize(
    "place", ["nowhere", "deleting", "explaining", "exiting", "shutting down", "everywhere"]
)
def test_more_ctrl_c_cannot_interrupt_the_clean_up(scan: Path, out: Path, place: str) -> None:
    command = processes.start(
        sys.executable, "press_ctrl_c.py", place, scan, "-o", out / "church.glb"
    )
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 130
    assert errors == "Interrupted, so no model was written.\n"
    assert list(out.iterdir()) == []


@pytest.mark.parametrize("stronger", [signal.SIGTERM, signal.SIGQUIT])
def test_a_clean_up_that_hangs_can_still_be_stopped(
    scan: Path, out: Path, stronger: signal.Signals
) -> None:
    command = processes.start(
        sys.executable,
        "press_ctrl_c.py",
        "a deletion that hangs",
        *(scan, "-o", out / "church.glb"),
    )
    assert command.stdout is not None
    assert any(line == "deleting\n" for line in command.stdout)

    command.send_signal(signal.SIGINT)
    command.send_signal(stronger)
    command.communicate(timeout=10)

    assert command.returncode == -stronger


def press_before_printing(monkeypatch: pytest.MonkeyPatch) -> None:
    def pressed(*args, **kwargs) -> None:
        signal.raise_signal(signal.SIGINT)
        print(*args, **kwargs)

    monkeypatch.setattr(cli, "print", pressed, raising=False)


def test_ctrl_c_after_the_model_is_complete_comes_too_late(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    build_every_stage(monkeypatch)
    press_before_printing(monkeypatch)
    before = signal.getsignal(signal.SIGINT)

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 0

    assert [path.name for path in out.iterdir()] == ["church.glb"]
    assert "The model is ready" in capsys.readouterr().out
    assert signal.getsignal(signal.SIGINT) is before


def test_ctrl_c_while_a_failure_is_explained(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    fail_ingest(monkeypatch, LidarTo3dError("the scan ends early"))
    press_before_printing(monkeypatch)
    before = signal.getsignal(signal.SIGINT)

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 130

    assert "Interrupted" in capsys.readouterr().err
    assert signal.getsignal(signal.SIGINT) is before


def test_the_command_is_killed_during_ingest(out: Path) -> None:
    command = start_thinning(out.parent)
    assert len(processes.running(command.pid)) > 1

    command.kill()
    command.wait()

    assert processes.wait_until_empty(command.pid, 5)


def test_a_process_is_killed_during_ingest(out: Path) -> None:
    command = start_thinning(out.parent)
    helpers = [
        process
        for process in processes.running(command.pid)
        if "spawn_main" in Path(f"/proc/{process}/cmdline").read_text()
    ]

    os.kill(helpers[-1], signal.SIGKILL)
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 1
    assert "The ingest stage failed: the system ended one of the processes" in errors
    assert "memory ran out" in errors
    assert "Traceback" not in errors
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, 1)


@pytest.fixture
def building(out: Path) -> subprocess.Popen[str]:
    """The command while Open3D builds the surface of a large ball.

    That takes clearly longer than the two seconds that Ctrl-C may take, so a command that only
    waited for Open3D would be too late.
    """
    ball, _ = shapes.ball((0, 0, 0), 300, density=1)
    path = scans.write(out.parent / "ball.ply", scans.columns(ball), "binary_little_endian")
    command = processes.start("lidar-to-3d", path, "-o", out / "church.glb", "--detail", "0.5")
    processes.wait_for_line(command, "Building the surface, which can take minutes")
    return command


@pytest.mark.parametrize("times", [1, 3])
def test_ctrl_c_during_meshing(building: subprocess.Popen[str], out: Path, times: int) -> None:
    end = time.monotonic() + 2

    for _ in range(times):
        os.killpg(building.pid, signal.SIGINT)
        time.sleep(0.03)
    _, errors = building.communicate(timeout=20)

    assert time.monotonic() < end
    assert building.returncode == 130
    assert errors == "Interrupted, so no model was written.\n"
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(building.pid, end - time.monotonic())


def test_the_command_is_killed_during_meshing(building: subprocess.Popen[str]) -> None:
    assert len(processes.running(building.pid)) > 1

    building.kill()
    building.wait()

    assert processes.wait_until_empty(building.pid, 2)


def test_the_system_ends_meshing(building: subprocess.Popen[str], out: Path) -> None:
    (helper,) = (
        process
        for process in processes.running(building.pid)
        if "spawn_main" in Path(f"/proc/{process}/cmdline").read_text()
    )

    os.kill(helper, signal.SIGKILL)
    _, errors = building.communicate(timeout=20)

    assert building.returncode == 1
    assert "The meshing stage failed: the system ended one of the processes" in errors
    assert "memory ran out" in errors
    assert "Traceback" not in errors
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(building.pid, 1)


# The command with a large rough surface in place of the mesh of the scan, so that unwrapping
# takes many seconds.
WITH_A_LARGE_MESH = """
import sys

import test_unwrapping
import worker_tasks

from lidar_to_3d import cli, meshing, unwrapping

if "xatlas fails" in sys.argv:
    sys.argv.remove("xatlas fails")
    unwrapping.xatlas_alone = worker_tasks.let_xatlas_raise
meshing.run = lambda cloud, triangles, work: meshing.Mesh.write(
    work, *test_unwrapping.rough(700, 700, 0.1)
)
sys.exit(cli.command())
"""


def wait_until_loaded(command: subprocess.Popen[str], name: str) -> int:
    """Wait until a process of the command has loaded a file of this name, and give it a
    moment to get to work. Returns the process."""
    end = time.monotonic() + 20
    while time.monotonic() < end:
        for process in processes.running(command.pid):
            with suppress(FileNotFoundError, ProcessLookupError):
                if name in Path(f"/proc/{process}/maps").read_text():
                    time.sleep(0.7)
                    assert process in processes.running(command.pid)
                    return process
        time.sleep(0.02)
    pytest.fail(f"no process loaded {name}")


def start_unwrapping(scan: Path, out: Path) -> tuple[subprocess.Popen[str], int]:
    """Until xatlas is at work."""
    command = processes.start(
        sys.executable, "-c", WITH_A_LARGE_MESH, scan, "-o", out / "church.glb"
    )
    processes.wait_for_line(command, "Unwrapping the surface")
    return command, wait_until_loaded(command, "/xatlas")


def start_colouring(scan: Path, out: Path) -> tuple[subprocess.Popen[str], int]:
    """Until the pixels are coloured, 8192 x 8192 of them."""
    command = processes.start("lidar-to-3d", scan, "-o", out / "church.glb")
    processes.wait_for_line(command, "Colouring the pixels")
    return command, wait_until_loaded(command, "/open3d/")


def start_the_fallback(scan: Path, out: Path) -> tuple[subprocess.Popen[str], int]:
    """Until Blender is at work."""
    command = processes.start(
        sys.executable, "-c", WITH_A_LARGE_MESH, "xatlas fails", scan, "-o", out / "church.glb"
    )
    processes.wait_for_line(command, "Unwrapping the surface")
    return command, wait_until_loaded(command, "/blender")


TEXTURING = [
    start_unwrapping,
    start_colouring,
    pytest.param(start_the_fallback, marks=pytest.mark.blender),
]


@pytest.mark.parametrize("times", [1, 3])
@pytest.mark.parametrize("start", TEXTURING)
def test_ctrl_c_during_texturing(scan: Path, out: Path, start: Callable, times: int) -> None:
    command, _ = start(scan, out)
    end = time.monotonic() + 2

    for _ in range(times):
        os.killpg(command.pid, signal.SIGINT)
        time.sleep(0.03)
    _, errors = command.communicate(timeout=20)

    assert time.monotonic() < end
    assert command.returncode == 130
    assert errors == "Interrupted, so no model was written.\n"
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, end - time.monotonic())


@pytest.mark.parametrize("start", TEXTURING)
def test_the_command_is_killed_during_texturing(scan: Path, out: Path, start: Callable) -> None:
    command, _ = start(scan, out)

    command.kill()
    command.wait()

    assert processes.wait_until_empty(command.pid, 2)


def test_the_system_ends_colouring(scan: Path, out: Path) -> None:
    command, helper = start_colouring(scan, out)
    assert helper != command.pid

    os.kill(helper, signal.SIGKILL)
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 1
    assert "The texturing stage failed: the system ended one of the processes" in errors
    assert "memory ran out" in errors
    assert "Traceback" not in errors
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, 1)


def test_neither_xatlas_nor_blender(
    scan: Path, out: Path, monkeypatch: pytest.MonkeyPatch, capfd
) -> None:
    monkeypatch.setattr(unwrapping, "xatlas_alone", worker_tasks.let_xatlas_raise)
    monkeypatch.setenv("PATH", str(out))

    assert cli.main([str(scan), "-o", str(out / "church.glb")]) == 1

    printed, errors = capfd.readouterr()
    assert "Blender unwraps the surface instead" in printed
    assert "The texturing stage failed: Blender was not found" in errors
    assert "development shell" in errors
    assert "Traceback" not in errors
    assert list(out.iterdir()) == []


# The command with stages that are done at once, and an image that is compressed again and again.
QUICK_UP_TO_EXPORT = """
import sys

import scene
import worker_tasks

from lidar_to_3d import cli, export, meshing, texturing

meshing.run = lambda cloud, triangles, work: scene.mesh(work)
texturing.run = lambda mesh, colours, size, work: scene.textured_mesh(work)
if sys.argv[-1].endswith(".glb"):
    export.build = worker_tasks.compress_without_end
sys.exit(cli.command())
"""


def start_compressing(scan: Path, out: Path) -> subprocess.Popen[str]:
    """Until an image of 8192 x 8192 pixels is compressed."""
    command = processes.start(
        sys.executable, "-c", QUICK_UP_TO_EXPORT, scan, "-o", out / "church.glb"
    )
    processes.wait_for_line(command, "compressing")
    time.sleep(0.2)  # from the line into the call
    return command


def start_blender(scan: Path, out: Path) -> subprocess.Popen[str]:
    """Until a stand-in for Blender computes. It does not react to Ctrl-C."""
    commands, marker = scan.with_name("bin"), scan.with_name("computing")
    commands.mkdir()
    (commands / "blender").write_text(
        f"#!/bin/sh\ntrap '' INT\n: > '{marker}'\nwhile :; do :; done\n"
    )
    (commands / "blender").chmod(0o755)
    command = processes.start(
        *("env", f"PATH={commands}:{os.environ['PATH']}"),
        *(sys.executable, "-c", QUICK_UP_TO_EXPORT, scan, "-o", out / "church.fbx"),
    )
    processes.wait_for_line(command, "Running export")
    end = time.monotonic() + 20
    while not marker.exists():
        assert time.monotonic() < end
        time.sleep(0.02)
    return command


@pytest.mark.parametrize("times", [1, 3])
@pytest.mark.parametrize("start", [start_compressing, start_blender])
def test_ctrl_c_during_export(scan: Path, out: Path, start: Callable, times: int) -> None:
    command = start(scan, out)
    end = time.monotonic() + 2

    for _ in range(times):
        os.killpg(command.pid, signal.SIGINT)
        time.sleep(0.03)
    _, errors = command.communicate(timeout=20)

    assert time.monotonic() < end
    assert command.returncode == 130
    assert errors == "Interrupted, so no model was written.\n"
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, end - time.monotonic())


@pytest.mark.parametrize("start", [start_compressing, start_blender])
def test_the_command_is_killed_during_export(scan: Path, out: Path, start: Callable) -> None:
    command = start(scan, out)
    assert len(processes.running(command.pid)) > 1

    command.kill()
    command.wait()

    assert processes.wait_until_empty(command.pid, 2)
    assert not list(out.glob("church.*"))


def test_the_system_ends_export(scan: Path, out: Path) -> None:
    command = start_compressing(scan, out)
    (helper,) = (
        process
        for process in processes.running(command.pid)
        if "spawn_main" in Path(f"/proc/{process}/cmdline").read_text()
    )

    os.kill(helper, signal.SIGKILL)
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 1
    assert "The export stage failed: the system ended one of the processes" in errors
    assert "memory ran out" in errors
    assert "Traceback" not in errors
    assert list(out.iterdir()) == []
    assert processes.wait_until_empty(command.pid, 1)
