"""Makes the review page of the small house, with empty pictures instead of Blender's."""

import shutil
from collections.abc import Sequence
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from PIL import Image
from rebuild_church import built_house

from rebuild import blueprint, checks, drawings
from rebuild.__main__ import main
from rebuild.building import Building
from rebuild.checks import Pictures
from rebuild.drawings import Shot
from rebuild.parts import PartsList, read_reasons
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
        return self.part(f'id="view-{name}"', "</figure>")

    def whole(self, region: str, name: str) -> str:
        """The picture of a whole side in the step of a region."""
        return self.part(f'id="whole-{region}-{name}"', "</figure>")

    def step(self, name: str) -> str:
        return self.part(f'id="{name}"', "</section>")


def blank(_: Path, shots: Sequence[Shot]) -> str:
    """Stands in for Blender."""
    for shot in shots:
        shot.path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", shot.camera.size, (120, 90, 60, 200)).save(shot.path)
    return "CPU"


def prepare(folder: Path) -> Path:
    """A building and its output folder, all but the page."""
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


def write(folder: Path, since: Path | None = None) -> Page:
    options = ["--building", str(folder / "house"), "--out", str(folder / "out")]
    if since is not None:
        options += ["--since", str(since)]
    assert main(["page", *options]) == 0
    return Page(folder / "out" / "page" / "index.html")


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


def earlier(folder: Path) -> Path:
    """The list that the user answered. Since then:

    2 lost its question and the proposal in its note, 3 got another name and a note, 4 other
    places, 5 is left out, and 11 is new.
    """
    text = (folder / "house" / "parts.toml").read_text()
    back_wall = text[text.rindex("[[part]]") :]
    assert "number = 11" in back_wall
    for now, before in (
        (back_wall, ""),
        (
            'note = "Behind the raised front"',
            f'note = "I would build both"\nquestion = "{QUESTION}"',
        ),
        ('name = "Lightning conductor"', 'name = "Cable <old>"\nnote = "A cable"'),
        ("[3.0, 6.6, 1.4, 3.06, 7.4, 2.6]", "[3.0, 6.5, 1.4, 3.06, 7.3, 2.6]"),
        ('action = "leave out"', 'action = "build"'),
    ):
        assert text.count(now) == 1
        text = text.replace(now, before)
    file = folder / "earlier.toml"
    file.write_text(text)
    return file


def add_close_view(folder: Path, view: str = CLOSE_VIEW) -> None:
    file = folder / "house" / "building.toml"
    file.write_text(file.read_text().replace("[[section]]", f"{view}\n[[section]]", 1))
