"""Samples of a building's kit: built without any region, drawn in two lights, and on one sheet.

Blender reads the list too, so nothing here may need Pillow before the sheet is drawn.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any

from lidar_to_3d import InputError, LidarTo3dError, explained
from rebuild import assembly
from rebuild.building import Building
from rebuild.tables import one_of
from rebuild.views import Camera, View
from rebuild.volumes import load

if TYPE_CHECKING:
    from PIL import Image

FOLDER, NAME, SHEET = "samples", "samples", "sheet.png"

_SCRIPT = Path(__file__).with_name("for_blender") / "build_samples.py"
_WIDTH = 1080  # as a phone shows it best
_GAP = 20
_COLUMN = (_WIDTH - 3 * _GAP) // 2
_TALLEST = _COLUMN  # a taller picture is made smaller, so that a phone shows a whole sample
_TITLE, _CAPTION = 60, 34  # sizes of the letters; a capital is about 0.7 of it high
_PAPER, _INK, _FAINT = (250, 250, 248), (20, 20, 20), (90, 90, 90)


class Picture(StrEnum):
    """The pictures of one sample."""

    OVERCAST = "overcast"
    AFTERNOON = "afternoon"
    SCAN = "scan"  # the place that it copies
    BESIDE = "beside"  # the sample from the same side, for laying beside the scan


_CAPTIONS = {
    Picture.OVERCAST: "Overcast",
    Picture.AFTERNOON: "Late afternoon",
    Picture.SCAN: "Scan",
    Picture.BESIDE: "Rebuilt",
}


@dataclass(frozen=True)
class Sample:
    """One material or builder, to be looked at."""

    name: str  # for files and the command
    title: str  # for the user
    camera: Camera
    build: Callable[[Any], None]  # gets the Stage of for_blender/site.py
    place: View | None = None  # what it copies, at the same place in the building

    @property
    def rows(self) -> list[tuple[Picture, Picture]]:
        """What is side by side on the sheet, from the top."""
        copied = [(Picture.SCAN, Picture.BESIDE)] if self.place else []
        return [*copied, (Picture.OVERCAST, Picture.AFTERNOON)]

    @property
    def pictures(self) -> list[Picture]:
        return [kind for row in self.rows for kind in row]


def read(building: Building) -> list[Sample]:
    """The list in kit/samples.py of a building."""
    path = building.folder / "kit" / "samples.py"
    module = load(path)
    if not hasattr(module, "SAMPLES"):
        raise LidarTo3dError(f"{path} does not define 'SAMPLES'")
    result = list(module.SAMPLES)
    for i, sample in enumerate(result):
        if not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", sample.name):
            raise LidarTo3dError(
                f"{path}: '{sample.name}' is no name for files. It has to be of a-z, 0-9 and -"
            )
        if sample.name in [other.name for other in result[:i]]:
            raise LidarTo3dError(f"{path}: the name '{sample.name}' is used twice")
    return result


def chosen(samples: list[Sample], only: Sequence[str]) -> list[Sample]:
    """Those with the names, or all."""
    names = [sample.name for sample in samples]
    for name in only:
        if name not in names:
            there_are = f"It has to be {one_of(names)}" if names else "There is none yet"
            raise InputError(f"there is no sample '{name}'. {there_are}")
    return [sample for sample in samples if not only or sample.name in only]


def path(folder: Path, sample: Sample, kind: Picture) -> Path:
    return folder / f"{sample.name}-{kind}.png"


def build(building: Building, out: Path, twice: bool = False) -> assembly.Church:
    """Build all samples into one Blender file. The church file is not touched."""
    return assembly.run(_SCRIPT, building, out / FOLDER, NAME, twice)


def draw(samples: list[Sample], out: Path, scan_file: Path | None) -> None:
    """Each sample alone, and the scan where one copies it."""
    from rebuild import drawings
    from rebuild.drawings import Light, Shot

    folder = out / FOLDER
    ours, scans = [], []
    for sample in samples:
        for kind in (Picture.OVERCAST, Picture.AFTERNOON):
            target = path(folder, sample, kind)
            ours.append(Shot(sample.camera, Light(kind), target, sample.name))
        if sample.place:
            target = path(folder, sample, Picture.BESIDE)
            ours.append(Shot(sample.place, Light.OVERCAST, target, sample.name))
            scans.append(Shot(sample.place, Light.NONE, path(folder, sample, Picture.SCAN)))
    drawings.render(folder / f"{NAME}.blend", ours)
    if scans:
        assert scan_file is not None
        drawings.render(scan_file, scans)


def write_sheet(samples: list[Sample], out: Path) -> Path:
    target = out / FOLDER / SHEET
    picture = sheet(samples, out / FOLDER)
    with explained(f"{target} could not be written"):
        picture.save(target)
    return target


def sheet(samples: Sequence[Sample], folder: Path) -> "Image.Image":
    """All samples that have been drawn, below each other and two pictures side by side.

    What a picture shows stands in its corner, because a line of its own would make the sheet long.
    """
    from PIL import Image, ImageDraw, ImageFont

    title, caption = ImageFont.load_default(_TITLE), ImageFont.load_default(_CAPTION)
    drawn: list[Callable[[Any, Any], None]] = []
    y = _GAP

    def text(at: tuple[float, float], line: str, font: Any, colour: tuple[int, int, int]) -> None:
        drawn.append(lambda _, draw: draw.text(at, line, font=font, fill=colour, anchor="ls"))

    def show(picture: "Image.Image", name: str, left: int) -> None:
        x, foot = left + (_COLUMN - picture.width) // 2, y + picture.height
        drawn.append(lambda page, _: page.paste(picture, (x, foot - picture.height)))
        edge = round(0.3 * _CAPTION)
        label = (x, foot - _CAPTION - edge, x + caption.getlength(name) + 2 * edge, foot)
        drawn.append(lambda _, draw: draw.rectangle(label, fill=_PAPER))
        text((x + edge, foot - edge), name, caption, _FAINT)

    for sample in samples:
        if not all(path(folder, sample, kind).is_file() for kind in sample.pictures):
            continue
        for line in _lines(sample.title, title):
            text((_GAP, y + round(0.85 * _TITLE)), line, title, _INK)
            y += round(1.15 * _TITLE)
        for row in sample.rows:
            shown = [_fitting(path(folder, sample, kind)) for kind in row]
            for i, (kind, picture) in enumerate(zip(row, shown, strict=True)):
                show(picture, _CAPTIONS[kind], _GAP + i * (_COLUMN + _GAP))
            y += max(picture.height for picture in shown) + _GAP // 2
        y += _GAP
    result = Image.new("RGB", (_WIDTH, y), _PAPER)
    draw = ImageDraw.Draw(result)
    for step in drawn:
        step(result, draw)
    return result


def _fitting(path: Path) -> "Image.Image":
    """A whole picture, as large as a column allows. The empty background of the scan is paper."""
    from PIL import Image

    with explained(f"{path} could not be read"), Image.open(path) as opened:
        picture = opened.convert("RGBA")
    paper = Image.new("RGBA", picture.size, _PAPER)
    scale = min(_COLUMN / picture.width, _TALLEST / picture.height)
    size = round(scale * picture.width), round(scale * picture.height)
    return Image.alpha_composite(paper, picture).convert("RGB").resize(size)


def _lines(text: str, font: Any) -> list[str]:
    """Broken between words where the sheet ends."""
    result = [""]
    for word in text.split():
        longer = f"{result[-1]} {word}".strip()
        if result[-1] and font.getlength(longer) > _WIDTH - 2 * _GAP:
            result.append(word)
        else:
            result[-1] = longer
    return result
