"""A building's folder: building.toml, and where the other files are."""

import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

from lidar_to_3d import explained
from rebuild.box import Box, Position
from rebuild.region import Region
from rebuild.tables import Table
from rebuild.views import Axis, Camera, Section, Side, View

CHURCH = Path(__file__).with_name("church")


@dataclass(frozen=True)
class Credit:
    """Who made the scan. The page shows all of it."""

    makers: list[str]
    licence: str
    address: str
    changes: str


@dataclass(frozen=True)
class Measure:
    """Where the frame is looked for: boxes in the scan, turned so that the front faces -Y."""

    left: Box  # the outer side of the building, left of the front
    right: Box
    front: Box
    ground: Box  # a strip in front of the lowest step


@dataclass(frozen=True)
class Frame:
    """The recorded frame, and the scan that it was measured on."""

    front: float  # where the front faces in the scan: degrees from its X axis towards its Y axis
    origin: Position  # in the scan, turned so that the front faces -Y
    points: int
    bytes: int

    @cached_property
    def _turn(self) -> np.ndarray:
        return turn(self.front)

    def place(self, positions: np.ndarray) -> np.ndarray:
        """Move positions of the scan into the frame, in double precision."""
        return positions @ self._turn.T - np.array(self.origin)

    def matrix(self) -> list[list[float]]:
        """The same as four rows for Blender."""
        rows = np.column_stack([self._turn, -np.array(self.origin)]).tolist()
        return [*rows, [0.0, 0.0, 0.0, 1.0]]

    def record(self) -> dict[str, object]:
        """What makes two frames the same one."""
        return {"front": self.front, "origin": list(self.origin)}


def turn(front: float) -> np.ndarray:
    """The rotation after which a front that faced in this direction faces -Y."""
    angle = np.radians(-90 - front)
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array([[cosine, -sine, 0], [sine, cosine, 0], [0, 0, 1]])


@dataclass(frozen=True)
class Room:
    """A box within a closed room, away from its walls. No light may fall into it."""

    name: str
    region: Region
    box: Box


@dataclass(frozen=True)
class Floor:
    """What the film pictures stand on: a plane below the lower edge of the side of the ground."""

    entry: int  # that side, on the parts list
    colour: tuple[int, int, int]  # as the camera sees it, of 255
    bounce: tuple[int, int, int]  # as it throws light back at the building
    fade: tuple[float, float]  # metres from the middle, between which it fades into the horizon


@dataclass(frozen=True)
class Building:
    folder: Path
    title: str
    scan: str  # what the scan is, in words
    credit: Credit
    measure: Measure
    recorded: Frame | None
    views: list[View]
    sections: list[Section]
    cameras: list[View | Camera]  # for comparing the scan and the rebuild
    film: list[Camera]  # for judging the look
    rooms: list[Room]
    floor: Floor | None  # of the film pictures

    @property
    def file(self) -> Path:
        return self.folder / "building.toml"

    @property
    def parts(self) -> Path:
        return self.folder / "parts.toml"

    @property
    def reasons(self) -> Path:
        return self.folder / "reasons.toml"

    @property
    def volumes(self) -> Path:
        return self.folder / "volumes.py"

    @property
    def regions(self) -> Path:
        return self.folder / "regions"

    @property
    def outlines(self) -> Path:
        """One file for each wall with marks on it."""
        return self.folder / "outlines"

    @property
    def heights(self) -> Path:
        """One file for each table of heights of the ground."""
        return self.folder / "heights"

    @property
    def frame(self) -> Frame:
        """The recorded frame. Raises when there is none yet."""
        if self.recorded is None:
            raise Table({}, str(self.file)).refuse(
                "it has no [frame] yet. Measure it with: python -m rebuild frame --write"
            )
        return self.recorded

    @classmethod
    def read(cls, folder: Path) -> "Building":
        table = Table.read(folder / "building.toml")
        credit = table.table("credit")
        makers = credit.take("makers", list, "a list of names")
        if not makers or not all(isinstance(maker, str) for maker in makers):
            raise credit.refuse("'makers' has to be a list of names")
        measure = table.table("measure")
        result = cls(
            folder=folder,
            title=table.text("title"),
            scan=table.text("scan"),
            credit=Credit(
                makers, credit.text("licence"), credit.text("address"), credit.text("changes")
            ),
            measure=Measure(*(measure.box(key) for key in ("left", "right", "front", "ground"))),
            recorded=_frame(table.table("frame")) if table.has("frame") else None,
            views=[_view(row, may_be_close=True) for row in table.tables("view")],
            sections=[_section(row) for row in table.tables("section")],
            cameras=[
                _view(row) if row.has("side") else _camera(row) for row in table.tables("camera")
            ],
            film=[_camera(row, may_have_sun=True) for row in table.tables("film")],
            rooms=[_room(row) for row in table.tables("room")],
            floor=_floor(table.table("floor")) if table.has("floor") else None,
        )
        for used in (credit, measure, table):
            used.end()
        kinds = (result.views, result.sections, result.cameras, result.film, result.rooms)
        for kind in kinds:
            names = [each.name for each in kind]
            for name in names:
                if names.count(name) > 1:
                    raise table.refuse(f"the name '{name}' is used twice")
        return result

    def write_frame(self, frame: Frame) -> None:
        """Put the frame into building.toml and leave the rest of the file as it is."""
        section = (
            "[frame]\n"
            f"front = {frame.front!r}\n"
            f"origin = [{', '.join(map(repr, frame.origin))}]\n"
            f"points = {frame.points}\n"
            f"bytes = {frame.bytes}\n"
        )
        with explained(f"{self.file} could not be read"):
            text = self.file.read_text()
        # Up to the next table, whose comments above it stay with it.
        found = re.compile(r"^\[frame\][^\n]*\n(?:\w+ *=[^\n]*\n?)*", re.MULTILINE)
        if found.search(text):
            text = found.sub(lambda _: section, text, count=1)
        else:
            text = f"{text.rstrip()}\n\n{section}"
        with explained(f"{self.file} could not be written"):
            self.file.write_text(text)


def _frame(table: Table) -> Frame:
    x, y, z = table.numbers("origin", 3)
    result = Frame(table.number("front"), (x, y, z), table.whole("points"), table.whole("bytes"))
    table.end()
    return result


def _view(table: Table, may_be_close: bool = False) -> View:
    """A straight-on view. One for the page can be a close one of a region."""
    is_close = may_be_close and table.has("region")
    result = View(
        _name(table),
        table.word("side", Side),
        table.box("box"),
        table.above_zero("scale"),
        table.word("region", Region) if is_close else None,
    )
    table.end()
    return result


def _section(table: Table) -> Section:
    result = Section(
        _name(table),
        table.word("axis", Axis),
        table.number("at"),
        table.box("box"),
        table.above_zero("scale"),
    )
    table.end()
    return result


def _camera(table: Table, may_have_sun: bool = False) -> Camera:
    """One that stands somewhere and looks at something. One for the film can have a sun."""
    name = _name(table)
    x, y, z = table.numbers("position", 3)
    to_x, to_y, to_z = table.numbers("target", 3)
    if (x, y) == (to_x, to_y):
        raise table.refuse("the camera looks straight up or down. Use 'side' for that")
    width, height = (int(value) for value in table.numbers("size", 2))
    if min(width, height) < 1:
        raise table.refuse("'size' has to be a width and a height in pixels")
    result = Camera(
        name,
        (x, y, z),
        (to_x, to_y, to_z),
        table.above_zero("lens"),
        (width, height),
        _sun(table) if may_have_sun and table.has("sun") else None,
    )
    table.end()
    return result


def _sun(table: Table) -> tuple[float, float]:
    x, y = table.numbers("sun", 2)
    if x == y == 0:
        raise table.refuse("'sun' has to say as x and y on which side it stands, and it is 0, 0")
    return x, y


def _room(table: Table) -> Room:
    result = Room(_name(table), table.word("region", Region), table.box("box"))
    table.end()
    return result


def _floor(table: Table) -> Floor:
    colours = []
    for key in ("colour", "bounce"):
        red, green, blue = table.numbers(key, 3)
        if not all(value in range(256) for value in (red, green, blue)):
            raise table.refuse(f"'{key}' has to be red, green and blue as whole numbers up to 255")
        colours.append((int(red), int(green), int(blue)))
    start, end = table.numbers("fade", 2)
    if not 0 < start < end:
        raise table.refuse("'fade' has to be two distances in metres, the smaller one first")
    result = Floor(table.whole("entry"), colours[0], colours[1], (start, end))
    table.end()
    return result


def _name(table: Table) -> str:
    """It is used for files as well."""
    name = table.text("name")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise table.refuse(f"'name' may only have a-z, 0-9 and single dashes, and it is {name!r}")
    return name
