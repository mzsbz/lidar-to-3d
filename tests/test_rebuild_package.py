"""`rebuild/` and what only it needs stay out of the installed package."""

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
