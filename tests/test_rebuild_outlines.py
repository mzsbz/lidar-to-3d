"""Outlines of marks on a wall: the file, the distance to an outline, proposing and looking."""

import re
import shutil
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
from PIL import Image, ImageDraw

from lidar_to_3d import LidarTo3dError
from rebuild import blueprint, drawings, outlines, tracing
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.building import CHURCH, Building
from rebuild.outlines import Mark, Outline, Runs, Wall
from rebuild.parts import PartsList, Seen
from rebuild.views import Side, View

SQUARE = [(1.0, 1.0), (2.0, 1.0), (2.0, 2.0), (1.0, 2.0)]
HOLE = [(1.4, 1.4), (1.6, 1.4), (1.6, 1.6), (1.4, 1.6)]
REPAIR = """
[[outline]]
number = 1
kind = "repair"
entry = 4
place = 3
seen = "seen"
points = [[1, 1], [2, 1], [2, 2], [1, 2]]
"""
CRACK = """
[[outline]]
number = 2
kind = "crack"
entry = 7
seen = "invented"
line = [[0, 0], [0.5, 1], [0.5, 2]]
width = 0.004
"""


@pytest.fixture(scope="module")
def parts() -> PartsList:
    return PartsList.read(scene.FOLDER / "parts.toml")


def read(folder: Path, parts: PartsList, text: str) -> Wall:
    (folder / "right.toml").write_text('side = "right"\n' + text)
    return outlines.read(folder / "right.toml", parts)


def outline(points=SQUARE, holes=(), **values) -> Outline:
    given = {"number": 1, "kind": Mark.REPAIR, "entry": 7, "seen": Seen.SEEN, **values}
    return Outline(points=tuple(points), holes=tuple(map(tuple, holes)), **given)


# --- the file


def test_every_key(tmp_path: Path, parts: PartsList) -> None:
    more = "tone = 0.4\nedge = 0.2\nholes = [[[1.4, 1.4], [1.6, 1.4], [1.6, 1.6], [1.4, 1.6]]]\n"
    wall = read(tmp_path, parts, REPAIR + more + CRACK)

    assert (wall.name, wall.side) == ("right", Side.RIGHT)
    repair, crack = wall.outlines
    assert repair == outline(entry=4, place=3, tone=0.4, edge=0.2, holes=[HOLE])
    assert (crack.number, crack.kind, crack.entry, crack.seen) == (2, "crack", 7, "invented")
    assert crack.line == ((0, 0), (0.5, 1), (0.5, 2))
    assert (crack.width, crack.points, crack.place) == (0.004, (), None)


def test_tone_comes_from_the_number_and_the_edge_has_a_middle_softness(
    tmp_path: Path, parts: PartsList
) -> None:
    text = "".join(REPAIR.replace("number = 1", f"number = {i}") for i in range(1, 9))

    tones = [mark.tone for mark in read(tmp_path, parts, text).outlines]
    again = [mark.tone for mark in read(tmp_path, parts, text).outlines]

    assert tones == again
    assert all(0 <= tone <= 1 for tone in tones)
    assert min(abs(a - b) for i, a in enumerate(tones) for b in tones[:i]) > 0.05
    assert {mark.edge for mark in read(tmp_path, parts, text).outlines} == {0.5}


def test_a_stroke_of_writing_may_be_a_line(tmp_path: Path, parts: PartsList) -> None:
    stroke = CRACK.replace("crack", "writing").replace("0.004", "0.02")

    assert read(tmp_path, parts, stroke).outlines[0].width == 0.02
    assert read(tmp_path, parts, REPAIR.replace("repair", "writing")).outlines[0].points


def test_a_stain_runs_down_unless_the_file_says_across(tmp_path: Path, parts: PartsList) -> None:
    stain = REPAIR.replace("repair", "stain")

    def runs(line: str) -> Runs:
        return read(tmp_path, parts, stain + line).outlines[0].runs

    assert runs("") is Runs.DOWN
    assert runs('runs = "down"\n') is Runs.DOWN
    assert runs('runs = "across"\n') is Runs.ACROSS


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (REPAIR.replace("repair", "stain") + 'runs = "up"\n',
         "outline 1: 'runs' is 'up', and it has to be 'down' or 'across'"),
        (CRACK + 'runs = "across"\n', "outline 2: only a stain has 'runs', and this is a crack"),
        (REPAIR + 'runs = "down"\n', "outline 1: only a stain has 'runs', and this is a repair"),
    ],
)  # fmt: skip
def test_a_direction_that_makes_no_sense(
    tmp_path: Path, parts: PartsList, text: str, message: str
) -> None:
    with pytest.raises(LidarTo3dError) as caught:
        read(tmp_path, parts, text)

    assert message in str(caught.value)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"repair"', '"patch"', "'kind' is 'patch', and it has to be 'repair', 'faded', 'stain'"),
        ("[2, 1], [2, 2], [1, 2]]", "[2, 1]]",
         "'points' has 2 points, and an area needs at least 3"),
        ("[2, 1]", "[2, 1, 3]", "'points' has to be a list of points"),
        ("[2, 1]", "[2, nan]", "'points' has to be a list of points"),
        ("entry = 4", "entry = 12", "the parts list has no entry 12"),
        ("entry = 4", "entry = 5", "entry 5, 'Tree', is left out on the parts list"),
        ("entry = 4\n", "", "'entry' is missing"),
        ("place = 3", "place = 6", "'place' is 6, and entry 4 has 5 places"),
        ("place = 3", "place = 0", "'place' is 0, and entry 4 has 5 places"),
        ("number = 1", "number = 0", "the numbers begin at 1"),
        ('seen = "seen"', 'seen = "yes"', "'seen' is 'yes'"),
        ('seen = "seen"', 'seen = "seen"\ntone = 1.2',
         "'tone' is 1.2, and it has to be from 0 to 1"),
        ('seen = "seen"', 'seen = "seen"\nedge = -1', "'edge' is -1, and it has to be from 0 to 1"),
        ('seen = "seen"', 'seen = "seen"\ncolour = [90, 80, 70]', "'colour' is not a known key"),
        ('"repair"', '"crack"', "a crack is a 'line' with a 'width'"),
        ('seen = "seen"', 'seen = "seen"\nwidth = 0.1', "'width' is not a known key"),
        ('seen = "seen"', 'seen = "seen"\nholes = [[[1.4, 1.4], [1.6, 1.4]]]',
         "'holes' has 2 points, and an area needs at least 3"),
        ('seen = "seen"', 'seen = "seen"\nholes = [[[1.4, 1.4], [2.6, 1.4], [1.6, 1.6]]]',
         "a hole reaches out of its outline"),
        ("[[1, 1], [2, 1], [2, 2], [1, 2]]", "[[1, 1], [1.02, 1], [1.02, 1.01], [1, 1.01]]",
         "it is 2 cm long. Marks below 3 cm belong to the material, which invents such grain"),
    ],
)  # fmt: skip
def test_a_mistake_in_an_outline(
    tmp_path: Path, parts: PartsList, old: str, new: str, message: str
) -> None:
    assert old in REPAIR
    with pytest.raises(LidarTo3dError) as caught:
        read(tmp_path, parts, REPAIR.replace(old, new, 1))

    assert message in str(caught.value)
    assert "right.toml, outline " in str(caught.value)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("width = 0.004\n", "", "'width' is missing"),
        ("width = 0.004", "width = 0", "'width' has to be above zero"),
        ('"crack"', '"repair"', "'points' is missing"),
        ("[[0, 0], [0.5, 1], [0.5, 2]]", "[[0, 0]]",
         "'line' has 1 points, and it needs at least 2"),
        ("[[0, 0], [0.5, 1], [0.5, 2]]", "[[0, 0], [0.01, 0.02]]", "it is 2 cm long"),
        ("width = 0.004", "width = 0.004\nholes = []", "'holes' is not a known key"),
    ],
)  # fmt: skip
def test_a_mistake_in_a_line(
    tmp_path: Path, parts: PartsList, old: str, new: str, message: str
) -> None:
    assert old in CRACK
    with pytest.raises(LidarTo3dError, match=r"right.toml, outline 2: ") as caught:
        read(tmp_path, parts, CRACK.replace(old, new, 1))

    assert message in str(caught.value)


def test_a_place_has_one_mark_of_how_clearly_it_is_seen(tmp_path: Path, parts: PartsList) -> None:
    other = REPAIR.replace("number = 1", "number = 2")
    assert len(read(tmp_path, parts, REPAIR + other).outlines) == 2
    invented = other.replace('"seen"', '"invented"')

    with pytest.raises(LidarTo3dError, match=r"outline 2: .*place 3 of entry 4 .*outline 1"):
        read(tmp_path, parts, REPAIR + invented)

    # Another place, or none, is another thing.
    assert read(tmp_path, parts, REPAIR + invented.replace("place = 3", "place = 2")).outlines
    assert read(tmp_path, parts, REPAIR + invented.replace("place = 3\n", "")).outlines


def test_a_number_is_used_once(tmp_path: Path, parts: PartsList) -> None:
    with pytest.raises(LidarTo3dError, match="two outlines have the number 1"):
        read(tmp_path, parts, REPAIR + REPAIR)


def test_a_proposal_has_no_entry_yet(tmp_path: Path, parts: PartsList) -> None:
    text = REPAIR.replace("entry = 4\nplace = 3\n", "")
    (tmp_path / "right.toml").write_text('side = "right"\n' + text)

    (mark,) = outlines.read(tmp_path / "right.toml", parts, is_proposal=True).outlines

    assert mark.entry is None


def test_the_walls_of_a_building(tmp_path: Path, parts: PartsList) -> None:
    building = Building.read(scene.FOLDER)

    walls = outlines.read_all(building.outlines, parts)

    assert list(walls) == ["right"]
    assert walls["right"].side is Side.RIGHT
    assert outlines.read_all(tmp_path / "nothing", parts) == {}


def test_the_outlines_of_the_church_are_valid() -> None:
    building = Building.read(CHURCH)

    outlines.read_all(building.outlines, PartsList.read(building.parts))


# --- the distance


def plain_distance(mark: Outline, place: np.ndarray) -> float:
    """How far inside, worked out one edge after the other."""
    loops = [np.array(loop) for loop in (mark.points, *mark.holes)]
    nearest, crossings = np.inf, 0
    for loop in loops:
        for a, b in zip(loop, np.roll(loop, -1, axis=0), strict=True):
            share = np.clip((place - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            nearest = min(nearest, float(np.linalg.norm(a + share * (b - a) - place)))
            if (a[1] > place[1]) != (b[1] > place[1]):
                crossings += place[0] < a[0] + (place[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
    return nearest if crossings % 2 else -nearest


def ragged(seed: int, middle: tuple[float, float], count: int, radius: float) -> np.ndarray:
    turns = np.arange(count) / count * 2 * np.pi
    away = radius * np.random.default_rng(seed).uniform(0.6, 1, count)
    return np.array(middle) + np.column_stack([np.cos(turns), np.sin(turns)]) * away[:, None]


def test_the_distance_to_a_square_with_a_hole() -> None:
    places = np.array([[1.2, 1.5], [1.5, 1.5], [0.9, 1.5], [1.0, 1.5], [1.35, 1.5], [2.03, 2.04]])

    found = outline(holes=[HOLE]).inside(places)

    # In the hole it does not belong to the repair.
    assert found.tolist() == pytest.approx([0.2, -0.1, -0.1, 0, 0.05, -0.05])


def test_the_distance_equals_a_plain_calculation() -> None:
    mark = outline(ragged(1, (3, 2), 60, 0.8).tolist(), [ragged(2, (3, 2), 20, 0.3).tolist()])
    places = np.random.default_rng(3).uniform((2, 1), (4, 3), (500, 2))

    expected = [plain_distance(mark, place) for place in places]

    assert min(expected) < 0 < max(expected)
    np.testing.assert_allclose(mark.inside(places), expected, atol=1e-12)


def test_the_distance_to_a_line() -> None:
    crack = outline((), line=((0, 0), (0, 1), (1, 1)), width=0.02, kind=Mark.CRACK)

    found = crack.inside(np.array([[0, 0.5], [0.005, 0.5], [0.5, 1.03], [0, -0.05]]))

    assert found.tolist() == pytest.approx([0.01, 0.005, -0.02, -0.04])


def test_the_nearest_of_several_outlines() -> None:
    marks = [
        outline(number=1),
        outline([(x + 1.05, y) for x, y in SQUARE], number=2),
        outline(ragged(4, (9, 9), 30, 0.5).tolist(), number=3),
    ]
    places = np.array([[1.95, 1.5], [2.04, 1.5], [5.0, 5.0], [9.0, 9.0], [3.12, 1.5]])

    depth, which = outlines.nearest(marks, places, reach=0.1)

    assert which.tolist() == [0, 1, -1, 2, 1]
    assert depth[[0, 1, 4]].tolist() == pytest.approx([0.05, -0.01, -0.07])
    assert depth[2] == -np.inf  # too far from all of them
    assert depth[3] > 0.2


def test_without_outlines_nothing_is_near() -> None:
    depth, which = outlines.nearest([], np.zeros((3, 2)), reach=0.1)

    assert depth.tolist() == [-np.inf] * 3
    assert which.tolist() == [-1] * 3


# --- proposing

RED, GREY = (186, 104, 78), (146, 138, 133)
WALL = View("wall", Side.RIGHT, Box.of([2.9, 1, 0, 3.1, 5, 3]), 200)
BAND = [(1, 1.0), (5, 1.4), (5, 1.75), (1, 1.35)]  # across the whole picture


def red_wall(view: View = WALL) -> Image.Image:
    """Its tone changes slowly from place to place, and every pixel is a little different."""
    width, height = view.size
    x, y = np.meshgrid(np.linspace(0, 1, width), np.linspace(0, 1, height))
    slow = 0.5 * np.sin(5 * x + 1) + 0.5 * np.cos(4 * y + 2 * x)
    colours = np.array(RED) * (1 + slow[..., None] * np.array([0.10, 0.03, -0.06]))
    colours += np.random.default_rng(5).normal(0, 4, colours.shape)
    return Image.fromarray(colours.clip(0, 255).astype(np.uint8))


def painted(picture: Image.Image, loop, colour, view: View = WALL) -> Image.Image:
    pixels = view.pixels(view.side.deep(np.array(loop)))
    ImageDraw.Draw(picture).polygon([tuple(pixel) for pixel in pixels], fill=colour)
    return picture


def far_from(loop, points: np.ndarray) -> float:
    """The largest distance between points and the line of a loop."""
    return float(np.abs(outline(loop).inside(points)).max())


def test_a_grey_repair_on_a_red_wall() -> None:
    (band,) = tracing.propose(painted(red_wall(), BAND, GREY), WALL)

    assert band.kind is Mark.REPAIR
    assert far_from(BAND, np.array(band.points)) < 0.01
    # And the other way round: nowhere does the band reach farther than its proposal.
    along = np.linspace(0, 1, 300)[:, None]
    for start, end in ((BAND[0], BAND[1]), (BAND[3], BAND[2])):
        places = np.array(start) + along * np.subtract(end, start)
        assert np.abs(outline(band.points).inside(places)).max() < 0.01
    assert band.inside == pytest.approx(GREY, abs=3)
    assert band.around == pytest.approx(RED, abs=20)


def test_a_part_that_is_only_darker_is_not_proposed() -> None:
    picture = np.array(red_wall()) / 255
    light = np.where(picture <= 0.04045, picture / 12.92, ((picture + 0.055) / 1.055) ** 2.4)
    light[200:420, 300:600] *= 0.4  # in the shade: the same hue with less light
    dark = np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)

    assert tracing.propose(Image.fromarray((dark * 255).astype(np.uint8)), WALL) == []


def test_a_repair_around_a_piece_of_the_wall() -> None:
    whole = [(2, 0.8), (4, 0.8), (4, 2.4), (2, 2.4)]
    hole = [(2.6, 1.3), (3.4, 1.3), (3.4, 1.9), (2.6, 1.9)]
    red = red_wall()
    picture = painted(red.copy(), whole, GREY)
    is_hole = painted(Image.new("L", red.size), hole, 255)
    picture.paste(red, mask=is_hole)

    (found,) = tracing.propose(picture, WALL)

    assert far_from(whole, np.array(found.points)) < 0.01
    (inner,) = found.holes
    assert far_from(hole, np.array(inner)) < 0.01


def test_a_repair_that_is_larger_than_the_wall_around_it() -> None:
    loop = [(1, 0.6), (4.4, 0.6), (4.4, 3), (1, 3)]

    (found,) = tracing.propose(painted(red_wall(), loop, GREY), WALL)

    assert far_from(loop, np.array(found.points)) < 0.01


def test_a_wall_that_the_scan_does_not_show_everywhere() -> None:
    picture = painted(red_wall(), BAND, GREY).convert("RGBA")
    picture.paste((0, 0, 0, 0), (0, 0, 250, 200))

    (band,) = tracing.propose(picture, WALL)

    assert far_from(BAND, np.array(band.points)) < 0.01


@pytest.mark.parametrize("side", list(Side))
def test_from_a_pixel_to_its_place_and_back(side: Side) -> None:
    view = View("any", side, Box.of([-3, 2, 1, 4, 9, 6]), 100)
    pixels = np.array([[0, 0], [130, 40], [299.5, 410]])

    points = view.places(pixels)

    np.testing.assert_allclose(view.pixels(side.deep(points)), pixels, atol=1e-9)
    # The upper left corner, in the building's own coordinates.
    corner = {
        "front": (-3, 6), "back": (4, 6), "left": (9, 6), "right": (2, 6), "top": (-3, 9),
    }  # fmt: skip
    assert points[0].tolist() == pytest.approx(corner[side])


def test_a_proposal_can_be_read_back(tmp_path: Path, parts: PartsList) -> None:
    proposals = tracing.propose(painted(red_wall(), BAND, GREY), WALL)

    tracing.write(tmp_path / "proposal.toml", Side.RIGHT, proposals)

    wall = outlines.read(tmp_path / "proposal.toml", parts, is_proposal=True)
    assert wall.side is Side.RIGHT
    (band,) = wall.outlines
    assert (band.number, band.kind, band.seen, band.entry) == (1, "repair", "seen", None)
    np.testing.assert_allclose(band.points, proposals[0].points, atol=0.0005)
    # Until somebody has said what it is, it is no outline of the building.
    with pytest.raises(LidarTo3dError, match="'entry' is missing"):
        outlines.read(tmp_path / "proposal.toml", parts)


# --- looking


def test_a_known_corner_is_on_its_pixel() -> None:
    corner = (2.5, 2.0)
    mark = outline([corner, (3.5, 2.0), (3.5, 1.2)])
    scan = red_wall()

    drawn = tracing.draw(scan, WALL, [mark])

    width, height = WALL.size
    assert drawn.size == (2 * width + tracing.GAP, height)
    left = np.array(drawn)[:, :width]
    right = np.array(drawn)[:, width + tracing.GAP :]
    np.testing.assert_array_equal(left, np.array(scan))  # the scan alone
    changed = np.stack(np.nonzero((right != left).any(axis=2)))[::-1].T
    pixel = WALL.pixels(Side.RIGHT.deep(np.array(corner)))
    assert np.linalg.norm(changed - pixel, axis=1).min() <= 2
    # Nothing is drawn beyond the corner, except its line.
    assert changed[:, 0].min() == pytest.approx(pixel[0], abs=3)
    assert changed[:, 1].min() == pytest.approx(pixel[1], abs=3)


def test_every_number_is_drawn() -> None:
    marks = [outline(number=1), outline((), line=((3, 1), (4, 2)), width=0.01, kind=Mark.CRACK)]
    without = np.array(tracing.draw(red_wall(), WALL, []))

    for mark in marks:
        lines = tracing.draw(red_wall(), WALL, [mark], with_numbers=False)
        numbers = tracing.draw(red_wall(), WALL, [mark])
        assert (np.array(lines) != without).any()
        assert (np.array(lines) != np.array(numbers)).any()


def test_the_box_to_look_at_is_around_the_outlines(parts: PartsList) -> None:
    """A little larger, and as deep as the places of their entries on this side."""
    marks = (outline(entry=4, place=1), outline([(4, 2), (5, 2), (5, 3)], number=2, entry=7))

    box = tracing.box_around(Wall("right", Side.RIGHT, marks), parts)

    assert box.numbers == pytest.approx([-3.3, 0.8, 0.8, 3.36, 5.2, 3.2])

    # The same number stands for a thing on the other side of the house as well.
    bells = Wall("left", Side.LEFT, (outline(entry=2),))
    assert tracing.box_around(bells, parts).numbers[::3] == pytest.approx([-2.1, -0.9])


@pytest.mark.parametrize("marks", [(), (outline(entry=None),)])
def test_a_box_is_needed_when_nothing_says_how_deep(
    parts: PartsList, marks: tuple[Outline, ...]
) -> None:
    with pytest.raises(LidarTo3dError, match="--box"):
        tracing.box_around(Wall("right", Side.RIGHT, marks), parts)


# --- the commands, with Blender


@pytest.fixture(scope="module")
def ready(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An output folder with a blueprint, and its house beside it."""
    folder = tmp_path_factory.mktemp("house")
    building = Building.read(Path(shutil.copytree(scene.FOLDER, folder / "house")))
    model = scene.write_model(folder / "house.glb")
    scan = scene.write_scan(folder / "house.ply")
    made = blueprint.make(building, scan, model, folder / "out", with_pictures=False)
    drawings.write_scan_file(model, building.frame, made.scan_file)
    return folder


@pytest.mark.blender
def test_the_command_that_proposes(
    ready: Path, parts: PartsList, capsys: pytest.CaptureFixture[str]
) -> None:
    where = ["--building", str(ready / "house"), "--out", str(ready / "out")]
    recorded = ready / "house" / "outlines" / "right.toml"
    before = recorded.read_bytes()
    box = ["2.9", "0.5", "0.5", "3.3", "7.9", "3.5"]

    assert main(["trace", *where, "--side", "right", "--box", *box]) == 0

    printed = capsys.readouterr().out
    assert "5 outlines" in printed
    assert re.search(
        r"^1\. repair, 0\.\d\d x 1\.\d\d m, .* around it \(235, 225, 200\)$", printed, re.M
    )
    assert recorded.read_bytes() == before
    assert [path.name for path in recorded.parent.iterdir()] == ["right.toml"]
    (proposed,) = (ready / "out" / "outlines").glob("*.toml")
    assert proposed.with_suffix(".png").is_file()
    wall = outlines.read(proposed, parts, is_proposal=True)
    # The five windows, which have another colour than the wall.
    found = sorted([*mark.box[0], *mark.box[1]] for mark in wall.outlines)
    expected = [[y0, z0, y1, z1] for _, y0, z0, _, y1, z1 in scene.WINDOWS]
    np.testing.assert_allclose(found, expected, atol=0.01)

    # A proposal can be drawn again after it was corrected.
    proposed.with_suffix(".png").unlink()
    assert main(["outlines", str(proposed), *where, "--box", *box]) == 0
    assert proposed.with_suffix(".png").is_file()


@pytest.mark.blender
def test_the_command_that_draws(ready: Path, capsys: pytest.CaptureFixture[str]) -> None:
    where = ["--building", str(ready / "house"), "--out", str(ready / "out")]
    recorded = ready / "house" / "outlines" / "right.toml"

    assert main(["outlines", str(recorded), *where]) == 0

    target = ready / "out" / "outlines" / "right.png"
    width, height = Image.open(target).size
    assert width == 2 * 1600 + tracing.GAP
    assert str(target) in capsys.readouterr().out
    picture = np.array(Image.open(target))
    assert (picture[:, :1600] != picture[:, 1600 + tracing.GAP :]).any()
    assert (picture[height // 2, 5] < 250).any()  # the wall is there
