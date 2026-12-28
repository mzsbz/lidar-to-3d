"""The scan at full detail: no point is lost, and a box gives exactly the points in it."""

import json
import re
import shutil
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
import scans

from lidar_to_3d import InputError, LidarTo3dError, ingest
from rebuild import blueprint, points
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.building import Building, Frame
from rebuild.heights import Heights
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


# --- heights of the ground. The ground of these scans reaches from (-7, -6) to (7, 12).

CAR = (4.0, -4.0, 6.0, -1.0)  # x and y of the ground that it hides


def slope(places: np.ndarray) -> np.ndarray:
    """Rises to the back, and rolls a little from left to right."""
    return -0.5 + 0.03 * places[:, 1] + 0.05 * np.sin(places[:, 0] / 3)


def ground(density: int = 900) -> np.ndarray:
    """So many points on each square metre of the slope."""
    flat = np.random.default_rng(1).uniform((-7, -6), (7, 12), (density * 14 * 18, 2))
    return np.column_stack([flat, slope(flat)])


def within(places: np.ndarray, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    x, y = places[:, 0], places[:, 1]
    return (x > x0) & (x < x1) & (y > y0) & (y < y1)


def scanned(house: Path, out: Path, places: np.ndarray) -> None:
    """A blueprint with these points and nothing else."""
    building = Building.read(house)
    path = scans.write(
        house / "ground.ply", scans.columns(scene.to_scan(places)), "binary_little_endian"
    )
    (out / "blueprint").mkdir(parents=True)
    points.write(out / "blueprint", path, ingest.check_scan(path), building.frame)
    stamp = {"frame": building.frame.record()}
    (out / "blueprint" / "stamp.json").write_text(json.dumps(stamp))


def listed(house: Path, name: str, action: str, place: Sequence[float]) -> None:
    """One more entry on the parts list of the house."""
    with (house / "parts.toml").open("a") as file:
        file.write(
            f'\n[[part]]\nnumber = 12\nname = "{name}"\nregion = "surroundings"\n'
            f'action = "{action}"\nseen = "seen"\nplaces = [{list(place)}]\n'
        )


def run_heights(house: Path, out: Path, *options: object) -> int:
    return main(["heights", "--building", str(house), "--out", str(out), *map(str, options)])


def nodes(table: Heights) -> tuple[np.ndarray, np.ndarray]:
    """The places with a height, one a row, and those without."""
    is_known = np.isfinite(table.metres).ravel()
    return table.places[is_known], table.places[~is_known]


def assert_on_the_slope(table: Heights) -> None:
    known, _ = nodes(table)
    found = table.metres[np.isfinite(table.metres)]
    assert np.abs(found - slope(known)).max() < 0.005


def test_heights_of_a_slope(tmp_path: Path, house: Path) -> None:
    scanned(house, tmp_path / "out", ground())

    assert run_heights(house, tmp_path / "out") == 0

    table = Heights.read(tmp_path / "out" / "heights.toml")
    assert table.spacing == 0.5
    known, _ = nodes(table)
    assert len(known) == 29 * 37  # every half metre, and both borders
    assert_on_the_slope(table)


def test_heights_under_a_car_stay_empty(tmp_path: Path, house: Path) -> None:
    places = ground()
    places = places[~within(places, *CAR)]
    x0, y0, x1, y1 = CAR
    # Its underside is 12 cm above the ground, and the box of its entry ends a little outside.
    body = np.random.default_rng(2).uniform((x0, y0, 0), (x1, y1, 1), (20_000, 3))
    body[:, 2] = np.where(body[:, 2] < 0.5, slope(body) + 0.12, 1.2)
    listed(house, "Car", "leave out", (x0 - 0.1, y0 - 0.1, -1.0, x1 + 0.1, y1 + 0.1, 1.4))
    scanned(house, tmp_path / "out", np.concatenate([places, body]))

    assert run_heights(house, tmp_path / "out") == 0

    table = Heights.read(tmp_path / "out" / "heights.toml")
    _, empty = nodes(table)
    below = table.places[within(table.places, 4.2, -3.8, 5.8, -1.2)]
    assert len(below) == 15
    assert {tuple(place) for place in below.tolist()} <= {tuple(p) for p in empty.tolist()}
    assert within(empty, 3.9, -4.1, 6.1, -0.9).all()  # and only there
    assert_on_the_slope(table)


def test_heights_have_no_mound_at_the_border(tmp_path: Path, house: Path) -> None:
    places = ground()
    places[within(places, 6.75, 4.75, 7.0, 5.25), 2] += 0.3
    scanned(house, tmp_path / "out", places)

    assert run_heights(house, tmp_path / "out") == 0

    table = Heights.read(tmp_path / "out" / "heights.toml")
    _, empty = nodes(table)
    assert empty.tolist() == [[7.0, 5.0]]
    assert_on_the_slope(table)


def test_heights_of_grass(tmp_path: Path, house: Path, capsys: pytest.CaptureFixture[str]) -> None:
    places = ground(3600)  # as dense as the scan of the church. Fewer blades have another middle
    is_grass = within(places, -7, 6, 7, 12)
    blades = np.random.default_rng(3).uniform(-0.03, 0.03, is_grass.sum())
    places[is_grass, 2] += blades
    listed(house, "Lawn", "build", (-7, 6.5, -1, 7, 12, 1))
    scanned(house, tmp_path / "out", places)

    assert run_heights(house, tmp_path / "out") == 0

    assert_on_the_slope(Heights.read(tmp_path / "out" / "heights.toml"))
    said = capsys.readouterr().out
    found = re.search(r"12 Lawn: median ([\d.]+) mm, .*scatter over ([\d.]+) mm", said)
    assert found
    median, scatter = map(float, found.groups())
    assert median == pytest.approx(15, abs=1)  # half of 3 cm to both sides
    assert scatter == pytest.approx(54, abs=2)  # nine tenths of 6 cm


def test_heights_can_leave_out_a_built_thing(
    tmp_path: Path, house: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A raised path is a body of its own, and the ground below it is not seen."""
    places = ground()
    places[within(places, 4, 0, 6, 8), 2] += 0.3
    listed(house, "Path", "build", (3.9, -0.1, -1, 6.1, 8.1, 1))
    scanned(house, tmp_path / "out", places)

    assert run_heights(house, tmp_path / "out", "--without", 12) == 0

    table = Heights.read(tmp_path / "out" / "heights.toml")
    _, empty = nodes(table)
    # Whose half metre lies in the entry's box as a whole.
    assert len(empty) == 3 * 15 == within(empty, 4.1, 0.1, 5.9, 7.9).sum()
    assert_on_the_slope(table)

    with pytest.raises(SystemExit):
        run_heights(house, tmp_path / "out", "--without", 99)
    assert "the parts list has no entry 99" in capsys.readouterr().err


GOOD_EDGE = (-6.5, -5.5, 6.5, -5.5, 6.5, 11.5, -6.5, 11.5)


def test_heights_say_how_much_ground_inside_an_edge_is_not_seen(
    tmp_path: Path, house: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    places = ground()
    places = places[~within(places, *CAR)]
    thin = within(places, 4, 8, 6, 9)
    thin[np.flatnonzero(thin)[::4]] = False  # 9 points stay on each square of 20 cm
    scanned(house, tmp_path / "out", places[~thin])

    assert run_heights(house, tmp_path / "out", "--edge", *GOOD_EDGE) == 0

    said = capsys.readouterr().out
    # 6 of 221 square metres are hidden, and 2 are thin.
    found = re.search(r"Inside the edge: (\d+) m².* ([\d.]+) %.*fewer than 20.* ([\d.]+) %", said)
    assert found
    area, few, none = map(float, found.groups())
    assert area == pytest.approx(221, abs=1)
    assert none == pytest.approx(100 * 6 / 221, abs=0.1)
    # By chance some of the other squares have fewer than 20 of their 36 points.
    assert few == pytest.approx(100 * 8 / 221, abs=0.3)
    assert "Every corner lies on scanned ground." in said


def test_heights_name_a_corner_outside_the_scan(
    tmp_path: Path, house: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scanned(house, tmp_path / "out", ground())
    edge = [*GOOD_EDGE]
    edge[2] = 8.0  # the ground ends at 7

    assert run_heights(house, tmp_path / "out", "--edge", *edge) == 1

    said = capsys.readouterr().out
    assert "Corner 2 (8, -5.5) lies outside: 1.0 m from the nearest scanned ground" in said
    assert len(re.findall("lies outside", said)) == 1


def test_heights_take_the_edge_that_the_volumes_record(
    tmp_path: Path, house: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    scanned(house, tmp_path / "out", ground())
    with (house / "volumes.py").open("a") as file:
        file.write("\nEDGE = [(-6.5, -5.5), (6.5, -5.5), (6.5, 14), (-6.5, 11.5)]\n")

    assert run_heights(house, tmp_path / "out") == 1

    assert "Corner 3 (6.5, 14) lies outside: 2.0 m" in capsys.readouterr().out


@pytest.mark.parametrize("edge", [(0, 0, 1, 0, 1), (0, 0, 1, 0)])
def test_heights_refuse_an_edge_that_is_none(
    tmp_path: Path, house: Path, capsys: pytest.CaptureFixture[str], edge: tuple[float, ...]
) -> None:
    with pytest.raises(SystemExit):
        run_heights(house, tmp_path / "out", "--edge", *edge)
    assert "at least 3 corners" in capsys.readouterr().err


TABLE = """\
# Heights of the ground in millimetres. 3 places every 0.5 m from left to right, and a row for each
# 0.5 m from the front to the back. A dot: the scan has too few points there.
# Made with: python -m rebuild heights --box 1 2 -1 2 2.5 1
spacing = 0.5
first = [1.0, 2.0]
rows = """

ROWS = '''"""
  -20     .   105
    0     3  1250
"""
'''


def test_heights_are_a_text_that_one_can_read(tmp_path: Path) -> None:
    metres = np.array([[-0.02, 0], [np.nan, 0.003], [0.1049, 1.25]])
    table = Heights((1.0, 2.0), 0.5, metres)

    table.write(tmp_path / "ground.toml", "python -m rebuild heights --box 1 2 -1 2 2.5 1")

    assert (tmp_path / "ground.toml").read_text() == TABLE + ROWS
    again = Heights.read(tmp_path / "ground.toml")
    assert (again.first, again.spacing) == ((1.0, 2.0), 0.5)
    np.testing.assert_array_equal(again.metres, [[-0.02, 0], [np.nan, 0.003], [0.105, 1.25]])


@pytest.mark.parametrize(
    ("rows", "problem"),
    [
        ('"""\n1 2\n3\n"""', "row 2 has 1 places, and the first one has 2"),
        ('"""\n1 x\n"""', "'x' is neither a whole number nor a dot"),
        ('"""\n\n"""', "it has no heights"),
    ],
)
def test_damaged_heights_are_refused(tmp_path: Path, rows: str, problem: str) -> None:
    (tmp_path / "ground.toml").write_text(f"spacing = 0.5\nfirst = [0, 0]\nrows = {rows}\n")

    with pytest.raises(LidarTo3dError, match=problem):
        Heights.read(tmp_path / "ground.toml")


def test_heights_between_the_places_and_in_the_holes() -> None:
    x, y = np.meshgrid(np.arange(9) * 0.5, np.arange(7) * 0.5, indexing="ij")
    metres = 0.1 * x + 0.02 * y
    holed = metres.copy()
    holed[3:6, 2:5] = np.nan
    table = Heights((0.0, 0.0), 0.5, holed)

    places = np.array([[0.75, 0.25], [2.0, 1.5], [0.0, 3.0]])

    assert table.at(places)[[0, 2]] == pytest.approx([0.08, 0.06])
    assert np.isnan(table.at(places)[1])
    filled = table.filled()
    # What was measured stays, and a hole in a plane is filled with the plane.
    np.testing.assert_allclose(filled.metres, metres, atol=0.0005)
    np.testing.assert_array_equal(filled.metres[~np.isnan(holed)], metres[~np.isnan(holed)])
