"""The parts list, and the written reasons for what fails in the checks."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from rebuild.box import Box
from rebuild.region import Region
from rebuild.tables import Table
from rebuild.views import Side

MEDIAN = 0.01  # metres: the largest median distance of a region, and of each thing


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
    question: str = ""  # for the user, with a recommendation at its end
    question_side: Side | None = None  # for its picture, in place of the automatic choice
    question_box: Box | None = None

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
    question = table.text("question") if table.has("question") else ""
    for key in ("question_side", "question_box"):
        if table.has(key) and not question:
            raise table.refuse(f"'{key}' is for the picture of a 'question', and there is none")
    side = table.word("question_side", Side) if table.has("question_side") else None
    box = table.box("question_box") if table.has("question_box") else None
    table.end()
    return Entry(number, name, region, action, seen, places, note, within, question, side, box)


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
    entry: int | None = None  # for the parts list, a thin surface, and the distance of its things
    region: Region | None = None  # for the distance of a region
    facing: Facing | None = None  # for a thin surface
    reaches: float | None = None  # metres: the largest median distance that it excuses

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
        if table.has("region") == table.has("entry"):
            raise table.refuse("a distance needs either a 'region' or an 'entry'")
        entry = table.whole("entry") if table.has("entry") else None
        region = None if entry is not None else table.word("region", Region)
        reaches = table.above_zero("reaches") if table.has("reaches") else None
        if reaches is not None and reaches <= MEDIAN:
            what = f"the region '{region}'" if entry is None else f"entry {entry}"
            raise table.refuse(
                f"the reason for {what} reaches to {reaches * 100:g} cm, and a median of up to "
                f"{MEDIAN * 100:g} cm is no failure. 'reaches' is in metres"
            )
        result = Reason(check, why, entry=entry, region=region, reaches=reaches)
    elif check is Check.PARTS_LIST:
        result = Reason(check, why, entry=table.whole("entry"))
    else:
        entry, facing = table.whole("entry"), table.word("facing", Facing)
        result = Reason(check, why, entry=entry, facing=facing)
    table.end()
    return result
