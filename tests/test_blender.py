"""Blender runs the same way everywhere, and its failures are shown.

The unmarked tests use a stand-in `blender` and prove what our code sends and
reports. The marked ones prove that the real Blender reacts as assumed.
"""

import os
import signal
import subprocess
import time
from pathlib import Path

import processes
import pytest

from lidar_to_3d.blender import BlenderError, is_found, run_script

PROBE = """
import bpy
bpy.context.scene.render.engine = "CYCLES"
bpy.ops.wm.ply_import.get_rna_type()
bpy.ops.export_scene.gltf.get_rna_type()
bpy.ops.wm.obj_export.get_rna_type()
print("PROBE OK")
"""

# Unwraps 2.25 million faces, again and again. Python stands still during each call.
COMPUTE_WITHOUT_END = """
import sys
from pathlib import Path

import bpy

bpy.ops.mesh.primitive_grid_add(x_subdivisions=1500, y_subdivisions=1500)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
Path(sys.argv[-1]).touch()
while True:
    bpy.ops.uv.smart_project()
"""


def stand_in(folder: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    """Put a `blender` that is a small shell script first on the PATH."""
    folder.mkdir()
    command = folder / "blender"
    command.write_text(f"#!/bin/sh\n{body}\n")
    command.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder))


def test_the_command_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stand_in(tmp_path / "bin", monkeypatch, "printf '[%s]\\n' \"$@\"")

    printed = run_script(Path("/scripts/unwrap mesh.py"), "my church.ply", "-1.5")

    assert printed.splitlines() == [
        "[--background]",
        "[--factory-startup]",
        "[--python-exit-code]",
        "[1]",
        "[--python]",
        "[/scripts/unwrap mesh.py]",
        "[--]",
        "[my church.ply]",
        "[-1.5]",
    ]


def test_an_error_has_the_script_and_the_output_of_both_streams(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, "echo progress; echo traceback >&2; exit 1")

    with pytest.raises(BlenderError) as failure:
        run_script(Path("/scripts/unwrap.py"))

    assert "unwrap.py" in str(failure.value)
    assert "progress\ntraceback" in str(failure.value)


def test_a_crash_of_blender_is_an_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stand_in(tmp_path / "bin", monkeypatch, "echo started; kill -SEGV $$")

    with pytest.raises(BlenderError, match="started"):
        run_script(Path("/scripts/unwrap.py"))


def test_output_that_is_not_utf_8_does_not_hide_the_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, "printf 'caf\\351 broke'; exit 1")

    with pytest.raises(BlenderError, match="broke"):
        run_script(Path("/scripts/unwrap.py"))


def test_a_missing_blender_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(BlenderError, match=r"Blender was not found.*nix develop"):
        run_script(Path("/scripts/unwrap.py"))


def test_whether_blender_can_be_found(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    assert not is_found()

    stand_in(tmp_path / "bin", monkeypatch, "exit 0")
    assert is_found()


FULL_DISK = "echo 'Traceback of many lines'; echo 'OSError: [Errno 28] No space left on device'"


def test_a_full_disk_is_explained_in_one_sentence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, f"{FULL_DISK}; echo more; exit 1")

    with pytest.raises(BlenderError) as failure:
        run_script(Path("/scripts/export_fbx.py"))

    assert str(failure.value) == (
        "Blender failed on export_fbx.py: no space left on the disk. Make room and try again."
    )


def test_a_script_that_succeeds_may_print_anything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, FULL_DISK)

    assert "No space left on device" in run_script(Path("/scripts/export_fbx.py"))


def test_a_script_past_its_limit_is_ended(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    process = tmp_path / "process"
    stand_in(tmp_path / "bin", monkeypatch, f"echo $$ > {process}; while :; do :; done")
    start = time.monotonic()

    with pytest.raises(BlenderError, match=r"unwrap\.py.* within 2 s"):
        run_script(Path("/scripts/unwrap.py"), seconds=2)

    assert 2 <= time.monotonic() - start < 3
    assert not Path(f"/proc/{process.read_text().strip()}").exists()


def test_a_script_within_its_limit_is_not_affected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, "echo done")

    assert run_script(Path("/scripts/unwrap.py"), seconds=20) == "done\n"


def test_running_out_of_memory_is_explained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, "echo started; kill -KILL $$")

    with pytest.raises(BlenderError, match=r"unwrap\.py.*memory ran out.*Close other programs"):
        run_script(Path("/scripts/unwrap.py"))


def test_the_system_ends_blender_first_when_the_memory_runs_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stand_in(tmp_path / "bin", monkeypatch, 'read score < /proc/self/oom_score_adj; echo "$score"')

    assert run_script(Path("/scripts/unwrap.py")) == "1000\n"


@pytest.fixture
def standing_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> subprocess.Popen[str]:
    """A command whose `blender` computes without end, and does not react to Ctrl-C."""
    marker = tmp_path / "computing"
    stand_in(tmp_path / "bin", monkeypatch, f"trap '' INT; : > {marker}; while :; do :; done")
    return computing(Path("/scripts/unwrap.py"), marker)


@pytest.fixture
def unwrapping(tmp_path: Path) -> subprocess.Popen[str]:
    """A command whose Blender is inside a call without end."""
    script = tmp_path / "endless.py"
    script.write_text(COMPUTE_WITHOUT_END)
    return computing(script, tmp_path / "computing")


def computing(script: Path, marker: Path) -> subprocess.Popen[str]:
    command = processes.start_python("run_blender.py", str(script), str(marker))
    while not marker.exists():
        if command.poll() is not None:
            pytest.fail(f"it ended early: {command.communicate()[1]}")
        time.sleep(0.02)
    time.sleep(0.2)  # from the marker into the call
    assert len(processes.running(command.pid)) == 2
    return command


COMMANDS = ["standing_in", pytest.param("unwrapping", marks=pytest.mark.blender)]


@pytest.mark.parametrize("command", COMMANDS)
@pytest.mark.parametrize("times", [1, 3])
def test_ctrl_c_ends_blender(request: pytest.FixtureRequest, command: str, times: int) -> None:
    running = request.getfixturevalue(command)
    end = time.monotonic() + 2

    for _ in range(times):
        os.killpg(running.pid, signal.SIGINT)
        time.sleep(0.03)
    printed = running.communicate(timeout=20)

    assert processes.wait_until_empty(running.pid, end - time.monotonic())
    assert running.returncode == 130
    assert printed == ("", "")


@pytest.mark.parametrize("command", COMMANDS)
def test_blender_ends_when_the_command_is_killed(
    request: pytest.FixtureRequest, command: str
) -> None:
    running = request.getfixturevalue(command)

    running.kill()
    running.wait()

    assert processes.wait_until_empty(running.pid, 2)


@pytest.mark.blender
def test_blender_past_its_limit_is_ended(tmp_path: Path) -> None:
    script = tmp_path / "endless.py"
    script.write_text(COMPUTE_WITHOUT_END)
    # Blender starts and prepares the calculation in about 6 s on a slow day.
    limit = 15
    start = time.monotonic()

    with pytest.raises(BlenderError, match=rf"endless\.py.* within {limit} s"):
        run_script(script, str(tmp_path / "computing"), seconds=limit)

    assert limit <= time.monotonic() - start < limit + 1
    assert (tmp_path / "computing").exists()
    assert str(script) not in subprocess.check_output(["ps", "-eo", "args"], text=True)


@pytest.mark.blender
def test_a_real_script_is_ended_first_and_says_so(tmp_path: Path) -> None:
    script = tmp_path / "score.py"
    script.write_text(
        "import os, signal\n"
        "print('SCORE', open('/proc/self/oom_score_adj').read(), flush=True)\n"
        "if 'die' in __import__('sys').argv:\n"
        "    os.kill(os.getpid(), signal.SIGKILL)\n"
    )

    assert "SCORE 1000" in run_script(script)
    with pytest.raises(BlenderError, match="memory ran out"):
        run_script(script, "die")


@pytest.mark.blender
def test_blender_has_baking_and_export(tmp_path: Path) -> None:
    script = tmp_path / "probe.py"
    script.write_text(PROBE)

    assert "PROBE OK" in run_script(script)


@pytest.mark.blender
def test_a_script_that_raises_is_an_error(tmp_path: Path) -> None:
    script = tmp_path / "broken.py"
    script.write_text("import bpy\n\nraise RuntimeError('no such roof')\n")

    with pytest.raises(BlenderError) as failure:
        run_script(script)

    assert "RuntimeError: no such roof" in str(failure.value)
    assert 'broken.py", line 3' in str(failure.value)


@pytest.mark.blender
def test_a_script_that_does_not_exist_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(BlenderError, match=r"absent\.py"):
        run_script(tmp_path / "absent.py")


@pytest.mark.blender
def test_arguments_arrive_unchanged(tmp_path: Path) -> None:
    script = tmp_path / "arguments.py"
    script.write_text("import sys\nprint('GOT', sys.argv[sys.argv.index('--') + 1 :])\n")

    assert "GOT ['my church.ply', '-1.5']" in run_script(script, "my church.ply", "-1.5")
