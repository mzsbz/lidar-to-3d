"""The scan at full detail: no point is lost, and a box gives exactly the points in it."""

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
import scans

from lidar_to_3d import InputError, LidarTo3dError, ingest
from rebuild import blueprint, points
from rebuild.box import Box
from rebuild.building import Building, Frame
from rebuild.points import CUBE, Points

NO_TURN = Frame(front=-90.0, origin=(0.0, 0.0, 0.0), points=0, bytes=0)


@pytest.fixture(scope="module")
def files(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    folder = tmp_path_factory.mktemp("files")
    return scene.write_scan(folder / "house.ply"), scene.write_model(folder / "house.glb")


@pytest.fixture
def house(tmp_path: Path) -> Path:
    return Path(shutil.copytree(scene.FOLDER, tmp_path / "house"))


def in_order(places: np.ndarray, colours: np.ndarray) -> np.ndarray:
    """The same rows for the same points, in whatever order they came."""
    rows = np.column_stack([places.astype(np.float32), colours])
    return rows[np.lexsort(rows.T)]


def test_every_finite_point_is_kept_with_its_colour(tmp_path: Path) -> None:
    path = scene.write_scan(tmp_path / "house.ply", not_finite=3)
    header = ingest.check_scan(path)
    frame = Building.read(scene.FOLDER).frame

    written = points.write(tmp_path, path, header, frame)

    assert header.points == len(scene.points()) + 3
    assert written.count == len(scene.points())
    places, colours = (np.concatenate(part) for part in zip(*written.each_cube(), strict=True))
    expected = frame.place(scene.to_scan(scene.points()))
    np.testing.assert_array_equal(
        in_order(places, colours), in_order(expected, scene.colours().astype(np.uint8))
    )
    # Nothing is left of the pieces.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["house.ply", "points.bin", "points.npz"]


@pytest.fixture(scope="module")
def cloud(tmp_path_factory: pytest.TempPathFactory) -> tuple[Points, np.ndarray, np.ndarray]:
    """Points on both sides of zero, many of them exactly on the borders of cubes."""
    folder = tmp_path_factory.mktemp("cloud")
    generator = np.random.default_rng(0)
    places = generator.uniform(-5, 5, (20_000, 3))
    places[:5_000] = np.round(places[:5_000])
    colours = generator.integers(0, 256, (len(places), 3))
    path = scans.write(folder / "cloud.ply", scans.columns(places, colours, "float"), "ascii")
    return points.write(folder, path, ingest.check_scan(path), NO_TURN), places, colours


@pytest.mark.parametrize(
    "numbers",
    [
        (0.3, 0.3, 0.3, 1.2, 1.7, 1.9),  # inside one cube
        (-3.3, -1.0, -4.9, 3.1, 4.2, 0.7),  # across several
        (-2, -2, -2, 2, 2, 2),  # along the borders of cubes
        (-10, -10, -10, 10, 10, 10),  # everything
        (8, 8, 8, 9, 9, 9),  # outside
        (0.0001, 0.0001, 0.0001, 0.0002, 0.0002, 0.0002),  # nothing in it
    ],
)
def test_a_box_gives_exactly_its_points(
    cloud: tuple[Points, np.ndarray, np.ndarray], numbers: tuple[float, ...]
) -> None:
    stored, places, colours = cloud
    single = places.astype(np.float32).astype(np.float64)
    inside = ((single >= numbers[:3]) & (single < numbers[3:])).all(axis=1)

    found = stored.in_box(Box.of(numbers))

    np.testing.assert_array_equal(in_order(*found), in_order(places[inside], colours[inside]))


def test_each_cube_holds_the_points_of_one_place(
    cloud: tuple[Points, np.ndarray, np.ndarray],
) -> None:
    seen = [np.unique(np.floor(places / CUBE), axis=0) for places, _ in cloud[0].each_cube()]

    assert all(len(cube) == 1 for cube in seen)
    assert len(np.unique(np.concatenate(seen), axis=0)) == len(seen)


def test_only_the_cubes_that_touch_a_box_are_read(
    cloud: tuple[Points, np.ndarray, np.ndarray],
) -> None:
    boxes = [Box.of([-3.3, -1, -4.9, -2.1, 0.5, -4.1]), Box.of([-2.5, -1, -4.5, 0, 0, -4])]

    found = cloud[0].each_cube(boxes)

    cubes = [tuple(np.floor(places[0] / CUBE).astype(int).tolist()) for places, _ in found]
    # The second box ends at 0 and at -4 and holds no place on the border.
    assert sorted(cubes) == [(-2, -1, -3), (-2, 0, -3), (-1, -1, -3)]


def test_colours_in_16_bits_and_none(tmp_path: Path) -> None:
    places = np.array([[0.5, 0.5, 0.5]])
    deep = np.array([[65535, 0, 32896]])
    (tmp_path / "a").mkdir()
    path = scans.write(tmp_path / "deep.ply", scans.columns(places, deep, colour_kind="ushort"))
    written = points.write(tmp_path / "a", path, ingest.check_scan(path), NO_TURN)
    assert next(written.each_cube())[1].tolist() == [[255, 0, 128]]

    (tmp_path / "b").mkdir()
    path = scans.write(tmp_path / "grey.ply", scans.columns(places))
    written = points.write(tmp_path / "b", path, ingest.check_scan(path), NO_TURN)
    assert next(written.each_cube())[1].tolist() == [[128, 128, 128]]


def test_another_scan_is_refused_before_anything_is_written(
    tmp_path: Path, files: tuple[Path, Path]
) -> None:
    other = scene.write_scan(tmp_path / "other.ply", not_finite=1)

    with pytest.raises(InputError, match=r"1,034,612 points.*1,034,611.*frame --write"):
        blueprint.make(Building.read(scene.FOLDER), other, files[1], tmp_path / "out")

    assert not (tmp_path / "out").exists()


def test_a_blueprint_of_another_frame_is_refused(
    tmp_path: Path, house: Path, files: tuple[Path, Path]
) -> None:
    blueprint.make(Building.read(house), *files, tmp_path / "out", with_pictures=False)
    made = blueprint.read(Building.read(house), tmp_path / "out")
    stamp = json.loads(made.stamp.read_text())
    assert stamp["frame"] == {"front": 44.3, "origin": [200.0, -100.0, 50.0]}
    assert stamp["scan"]["points"] == stamp["points"] == len(scene.points())
    assert stamp["model"]["name"] == "house.glb"

    file = house / "building.toml"
    file.write_text(file.read_text().replace("origin = [200.0", "origin = [200.1"))

    with pytest.raises(LidarTo3dError, match=r"another frame.*python -m rebuild blueprint --scan"):
        blueprint.read(Building.read(house), tmp_path / "out")


def test_a_missing_blueprint_is_explained(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="python -m rebuild blueprint --scan"):
        blueprint.read(Building.read(scene.FOLDER), tmp_path)


def test_an_interrupted_run_leaves_nothing_that_looks_complete(
    tmp_path: Path, files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    building = Building.read(scene.FOLDER)

    def interrupted(*_: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(blueprint, "write_stamp", interrupted)
    with pytest.raises(KeyboardInterrupt):
        blueprint.make(building, *files, tmp_path / "out", with_pictures=False)

    assert not list((tmp_path / "out").iterdir())
    monkeypatch.undo()

    # An earlier blueprint stays as it was.
    blueprint.make(building, *files, tmp_path / "out", with_pictures=False)
    before = blueprint.read(building, tmp_path / "out").stamp.stat().st_mtime_ns
    monkeypatch.setattr(blueprint, "write_stamp", interrupted)
    with pytest.raises(KeyboardInterrupt):
        blueprint.make(building, *files, tmp_path / "out", with_pictures=False)
    assert blueprint.read(building, tmp_path / "out").stamp.stat().st_mtime_ns == before
    assert [path.name for path in (tmp_path / "out").iterdir()] == ["blueprint"]
