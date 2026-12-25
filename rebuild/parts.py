"""The parts list, and the written reasons for what fails in the checks."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from rebuild.box import Box
from rebuild.tables import Table


class Region(StrEnum):
    """The parts of a building that have a script each, in the order in which they are built."""

    FRONT = "front"
    TOWERS = "towers"
    NAVE = "nave"
    REAR_WING = "rear_wing"
    SURROUNDINGS = "surroundings"

    @property
    def shown(self) -> str:
        """For people. It is also the name of the region's topmost object in Blender."""
        return self.value.replace("_", " ").capitalize()


class Action(StrEnum):
    BUILD = "build"
    LEAVE_OUT = "leave out"


class Seen(StrEnum):
    """How clearly the scan shows something."""

    SEEN = "seen"
    PARTLY = "partly seen"
    INVENTED = "invented"


class Check(StrEnum):
    """What can fail and be explained."""

    PARTS_LIST = "parts list"
    DISTANCE = "distance"
    THIN_SURFACE = "thin surface"


class Facing(StrEnum):
    """Where a surface mainly faces: two for each axis, the one against it first."""

    LEFT = "left"
    RIGHT = "right"
    FRONT = "front"
    BACK = "back"
    DOWN = "down"
    UP = "up"


@dataclass(frozen=True)
class Entry:
    """One line of the list: a thing, or several of the same kind."""

    number: int
    name: str
    region: Region
    action: Action
    seen: Seen
    places: list[Box]
    note: str = ""
    within: float | None = None  # metres, in place of the usual tolerance

    @property
    def count(self) -> int:
        return len(self.places)

    @property
    def is_built(self) -> bool:
        return self.action is Action.BUILD


@dataclass(frozen=True)
class PartsList:
    entries: list[Entry]
    retired: list[int]
    reviewed: date | None  # by the user

    @property
    def left_out(self) -> list[Box]:
        """Every place whose points do not count."""
        return [place for entry in self.entries if not entry.is_built for place in entry.places]

    def find(self, number: int) -> Entry | None:
        return next((entry for entry in self.entries if entry.number == number), None)

    @classmethod
    def read(cls, path: Path) -> "PartsList":
        table = Table.read(path)
        reviewed = table.take("reviewed", date, "a day") if table.has("reviewed") else None
        retired = table.take("retired", list, "a list of numbers")
        if not all(isinstance(number, int) for number in retired):
            raise table.refuse("'retired' has to be a list of numbers")
        entries = [_entry(row, path) for row in table.tables("part")]
        table.end()
        if not entries:
            raise table.refuse("it has no [[part]]")
        _check_numbers(table, [entry.number for entry in entries], retired)
        return cls(sorted(entries, key=lambda entry: entry.number), retired, reviewed)


def _entry(table: Table, path: Path) -> Entry:
    number = table.whole("number")
    table.where = f"{path}, entry {number}"
    name = table.text("name")
    region = table.word("region", Region)
    action = table.word("action", Action)
    seen = table.word("seen", Seen)
    places = table.boxes("places")
    if not places:
        raise table.refuse("'places' is empty, and it needs at least one box")
    note = table.text("note") if table.has("note") else ""
    within = table.above_zero("within") if table.has("within") else None
    table.end()
    return Entry(number, name, region, action, seen, places, note, within)


def _check_numbers(table: Table, used: list[int], retired: list[int]) -> None:
    """Every number from 1 on belongs to one entry, or to one that was removed."""
    everything = [*used, *retired]
    for number in everything:
        if number < 1:
            raise table.refuse(f"the numbers begin at 1, and there is a {number}")
        if used.count(number) > 1:
            raise table.refuse(f"two entries have the number {number}. Give one a new number")
        if everything.count(number) > 1:
            raise table.refuse(
                f"the number {number} is retired and cannot be used again. Give the entry a new one"
            )
    for number in range(1, max(everything) + 1):
        if number not in everything:
            raise table.refuse(
                f"the number {number} is missing. If its entry was removed, add {number} to "
                "'retired'"
            )


@dataclass(frozen=True)
class Reason:
    """Why something may fail, in a sentence."""

    check: Check
    why: str
    entry: int | None = None  # for the parts list and a thin surface
    region: Region | None = None  # for the distance
    facing: Facing | None = None  # for a thin surface

    @property
    def subject(self) -> tuple[Check, int | None, Region | None, Facing | None]:
        """What it explains."""
        return self.check, self.entry, self.region, self.facing


def read_reasons(path: Path) -> list[Reason]:
    """The recorded reasons. A building without the file has none."""
    if not path.exists():
        return []
    table = Table.read(path)
    reasons = [_reason(row) for row in table.tables("reason")]
    table.end()
    subjects = [reason.subject for reason in reasons]
    for i, subject in enumerate(subjects, 1):
        if subject in subjects[: i - 1]:
            raise table.refuse(f"[[reason]] {i} explains what another one explains already")
    return reasons


def _reason(table: Table) -> Reason:
    check = table.word("check", Check)
    why = table.text("why")
    if check is Check.DISTANCE:
        result = Reason(check, why, region=table.word("region", Region))
    elif check is Check.PARTS_LIST:
        result = Reason(check, why, entry=table.whole("entry"))
    else:
        entry, facing = table.whole("entry"), table.word("facing", Facing)
        result = Reason(check, why, entry=entry, facing=facing)
    table.end()
    return result
