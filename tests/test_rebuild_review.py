"""The review page in a real browser: its steps, the answers and where they are kept."""

import os
import re
import shutil
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import rebuild_pages as pages
from playwright.sync_api import Browser, Page, expect, sync_playwright

from rebuild import drawings

PHONE, DESKTOP = (390, 844), (1280, 800)
LONG = (
    "Is this dark opening above the roof of the rear wing a vent with slats, or a hatch that was "
    "closed, or only a stain on the wall that the scan shows darker than it is in truth? I would "
    "build slats here."
)
STEPS = ["decide", "front", "towers", "nave", "rear_wing", "surroundings"]
STEPS += ["compare", "checks", "summary"]
KEPT = "rebuild-review:A small house"

# Stands in for the database of an artifact. The test says when it arrives and what it holds.
FAKE = """
(() => {
  const fake = { docs: {}, writes: [], refuses: false, waits: false, ended: [] };
  let listener = null;
  const snapshot = (docs, metadata) => ({
    metadata,
    docs: Object.entries(docs).map(([id, data]) => ({
      id, metadata, data: () => Object.freeze({ ...data }),
    })),
  });
  fake.tell = (docs = fake.docs, fromCache = false) =>
    listener && listener(snapshot(docs, { fromCache, hasPendingWrites: false }));
  const write = async (path, change, note) => {
    fake.writes.push(note);
    if (fake.waits) await new Promise((resolve) => fake.ended.push(resolve));
    if (fake.refuses) throw new Error("unavailable");
    change(path.split("/")[1]);
    fake.tell();
  };
  const database = Object.freeze({
    collection: (name) => ({
      onSnapshot(next) {
        if (name !== "answers") throw new Error(name);
        listener = next;
        if (!fake.isSilent) setTimeout(() => fake.tell(), 0);
        return () => {};
      },
    }),
    doc: (path) => ({
      set: (data) => write(path, (id) => (fake.docs[id] = data), ["set", path, data]),
      delete: () => write(path, (id) => delete fake.docs[id], ["delete", path]),
    }),
  });
  fake.arrives = new Promise((resolve) => {
    fake.open = () => resolve(database);
    fake.refuse = () => resolve(null);
  });
  window.fake = fake;
  window.claude = { use: (name) => (name === "db" ? fake.arrives : Promise.resolve(null)) };
})();
"""


@pytest.fixture(scope="module")
def file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The page of the small house with three questions and close pictures of the nave."""
    folder = pages.prepare(tmp_path_factory.mktemp("review"))
    pages.add_close_view(folder)
    pages.ask(folder, 2, pages.QUESTION)
    pages.ask(folder, 3, LONG)
    pages.ask(folder, 5, "Shall the tree stay out? I would leave it out.")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(drawings, "render", pages.blank)
        return pages.write(folder).folder / "index.html"


@pytest.fixture(scope="module")
def changed_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The same house after a correction, with the list from before it."""
    folder = pages.prepare(tmp_path_factory.mktemp("changed"))
    pages.add_close_view(folder)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(drawings, "render", pages.blank)
        return pages.write(folder, pages.earlier(folder)).folder / "index.html"


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        found = playwright.chromium.launch(executable_path=os.environ["PLAYWRIGHT_CHROMIUM"])
        yield found
        found.close()


@dataclass
class Visit:
    """One browser with the page open."""

    page: Page
    errors: list[str] = field(default_factory=list)

    def press(self, name: str) -> None:
        self.page.get_by_role("button", name=name, exact=True).click()

    def step(self, name: str) -> None:
        self.page.locator(f'nav a[href="#{name}"]').click()

    def is_at(self, address: str) -> None:
        expect(self.page).to_have_url(re.compile(rf"#{address}$"))

    @property
    def card(self) -> Any:
        return self.page.locator(".card:visible")

    @property
    def panel(self) -> Any:
        return self.page.get_by_role("dialog")

    def says(self, state: str) -> None:
        expect(self.page.locator(".kept")).to_have_text(state)

    def kept(self) -> dict[str, Any]:
        return self.page.evaluate(f"JSON.parse(localStorage.getItem('{KEPT}')) ?? {{}}")

    def fake(self, script: str) -> Any:
        return self.page.evaluate(f"(() => {{ const fake = window.fake; return {script}; }})()")

    def is_within(self, locator: Any) -> bool:
        box, size = locator.bounding_box(), self.page.viewport_size
        assert box is not None and size is not None
        return box["y"] >= 0 and box["y"] + box["height"] <= size["height"] + 0.5


Open = Callable[..., Visit]


@pytest.fixture
def visit(browser: Browser, file: Path) -> Iterator[Open]:
    """Opens the page. Every test fails if the page reported an error."""
    visits: list[Visit] = []

    def open_page(
        size: tuple[int, int] = PHONE,
        at: str = "",
        script: str = "",
        page: Path = file,
        **options: Any,
    ) -> Visit:
        is_phone = size == PHONE
        context = browser.new_context(
            viewport={"width": size[0], "height": size[1]},
            is_mobile=is_phone,
            has_touch=is_phone,
            offline=True,
            **options,
        )
        if script:
            context.add_init_script(script)
        result = Visit(context.new_page())
        result.page.on("pageerror", lambda error: result.errors.append(str(error)))
        result.page.on(
            "console",
            lambda line: result.errors.append(line.text) if line.type == "error" else None,
        )
        result.page.set_default_timeout(5000)
        visits.append(result)
        result.page.goto(page.as_uri() + at)
        return result

    yield open_page
    for each in visits:
        assert each.errors == []
        each.page.context.close()


both = pytest.mark.parametrize("size", [PHONE, DESKTOP], ids=["phone", "desktop"])


# --- one step at a time


@both
def test_only_the_step_that_was_tapped_is_visible(visit: Open, size: tuple[int, int]) -> None:
    shown = visit(size)
    expect(shown.page.locator(".step:visible")).to_have_id("decide")

    for name in STEPS:
        shown.step(name)

        shown.is_at(name)
        expect(shown.page.locator(".step:visible")).to_have_id(name)
        expect(shown.page.locator("nav a[aria-current]")).to_have_attribute("href", f"#{name}")
        width = shown.page.evaluate("document.documentElement.scrollWidth")
        assert width == size[0]
    assert not shown.page.locator("#list").is_visible()


def test_a_copy_of_the_folder_shows_every_text_and_picture(
    visit: Open, file: Path, tmp_path: Path
) -> None:
    """Without a network, like every visit here."""
    copy = Path(shutil.copytree(file.parent, tmp_path / "elsewhere"))
    shown = visit(page=copy / "index.html", java_script_enabled=False)

    widths = shown.page.evaluate("""async () => {
      const all = [...document.images];
      all.forEach(e => { e.loading = "eager"; });
      await Promise.allSettled(all.map(e => e.decode()));
      return all.map(e => [e.getAttribute("src"), e.naturalWidth]);
    }""")
    assert {address for address, _ in widths} == {
        str(path.relative_to(copy)) for path in copy.rglob("*.jpg")
    }
    assert [address for address, width in widths if width == 0] == []
    for text in (LONG, "The tree hides the third", "Ada Example and Ben Example"):
        expect(shown.page.get_by_text(text).first).to_be_visible()


SCROLLERS = """() => [...document.querySelectorAll("body *")].filter(e => e.checkVisibility()
  && e.scrollWidth > e.clientWidth + 1
  && ["auto", "scroll"].includes(getComputedStyle(e).overflowX)
  && !e.matches("nav, .gallery, .enlarged .frame")).map(e => e.outerHTML.slice(0, 200))"""


@pytest.mark.parametrize("name", STEPS)
def test_on_a_phone_only_the_bar_and_pictures_scroll_sideways(visit: Open, name: str) -> None:
    shown = visit(at=f"#{name}")
    shown.page.evaluate("document.querySelectorAll('details').forEach(e => { e.open = true; })")

    assert shown.page.evaluate("document.documentElement.scrollWidth") == 390
    assert shown.page.evaluate(SCROLLERS) == []


def test_the_bar_stays_at_the_top_and_scrolls_to_the_present_step(visit: Open) -> None:
    shown = visit(at="#summary")

    link = shown.page.locator('nav a[href="#summary"]').bounding_box()
    assert link is not None and link["x"] >= 0 and link["x"] + link["width"] <= 390
    assert link["height"] >= 44
    shown.step("nave")
    shown.page.evaluate("scrollTo(0, 9999)")
    header = shown.page.locator("header").bounding_box()
    assert header is not None and header["y"] == 0


def test_an_address_does_not_push_the_step_under_the_bar(visit: Open) -> None:
    shown = visit()

    shown.page.evaluate("location.hash = 'checks'")

    expect(shown.page.locator(".step:visible")).to_have_id("checks")
    shown.page.wait_for_timeout(200)  # the browser scrolls on its own
    header = shown.page.locator("header").bounding_box()
    heading = shown.page.locator("#checks h2").bounding_box()
    assert header is not None and heading is not None
    assert heading["y"] >= header["height"]


TARGETS = """() => [...document.querySelectorAll("main a, main button, summary, nav a, .panel a,"
  + ".panel button")].filter(e => e.checkVisibility() && !e.closest("[inert]")
  && !e.classList.contains("number")).map(e => [e.textContent, e.getBoundingClientRect()])
  .filter(([, box]) => box.height < 43.5 || box.width < 43.5).map(([text]) => text)"""


@pytest.mark.parametrize("at", [*STEPS, "question-2", "entry-3"])
def test_everything_to_tap_is_large_enough(visit: Open, at: str) -> None:
    """The small numbers are left out: a tap beside them counts, and each has a line below."""
    shown = visit(at=f"#{at}")

    assert shown.page.evaluate(TARGETS) == []


def test_back_returns_to_the_step_before(visit: Open) -> None:
    shown = visit()
    shown.step("towers")
    shown.step("nave")
    shown.press("Next")
    shown.is_at("whole-nave-front")

    shown.page.go_back()

    shown.is_at("towers")
    expect(shown.page.locator(".step:visible")).to_have_id("towers")
    shown.page.go_forward()
    expect(shown.page.locator(".step:visible")).to_have_id("nave")
    expect(shown.page.locator("#whole-nave-front")).to_be_in_viewport(ratio=0.5)


def test_without_script_everything_is_visible(visit: Open) -> None:
    shown = visit(java_script_enabled=False)

    for name in [*STEPS, "list"]:
        assert shown.page.locator(f"#{name}").is_visible()
    assert shown.page.locator(".card:visible").count() == 3
    figures = shown.page.locator("figure.item")
    assert figures.count() > 5
    assert all(figure.is_visible() for figure in figures.all())
    assert shown.page.get_by_role("button").count() == 0
    assert shown.page.evaluate("document.documentElement.scrollWidth") == 390


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("theme", [None, "light", "dark"])
def test_light_and_dark(visit: Open, scheme: str, theme: str | None) -> None:
    shown = visit(color_scheme=scheme)
    if theme:
        shown.page.evaluate(f"document.documentElement.dataset.theme = '{theme}'")

    back, text = shown.page.evaluate(
        "(({backgroundColor, color}) => [backgroundColor, color])(getComputedStyle(document.body))"
    )

    def brightness(colour: str) -> float:
        return sum(map(int, re.findall(r"\d+", colour)[:3])) / 3

    is_dark = (theme or scheme) == "dark"
    assert (brightness(back) < 60, brightness(text) > 200) == (is_dark, is_dark)
    assert (brightness(back) > 230, brightness(text) < 60) == (not is_dark, not is_dark)


# --- the questions


def test_the_next_question_comes_by_itself(visit: Open) -> None:
    shown = visit()
    expect(shown.card).to_have_id("question-2")
    expect(shown.page.locator("#decide .pager")).to_contain_text("1 of 3")

    shown.press("As recommended")

    expect(shown.card).to_have_id("question-3")
    expect(shown.page.locator("#decide .pager")).to_contain_text("2 of 3")
    kept = shown.kept()["question-2"]
    assert (kept["choice"], kept["number"], kept["name"]) == ("recommended", 2, "Bells")
    assert re.fullmatch(r"[0-9a-f]{8}", kept["list"])
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", kept["at"])


def test_something_else_is_written_down(visit: Open) -> None:
    shown = visit()
    shown.press("Something else")
    field = shown.card.get_by_role("textbox")
    expect(field).to_be_focused()

    field.fill("a hatch")
    shown.press("Next")

    expect(shown.card).to_have_id("question-3")
    kept = shown.kept()["question-2"]
    assert (kept["choice"], kept["text"]) == ("other", "a hatch")


@pytest.mark.parametrize("second", ["Something else", "Take back my answer"])
def test_a_quick_second_thought_stays_on_its_question(visit: Open, second: str) -> None:
    shown = visit()
    shown.press("As recommended")
    shown.press(second)

    shown.page.wait_for_timeout(700)  # longer than it waits before the next question

    expect(shown.card).to_have_id("question-2")


def test_a_text_is_kept_after_a_pause(visit: Open) -> None:
    shown = visit()
    shown.press("Something else")

    shown.card.get_by_role("textbox").press_sequentially("slats", delay=20)

    shown.page.wait_for_function(
        f"JSON.parse(localStorage.getItem('{KEPT}'))['question-2'].text === 'slats'"
    )
    expect(shown.card.get_by_role("textbox")).to_be_focused()


def test_all_remaining_recommendations_at_once(visit: Open) -> None:
    shown = visit()
    shown.press("Something else")
    shown.card.get_by_role("textbox").fill("only one bell")

    shown.press("Accept all 2 remaining recommendations")

    expect(shown.page.locator("#decided")).to_contain_text("All 3 questions are answered.")
    choices = {id: answer["choice"] for id, answer in shown.kept().items()}
    assert choices == {
        "question-2": "other",
        "question-3": "recommended",
        "question-5": "recommended",
    }
    assert shown.kept()["question-2"]["text"] == "only one bell"
    expect(shown.page.locator('nav a[href="#decide"]')).to_contain_text("done")

    shown.press("Take these back")

    expect(shown.page.locator("#decided")).to_contain_text("2 of 3 questions are still open.")
    shown.press("Go to the first open one")
    expect(shown.card).to_have_id("question-3")


def test_a_question_fits_on_a_phone(visit: Open) -> None:
    assert len(LONG) >= 200
    shown = visit(at="#question-3")

    everything = [shown.card.locator(".look"), shown.card.locator(".question")]
    everything += shown.page.locator("#decide button:visible").all()
    assert len(everything) == 2 + 5
    assert all(shown.is_within(each) for each in everything)
    assert shown.page.evaluate("document.documentElement.scrollHeight") <= 844
    picture = shown.card.locator(".look").bounding_box()
    assert picture is not None and picture["width"] == 390 and picture["height"] >= 180
    # The buttons stay under the thumb from question to question.
    button = shown.page.get_by_role("button", name="As recommended")
    place = button.bounding_box()
    shown.press("Back")
    assert button.bounding_box() == place
    # Where there is room the picture is as high as it can be, and no higher.
    picture = shown.card.locator(".look").bounding_box()
    natural = shown.card.locator("img").evaluate("e => e.naturalWidth / e.naturalHeight")
    assert picture is not None
    assert picture["width"] / picture["height"] == pytest.approx(natural, rel=0.02)


# --- the pictures of a region


def lines(shown: Visit) -> list[int]:
    found = shown.page.locator(".line:visible .number").all_text_contents()
    return [int(number.strip("()")) for number in found]


def numbers(shown: Visit, picture: str) -> list[int]:
    found = shown.page.locator(f"#{picture} .number").all_text_contents()
    return sorted({int(number.strip("()")) for number in found})


def swipe(shown: Visit, picture: str) -> None:
    """A finger that moves to the left, as single touches."""
    box = shown.page.locator(f"#{picture} .frame").bounding_box()
    assert box is not None
    session = shown.page.context.new_cdp_session(shown.page)

    def touch(kind: str, *points: dict[str, float]) -> None:
        session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": list(points)})
        shown.page.wait_for_timeout(16)

    y = box["y"] + box["height"] / 2
    touch("touchStart", {"x": 340, "y": y})
    for x in range(320, 60, -20):
        touch("touchMove", {"x": x, "y": y})
    touch("touchEnd")


@pytest.mark.parametrize("how", ["swipe", "button", "key"])
def test_the_next_picture_and_its_entries(visit: Open, how: str) -> None:
    shown = visit(at="#nave")
    expect(shown.page.locator("#view-windows")).to_be_in_viewport(ratio=0.9)
    expect(shown.page.locator("#whole-nave-front")).not_to_be_in_viewport()
    assert lines(shown) == [4]

    if how == "swipe":
        swipe(shown, "view-windows")
    elif how == "button":
        shown.press("Next")
    else:
        shown.page.keyboard.press("ArrowRight")

    shown.is_at("whole-nave-front")
    expect(shown.page.locator("#whole-nave-front")).to_be_in_viewport(ratio=0.9)
    expect(shown.page.locator("#view-windows")).not_to_be_in_viewport()
    assert lines(shown) == numbers(shown, "whole-nave-front")
    shown.page.keyboard.press("ArrowLeft")
    expect(shown.page.locator("#view-windows")).to_be_in_viewport(ratio=0.9)


def test_a_picture_fits_first_and_can_be_enlarged(visit: Open) -> None:
    shown = visit(at="#whole-nave-front")
    frame = shown.page.locator("#whole-nave-front .frame")
    sizes = "e => [e.clientWidth, e.scrollWidth, e.firstElementChild.offsetWidth]"
    assert frame.evaluate(sizes) == [390, 390, 390]

    shown.press("Enlarge")

    assert frame.evaluate(sizes) == [390, 1100, 1100]
    assert shown.page.evaluate("document.documentElement.scrollWidth") == 390
    frame.evaluate("e => e.scrollTo(700, 0)")
    assert frame.evaluate("e => e.scrollLeft") == 700
    shown.is_at("whole-nave-front")
    shown.press("Whole picture")
    assert frame.evaluate(sizes) == [390, 390, 390]


@both
@pytest.mark.parametrize("is_enlarged", [False, True])
def test_numbers_do_not_cover_each_other(
    visit: Open, size: tuple[int, int], is_enlarged: bool
) -> None:
    shown = visit(size, at="#front")
    if is_enlarged:
        shown.press("Enlarge")
    boxes = (
        shown.page.locator("#front .item")
        .first.locator(".number")
        .evaluate_all(
            "all => all.map(e => e.getBoundingClientRect()).map(r => [r.x, r.y, r.right, r.bottom])"
        )
    )
    assert len(boxes) >= 3
    for i, (left, top, right, bottom) in enumerate(boxes):
        for other in boxes[:i]:
            apart = left >= other[2] or other[0] >= right or top >= other[3] or other[1] >= bottom
            assert apart


# --- an entry and a region


@both
def test_a_number_opens_its_entry_and_stays_visible(visit: Open, size: tuple[int, int]) -> None:
    shown = visit(size, at="#whole-nave-front")
    number = shown.page.locator('#whole-nave-front .number[href="#entry-3"]')

    number.click()

    for text in ("3 Lightning conductor", "Partly seen", "Build"):
        expect(shown.panel).to_contain_text(text)
    shown.page.wait_for_timeout(500)  # until it has scrolled
    panel, box = shown.panel.bounding_box(), number.bounding_box()
    header = shown.page.locator("header").bounding_box()
    assert panel is not None and box is not None and header is not None
    assert panel["y"] + panel["height"] == pytest.approx(size[1], abs=1)
    beside = box["x"] + box["width"] <= panel["x"]
    assert box["y"] >= header["height"] and (beside or box["y"] + box["height"] <= panel["y"])
    for name in ("Right", "Wrong", "Close"):
        button = shown.panel.get_by_role("button", name=name, exact=True)
        assert shown.is_within(button)
        height = button.bounding_box()
        assert height is not None and height["height"] >= 44


def test_a_tap_beside_a_small_number_counts(visit: Open) -> None:
    shown = visit(at="#view-windows")
    box = shown.page.locator("#view-windows .number").first.bounding_box()
    assert box is not None

    shown.page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] + 10)

    expect(shown.panel).to_contain_text("4 Windows on the right side")


def test_a_dot_opens_its_entry_and_is_a_number_when_enlarged(visit: Open) -> None:
    shown = visit(at="#whole-nave-front")
    number = shown.page.locator('#whole-nave-front .number[href="#entry-3"]')
    number.evaluate("e => e.classList.add('dot')")
    small = number.bounding_box()
    assert small is not None and small["width"] == small["height"] < 15

    shown.press("Enlarge")
    large = number.bounding_box()
    assert large is not None and large["height"] > 20
    shown.press("Whole picture")
    number.click()

    expect(shown.panel).to_contain_text("3 Lightning conductor")


def test_a_wrong_entry(visit: Open) -> None:
    shown = visit(at="#view-windows")
    shown.page.locator(".line", has_text="Windows on the right side").click()
    expect(shown.panel).to_contain_text("The tree hides the third")

    shown.press("Wrong")
    shown.panel.get_by_role("textbox").fill("there are six")
    shown.page.keyboard.press("Escape")

    expect(shown.panel).to_have_count(0)
    shown.is_at("view-windows")
    kept = shown.kept()["entry-4"]
    assert (kept["kind"], kept["number"], kept["name"]) == (
        "entry",
        4,
        "Windows on the right side",
    )
    assert (kept["choice"], kept["text"]) == ("wrong", "there are six")
    expect(shown.page.locator(".line", has_text="Windows on")).to_contain_text("Wrong")


def test_back_closes_the_panel(visit: Open) -> None:
    shown = visit()
    shown.step("nave")
    shown.page.locator(".line").first.click()
    expect(shown.panel).to_be_visible()

    shown.page.go_back()

    expect(shown.panel).to_have_count(0)
    expect(shown.page.locator(".step:visible")).to_have_id("nave")


def test_an_address_of_an_entry_opens_it_on_its_picture(visit: Open) -> None:
    shown = visit(at="#entry-3")

    expect(shown.panel).to_contain_text("Lightning conductor")
    expect(shown.page.locator('.item:not([inert]) .number[href="#entry-3"]')).to_be_visible()


def test_a_region_is_done_with_its_own_decision(visit: Open) -> None:
    shown = visit(at="#rear_wing")
    link = shown.page.locator('nav a[href="#rear_wing"]')
    expect(link).not_to_contain_text("done")

    shown.press("This part is complete")

    expect(link).to_contain_text("done")
    kept = shown.kept()["region-rear_wing"]
    assert (kept["kind"], kept["region"], kept["name"]) == ("region", "rear_wing", "Rear wing")
    assert kept["choice"] == "complete" and "number" not in kept
    shown.press("Something is missing or wrong")
    shown.page.get_by_role("textbox").fill("the drain")
    shown.step("summary")
    kept = shown.kept()["region-rear_wing"]
    assert (kept["choice"], kept["text"]) == ("missing", "the drain")


@both
def test_scan_and_rebuild_fit_on_one_screen(visit: Open, size: tuple[int, int]) -> None:
    shown = visit(size, at="#compare")
    for picture in shown.page.locator("#compare img").all():  # as high as the church's
        picture.evaluate("e => { e.style.aspectRatio = '960 / 942'; }")

    assert all(shown.is_within(e) for e in shown.page.locator("#compare img:visible").all())
    assert all(shown.is_within(e) for e in shown.page.locator("#compare button:visible").all())


def test_colour_or_grey(visit: Open) -> None:
    shown = visit(at="#compare")
    pictures = shown.page.locator("#compare img:visible")
    sources = "all => all.map(e => e.getAttribute('src'))"
    front = [f"pictures/camera-front-{of}-colour.jpg" for of in ("scan", "rebuild")]
    assert pictures.evaluate_all(sources) == front
    top, bottom = (picture.bounding_box() for picture in pictures.all())
    assert top is not None and bottom is not None and bottom["y"] >= top["y"] + top["height"]

    shown.press("Grey")
    shown.press("Next")

    street = [f"pictures/camera-street-{of}-grey.jpg" for of in ("scan", "rebuild")]
    assert pictures.evaluate_all(sources) == street


# --- where the answers are kept

OLD = {"at": "2026-01-01T10:00:00.000Z", "list": "00000000", "text": ""}


def answer(kind: str, number: int, choice: str, **more: str) -> dict[str, Any]:
    return {"kind": kind, "number": number, "name": "Thing", "choice": choice, **OLD, **more}


def test_answers_are_there_after_a_reload(visit: Open) -> None:
    shown = visit()
    shown.press("Something else")
    shown.card.get_by_role("textbox").fill("only one")
    shown.page.reload()  # without a pause: leaving the page keeps the text too

    shown.page.goto(shown.page.url.split("#")[0] + "#question-2")

    expect(shown.page.get_by_role("button", name="Something else")).to_have_attribute(
        "aria-pressed", "true"
    )
    expect(shown.card.get_by_role("textbox")).to_have_value("only one")
    shown.says("Saved only on this device")


def test_a_database_that_comes_late(visit: Open) -> None:
    shown = visit(script=FAKE)
    older = {
        "question-2": answer("question", 2, "other", text="from yesterday"),
        "question-5": answer("question", 5, "other", text="keep the tree"),
    }
    shown.page.evaluate("docs => { window.fake.docs = docs; }", older)
    shown.press("As recommended")
    shown.says("Saved only on this device")

    shown.fake("fake.open()")

    shown.says("Saved")
    held = shown.fake("fake.docs")
    assert held["question-2"]["choice"] == "recommended" and held["question-2"]["text"] == ""
    assert held["question-5"] == older["question-5"]
    writes = shown.fake("fake.writes")
    assert [write[:2] for write in writes] == [["set", "answers/question-2"]]
    assert set(writes[0][2]) == {"kind", "number", "name", "choice", "text", "at", "list"}
    shown.page.goto(shown.page.url.split("#")[0] + "#question-5")
    expect(shown.card.get_by_role("textbox")).to_have_value("keep the tree")
    expect(shown.card).to_contain_text("You answered this for an earlier list.")


def test_an_answer_that_only_the_database_has_is_not_written_again(visit: Open) -> None:
    shown = visit(script=FAKE)
    older = {"entry-4": answer("entry", 4, "right")}
    shown.page.evaluate("docs => { window.fake.docs = docs; window.fake.open(); }", older)

    shown.says("Saved")

    assert shown.fake("fake.writes") == []
    assert shown.kept()["entry-4"]["choice"] == "right"


def test_no_database(visit: Open) -> None:
    shown = visit(script=FAKE)
    shown.press("As recommended")

    shown.fake("fake.refuse()")

    shown.page.wait_for_timeout(100)
    shown.says("Saved only on this device")
    assert shown.kept()["question-2"]["choice"] == "recommended"


def test_a_database_that_refuses_is_tried_again(visit: Open) -> None:
    shown = visit(script=FAKE)
    shown.fake("(fake.refuses = true, fake.open())")
    shown.press("As recommended")

    shown.says("Saved only on this device")
    assert shown.kept()["question-2"]["choice"] == "recommended"
    shown.fake("fake.refuses = false")

    shown.says("Saved")
    assert shown.fake("fake.docs['question-2'].choice") == "recommended"


def test_neither_a_database_nor_a_store_in_the_browser(visit: Open) -> None:
    refuse = """Object.defineProperty(window, "localStorage", {
      get() { throw new DOMException("denied", "SecurityError"); } });"""
    shown = visit(script=refuse)

    shown.press("As recommended")

    shown.says("Not saved")
    expect(shown.card).to_have_id("question-3")
    shown.step("summary")
    expect(shown.page.locator("#summary")).to_contain_text("2 Bells: As recommended")


def test_a_cached_copy_is_shown_and_nothing_is_written_yet(visit: Open) -> None:
    """The copy can be older than what another device wrote since."""
    shown = visit(script=FAKE)
    shown.fake("(fake.isSilent = true, fake.open())")
    shown.press("As recommended")
    shown.page.evaluate(
        "docs => window.fake.tell(docs, true)", {"entry-4": answer("entry", 4, "right")}
    )
    shown.page.wait_for_function(f"localStorage.getItem('{KEPT}').includes('entry-4')")
    assert shown.fake("fake.writes") == []
    shown.says("Saved only on this device")

    newer = answer("question", 2, "other", at="2999-01-01T00:00:00.000Z", text="from the phone")
    shown.page.evaluate("docs => { window.fake.docs = docs; window.fake.tell(); }",
                        {"question-2": newer})  # fmt: skip

    shown.page.goto(shown.page.url.split("#")[0] + "#question-2")
    expect(shown.card.get_by_role("textbox")).to_have_value("from the phone")
    # The answer that only the copy had is written again, never dropped.
    assert [write[1] for write in shown.fake("fake.writes")] == ["answers/entry-4"]


def test_changed_and_taken_back(visit: Open) -> None:
    shown = visit(at="#question-2", script=FAKE)
    shown.fake("fake.open()")
    shown.press("Something else")
    shown.card.get_by_role("textbox").fill("three bells")
    shown.says("Saved")
    shown.page.wait_for_function("window.fake.docs['question-2'].text === 'three bells'")

    shown.press("Take back my answer")

    shown.page.wait_for_function("!('question-2' in window.fake.docs)")
    shown.says("Saved")
    assert shown.fake("fake.writes").pop() == ["delete", "answers/question-2"]
    shown.page.reload()  # what the browser remembers does not bring it back
    shown.fake("fake.open()")
    shown.page.wait_for_timeout(200)
    assert shown.fake("fake.writes") == []
    expect(shown.page.get_by_role("button", name="Something else")).to_have_attribute(
        "aria-pressed", "false"
    )


def test_an_answer_taken_back_on_another_device(visit: Open) -> None:
    shown = visit(at="#question-2", script=FAKE)
    shown.fake("fake.open()")
    shown.press("Something else")
    shown.card.get_by_role("textbox").fill("three bells")
    shown.page.keyboard.press("Tab")
    shown.page.wait_for_function("window.fake.docs['question-2']?.text === 'three bells'")
    shown.says("Saved")

    shown.fake("(fake.docs = {}, fake.tell())")

    expect(shown.page.get_by_role("button", name="Something else")).to_have_attribute(
        "aria-pressed", "false"
    )
    assert shown.kept()["question-2"]["gone"] is True


def test_one_write_at_a_time_for_each_answer(visit: Open) -> None:
    shown = visit(at="#question-2", script=FAKE)
    shown.fake("(fake.waits = true, fake.open())")
    shown.press("Something else")
    field = shown.card.get_by_role("textbox")
    for text in ("a", "ab", "abc"):
        field.fill(text)
        shown.page.wait_for_function(
            f"JSON.parse(localStorage.getItem('{KEPT}'))['question-2'].text === '{text}'"
        )
    assert len(shown.fake("fake.writes")) == 1
    shown.says("Saving")

    shown.fake("(fake.waits = false, fake.ended.forEach(go => go()))")

    shown.says("Saved")
    assert [write[2]["text"] for write in shown.fake("fake.writes")] == ["", "abc"]


def test_a_field_that_is_written_in_is_left_alone(visit: Open) -> None:
    shown = visit(at="#question-2", script=FAKE)
    shown.fake("fake.open()")
    shown.press("Something else")
    field = shown.card.get_by_role("textbox")
    field.press_sequentially("my own")

    newer = answer("question", 2, "other", at="2999-01-01T00:00:00.000Z", text="from the phone")
    shown.page.evaluate("docs => { window.fake.docs = docs; window.fake.tell(); }",
                        {"question-2": newer})  # fmt: skip

    expect(field).to_have_value("my own")
    expect(field).to_be_focused()
    shown.page.wait_for_function("window.fake.docs['question-2'].text === 'my own'")
    assert shown.fake("fake.docs['question-2'].at") > newer["at"]
    expect(field).to_have_value("my own")


def test_saved_text_is_never_markup(visit: Open) -> None:
    shown = visit(at="#summary", script=FAKE)
    nasty = '<img src=x onerror="window.wasRun = true">'
    held = {"question-2": answer("question", 2, "other", text=nasty)}
    held["entry-999"] = {**answer("entry", 999, "wrong", text=nasty), "name": nasty}
    shown.page.evaluate("docs => { window.fake.docs = docs; window.fake.open(); }", held)

    expect(shown.page.locator("#summary .text").first).to_have_text(nasty)

    assert shown.page.locator("#summary img").count() == 0
    # Something that is no longer on the list is shown, and leads nowhere.
    gone = shown.page.locator("#summary li", has_text="999")
    expect(gone).to_contain_text(nasty)
    assert gone.locator("a").count() == 0
    assert shown.page.evaluate("window.wasRun") is None


# --- the summary


def answered(shown: Visit) -> None:
    shown.press("As recommended")
    expect(shown.card).to_have_id("question-3")
    shown.press("Something else")
    shown.card.get_by_role("textbox").fill("a <hatch>")
    shown.step("towers")
    shown.press("This part is complete")
    shown.page.goto(shown.page.url.split("#")[0] + "#entry-4")
    shown.press("Wrong")
    shown.panel.get_by_role("textbox").fill("there are six")
    shown.press("Close")
    shown.step("summary")


EXPECTED = """A small house: my answers
List {list}

Questions
- 2 Bells: As recommended
- 3 Lightning conductor: Something else: a <hatch>

Parts of the building
- Towers: This part is complete

Single entries
- 4 Windows on the right side: Wrong: there are six

Still open
- 5 Tree
- Front: is it complete?
- Nave: is it complete?
- Rear wing: is it complete?
- Surroundings: is it complete?
"""


def test_the_answers_are_copied(visit: Open, file: Path) -> None:
    shown = visit()
    shown.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    answered(shown)
    expect(shown.page.locator("#summary")).to_contain_text("Still open: 5")

    shown.press("Copy my answers")

    expect(shown.page.locator("#summary")).to_contain_text("Copied.")
    version = shown.page.evaluate("document.body.dataset.list")
    copied = shown.page.evaluate("navigator.clipboard.readText()")
    assert copied == EXPECTED.format(list=version)


def test_a_refused_clipboard(visit: Open) -> None:
    refuse = """navigator.clipboard.writeText = () =>
      Promise.reject(new DOMException("denied", "NotAllowedError"));"""
    shown = visit(script=refuse)
    answered(shown)

    shown.press("Copy my answers")

    field = shown.page.get_by_role("textbox", name="My answers")
    expect(field).to_be_focused()
    selected = field.evaluate("e => e.value.slice(e.selectionStart, e.selectionEnd)")
    version = shown.page.evaluate("document.body.dataset.list")
    assert selected == EXPECTED.format(list=version)


@pytest.mark.parametrize(
    ("line", "address", "step"),
    [
        ("3 Lightning conductor", "question-3", "decide"),
        ("Towers", "towers", "towers"),
        ("4 Windows", "entry-4", "nave"),
        ("5 Tree", "question-5", "decide"),
    ],
)
def test_the_summary_leads_back(visit: Open, line: str, address: str, step: str) -> None:
    shown = visit()
    answered(shown)

    shown.page.locator("#summary a", has_text=line).first.click()

    shown.is_at(address)
    expect(shown.page.locator(".step:visible")).to_have_id(step)
    shown.page.go_back()
    expect(shown.page.locator(".step:visible")).to_have_id("summary")


# --- what changed since the list that the user answered

NEW, LEFT_OUT, RENAMED, MOVED, SETTLED = 11, 5, 3, 4, 2


@pytest.fixture
def since(visit: Open, changed_file: Path) -> Open:
    """Opens the page of the corrected list, with answers that the browser or the database has."""

    def open_page(
        size: tuple[int, int] = PHONE,
        at: str = "",
        kept: dict[str, dict[str, Any]] | None = None,
        **options: Any,
    ) -> Visit:
        shown = visit(size, at, page=changed_file, **options)
        if kept:
            version = shown.page.evaluate("document.body.dataset.since")
            for each in kept.values():
                each["list"] = each["list"] or version
            if options.get("script"):
                shown.page.evaluate("docs => { fake.docs = docs; fake.open(); }", kept)
            else:
                store = "docs => localStorage.setItem('KEY', JSON.stringify(docs))"
                shown.page.evaluate(store.replace("KEY", KEPT), kept)
                shown.page.reload()
        return shown

    return open_page


def before(
    kind: str, which: int | str, choice: str, text: str = "", to: str = ""
) -> dict[str, Any]:
    """An answer to the earlier list, with the fields that the live database holds."""
    result = {"kind": kind, "name": "Thing", "choice": choice, "text": text, "list": to}
    return {**result, "at": OLD["at"], "region" if kind == "region" else "number": which}


def go_to(shown: Visit, address: str) -> None:
    shown.page.goto(shown.page.url.split("#")[0] + "#" + address)


@both
def test_every_step_after_a_correction_fits_the_width(since: Open, size: tuple[int, int]) -> None:
    kept = {"entry-3": before("entry", 3, "wrong", "it is a rod " * 30)}
    kept["region-nave"] = before("region", "nave", "missing", "a drain")
    shown = since(size, kept=kept)
    expect(shown.page.locator(".step:visible")).to_have_id("changes")

    for name in ["changes", *STEPS[1:]]:
        shown.step(name)
        expect(shown.page.locator(".step:visible")).to_have_id(name)
        assert shown.page.evaluate("document.documentElement.scrollWidth") == size[0]
        assert shown.page.evaluate(TARGETS) == []
    for number in (NEW, LEFT_OUT, RENAMED, MOVED, SETTLED):
        go_to(shown, f"change-{number}")
        expect(shown.card).to_have_id(f"change-{number}")
        assert shown.page.evaluate("document.documentElement.scrollWidth") == size[0]


@both
def test_one_change_at_a_time(since: Open, size: tuple[int, int]) -> None:
    shown = since(size)
    expect(shown.card).to_have_id("change-11")
    expect(shown.card).to_contain_text("New")
    pager = shown.page.locator("#changes .pager")
    expect(pager).to_contain_text("1 of 5")
    everything = [shown.card.locator(".look"), *shown.page.locator("#changes button:visible").all()]
    assert all(shown.is_within(each) for each in everything)

    shown.press("Right")

    expect(shown.card).to_have_id("change-5")
    kept = shown.kept()["entry-11"]
    assert (kept["kind"], kept["number"], kept["name"]) == ("entry", 11, "Back wall")
    assert kept["choice"] == "right"
    shown.page.keyboard.press("ArrowRight")
    expect(shown.card).to_have_id("change-3")
    shown.press("Back")
    expect(shown.card).to_have_id("change-5")
    expect(pager).to_contain_text("2 of 5")
    shown.step("nave")
    shown.page.go_back()
    expect(shown.page.locator(".step:visible")).to_have_id("changes")


def test_a_long_change_makes_the_picture_lower(since: Open) -> None:
    shown = since()
    long = "e => { e.textContent = 'It goes down the back of the tower. '.repeat(16); }"
    shown.page.locator("#change-3 .difference").first.evaluate(long)

    go_to(shown, f"change-{RENAMED}")

    expect(shown.card).to_have_id("change-3")
    pager = shown.page.locator("#changes .pager").bounding_box()
    picture = shown.card.locator(".look").bounding_box()
    assert pager is not None and picture is not None and picture["height"] >= 180
    for name in ("Right", "Something is wrong"):
        box = shown.page.get_by_role("button", name=name).bounding_box()
        assert box is not None and box["y"] + box["height"] <= pager["y"]
    shown.press("Back")
    picture = shown.card.locator(".look").bounding_box()
    assert picture is not None and picture["height"] > 250  # with room it is large again


def test_all_remaining_changes_at_once(since: Open) -> None:
    shown = since(at=f"#change-{RENAMED}")
    shown.press("Something is wrong")
    shown.card.get_by_role("textbox").fill("it is a rope")

    shown.press("Accept all 4 remaining changes")

    expect(shown.page.locator("#changes-end")).to_contain_text("All 5 changes are judged.")
    choices = {id.split("-")[1]: answer["choice"] for id, answer in shown.kept().items()}
    assert choices == {"2": "right", "3": "wrong", "4": "right", "5": "right", "11": "right"}
    link = shown.page.locator('nav a[href="#changes"]')
    expect(link).not_to_contain_text("done")  # the approval is missing
    shown.press("I approve this list")
    expect(link).to_contain_text("done")


def test_the_answer_on_a_card_is_the_one_in_the_panel(since: Open) -> None:
    shown = since(at=f"#change-{RENAMED}")
    shown.press("Something is wrong")
    shown.card.get_by_role("textbox").fill("it is a rope")

    go_to(shown, "entry-3")

    expect(shown.panel.get_by_role("textbox")).to_have_value("it is a rope")
    expect(shown.panel.get_by_role("link", name="See what changed")).to_be_visible()


def test_an_old_answer_to_an_entry_that_did_not_change_counts(since: Open) -> None:
    kept = {"entry-7": before("entry", 7, "wrong", "too low")}
    shown = since(at="#whole-nave-left", kept=kept)

    line = shown.page.locator(".line:visible", has_text="Side walls")
    expect(line).to_contain_text("Wrong")
    line.click()
    expect(shown.panel.get_by_role("textbox")).to_have_value("too low")
    expect(shown.panel).not_to_contain_text("since")
    expect(shown.panel).not_to_contain_text("earlier")
    shown.step("summary")
    expect(shown.page.locator("#summary li", has_text="too low")).not_to_contain_text("earlier")


def test_an_old_answer_to_an_entry_that_changed_no_longer_counts(since: Open) -> None:
    kept = {"entry-3": before("entry", 3, "wrong", "it is a rod")}
    shown = since(at="#whole-nave-front", kept=kept)

    line = shown.page.locator(".line:visible", has_text="Lightning conductor")
    expect(line).to_contain_text("Changed since your answer")
    line.click()
    expect(shown.panel).to_contain_text("Before it changed you said: Wrong")
    expect(shown.panel).to_contain_text("it is a rod")
    for name in ("Right", "Wrong"):
        button = shown.panel.get_by_role("button", name=name, exact=True)
        expect(button).to_have_attribute("aria-pressed", "false")
    go_to(shown, "change-3")
    expect(shown.card).to_contain_text("it is a rod")
    shown.step("summary")
    expect(shown.page.locator("#summary")).to_contain_text("Changes: 5 of 5 are still open")
    heading = shown.page.get_by_role("heading", name="Answered before a change: 1")
    expect(heading).to_be_visible()


def test_a_new_answer_leaves_the_old_one_in_the_database(since: Open) -> None:
    old = before("entry", 3, "wrong", "it is a rod")
    shown = since(at="#change-3", kept={"entry-3": old}, script=FAKE)
    expect(shown.card).to_contain_text("it is a rod")

    shown.press("Right")

    shown.says("Saved")
    held = shown.fake("fake.docs")
    assert held["entry-3"] == old
    (new,) = (id for id in held if id != "entry-3")
    assert re.fullmatch(r"entry-3-[0-9a-f]{8}", new)
    assert set(held[new]) == {"kind", "number", "name", "choice", "text", "at", "list"}
    assert (held[new]["number"], held[new]["choice"]) == (3, "right")
    assert held[new]["list"] == shown.page.evaluate("document.body.dataset.list")
    go_to(shown, "change-3")
    shown.press("Take back my answer")
    shown.page.wait_for_function("Object.keys(fake.docs).length === 1")
    assert shown.fake("fake.docs")["entry-3"] == old


def test_an_answer_before_the_database_is_ready_does_not_overwrite_either(since: Open) -> None:
    shown = since(at="#change-3", script=FAKE)
    old = before("entry", 3, "wrong", "it is a rod")
    old["list"] = shown.page.evaluate("document.body.dataset.since")
    shown.press("Right")

    shown.page.evaluate("docs => { fake.docs = docs; fake.open(); }", {"entry-3": old})

    shown.says("Saved")
    assert shown.fake("fake.docs")["entry-3"] == old
    assert len(shown.fake("fake.docs")) == 2


def test_a_new_entry_says_so_and_is_answered_like_any_other(since: Open) -> None:
    shown = since(at="#rear_wing")
    line = shown.page.locator(".line:visible", has_text="Back wall")
    expect(line).to_contain_text("New")

    line.click()
    shown.press("Right")
    shown.press("Close")

    expect(line).to_contain_text("Right")
    assert list(shown.kept()) == ["entry-11"]


def test_a_region_loses_its_tick_until_its_changes_are_judged(since: Open) -> None:
    regions = ("front", "nave", "rear_wing")
    kept = {f"region-{name}": before("region", name, "complete") for name in regions}
    shown = since(at="#nave", kept=kept)
    front, nave = (shown.page.locator(f'nav a[href="#{name}"]') for name in ("front", "nave"))
    expect(front).to_contain_text("done")  # nothing changed there
    expect(nave).not_to_contain_text("done")
    expect(shown.page.locator("#nave .older")).to_contain_text(
        "Before parts of it changed you said: This part is complete"
    )

    go_to(shown, f"change-{RENAMED}")
    shown.press("Right")
    expect(nave).not_to_contain_text("done")  # the windows are open
    go_to(shown, f"change-{MOVED}")
    shown.press("Right")

    expect(nave).to_contain_text("done")
    assert shown.kept()["region-nave"]["choice"] == "complete"
    # It can be answered again too, and then has a document of its own.
    go_to(shown, "rear_wing")
    shown.press("This part is complete")
    expect(shown.page.locator('nav a[href="#rear_wing"]')).to_contain_text("done")
    assert len([id for id in shown.kept() if id.startswith("region-rear_wing")]) == 2


def test_the_answer_to_a_settled_question_stays_in_the_summary(since: Open) -> None:
    kept = {"question-2": before("question", 2, "other", "only one bell")}
    shown = since(at="#change-2", kept=kept)
    expect(shown.card).to_contain_text("Your answer to the question: Something else")
    expect(shown.card).to_contain_text("only one bell")

    shown.step("summary")

    expect(shown.page.get_by_role("heading", name="Settled questions: 1")).to_be_visible()
    row = shown.page.locator("#summary li", has_text="only one bell")
    expect(row).to_have_count(1)
    assert row.locator("a").count() == 0


@pytest.mark.parametrize("step", ["changes", "summary"])
def test_the_list_is_approved(since: Open, step: str) -> None:
    shown = since(script=FAKE)
    shown.fake("fake.open()")
    shown.press("Accept all 5 remaining changes")
    shown.step(step)

    shown.press("I approve this list")

    shown.says("Saved")
    kept = shown.fake("fake.docs")["approval"]
    assert (kept["kind"], kept["choice"]) == ("approval", "approved")
    assert kept["list"] == shown.page.evaluate("document.body.dataset.list")
    shown.step("summary")
    pressed = shown.page.get_by_role("button", name="I approve this list")
    expect(pressed).to_have_attribute("aria-pressed", "true")


def test_not_yet_with_a_reason(since: Open) -> None:
    shown = since(at="#changes-end")
    expect(shown.page.locator("#changes-end")).to_contain_text("5 of 5 changes are still open.")
    shown.press("Not yet")
    shown.page.locator("#changes-end").get_by_role("textbox").fill("the bells")
    shown.step("summary")

    kept = shown.kept()["approval"]
    assert (kept["choice"], kept["text"]) == ("not-yet", "the bells")
    shown.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    shown.press("Copy my answers")
    expect(shown.page.locator("#summary")).to_contain_text("Copied.")
    copied = shown.page.evaluate("navigator.clipboard.readText()")
    assert "- Parts list: Not yet: the bells\n" in copied
    assert "- Changes: 5 of 5 are still open\n" in copied


@pytest.mark.parametrize("version", ["", "12345678"], ids=["earlier", "unknown"])
def test_an_approval_of_another_list_does_not_count(since: Open, version: str) -> None:
    old = before("approval", 0, "approved", to=version)
    del old["number"]
    shown = since(at="#summary", kept={"approval": old}, script=FAKE)
    summary = shown.page.locator("#summary")
    expect(summary).to_contain_text("You approved another version of the list")
    expect(summary).to_contain_text("The list is not approved yet")
    approve = shown.page.get_by_role("button", name="I approve this list")
    expect(approve).to_have_attribute("aria-pressed", "false")

    approve.click()

    shown.says("Saved")
    expect(summary).not_to_contain_text("not approved yet")
    held = shown.fake("fake.docs")
    this = shown.page.evaluate("document.body.dataset.list")
    assert held["approval"] == old
    assert held[f"approval-{this}"]["choice"] == "approved"


def test_without_an_earlier_list_nothing_is_approved(visit: Open) -> None:
    shown = visit(at="#summary")

    assert shown.page.locator("#changes").count() == 0
    assert shown.page.get_by_role("button", name="I approve this list").count() == 0


def test_many_answers_are_folded_in_the_summary(since: Open) -> None:
    kept = {f"entry-{100 + i}": before("entry", 100 + i, "right") for i in range(13)}
    shown = since(at="#summary", kept=kept)
    group = shown.page.locator("#summary details", has_text="Single entries, answered: 13")
    expect(group.locator("li").first).not_to_be_visible()

    group.locator("summary").click()
    expect(group.locator("li").first).to_be_visible()
    shown.press("Not yet")  # draws the summary again

    expect(group.locator("li").first).to_be_visible()
