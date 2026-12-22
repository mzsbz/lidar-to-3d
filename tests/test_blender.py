"""Blender runs the same way everywhere, and its failures are shown.

The unmarked tests use a stand-in `blender` and prove what our code sends and
reports. The marked ones prove that the real Blender reacts as assumed.
"""

from pathlib import Path

import pytest

from lidar_to_3d.blender import BlenderError, run_script

PROBE = """
import bpy
bpy.context.scene.render.engine = "CYCLES"
bpy.ops.wm.ply_import.get_rna_type()
bpy.ops.export_scene.gltf.get_rna_type()
bpy.ops.wm.obj_export.get_rna_type()
print("PROBE OK")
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
