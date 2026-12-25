"""The gates cover `rebuild/`, and it stays out of the installed package with what only it needs."""

import os
import shutil
import subprocess
from email import message_from_bytes
from pathlib import Path
from zipfile import ZipFile

import pytest

PROJECT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def wheel(tmp_path_factory: pytest.TempPathFactory) -> ZipFile:
    folder = tmp_path_factory.mktemp("wheel")
    subprocess.run(["uv", "build", "--wheel", "--out-dir", folder, PROJECT], check=True)
    (path,) = folder.glob("*.whl")
    return ZipFile(path)


def test_the_wheel_has_the_package_and_nothing_of_rebuild(wheel: ZipFile) -> None:
    names = wheel.namelist()

    assert "lidar_to_3d/cli.py" in names
    assert not [name for name in names if "rebuild" in name]


def test_pillow_is_no_dependency(wheel: ZipFile) -> None:
    (metadata,) = [name for name in wheel.namelist() if name.endswith(".dist-info/METADATA")]
    needs = message_from_bytes(wheel.read(metadata)).get_all("Requires-Dist") or []

    assert any(need.startswith("numpy") for need in needs)
    assert not [need for need in needs if need.lower().startswith("pillow")]


@pytest.mark.parametrize("options", [[], ["--ci"]], ids=["here", "in CI"])
@pytest.mark.parametrize(
    ("mistake", "answer"),
    [("import os\n", "F401"), ('count: int = "three"\n', "reportAssignmentType")],
    ids=["unused import", "wrong type"],
)
def test_the_gates_find_a_mistake_in_rebuild(
    tmp_path: Path, mistake: str, answer: str, options: list[str]
) -> None:
    for name in ("src", "rebuild", "tests", "scripts"):
        (tmp_path / name).mkdir()
    shutil.copy(PROJECT / "pyproject.toml", tmp_path)
    shutil.copy(PROJECT / "scripts" / "project.sh", tmp_path / "scripts")
    (tmp_path / "rebuild" / "wrong.py").write_text(mistake)

    # There is no flake in the copy, so the tools are those that run this test.
    done = subprocess.run(
        ["sh", "scripts/project.sh", "gates", *options],
        cwd=tmp_path,
        env=os.environ | {"IN_NIX_SHELL": "impure"},
        capture_output=True,
        text=True,
    )

    assert done.returncode != 0
    assert answer in done.stdout
    assert "tests (pytest)" not in done.stdout
