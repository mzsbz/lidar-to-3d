"""Marks on the walls, such as repairs and stains, as measured outlines in the building's frame.

A building has one file for each wall in `outlines/`. rebuild/README.md describes it. Blender's own
Python reads this file as well, so it needs nothing but NumPy.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from functools import cached_property
from pathlib import Path

import numpy as np

from rebuild.parts import Entry, PartsList, Seen
from rebuild.tables import Table
from rebuild.views import Side

type Point = tuple[float, float]
type Loop = tuple[Point, ...]

SMALLEST = 0.03  # metres along the longer side
_PAIRS = 2_000_000  # places times edges that are worked out at once


class Mark(StrEnum):
    """What an outline is. Its values are used in the files."""

    REPAIR = "repair"
    FADED = "faded"
    STAIN = "stain"
    WRITING = "writing"
    CRACK = "crack"


class Runs(StrEnum):
    """Which way the streaks of a stain run on an upright wall. Its values are used in the files."""

    DOWN = "down"
    ACROSS = "across"


@dataclass(frozen=True)
class Outline:
    """One mark: an area with holes, or a line with a width.

    A point has the two coordinates of the building that its side shows, in the order x, y, z.
    """

    number: int
    kind: Mark
    entry: int | None  # None: proposed by a program, and nobody has said yet what it is
    seen: Seen
    points: Loop = ()
    holes: tuple[Loop, ...] = ()
    line: Loop = ()
    width: float = 0.0
    place: int | None = None  # which place of the entry, from 1
    tone: float = 0.5  # 0 dark to 1 light
    edge: float = 0.5  # 0 sharp to 1 soft
    runs: Runs = Runs.DOWN  # only a stain has another

    @cached_property
    def _edges(self) -> tuple[np.ndarray, np.ndarray]:
        """Where each one starts and ends."""
        if self.line:
            line = np.array(self.line, dtype=float)
            return line[:-1], line[1:]
        loops = [np.array(loop, dtype=float) for loop in (self.points, *self.holes)]
        ends = [np.roll(loop, -1, axis=0) for loop in loops]
        return np.concatenate(loops), np.concatenate(ends)

    @cached_property
    def box(self) -> tuple[np.ndarray, np.ndarray]:
        """The lowest and the highest coordinates that it reaches."""
        points = np.array(self.points or self.line, dtype=float)
        return points.min(axis=0) - self.width / 2, points.max(axis=0) + self.width / 2

    def inside(self, places: np.ndarray) -> np.ndarray:
        """How far each place is inside, in metres. Below zero it is outside."""
        places = np.asarray(places, dtype=float)
        starts, _ends = self._edges
        some = max(1, _PAIRS // len(starts))
        found = [self._inside(places[i : i + some]) for i in range(0, len(places), some)]
        return np.concatenate(found) if found else np.empty(0)

    def _inside(self, places: np.ndarray) -> np.ndarray:
        starts, ends = self._edges
        side = ends - starts
        x, y = places[:, None, 0] - starts[:, 0], places[:, None, 1] - starts[:, 1]
        length = np.maximum((side**2).sum(axis=1), 1e-30)
        share = np.clip((x * side[:, 0] + y * side[:, 1]) / length, 0, 1)
        away = (x - share * side[:, 0]) ** 2 + (y - share * side[:, 1]) ** 2
        distance = np.sqrt(away.min(axis=1))
        if self.line:
            return self.width / 2 - distance
        # A line from the place to the right crosses the edges an odd number of times. The edges of
        # the holes count as well, so a place in a hole is outside.
        is_level = (y >= 0) != (places[:, None, 1] >= ends[:, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            is_right = x < y * side[:, 0] / side[:, 1]
        is_inside = (is_level & is_right).sum(axis=1) % 2 == 1
        return np.where(is_inside, distance, -distance)


@dataclass(frozen=True)
class Wall:
    """The outlines of one wall, all seen from the same side."""

    name: str
    side: Side
    outlines: tuple[Outline, ...]


def nearest(
    outlines: Sequence[Outline], places: np.ndarray, reach: float
) -> tuple[np.ndarray, np.ndarray]:
    """How far each place is inside the outline that is nearest to it, and which one that is.

    Where several overlap, the one counts that the place is deepest in. Farther than `reach` outside
    of all of them it is -infinity and the outline -1.
    """
    places = np.asarray(places, dtype=float)
    depth = np.full(len(places), -np.inf)
    which = np.full(len(places), -1)
    for i, outline in enumerate(outlines):
        lower, upper = outline.box
        near = ((places >= lower - reach) & (places <= upper + reach)).all(axis=1)
        rows = np.flatnonzero(near)
        found = outline.inside(places[rows])
        is_better = (found > depth[rows]) & (found >= -reach)
        depth[rows[is_better]] = found[is_better]
        which[rows[is_better]] = i
    return depth, which


def read_all(folder: Path, parts: PartsList) -> dict[str, Wall]:
    """The outlines of every wall by its name. A building without the folder has none."""
    files = {path.stem: path for path in folder.glob("*.toml")}
    return {name: read(files[name], parts) for name in sorted(files)}


def read(path: Path, parts: PartsList, is_proposal: bool = False) -> Wall:
    """One file, checked against the parts list. Only in a proposal `entry` may be missing."""
    table = Table.read(path)
    side = table.word("side", Side)
    outlines: list[Outline] = []
    for row in table.tables("outline"):
        outline = _outline(row, path, parts, is_proposal)
        for other in outlines:
            if other.number == outline.number:
                raise table.refuse(f"two outlines have the number {outline.number}")
            is_same = outline.place is not None and (outline.entry, outline.place) == (
                other.entry,
                other.place,
            )
            if is_same and other.seen is not outline.seen:
                raise row.refuse(
                    f"'seen' is '{outline.seen}'. It belongs to place {outline.place} of entry "
                    f"{outline.entry} like outline {other.number}, which is '{other.seen}', and "
                    "one place has one mark"
                )
        outlines.append(outline)
    table.end()
    return Wall(path.stem, side, tuple(outlines))


def _outline(table: Table, path: Path, parts: PartsList, is_proposal: bool) -> Outline:
    number = table.whole("number")
    table.where = f"{path}, outline {number}"
    if number < 1:
        raise table.refuse("the numbers begin at 1")
    kind = table.word("kind", Mark)
    entry = None
    if table.has("entry") or not is_proposal:
        entry = _entry(table, parts)
    place = table.whole("place") if entry is not None and table.has("place") else None
    if entry is not None and place is not None and not 1 <= place <= entry.count:
        raise table.refuse(f"'place' is {place}, and entry {entry.number} has {entry.count} places")
    seen = table.word("seen", Seen)
    # Without a tone two neighbours still differ: the golden section spreads the numbers evenly.
    tone = _share(table, "tone", number * 0.618034 % 1)
    edge = _share(table, "edge", 0.5)
    runs = Runs.DOWN
    if table.has("runs"):
        if kind is not Mark.STAIN:
            raise table.refuse(f"only a stain has 'runs', and this is a {kind}. Leave it out")
        runs = table.word("runs", Runs)
    points: Loop = ()
    holes: list[Loop] = []
    line: Loop = ()
    width = 0.0
    if kind is Mark.CRACK and not table.has("line"):
        raise table.refuse("a crack is a 'line' with a 'width', in metres")
    if kind in (Mark.CRACK, Mark.WRITING) and table.has("line"):
        line = _points(table, "line", table.take("line", list, "a list of points"))
        if len(line) < 2:
            raise table.refuse(f"'line' has {len(line)} points, and it needs at least 2")
        width = table.above_zero("width")
    else:
        points = _area(table, "points", table.take("points", list, "a list of points"))
        if table.has("holes"):
            loops = table.take("holes", list, "a list of outlines")
            holes = [_area(table, "holes", loop) for loop in loops]
    table.end()
    result = Outline(
        number=number,
        kind=kind,
        entry=entry and entry.number,
        seen=seen,
        points=points,
        holes=tuple(holes),
        line=line,
        width=width,
        place=place,
        tone=tone,
        edge=edge,
        runs=runs,
    )
    size = float(np.ptp(np.array(points or line), axis=0).max())
    if size < SMALLEST:
        raise table.refuse(
            f"it is {size * 100:.3g} cm long. Marks below {SMALLEST * 100:g} cm belong to the "
            "material, which invents such grain"
        )
    if any((Outline(1, kind, None, seen, points).inside(np.array(h)) < -1e-9).any() for h in holes):
        raise table.refuse("a hole reaches out of its outline")
    return result


def _entry(table: Table, parts: PartsList) -> Entry:
    number = table.whole("entry")
    entry = parts.find(number)
    if entry is None:
        raise table.refuse(f"the parts list has no entry {number}")
    if not entry.is_built:
        raise table.refuse(f"entry {number}, '{entry.name}', is left out on the parts list")
    return entry


def _share(table: Table, key: str, usual: float) -> float:
    if not table.has(key):
        return usual
    value = table.number(key)
    if not 0 <= value <= 1:
        raise table.refuse(f"'{key}' is {value:g}, and it has to be from 0 to 1")
    return value


def _area(table: Table, key: str, values: object) -> Loop:
    points = _points(table, key, values)
    if len(points) < 3:
        raise table.refuse(f"'{key}' has {len(points)} points, and an area needs at least 3")
    return points


def _points(table: Table, key: str, values: object) -> Loop:
    problem = table.refuse(f"'{key}' has to be a list of points, each with two numbers in metres")
    if not isinstance(values, list):
        raise problem
    result = []
    for value in values:
        try:
            across, up = value
            point = float(across), float(up)
        except (TypeError, ValueError):
            raise problem from None
        if not np.isfinite(point).all():
            raise problem
        result.append(point)
    return tuple(result)
