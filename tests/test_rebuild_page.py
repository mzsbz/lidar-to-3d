"""The page on which the user reviews a rebuild, made with empty pictures instead of Blender's."""

import json
import re
import shutil
from collections.abc import Sequence
from dataclasses import replace
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from PIL import Image
from rebuild_church import built_house

from lidar_to_3d import LidarTo3dError
from rebuild import blueprint, checks, drawings, page
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.building import CHURCH, Building
from rebuild.checks import Pictures, RegionResult, Report, State, ThinResult
from rebuild.drawings import Shot
from rebuild.page import Mark
from rebuild.parts import Action, Entry, Facing, PartsList, Region, Seen, read_reasons
from rebuild.surface import Solid, Surface
from rebuild.thin import ThinSurface
from rebuild.views import Side, View
from rebuild.volumes import Volumes


class Page(HTMLParser):
    """The elements of a page with their attributes, and the text of each by id."""

    def __init__(self, file: Path) -> None:
        super().__init__()
        self.folder = file.parent
        self.elements: list[tuple[str, dict[str, str]]] = []
        self.source = file.read_text()
        self.text = ""
        self.feed(self.source)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, {key: value or "" for key, value in attrs}))

    def handle_data(self, data: str) -> None:
        self.text += data

    def all(self, tag: str) -> list[dict[str, str]]:
        return [attributes for found, attributes in self.elements if found == tag]

    @property
    def numbers(self) -> list[dict[str, str]]:
        return [a for a in self.all("a") if a.get("class", "").startswith("number")]

    def part(self, start: str, end: str) -> str:
        """The source from one piece of it to the next other one."""
        begin = self.source.index(start)
        return self.source[begin : self.source.index(end, begin)]

    def row(self, number: int) -> str:
        return self.part(f'<tr id="entry-{number}"', "</tr>")

    def view(self, name: str) -> str:
        return self.part(f'<figure id="view-{name}"', "</figure>")


def blank(_: Path, shots: Sequence[Shot]) -> str:
    """Stands in for Blender."""
    for shot in shots:
        shot.path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", shot.camera.size, (120, 90, 60, 200)).save(shot.path)
    return "CPU"


@pytest.fixture(autouse=True)
def without_blender(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(drawings, "render", blank)


@pytest.fixture(scope="module")
def ready(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A building and its output folder, all but the page."""
    folder = tmp_path_factory.mktemp("ready")
    house = Path(shutil.copytree(scene.FOLDER, folder / "house"))
    building, out = Building.read(house), folder / "out"
    scan, model = scene.write_scan(folder / "s.ply"), scene.write_model(folder / "m.glb")
    made = blueprint.make(building, scan, model, out, with_pictures=False)
    (made.folder / "views").mkdir()
    report = checks.examine(
        PartsList.read(building.parts),
        Volumes.read(building.volumes),
        read_reasons(building.reasons),
        churches.church(built_house()),
        [scene.points().astype(np.float32)],
    )
    report.write(out / "checks.json")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(drawings, "render", blank)
        Pictures(out).draw(building, made)
    return folder


@pytest.fixture
def made(ready: Path, tmp_path: Path) -> Path:
    """The same for a test that changes something, and without a page."""
    ignore = shutil.ignore_patterns("page")
    return Path(shutil.copytree(ready, tmp_path / "made", ignore=ignore))


def write(folder: Path) -> Page:
    options = ["--building", str(folder / "house"), "--out", str(folder / "out")]
    assert main(["page", *options]) == 0
    return Page(folder / "out" / "page" / "index.html")


@pytest.fixture(scope="module")
def shown(ready: Path) -> Page:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(drawings, "render", blank)
        return write(ready)


QUESTION = "Are these <two> bells? I would build both."
CLOSE_VIEW = """
[[view]]
name = "windows"
side = "right"
region = "nave"
box = [2.9, 0.5, 1.0, 3.6, 8.0, 3.0]
scale = 100
"""


def ask(folder: Path, number: int, question: str, more: str = "") -> None:
    """Give an entry of the list a question."""
    file = folder / "house" / "parts.toml"
    head = f"number = {number}\n"
    assert head in file.read_text()
    text = file.read_text().replace(head, f'{head}question = "{question}"\n{more}')
    file.write_text(text)


# --- the questions


def card(shown: Page, number: int) -> str:
    return shown.part(f'<article class="card" id="question-{number}"', "</article>")


def test_the_page_begins_with_the_questions(made: Path) -> None:
    ask(made, 2, QUESTION)
    ask(made, 5, "Shall the tree stay out? I would leave it out.")

    shown = write(made)

    assert '<main>\n<section id="questions">\n<h2>Please decide</h2>' in shown.source
    assert shown.source.count('<article class="card"') == 2
    assert '<a href="#questions">' in shown.part("<nav>", "</nav>")
    bells, tree = card(shown, 2), card(shown, 5)
    assert '<a href="#entry-2">' in bells and "Bells" in bells
    assert "Are these &lt;two&gt; bells? I would build both." in bells
    assert "Build" in bells and "Left out" not in bells
    assert "Left out" in tree and "Tree" in tree
    for number, found in ((2, bells), (5, tree)):
        assert f'src="pictures/question-{number}.jpg"' in found
        assert (shown.folder / "pictures" / f"question-{number}.jpg").is_file()
        assert "<rect" in found
    assert '<a href="#question-2">' in shown.row(2)


def test_without_a_question_there_is_no_section(shown: Page) -> None:
    assert "Please decide" not in shown.text
    assert "#question" not in shown.source


def look(places: list[Box], *things: scene.Surface, **choice: object) -> page.Look:
    entry = Entry(1, "Thing", Region.FRONT, Action.BUILD, Seen.SEEN, places)
    entry = replace(entry, question="Is it one?", **choice)  # pyright: ignore[reportArgumentType]
    joined = scene.join(list(things or [WALL]))
    surface = Surface(joined.vertices, joined.triangles)
    return page.choose_look(entry, Box.of([-10, -10, -1, 10, 10, 12]), Solid(surface))


BELL = Box.of([-0.3, -0.3, 4.7, 0.3, 0.3, 5.3])
WALL = scene.slab((-3, 1, 0, 3, 1.2, 8), cells=1)


def test_the_picture_is_taken_from_the_side_that_shows_the_place() -> None:
    sign = Box.of([-0.5, 0.95, 4, 0.5, 1.0, 5])

    found = look([sign], WALL)

    view = found.view
    assert view.side is Side.FRONT
    assert not found.is_cut
    # In the middle, with at least 2.5 m around it, and all of it in the picture.
    np.testing.assert_allclose(view.pixels(sign.middle), np.array(view.size) / 2, atol=1)
    assert min(view.metres) >= 2.5
    assert view.box.lower[1] == -10


def test_a_thing_inside_a_chamber_is_seen_from_inside() -> None:
    chamber = scene.slab((-2, -2, 2, 2, 2, 8), cells=1)

    found = look([BELL], chamber, scene.ball((0, 0, 5), 0.3))

    assert found.is_cut
    view = found.view
    near = view.for_blender()["position"] @ view.side.outwards
    bell = max(BELL.lower @ view.side.outwards, BELL.upper @ view.side.outwards)
    assert bell < near < 2  # between the bell and the chamber's wall


def test_what_stands_in_front_is_cut_away() -> None:
    """Something hides half of the place from the front, and the wall hides it from the back."""
    sign = Box.of([-0.5, 0.95, 4, 0.5, 1.0, 5])
    leaves = scene.slab((-0.6, -5, 3, 0, -4.8, 6), cells=1)

    found = look([sign], WALL, leaves)

    assert found.view.side is Side.FRONT and found.is_cut
    assert found.view.box.lower[1] > -4.8


def test_the_place_that_is_seen_best_is_shown_and_its_neighbour_framed() -> None:
    front = Box.of([-0.5, 0.95, 4, 0.5, 1.0, 5])
    neighbour = Box.of([0.8, 0.95, 4, 1.4, 1.0, 5])
    behind_wood = Box.of([-9, 0.95, 4, -8, 1.0, 5])
    wood = scene.slab((-9.8, 0.5, 3, -7, 0.6, 6), cells=1)
    back = scene.slab((-9.8, 1.1, 3, -7, 1.2, 6), cells=1)

    found = look([behind_wood, front, neighbour], WALL, wood, back)

    assert found.view.box.holds(front.middle[None])[0]
    assert found.places == [front, neighbour]


def test_a_side_and_a_box_can_be_chosen() -> None:
    box = Box.of([-4, -4, 3, 4, 4, 7])

    assert look([BELL], question_side=Side.TOP).view.side is Side.TOP
    found = look([BELL], question_side=Side.LEFT, question_box=box)
    assert (found.view.side, found.view.box) == (Side.LEFT, box)
    assert found.is_cut  # it starts inside of what there is, and the page says so
    whole = Box.of([-10, -10, 3, 10, 10, 7])
    assert not look([BELL], question_side=Side.LEFT, question_box=whole).is_cut


# --- close pictures


@pytest.fixture
def close(made: Path) -> Page:
    """With a close view of the windows on the right."""
    file = made / "house" / "building.toml"
    file.write_text(file.read_text().replace("[[section]]", f"{CLOSE_VIEW}\n[[section]]", 1))
    return write(made)


def test_a_close_picture_takes_the_numbers_from_the_whole_side(close: Page) -> None:
    assert close.view("windows").count('href="#entry-4"') == 5
    assert "(4)" not in close.view("windows")  # it starts behind the tree
    assert 'href="#entry-4"' not in close.view("right")
    assert {a["href"] for a in close.numbers} == {
        f"#entry-{number}" for number in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11)
    }


def test_what_no_close_picture_shows_stays_on_the_whole_side(close: Page) -> None:
    assert close.view("top").count('href="#entry-2"') == 2
    assert 'href="#entry-5"' in close.view("right")


def test_close_pictures_stand_under_their_region(close: Page) -> None:
    assert '<a href="#region-nave">Nave</a>' in close.part("<nav", "</header>")
    region = close.part('<h3 id="region-nave">Nave</h3>', "</section>")
    assert 'id="view-windows"' in region and 'id="view-right"' not in region
    assert "<span>Close pictures:</span>" in close.source
    assert "region-towers" not in close.source  # it has no close picture


# --- it needs nothing else


def test_every_address_is_in_the_folder_or_the_credit(shown: Page, tmp_path: Path) -> None:
    copy = Path(shutil.copytree(shown.folder, tmp_path / "elsewhere"))
    ids = {a["id"] for _, a in shown.elements if "id" in a}
    used = set()
    for _, attributes in shown.elements:
        for name in ("src", "href", "srcset", "data", "poster", "action"):
            address = attributes.get(name)
            if address is None or address == "https://example.org/scan":
                continue
            if address.startswith("#"):
                assert address[1:] in ids
            else:
                assert not address.startswith(("/", "http", "file", "..", "data:"))
                assert (copy / address).is_file()
                used.add(address)
    # Nothing in the style is fetched either, and no picture lies there unused.
    assert "url(" not in shown.source and "@import" not in shown.source
    assert not shown.all("script") and not shown.all("link")
    files = {str(f.relative_to(copy)) for f in copy.rglob("*") if f.is_file()}
    assert files == used | {"index.html"}


def test_the_pictures_can_be_opened(shown: Page) -> None:
    pictures = shown.all("img")
    assert len(pictures) == 5 + 2 * 4
    for picture in pictures:
        with Image.open(shown.folder / picture["src"]) as opened:
            assert opened.format == "JPEG" and opened.width >= 480
        assert picture["alt"]


# --- numbers and list


def test_every_entry_is_in_the_list_and_on_a_picture(shown: Page) -> None:
    numbers = {1, 2, 3, 4, 5, 6, 7, 8, 10, 11}
    rows = [a["id"] for a in shown.all("tr") if "id" in a]
    assert rows == [f"entry-{number}" for number in sorted(numbers)]
    assert {a["href"] for a in shown.numbers} == {f"#entry-{number}" for number in numbers}


def test_a_number_leads_to_its_entry(shown: Page) -> None:
    for number in re.findall(r'<a class="number[^>]*href="#entry-(\d+)"[^>]*>\(?(\d+)\)?</a>',
                             shown.source):  # fmt: skip
        assert number[0] == number[1]
        assert f'<th scope="row">{number[0]}</th>' in shown.row(int(number[0]))


def test_the_window_behind_the_tree_is_marked_as_hidden(shown: Page) -> None:
    number = r'<a class="number ([^"]*)" href="#entry-4"[^>]*>([^<]*)<'
    right = re.findall(number, shown.view("right"))
    assert sorted(right) == [("seen", "4")] * 4 + [("seen hidden", "(4)")]
    for name in ("front", "back", "left", "top"):
        assert 'href="#entry-4"' not in shown.view(name)
    assert "Right</a>" in shown.row(4) and "(hidden)" not in shown.row(4)


def test_the_bells_are_seen_from_above_and_hidden_nowhere(shown: Page) -> None:
    """The raised front hides them from the front, and another view shows them."""
    assert 'href="#entry-2"' not in shown.view("front")
    assert shown.view("top").count('href="#entry-2"') == 2
    assert "hidden" not in shown.row(2)


def test_a_number_stands_on_its_place(shown: Page) -> None:
    """The conductor from the front: its middle in a box of 14 by 7 metres."""
    place = r'href="#entry-3"[^>]*style="left:([\d.]+)%;top:([\d.]+)%'
    found = re.search(place, shown.view("front"))
    assert found is not None
    assert float(found[1]) == pytest.approx(100 * (7 - 3.03) / 14, abs=0.1)
    assert float(found[2]) == pytest.approx(100 * (6.5 - 2.5) / 7, abs=0.1)


def test_the_list_says_everything(shown: Page) -> None:
    row = shown.row(4)
    for text in (
        "Windows on the right side",
        "Nave",
        ">5<",
        "The tree hides the third",
        "Seen",
        "OK",
    ):
        assert text in row
    assert "Left out" in shown.row(5) and 'class="tag left-out"' in shown.row(5)
    assert "Partly seen" in shown.row(3) and 'class="tag partly-seen"' in shown.row(3)
    assert "Invented" in shown.row(10) and 'class="tag invented"' in shown.row(10)
    assert "tag" not in shown.row(4)


def test_text_is_shown_as_it_is_written(shown: Page) -> None:
    assert "no door &lt;at all&gt; &amp; no handle" in shown.row(10)
    assert "The scan shows no door <at all> & no handle" in shown.text


def labels(source: str) -> list[tuple[float, float, float]]:
    """The middle and the width of each number of a view, in pixels."""
    size = re.search(r'class="picture" style="width:(\d+)px;height:(\d+)px', source)
    assert size is not None
    found = re.findall(r"left:([\d.]+)%;top:([\d.]+)%;width:([\d.]+)px", source)
    width, height = float(size[1]) / 100, float(size[2]) / 100
    return [(float(x) * width, float(y) * height, float(w)) for x, y, w in found]


def assert_apart(found: list[tuple[float, float, float]]) -> None:
    for i, (x, y, w) in enumerate(found):
        for other_x, other_y, other_w in found[:i]:
            assert abs(x - other_x) >= (w + other_w) / 2 or abs(y - other_y) >= 26


@pytest.mark.parametrize("name", ["front", "back", "left", "right", "top"])
def test_numbers_do_not_cover_each_other(shown: Page, name: str) -> None:
    found = labels(shown.view(name))
    assert len(found) >= 3
    assert_apart(found)


def test_a_crowd_of_numbers_is_spread_out_with_lines() -> None:
    view = View("front", Side.FRONT, Box.of([0, 0, 0, 10, 10, 5]), 100)
    where = np.random.default_rng(0).uniform(0, 60, (60, 2))
    marks = [
        Mark(
            Entry(
                100 + i, "Bolt", Region.FRONT, Action.BUILD, Seen.SEEN, [Box.of([0, 0, 0, 1, 1, 1])]
            ),
            (float(x), float(y)),
            i % 3 == 0,
        )
        for i, (x, y) in enumerate(where)
    ]

    found = page.arrange(view, marks)

    assert len(found) == 60
    width, height = page.shown_size(view)
    assert_apart([(label.x, label.y, label.width) for label in found])
    for label in found:
        assert label.width / 2 <= label.x <= width - label.width / 2
        assert 13 <= label.y <= height - 13
    assert page._numbered(view, found).count("<line") == sum(label.is_moved for label in found) > 30


def test_an_entry_that_no_view_shows_is_refused(
    made: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = made / "house" / "building.toml"
    file.write_text(file.read_text().replace("12.0, 6.5]", "12.0, 4.5]"))

    assert main(["page", "--building", str(made / "house"), "--out", str(made / "out")]) == 1

    error = capsys.readouterr().err
    assert "2 Bells" in error and "[[view]]" in error
    assert not (made / "out" / "page").exists()


# --- pairs and checks


def test_scan_and_rebuild_are_side_by_side_for_every_camera(shown: Page) -> None:
    for camera in ("front", "street"):
        for look in ("colour", "grey"):
            pair = shown.part(f'<img src="pictures/camera-{camera}-scan-{look}.jpg"', "</div>")
            assert f'src="pictures/camera-{camera}-rebuild-{look}.jpg"' in pair


def test_a_narrow_screen(shown: Page) -> None:
    """What can be said without a browser. The widths themselves were measured in one."""
    assert {"name": "viewport", "content": "width=device-width, initial-scale=1"} in shown.all(
        "meta"
    )
    style = shown.part("<style>", "</style>")
    everywhere, narrow = style.split("@media (max-width: 760px)")
    assert ".frame { overflow-x: auto;" in everywhere
    assert "grid-template-columns: 1fr 1fr;" in everywhere
    assert ".pair, .cards { grid-template-columns: 1fr; }" in narrow
    # Nothing but the pictures with numbers, which lie in a frame, has a fixed width.
    for tag, attributes in shown.elements:
        if "width" in attributes.get("style", ""):
            assert (tag == "div" and attributes["class"] == "picture") or tag == "a"
    assert shown.source.count('<div class="frame"') == shown.source.count('<div class="picture"')


def saved(folder: Path) -> tuple[Path, Report]:
    file = folder / "out" / "checks.json"
    return file, Report.read(file)


def test_failures_with_and_without_a_reason(made: Path) -> None:
    file, report = saved(made)
    report.regions[2] = RegionResult(
        Region.NAVE, State.FAILED, 1234, 0.012, 0.71, "a tree hides this wall"
    )
    report.regions[3] = RegionResult(Region.REAR_WING, State.FAILED, 99, 0.3, 0.5)
    report.entries[0] = checks.EntryResult(1, State.FAILED, ["missing: <nothing>"])
    report.strays.append(checks.StrayPart("Weather vane", 12))
    report.write(file)

    shown = write(made)

    distance = shown.part("<h3>Distance to the scan</h3>", "<h3>Parts list</h3>")
    nave = distance[distance.index("Nave") : distance.index("Rear wing")]
    for text in ("Failed", "1.2 cm", "71%", "1,234", "a tree hides this wall"):
        assert text in nave
    assert "Open" not in nave
    assert "Open: no reason yet" in distance[distance.index("Rear wing") :]
    entries = shown.part("<h3>Parts list</h3>", "<h3>Thinly")
    assert "missing: &lt;nothing&gt;" in entries and "Weather vane" in entries
    assert entries.count("Open: no reason yet") == 2
    assert "Failures in the checks without a reason: 3." in shown.text


def test_a_small_thin_surface_is_listed_apart(made: Path) -> None:
    file, report = saved(made)
    reach = {"x": [0.0, 0.8], "y": [0.0, 0.2]}
    report.thin[:] = [
        ThinResult(ThinSurface(1, Region.FRONT, Facing.UP, 9, 8, reach), State.FAILED),
        ThinResult(ThinSurface(3, Region.NAVE, Facing.LEFT, 4, 4, reach), State.SMALL),
    ]
    report.write(file)

    shown = write(made)

    thin = shown.part("<h3>Thinly", "</section>")
    failed, small = thin.split("<details>")
    assert "8 of 9" in failed and "Open: no reason yet" in failed
    assert "Lightning conductor" not in failed
    assert "Small ones of fewer than 5 squares, not judged: 1" in small
    assert "Lightning conductor" in small and "4 of 4" in small and "Open" not in small


def test_a_list_that_changed_after_the_check_is_refused(
    made: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file, report = saved(made)
    report.entries.pop()
    report.write(file)

    assert main(["page", "--building", str(made / "house"), "--out", str(made / "out")]) == 1
    assert "python -m rebuild check" in capsys.readouterr().err


def test_a_list_that_nobody_reviewed_yet(made: Path) -> None:
    file = made / "house" / "parts.toml"
    file.write_text(file.read_text().replace("reviewed = 2026-12-25\n", ""))

    assert "has not been reviewed yet" in write(made).text


# --- credit and limits


def test_the_credit(shown: Page) -> None:
    footer = shown.part("<footer>", "</footer>")
    assert "Ada Example and Ben Example" in footer
    assert '<a href="https://example.org/scan">https://example.org/scan</a>' in footer
    assert "CC BY 4.0" in footer
    assert "The scan was changed: It was turned, moved and made into a surface." in footer


def test_the_credit_of_the_church() -> None:
    credit = page._credit(Building.read(CHURCH))
    for text in ("Paiva, Cogima, Dezen-Kempter and Carvalho", "CC BY 4.0", "was changed"):
        assert text in credit
    assert 'href="https://doi.org/10.5281/zenodo.2609498"' in credit


def test_the_church_has_its_standard_views_and_fixed_cameras() -> None:
    church = Building.read(CHURCH)
    whole = [view for view in church.views if view.region is None]
    assert [view.side for view in whole] == list(Side)
    assert {view.region for view in church.views} == {None, *Region}
    from_the_sides = [camera for camera in church.cameras if isinstance(camera, View)]
    assert [camera.side for camera in from_the_sides] == list(Side)
    others = [camera.name for camera in church.cameras if camera not in from_the_sides]
    assert others == ["air-front-left", "air-back-right", "street"]


def sparse(path: Path, size: int) -> None:
    with path.open("wb") as file:
        file.truncate(size)


@pytest.mark.parametrize(
    ("files", "size", "message"),
    [
        (257, 10, "257 files, and 256 is the most"),
        (1, 33 * 2**20, r"0\.jpg of the page would have 33 MiB, and 32 MiB is the most"),
        (3, 22 * 2**20, "66 MiB in all, and 64 MiB is the most"),
    ],
)
def test_a_page_that_could_not_be_published(
    tmp_path: Path, files: int, size: int, message: str
) -> None:
    for i in range(files):
        sparse(tmp_path / f"{i}.jpg", size)

    with pytest.raises(LidarTo3dError, match=message):
        page.check_limits(tmp_path)


def test_a_page_at_the_limits(tmp_path: Path) -> None:
    for i in range(256):
        sparse(tmp_path / f"{i}.jpg", 32 * 2**20 if i < 2 else 0)

    page.check_limits(tmp_path)


def test_a_refused_page_leaves_the_earlier_one(
    made: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    earlier = write(made)
    monkeypatch.setattr(page, "MOST_FILES", 3)

    assert main(["page", "--building", str(made / "house"), "--out", str(made / "out")]) == 1

    assert "and 3 is the most" in capsys.readouterr().err
    assert (made / "out" / "page" / "index.html").read_text() == earlier.source
    assert json.loads((made / "out" / "checks.json").read_text())
    assert not [f for f in (made / "out").iterdir() if "unfinished" in f.name]
