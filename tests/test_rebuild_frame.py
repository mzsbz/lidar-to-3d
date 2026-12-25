"""The frame of a building: measured from the files, recorded once, and never moved by itself."""

import re
import shutil
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene

from lidar_to_3d import LidarTo3dError
from rebuild import frame
from rebuild.__main__ import main
from rebuild.building import Building


@pytest.fixture(scope="module")
def files(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    folder = tmp_path_factory.mktemp("files")
    return scene.write_scan(folder / "house.ply"), scene.write_model(folder / "house.glb")


@pytest.fixture
def house(tmp_path: Path) -> Path:
    """A copy of the building's folder, to change."""
    return Path(shutil.copytree(scene.FOLDER, tmp_path / "house"))


def rewritten(house: Path, pattern: str, new: str) -> None:
    path = house / "building.toml"
    text, count = re.subn(pattern, new, path.read_text(), count=1, flags=re.DOTALL | re.MULTILINE)
    assert count == 1
    path.write_text(text)


def options(house: Path, files: tuple[Path, Path]) -> list[str]:
    return ["--building", str(house), "--scan", str(files[0]), "--model", str(files[1])]


def test_the_origin_is_on_the_ground_at_the_middle_of_the_front(files: tuple[Path, Path]) -> None:
    measured = frame.measure(Building.read(scene.FOLDER), *files)

    place = measured.place(scene.to_scan(np.array([[0.0, 0.0, 0.0]])))

    assert np.abs(place).max() < 0.02


def test_the_front_faces_minus_y(files: tuple[Path, Path]) -> None:
    measured = frame.measure(Building.read(scene.FOLDER), *files)

    behind, before = measured.place(scene.to_scan(np.array([[0.0, 8.0, 0.0], [0.0, 0.0, 0.0]])))

    x, y, _ = before - behind
    assert np.degrees(np.arctan2(y, x)) == pytest.approx(-90, abs=0.05)
    assert measured.front == pytest.approx(44.3, abs=0.05)


def test_measuring_again_reports_the_difference_and_changes_nothing(
    house: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    rewritten(house, r"^front = 44.3\norigin = \[200.0,", "front = 44.8\norigin = [199.95,")
    before = (house / "building.toml").read_bytes()

    assert main(["frame", *options(house, files)]) == 0

    printed = capsys.readouterr().out
    found = re.search(
        r"record: (\S+) degrees; (\S+) mm in x, (\S+) mm in y, (\S+) mm in z", printed
    )
    assert found
    degrees, x, y, z = map(float, found.groups())
    assert degrees == pytest.approx(-0.5, abs=0.05)
    assert [x, y, z] == pytest.approx([50, 0, 0], abs=20)
    assert (house / "building.toml").read_bytes() == before


def test_a_frame_is_written_on_request(house: Path, files: tuple[Path, Path]) -> None:
    text = (house / "building.toml").read_text()
    rewritten(house, r"^\[frame\].*?\n\n", "")
    assert Building.read(house).recorded is None

    assert main(["frame", *options(house, files), "--write"]) == 0

    written = Building.read(house).frame
    assert written.front == pytest.approx(scene.FRONT, abs=0.05)
    assert written.origin == pytest.approx(scene.ORIGIN, abs=0.02)
    assert (written.points, written.bytes) == (len(scene.points()), files[0].stat().st_size)
    # What a person wrote is still there.
    assert set(text.split("[frame]")[0].splitlines()) <= set(
        (house / "building.toml").read_text().splitlines()
    )


def test_writing_again_replaces_only_the_frame(house: Path, files: tuple[Path, Path]) -> None:
    rewritten(house, r"^front = 44.3$", "front = 44.8")
    before = (house / "building.toml").read_text()

    assert main(["frame", *options(house, files), "--write"]) == 0

    after = (house / "building.toml").read_text()
    assert after.count("[frame]") == 1
    assert after.split("[[view]]")[1:] == before.split("[[view]]")[1:]
    assert after.split("[frame]")[0] == before.split("[frame]")[0]
    assert "# The whole house from each side." in after


def test_a_building_without_a_frame_says_how_to_get_one(house: Path) -> None:
    rewritten(house, r"^\[frame\].*?\n\n", "")

    with pytest.raises(LidarTo3dError, match="rebuild frame --write"):
        _ = Building.read(house).frame


@pytest.mark.parametrize(
    ("pattern", "new", "message"),
    [
        (r"^ground = [^\n]*\n", "", r"\[measure\]: 'ground' is missing"),
        (r"^ground = ", "grund = ", r"\[measure\]: 'ground' is missing"),
        (r"^title", 'colour = "blue"\ntitle', "'colour' is not a known key"),
        (r"^axis = .z.", 'axis = "w"', r"\[\[section\]\] 1: 'axis' is 'w'.*'x', 'y' or 'z'"),
        (r"^scale = 60", "scale = 0", r"\[\[view\]\] 1: 'scale' has to be above zero"),
        (r"^scale = 60", "scale = true", "'scale' has to be a number"),
        (r'^name = "back"', 'name = "front"', "the name 'front' is used twice"),
        (r'^name = "back"', 'name = "../back"', "'name' may only have"),
        (r"^left = \[196.7", "left = [299.0", "a box without a size"),
        (r"^title = [^\n]*", "title = ", "is not valid TOML"),
    ],
)
def test_a_mistake_in_the_file_is_refused_with_its_place(
    house: Path, pattern: str, new: str, message: str
) -> None:
    rewritten(house, pattern, new)

    with pytest.raises(LidarTo3dError, match=message):
        Building.read(house)


def test_a_box_without_a_wall_is_named(house: Path, files: tuple[Path, Path]) -> None:
    rewritten(house, r"^left = [^\n]*", "left = [0, 0, 0, 1, 1, 1]")

    with pytest.raises(LidarTo3dError, match="'left'"):
        frame.measure(Building.read(house), *files)
