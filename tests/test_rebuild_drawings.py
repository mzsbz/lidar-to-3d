"""Views and sections are to scale: a place is on the pixel where the calculation puts it."""

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
import scans
from PIL import Image

from lidar_to_3d import InputError, ingest
from rebuild import blueprint, drawings, points
from rebuild.__main__ import main
from rebuild.blueprint import Blueprint
from rebuild.box import Box
from rebuild.building import Building, Frame
from rebuild.drawings import Light, Shot
from rebuild.surface import Surface
from rebuild.views import Axis, Section, Side, View

HOUSE = Box.of([-7, -6, -0.5, 7, 12, 6.5])
BLACK, RED, METRE = (0, 0, 0), (225, 0, 0), (165, 175, 215)
MAGENTA = (255, 0, 255)


def surface(*names: str, moved: tuple[float, float, float] = (0, 0, 0)) -> Surface:
    parts = scene.join([scene.things()[name] for name in names or scene.things()])
    return Surface(parts.vertices + moved, parts.triangles)


def where(path: Path, colour: tuple[int, int, int]) -> np.ndarray:
    """The rows and columns of the pixels with a colour."""
    return np.stack(np.nonzero((np.array(Image.open(path)) == colour).all(axis=2)))


def test_the_outline_of_a_level_section(tmp_path: Path) -> None:
    section = Section("level", Axis.Z, 2.0, HOUSE, 200)

    drawings.draw_section(section, tmp_path / "level.png", scan=surface())

    rows, columns = where(tmp_path / "level.png", BLACK)
    # Between the windows and the conductor, where only the walls are.
    (left, right), _ = section.view.pixels(np.array([[-3, 7.8, 2], [3, 7.8, 2]])).T
    row = int(section.view.pixels(np.array([0, 7.8, 2]))[1])
    in_row = columns[rows == row]
    assert np.ptp(in_row) / 200 == pytest.approx(6, abs=0.01)
    assert [in_row.min(), in_row.max()] == pytest.approx([left, right], abs=2)
    column = int(section.view.pixels(np.array([0, 0, 2]))[0])
    assert np.ptp(rows[columns == column]) / 200 == pytest.approx(8, abs=0.01)


def test_the_outline_of_an_upright_section(tmp_path: Path) -> None:
    section = Section("upright", Axis.X, 0.0, HOUSE, 200)

    drawings.draw_section(section, tmp_path / "upright.png", scan=surface("walls", "roof"))

    rows, columns = where(tmp_path / "upright.png", BLACK)
    assert np.ptp(columns) / 200 == pytest.approx(8, abs=0.01)
    assert np.ptp(rows) / 200 == pytest.approx(6, abs=0.01)
    # The front is on the left, and the raised part above it.
    front, back = section.view.pixels(np.array([[0, 0, 6], [0, 8, 4]]))
    assert [columns.min(), rows.min()] == pytest.approx(front.tolist(), abs=2)
    assert rows[columns == columns.max()].min() == pytest.approx(back[1], abs=2)


def test_the_points_near_the_cut_are_drawn(tmp_path: Path) -> None:
    places = np.array([[1.0, 1.0, 2.004], [2.0, 1.0, 1.996], [3.0, 1.0, 2.006], [4.0, 1.0, 1.994]])
    colours = np.array([[10, 200, 30], [200, 10, 30], [30, 10, 200], [30, 10, 200]])
    path = scans.write(tmp_path / "cloud.ply", scans.columns(places, colours))
    cloud = points.write(tmp_path, path, ingest.check_scan(path), Frame(-90, (0, 0, 0), 4, 0))
    section = Section("points", Axis.Z, 2.0, Box.of([0, 0, 0, 5, 2, 5]), 50)

    drawings.draw_section(section, tmp_path / "points.png", points=cloud)

    for place, colour, is_near in zip(places, colours, [True, True, False, False], strict=True):
        rows, columns = where(tmp_path / "points.png", tuple(colour))
        if is_near:
            assert (columns[0], rows[0]) == tuple(np.floor(section.view.pixels(place)).astype(int))
        else:
            assert not len(rows)


def test_scan_and_rebuild_are_as_far_apart_as_in_reality(tmp_path: Path) -> None:
    section = Section("both", Axis.Z, 2.0, Box.of([-3.5, -0.5, 0, -2, 1.5, 6]), 400)
    rebuild = surface("walls", moved=(0, 0.05, 0))

    drawings.draw_section(section, tmp_path / "both.png", surface("walls"), rebuild=rebuild)

    column = int(section.view.pixels(np.array([-2.5, 0, 2]))[0])
    rows, columns = where(tmp_path / "both.png", BLACK)
    (scanned,) = rows[columns == column]
    rows, columns = where(tmp_path / "both.png", RED)
    (rebuilt,) = rows[columns == column]
    assert (scanned - rebuilt) / 400 == pytest.approx(0.05, abs=0.0026)


@pytest.mark.parametrize("axis", list(Axis))
def test_the_grid_is_at_whole_metres(tmp_path: Path, axis: Axis) -> None:
    section = Section("grid", axis, 0.0, Box.of([-1.5, -2.5, -0.5, 2.5, 3.5, 4.5]), 100)

    drawings.draw_section(section, tmp_path / "grid.png")

    is_metre = (np.array(Image.open(tmp_path / "grid.png")) == METRE).all(axis=2)
    columns = np.nonzero(is_metre.mean(axis=0) > 0.9)[0]
    rows = np.nonzero(is_metre.mean(axis=1) > 0.9)[0]
    # What is on the lower and left border comes 50 pixels before the first line.
    across, up = {Axis.X: (6, 5), Axis.Y: (4, 5), Axis.Z: (4, 6)}[axis]
    assert columns.tolist() == pytest.approx([50 + 100 * i for i in range(across)], abs=1)
    assert rows.tolist() == pytest.approx([50 + 100 * i for i in range(up)], abs=1)


@pytest.mark.parametrize(
    ("side", "pixel", "size"),
    [
        # The place is 1 m right of, 2 m behind and 3 m above the lower corner of the box.
        ("front", (10, 20), (40, 50)),
        ("back", (30, 20), (40, 50)),
        ("left", (40, 20), (60, 50)),
        ("right", (20, 20), (60, 50)),
        ("top", (10, 40), (40, 60)),
    ],
)
def test_the_pixel_of_a_place(side: str, pixel: tuple[int, int], size: tuple[int, int]) -> None:
    view = View("view", Side(side), Box.of([10, 20, 30, 14, 26, 35]), 10)

    assert view.size == size
    assert view.pixels(np.array([11, 22, 33])).tolist() == pytest.approx(pixel)
    # The record leads back from the pixel to the place.
    record = view.record()
    back = np.outer([1, 0], record["right"]) + np.outer([0, 1], record["up"])
    left, top = record["left_top"]
    place = np.array([left + pixel[0] / 10, top - pixel[1] / 10]) @ back
    seen = back.any(axis=0)
    assert place[seen].tolist() == pytest.approx(np.array([11, 22, 33])[seen].tolist())


def test_a_picture_that_is_too_large_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"14,000 x 7,000 pixels.*smaller box or scale"):
        drawings.draw_section(Section("s", Axis.Y, 0, HOUSE, 1000), tmp_path / "large.png")


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory) -> Blueprint:
    folder = tmp_path_factory.mktemp("house")
    scan = scene.write_scan(folder / "house.ply")
    model = scene.write_model(folder / "house.glb")
    return blueprint.make(Building.read(scene.FOLDER), scan, model, folder / "out")


# For each side a corner of the house on its outline, and where the house is seen from it.
CORNERS = {
    "front": ((3, 0, 6), (-1, 1)),
    "back": ((-3, 0.4, 6), (-1, 1)),
    "left": ((-3, 0, 6), (-1, 1)),
    "right": ((3, 0, 6), (1, 1)),
    "top": ((-3, 8, 4), (1, 1)),
}


@pytest.mark.blender
@pytest.mark.parametrize("side", list(Side))
def test_a_corner_is_drawn_where_the_calculation_puts_it(
    made: Blueprint, tmp_path: Path, side: Side
) -> None:
    corner, (right, down) = CORNERS[side]
    # Not in the middle of the picture, so that a mirrored one would show.
    box = Box.of([*np.subtract(corner, (0.7, 0.8, 0.9)), *np.add(corner, (0.5, 0.45, 0.4))])
    view = View("corner", side, box, 200)

    drawings.render(made.scan_file, [Shot(view, Light.GREY, tmp_path / "corner.png")])

    alpha = np.array(Image.open(tmp_path / "corner.png"))[:, :, 3] > 127
    rows, columns = np.nonzero(alpha)
    found = columns.min() if right > 0 else columns.max() + 1, rows.min()
    assert down > 0
    assert found == pytest.approx(view.pixels(np.array(corner)).tolist(), abs=2)


@pytest.mark.blender
@pytest.mark.parametrize("side", list(Side))
def test_the_standard_views_show_the_house(made: Blueprint, side: Side) -> None:
    (view,) = [view for view in Building.read(scene.FOLDER).views if view.side is side]
    assert view.record() in json.loads(made.views_file.read_text())

    colour = np.array(Image.open(made.view(view)))
    grey = np.array(Image.open(made.view(view, Light.GREY)))

    assert colour.shape == grey.shape == (*reversed(view.size), 4)
    # Single pixels on the outline may differ, since the two have different samples.
    assert np.mean((colour[:, :, 3] > 127) != (grey[:, :, 3] > 127)) < 0.001
    shades = grey[grey[:, :, 3] == 255][:, :3].astype(int)
    assert np.ptp(shades, axis=1).max() <= 3  # hardly any colour
    assert np.ptp(shades[:, 0]) > 50
    # The middle of the roof from above, or of the walls, has the scan's own colour.
    place = np.array(
        [1, 5, 4]
        if side is Side.TOP
        else [1, 0, 1]
        if side is Side.FRONT
        else [-1, 8, 2]
        if side is Side.BACK
        else [-3, 6, 2]
        if side is Side.LEFT
        else [3, 0.5, 2]
    )
    across, down = view.pixels(place).astype(int)
    expected = scene.COLOURS["roof" if side is Side.TOP else "walls"]
    assert colour[down, across, :3].tolist() == pytest.approx(expected, abs=6)


@pytest.mark.blender
def test_the_standard_sections_are_there(made: Blueprint) -> None:
    for section in Building.read(scene.FOLDER).sections:
        rows, _ = where(made.section(section), BLACK)
        assert len(rows) > 100


@pytest.mark.blender
def test_pictures_without_a_gpu(
    made: Blueprint, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    view = View("front", Side.FRONT, HOUSE, 20)
    lights = [Light.NONE, Light.GREY]
    shots = [Shot(view, light, tmp_path / f"{light}.png") for light in lights]

    assert drawings.render(made.scan_file, shots) == "CPU"

    for shot in shots:
        picture = np.array(Image.open(shot.path))
        seen = picture[picture[:, :, 3] == 255][:, :3]
        assert len(seen) > 1000
        assert len(np.unique(seen, axis=0)) > 3


@pytest.mark.blender
def test_the_commands_for_any_place(
    made: Blueprint, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = ["--building", str(scene.FOLDER), "--out", str(made.folder.parent)]
    box = ["--box", "-1", "-1", "2", "1", "1", "4"]
    assert main(["build", *out]) == 0

    target = tmp_path / "view.png"
    for of in ("scan", "rebuild"):
        options = ["--side", "front", "--of", of, "--scale", "100", "--to", str(target)]
        assert main(["view", *out, *box, *options]) == 0
        assert Image.open(target).size == (200, 200)
        assert np.array(Image.open(target))[:, :, 3].min() == 255

    assert main(["section", *out, *box, "--axis", "x", "--at", "0", "--of", "both"]) == 0
    printed = capsys.readouterr().out.splitlines()[-1]
    assert printed.endswith("1600 x 1600 pixels, 800 for each metre")
    path = Path(printed.split(": ")[0])
    assert path.parent == made.folder.parent / "drawings"
    # The rebuild lies on the scan here, so its red covers the black.
    assert where(path, RED).size > 0


# --- the scan's own points


@pytest.fixture(scope="module")
def data(tmp_path_factory: pytest.TempPathFactory) -> Blueprint:
    """The blueprint of the house without its pictures, which needs no Blender."""
    folder = tmp_path_factory.mktemp("data")
    scan, model = scene.write_scan(folder / "h.ply"), scene.write_model(folder / "h.glb")
    building = Building.read(scene.FOLDER)
    return blueprint.make(building, scan, model, folder / "out", with_pictures=False)


WALL, WIRE, BEHIND = (235, 225, 200), (40, 40, 40), (30, 160, 60)
# A piece of the front wall, above the ledge and up to its right upper corner.
PIECE = Box.of([1.8, -0.5, 4.8, 3.2, 0.2, 6.2])
IN_BOX = ["--box", *map(str, PIECE.numbers), "--side", "front", "--scale", "250"]


def grid(x: tuple[float, float], z: tuple[float, float], y: float, step: float) -> np.ndarray:
    """Points on an upright sheet that faces the front. They reach to its borders."""
    across, up = (np.linspace(a, b, round((b - a) / step) + 1) for a, b in (x, z))
    places = np.stack(np.meshgrid(across, [y], up), axis=-1).reshape(-1, 3)
    return places


def scanned(folder: Path, made: Blueprint, *things: tuple[np.ndarray, tuple]) -> list[str]:
    """An output folder whose blueprint has these points in place of the house's.

    Returns the options for a view of the piece of wall.
    """
    out = folder / "out"
    shutil.copytree(made.folder, out / blueprint.NAME)
    places = np.concatenate([places for places, _ in things])
    colours = np.concatenate([np.tile(colour, (len(places), 1)) for places, colour in things])
    rows = scans.columns(scene.to_scan(places), colours.astype(np.uint8))
    path = scans.write(folder / "own.ply", rows, "binary_little_endian")
    frame = Building.read(scene.FOLDER).frame
    points.write(out / blueprint.NAME, path, ingest.check_scan(path), frame)
    return ["view", "--building", str(scene.FOLDER), "--out", str(out), *IN_BOX]


def picture(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"))


def is_colour(pixels: np.ndarray, colour: tuple[int, int, int], within: int = 0) -> np.ndarray:
    return (np.abs(pixels.astype(int) - colour) <= within).all(axis=-1)


@pytest.mark.blender
def test_the_points_show_a_wire_that_the_mesh_does_not_have(
    made: Blueprint, tmp_path: Path
) -> None:
    wall = grid((1.8, 3.0), (4.8, 6.0), 0.0, 0.004)
    wire = grid((2.4, 2.404), (4.8, 6.0), -0.1, 0.004)
    options = scanned(tmp_path, made, (wall, WALL), (wire, WIRE))

    assert main([*options, "--points", "--to", str(tmp_path / "points.png")]) == 0
    assert main([*options, "--to", str(tmp_path / "mesh.png")]) == 0

    shown, mesh = (picture(tmp_path / f"{name}.png") for name in ("points", "mesh"))
    is_wire = is_colour(shown, WIRE)
    rows, columns = np.nonzero(is_wire)
    # In every row from the foot of the box to the top of the wall, and only a centimetre wide.
    assert rows.max() == len(shown) - 1 and len(np.unique(rows)) >= 1.2 * 250 - 1
    assert [columns.min(), columns.max()] == pytest.approx([(2.402 - 1.8) * 250] * 2, abs=3)
    at_the_wire = mesh[rows, columns]
    assert is_colour(at_the_wire, WALL, within=8).all()


def test_the_points_behind_a_wall_are_hidden(data: Blueprint, tmp_path: Path) -> None:
    wall = grid((1.8, 3.0), (4.8, 6.0), 0.0, 0.004)
    # As far apart as 0.5 mm and 15 cm, and one of them before the wall in the file.
    near = grid((1.9, 2.2), (5.0, 5.3), 0.0005, 0.004)
    far = grid((1.9, 3.1), (5.0, 6.1), 0.15, 0.004)
    options = scanned(tmp_path, data, (far, BEHIND), (wall, WALL), (near, BEHIND))
    target = tmp_path / "points.png"

    assert main([*options, "--points", "--to", str(target)]) == 0

    shown = picture(target)
    (right, top), _ = View("", Side.FRONT, PIECE, 250).pixels(np.array([[3, 0, 6], [0, 0, 0]]))
    on_the_wall = shown[int(top) + 2 :, : int(right) - 2]
    assert is_colour(on_the_wall, WALL).all()
    # Beside the wall and above it nothing hides them.
    assert is_colour(shown[: int(top) - 2], BEHIND).any()
    assert is_colour(shown[:, int(right) + 2 :], BEHIND).any()


@pytest.mark.blender
def test_the_points_put_a_corner_where_the_mesh_has_it(made: Blueprint, tmp_path: Path) -> None:
    options = scanned(tmp_path, made, (grid((1.8, 3.0), (4.8, 6.0), 0.0, 0.004), WALL))

    assert main([*options, "--points", "--to", str(tmp_path / "points.png")]) == 0
    assert main([*options, "--to", str(tmp_path / "mesh.png")]) == 0

    shown, mesh = (Image.open(tmp_path / f"{name}.png") for name in ("points", "mesh"))
    assert shown.size == mesh.size == (350, 350)
    corners = []
    for is_there in (~is_colour(np.array(shown), MAGENTA), np.array(mesh)[:, :, 3] > 127):
        rows, columns = np.nonzero(is_there)
        corners.append([columns.max() + 1, rows.min()])
    assert corners[0] == pytest.approx(corners[1], abs=0.01 * 250)
    expected = View("", Side.FRONT, PIECE, 250).pixels(np.array([3, 0, 6]))
    assert corners[0] == pytest.approx(expected.tolist(), abs=0.01 * 250)


def test_a_gap_between_the_points_is_magenta(data: Blueprint, tmp_path: Path) -> None:
    """The laser did not get past an iron in front of a white wall."""
    white = (255, 255, 255)
    left = grid((1.8, 2.3), (4.8, 6.0), 0.0, 0.004)
    right = grid((2.34, 3.0), (4.8, 6.0), 0.0, 0.004)
    options = scanned(tmp_path, data, (left, white), (right, white))
    target = tmp_path / "points.png"

    assert main([*options, "--points", "--to", str(target)]) == 0

    shown = picture(target)
    below = shown[60:]  # the wall ends 50 pixels below the upper border
    strip = below[:, round((2.305 - 1.8) * 250) + 1 : round((2.335 - 1.8) * 250) - 1]
    assert strip.size and is_colour(strip, MAGENTA).all()
    assert is_colour(below[:, :120], white).all() and is_colour(below[:, 140:295], white).all()


@pytest.mark.parametrize("side", list(Side))
def test_single_points_are_on_their_pixels(data: Blueprint, tmp_path: Path, side: Side) -> None:
    """From every side, also where one point lies in another cube of the file than the next."""
    places = np.array([[1.95, -0.31, 5.95], [2.05, 0.11, 6.05], [2.9, -0.11, 5.05]])
    colours = [(200, 10, 30), (10, 200, 30), (30, 10, 200)]
    things = zip(places[:, None], colours, strict=True)
    options = scanned(tmp_path, data, *things)
    target = tmp_path / "points.png"

    assert main([*options, "--side", side, "--points", "--to", str(target)]) == 0

    shown = picture(target)
    view = View("", side, PIECE, 250)
    assert shown.shape == (*reversed(view.size), 3)
    for place, colour in zip(places, colours, strict=True):
        rows, columns = np.nonzero(is_colour(shown, colour))
        # Squares of 6 mm, which are 1.5 pixels here.
        assert (len(np.unique(rows)), len(np.unique(columns))) == (2, 2)
        middle = np.array([columns.mean(), rows.mean()]) + 0.5
        assert middle == pytest.approx(view.pixels(place), abs=0.51)


def test_points_are_at_least_one_pixel(data: Blueprint, tmp_path: Path) -> None:
    options = scanned(tmp_path, data, (np.array([[2.5, 0.0, 5.5]]), WIRE))
    target = tmp_path / "points.png"

    assert main([*options, "--scale", "20", "--points", "--to", str(target)]) == 0

    assert np.count_nonzero(is_colour(picture(target), WIRE)) == 1


@pytest.mark.parametrize(
    ("more", "message"),
    [
        (["--of", "rebuild"], "only the scan has points"),
        (["--grey"], "points have no light of their own"),
    ],
)
def test_views_of_points_that_are_refused(
    data: Blueprint,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    more: list[str],
    message: str,
) -> None:
    options = scanned(tmp_path, data, (np.array([[2.5, 0.0, 5.5]]), WIRE))
    target = tmp_path / "points.png"

    with pytest.raises(SystemExit) as caught:
        main([*options, "--points", *more, "--to", str(target)])

    assert caught.value.code == 2
    assert message in capsys.readouterr().err
    assert not target.exists()
