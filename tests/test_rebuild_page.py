"""The page on which the user reviews a rebuild, made with empty pictures instead of Blender's."""

import json
import re
import shutil
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
import rebuild_pages as pages
import rebuild_scene as scene
from PIL import Image
from rebuild_pages import QUESTION, Page, ask, blank, write

from lidar_to_3d import LidarTo3dError
from rebuild import checks, drawings, page
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.building import CHURCH, Building
from rebuild.checks import RegionResult, Report, RoomResult, State, ThingResult, ThinResult
from rebuild.page import LARGE, SMALL, Label, Layout, Mark
from rebuild.parts import Action, Entry, Facing, Region, Seen
from rebuild.surface import Solid, Surface
from rebuild.thin import ThinSurface
from rebuild.views import Side, View


@pytest.fixture(autouse=True)
def without_blender(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(drawings, "render", blank)


@pytest.fixture(scope="module")
def ready(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A building and its output folder, all but the page."""
    return pages.prepare(tmp_path_factory.mktemp("ready"))


@pytest.fixture
def made(ready: Path, tmp_path: Path) -> Path:
    """The same for a test that changes something, and without a page."""
    ignore = shutil.ignore_patterns("page")
    return Path(shutil.copytree(ready, tmp_path / "made", ignore=ignore))


@pytest.fixture(scope="module")
def shown(ready: Path) -> Page:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(drawings, "render", blank)
        return write(ready)


# --- the questions


def card(shown: Page, number: int) -> str:
    return shown.part(f'<article class="card item" id="question-{number}"', "</article>")


def test_the_page_begins_with_the_questions(made: Path) -> None:
    ask(made, 2, QUESTION)
    ask(made, 5, "Shall the tree stay out? I would leave it out.")

    shown = write(made)

    assert '<main>\n<section class="step" id="decide"' in shown.source
    assert shown.source.count('<article class="card item"') == 2
    assert shown.part("<nav", "</nav>").index("#decide") < shown.part("<nav", "</nav>").index(
        "#front"
    )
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
    assert 'id="decide"' not in shown.source and 'href="#decide"' not in shown.source
    assert 'href="#question' not in shown.source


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


# --- what changed since an earlier list


def change(shown: Page, number: int) -> str:
    return shown.part(f'<article class="card item" id="change-{number}"', "</article>")


def test_the_page_begins_with_the_changes_in_order(made: Path) -> None:
    ask(made, 10, QUESTION)
    earlier = pages.earlier(made)

    shown = write(made, earlier)

    assert '<main>\n<section class="step" id="changes"' in shown.source
    assert re.findall(r'id="change-(\d+)"', shown.source) == ["11", "5", "3", "4", "2"]
    links = re.findall(r'<a href="#(\w+)">', shown.part("<nav", "</nav>"))
    assert links[:3] == ["changes", "decide", "front"]
    for number, what in ((11, "New"), (5, "Now left out"), (3, "Changed"), (4, "Changed")):
        assert f">{what}</strong>" in change(shown, number)
        assert "<rect" in change(shown, number)
        assert (shown.folder / "pictures" / f"change-{number}.jpg").is_file()
    assert '<a href="#change-3">See what changed</a>' in shown.row(3)
    assert "See what changed" not in shown.row(1)


def test_a_card_says_what_the_list_said_before_and_says_now(made: Path) -> None:
    shown = write(made, pages.earlier(made))

    renamed = change(shown, 3)
    before, now = renamed.index("Cable &lt;old&gt;"), renamed.index("No note")
    assert "A cable" in renamed[before:now]
    assert "Partly seen" not in renamed  # that is as it was
    tree = change(shown, 5)
    assert tree.index("Build") < tree.rindex("Left out")
    moved = change(shown, 4)
    assert "Only the measured place or size was corrected" in moved and "Before" not in moved
    assert "Before" not in change(shown, 11)
    assert "Seen" in change(shown, 11)


def test_a_settled_question_keeps_the_picture_that_was_chosen_for_it(made: Path) -> None:
    earlier = pages.earlier(made)
    text = earlier.read_text()
    assert text.count("\nquestion = ") == 1
    earlier.write_text(text.replace("\nquestion = ", '\nquestion_side = "left"\nquestion = '))

    assert "Seen from the left" in change(write(made, earlier), 2)


def test_the_page_names_both_lists_and_what_changed(made: Path) -> None:
    earlier = pages.earlier(made)

    shown = write(made, earlier)

    (body,) = shown.all("body")
    assert body["data-since"] == sha256(earlier.read_bytes()).hexdigest()[:8]
    changed = {a["id"]: a.get("data-changed") for a in shown.all("section") if "data-region" in a}
    assert changed == {
        "front": None,
        "towers": "2",
        "nave": "3 4",
        "rear_wing": "11",
        "surroundings": "5",
    }


def test_what_is_gone_from_the_list_has_a_card(made: Path) -> None:
    earlier = made / "earlier.toml"
    text = (made / "house" / "parts.toml").read_text()
    lost = text[text.index("[[part]]") :].split("\n\n")[0].replace("number = 1", "number = 9")
    earlier.write_text(text.replace("retired = [9]", "retired = []") + "\n" + lost + "\n")

    shown = write(made, earlier)

    assert re.findall(r'id="change-(\d+)"', shown.source) == ["9"]
    assert "No longer on the list" in change(shown, 9)
    assert 'href="#entry-9"' not in shown.source


def test_without_an_earlier_list_there_are_no_changes(shown: Page) -> None:
    assert 'id="changes"' not in shown.source and "data-since" not in shown.part("<body", ">")
    assert "data-change" not in shown.part("<main>", "</main>")


def test_an_earlier_list_that_cannot_be_read(
    made: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    index = write(made).folder / "index.html"
    before = index.read_text()
    options = ["--building", str(made / "house"), "--out", str(made / "out")]

    assert main(["page", *options, "--since", str(made / "nothing.toml")]) == 1

    assert "nothing.toml" in capsys.readouterr().err
    assert index.read_text() == before


# --- close pictures


@pytest.fixture
def close(made: Path) -> Page:
    """With a close view of the windows on the right."""
    pages.add_close_view(made)
    return write(made)


def figures(shown: Page) -> list[str]:
    return re.findall(r"<figure .*?</figure>", shown.source, re.DOTALL)


def test_a_close_picture_takes_the_numbers_from_the_whole_side(close: Page) -> None:
    assert close.view("windows").count('href="#entry-4"') == 5
    assert "(4)" not in close.view("windows")  # it starts behind the tree
    others = [figure for figure in figures(close) if 'id="view-windows"' not in figure]
    assert others and not any('href="#entry-4"' in figure for figure in others)
    assert {a["href"] for a in close.numbers} == {
        f"#entry-{number}" for number in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11)
    }


def test_what_no_close_picture_shows_stays_on_the_whole_side(close: Page) -> None:
    assert close.whole("towers", "top").count('href="#entry-2"') == 2
    assert 'href="#entry-5"' in close.whole("surroundings", "right")
    nave = close.step("nave")
    assert 'href="#entry-3"' in nave[nave.index('id="whole-nave-front"') :]
    assert nave.index('id="view-windows"') < nave.index('id="whole-nave-')


def test_a_whole_side_shows_only_the_numbers_of_its_region(close: Page) -> None:
    regions = {
        "front": {1, 6, 10},
        "towers": {2},
        "nave": {3, 4, 7, 8},
        "rear_wing": {11},
        "surroundings": {5},
    }
    for region, entries in regions.items():
        found = re.findall(r'class="number [^"]*" href="#entry-(\d+)"', close.step(region))
        assert {int(number) for number in found} == entries
    assert all('class="number ' in figure for figure in figures(close))


# --- the steps


def test_a_step_for_each_part_of_the_review(made: Path) -> None:
    ask(made, 2, QUESTION)

    shown = write(made)

    names = {
        "decide": "Decide",
        "front": "Front",
        "towers": "Towers",
        "nave": "Nave",
        "rear_wing": "Rear wing",
        "surroundings": "Surroundings",
        "compare": "Compare",
        "checks": "Checks",
        "summary": "Summary",
    }
    steps = [a for a in shown.all("section") if a.get("class") == "step"]
    assert [step["id"] for step in steps] == list(names)
    links = re.findall(r'<a href="#(\w+)">([^<]+)</a>', shown.part("<nav", "</nav>"))
    assert dict(links) == names


def test_what_the_page_is_stands_after_the_title(shown: Page) -> None:
    found = re.search(r'</title>\n<meta name="claude:search" content="([^"]+)">', shown.source)
    assert found is not None
    assert "A small house" in found[1] and 2 <= found[1].count(".") <= 3
    assert "Ada" not in found[1]


def test_the_page_names_its_list(made: Path) -> None:
    file = made / "house" / "parts.toml"
    expected = sha256(file.read_bytes()).hexdigest()[:8]

    (body,) = write(made).all("body")
    assert body == {"data-title": "A small house", "data-list": expected}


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
    assert not shown.all("link")
    assert all(not script.get("src") for script in shown.all("script"))
    assert "http" not in shown.part("<script>\n", "</script>")
    files = {str(f.relative_to(copy)) for f in copy.rglob("*") if f.is_file()}
    assert files == used | {"index.html"}


def test_the_pictures_can_be_opened(shown: Page) -> None:
    pictures = shown.all("img")
    assert len({picture["src"] for picture in pictures}) == 5 + 2 * 4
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
    right = re.findall(number, shown.whole("nave", "right"))
    assert sorted(right) == [("seen", "4")] * 4 + [("seen hidden", "(4)")]
    assert len(re.findall(number, shown.source)) == 5  # and in no other picture
    assert "Right, the whole building</a>" in shown.row(4) and "(hidden)" not in shown.row(4)


def test_the_bells_are_seen_from_above_and_hidden_nowhere(shown: Page) -> None:
    """The raised front hides them from the front, and another view shows them."""
    assert "whole-towers-front" not in shown.source
    assert shown.whole("towers", "top").count('href="#entry-2"') == 2
    assert "hidden" not in shown.row(2)


def test_a_number_stands_on_its_place(shown: Page) -> None:
    """The conductor from the front: its middle in a box of 14 by 7 metres."""
    place = r'href="#entry-3"[^>]*style="--x:([\d.]+)%;--y:([\d.]+)%'
    found = re.search(place, shown.whole("nave", "front"))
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


def labels(figure: str, layout: Layout) -> list[tuple[float, float, float]]:
    """The middle and the width of each number of a picture, in pixels."""
    size = re.search(r'class="picture" style="--w:(\d+);--h:(\d+)"', figure)
    assert size is not None
    width, height = int(size[1]), int(size[2])
    if layout is SMALL:
        scale = min(SMALL.widest / width, SMALL.highest / height)
        width, height = width * scale, height * scale
    s = "s" if layout is SMALL else ""
    if layout is SMALL:
        figure = re.sub(r'<a class="number [^"]*\bdot\b[^>]*>', "", figure)
    found = re.findall(rf"--{s}x:([\d.]+)%;--{s}y:([\d.]+)%;--{s}w:([\d.]+)px", figure)
    return [(float(x) * width / 100, float(y) * height / 100, float(w)) for x, y, w in found]


def assert_apart(found: list[tuple[float, float, float]], layout: Layout) -> None:
    for i, (x, y, w) in enumerate(found):
        for other_x, other_y, other_w in found[:i]:
            assert abs(x - other_x) >= (w + other_w) / 2 or (
                abs(y - other_y) >= layout.label_height
            )


@pytest.mark.parametrize("layout", [LARGE, SMALL])
def test_numbers_do_not_cover_each_other(shown: Page, layout: Layout) -> None:
    found = [labels(figure, layout) for figure in figures(shown)]
    dots = shown.source.count(" dot") if layout is SMALL else 0
    assert sum(map(len, found)) == len(shown.numbers) - dots and max(map(len, found)) >= 4
    for places in found:
        assert_apart(places, layout)


def crowd(count: int) -> tuple[View, list[Mark]]:
    """Bolts in a corner of a picture."""
    view = View("front", Side.FRONT, Box.of([0, 0, 0, 10, 10, 5]), 100)
    where = np.random.default_rng(0).uniform(0, 60, (count, 2))
    place = Box.of([0, 0, 0, 1, 1, 1])
    marks = [
        Mark(
            Entry(100 + i, "Bolt", Region.FRONT, Action.BUILD, Seen.SEEN, [place]),
            (float(x), float(y)),
            i % 3 == 0,
        )
        for i, (x, y) in enumerate(where)
    ]
    return view, marks


def assert_inside(found: list[Label], view: View, layout: Layout) -> None:
    width, height = page.shown_size(view, layout)
    half = layout.label_height / 2
    for label in found:
        assert label.width / 2 <= label.x <= width - label.width / 2
        assert half <= label.y <= height - half


def test_a_crowd_of_numbers_is_spread_out_with_lines() -> None:
    view, marks = crowd(60)

    found = page.arrange(view, marks, LARGE)

    assert [label.mark for label in found] == marks
    assert not any(label.is_dot for label in found)
    assert_apart([(label.x, label.y, label.width) for label in found], LARGE)
    assert_inside(found, view, LARGE)
    assert page._lines(found).count("<line") == sum(label.is_moved for label in found) > 30


def test_on_a_phone_a_number_without_room_is_a_dot() -> None:
    view, marks = crowd(30)

    found = page.arrange(view, marks, SMALL)

    numbers = [label for label in found if not label.is_dot]
    assert 3 <= len(numbers) < 30
    assert_apart([(label.x, label.y, label.width) for label in numbers], SMALL)
    assert_inside(numbers, view, SMALL)
    for label in numbers:
        assert np.hypot(label.x - label.at[0], label.y - label.at[1]) <= 40
    # A dot stands on its place, without a line.
    assert all((label.x, label.y) == label.at for label in found if label.is_dot)
    assert page._lines(found).count("<line") == sum(label.is_moved for label in numbers)


def test_every_entry_gets_a_number_before_any_gets_a_second() -> None:
    view, marks = crowd(12)
    same = [replace(mark, entry=marks[0].entry) for mark in marks[:-1]]

    found = page.arrange(view, [*same, marks[-1]], SMALL)

    assert any(label.is_dot for label in found) and not found[-1].is_dot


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
        both = shown.part(f'<article class="item" id="camera-{camera}"', "</article>")
        for look in ("colour", "grey"):
            pair = both[both.index(f'<div class="pair" data-look="{look}"') :]
            pair = pair[: pair.index("</div>")]
            assert f'src="pictures/camera-{camera}-scan-{look}.jpg"' in pair
            assert f'src="pictures/camera-{camera}-rebuild-{look}.jpg"' in pair


def test_what_a_phone_needs(shown: Page) -> None:
    """The widths themselves are tested in a browser."""
    assert {"name": "viewport", "content": "width=device-width, initial-scale=1"} in shown.all(
        "meta"
    )
    # Pictures with numbers say how large they are, and nothing else has a fixed size.
    for tag, attributes in shown.elements:
        assert not re.search(r"(?<![-\w])(width|height):", attributes.get("style", "")), tag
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
    # The short result comes first.
    short = shown.step("checks")
    short = short[: short.index("<h3>")]
    assert "without a reason: 3." in short and "Nave: failed, median 1.2 cm" in short


def test_a_failed_thing_is_shown_with_its_median(made: Path) -> None:
    file, report = saved(made)
    report.things[:] = [
        ThingResult(4, "Window <1>", State.FAILED, 1500, 0.0135, 0.61, "it stood open"),
        ThingResult(2, "Bell 1", State.FAILED, 120, 0.021, 0.4),
        ThingResult(1, "Ledge on the front", State.OK, 9000, 0.002, 0.97),
        ThingResult(3, "Conductor", State.FEW, 7, 0.031, 0.1),
        ThingResult(10, "Door handle", State.INVENTED, 0, None, None),
    ]
    report.write(file)

    shown = write(made)

    things = shown.part("<h3>Distance of each thing</h3>", "<h3>Parts list</h3>")
    first, failed, right, others = things.split("<details>")
    assert "of at\nmost 1 cm" in first and "Failed: 2" in first and "<table>" not in first
    window = failed[: failed.index("Bell 1")]
    for text in ("Windows on the right side", "Window &lt;1&gt;", "1.35 cm", "61%", "1,500"):
        assert text in window
    assert "it stood open" in window and "Open: no reason yet" not in window
    assert "2.10 cm" in failed and failed.count("Open: no reason yet") == 1
    assert "Ledge on the front" in right and "0.20 cm" in right
    assert "not judged: 2" in others and "3.10 cm" in others and "Few points" in others
    assert "Door handle" in others and "Invented" in others
    assert "Failures in the checks without a reason: 1." in shown.text


def test_the_page_shows_how_far_a_reason_reaches(made: Path) -> None:
    file, report = saved(made)
    report.regions[2] = RegionResult(Region.NAVE, State.FAILED, 9, 0.012, 0.7, "a tree", 0.015)
    report.things[:] = [
        ThingResult(4, "Low lawn", State.FAILED, 1500, 0.018, 0.61, "it has grass", 0.025),
        ThingResult(4, "High lawn", State.FAILED, 1500, 0.1, 0.0, "it has grass", 0.025),
    ]
    report.write(file)

    shown = write(made)

    assert "a tree (reaches to 1.5 cm)" in shown.text
    things = shown.part("<h3>Distance of each thing</h3>", "<h3>Parts list</h3>")
    low, high = things[things.index("Low lawn") :].split("High lawn")
    assert "it has grass (reaches to 2.5 cm)" in low and "Open" not in low
    assert "Open: the reason reaches only to 2.5 cm" in high and "it has grass" in high
    assert "Failures in the checks without a reason: 1." in shown.text


def test_a_room_with_a_hole_is_shown_with_its_place(made: Path) -> None:
    file, report = saved(made)
    assert "Closed rooms" not in write(made).text
    report.rooms[:] = [
        RoomResult("hall", Region.NAVE, State.FAILED, 1234, [[1.05, 5.05, 3.95], [3, 3.5, 3.9]]),
        RoomResult("back", Region.REAR_WING, State.OK, 0, []),
    ]
    report.write(file)

    shown = write(made)

    hall, back = shown.part("<h3>Closed rooms</h3>", "</table>").split("Hall")[1].split("Back")
    for text in ("Nave", "Failed", "1,234", "1.05, 5.05, 3.95", "3.00, 3.50, 3.90"):
        assert text in hall
    assert "OK" in back and "Rear wing" in back
    assert "Failures in the checks without a reason: 1." in shown.text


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
    first, failed, small = thin.split("<details>")
    assert "Failed: 1" in first and "<table>" not in first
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
