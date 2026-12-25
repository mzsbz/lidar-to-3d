"""What differs between two parts lists."""

from dataclasses import replace

import pytest

from rebuild.box import Box
from rebuild.changes import What, compare, fingerprint
from rebuild.parts import Action, Entry, PartsList, Region, Seen

PLACE = Box.of([0, 0, 0, 1, 1, 1])
THING = Entry(1, "Thing", Region.NAVE, Action.BUILD, Seen.SEEN, [PLACE], "A note")


def parts(*entries: Entry) -> PartsList:
    return PartsList(list(entries), [], None)


@pytest.mark.parametrize(
    "different",
    [
        {"name": "Other"},
        {"region": Region.TOWERS},
        {"seen": Seen.PARTLY},
        {"note": ""},
        {"places": [PLACE, PLACE]},
    ],
)
def test_each_part_of_an_entry_counts(different: dict[str, object]) -> None:
    now = replace(THING, **different)  # pyright: ignore[reportArgumentType]

    (change,) = compare(parts(THING), parts(now))

    assert (change.what, change.before, change.now) == (What.CHANGED, THING, now)
    assert change.is_only_places == ("places" in different)
    assert fingerprint(THING) != fingerprint(now)


def test_what_says_nothing_about_the_building_is_no_change() -> None:
    now = replace(THING, within=0.2, question="Is it one?")

    assert compare(parts(THING), parts(now)) == []
    assert fingerprint(THING) == fingerprint(now)


def test_new_gone_built_and_left_out() -> None:
    before = parts(
        THING,
        replace(THING, number=2),
        replace(THING, number=3, action=Action.LEAVE_OUT),
        replace(THING, number=4),
    )
    now = parts(
        replace(THING, action=Action.LEAVE_OUT),
        replace(THING, number=3),
        replace(THING, number=4),
        replace(THING, number=5),
    )

    found = [(change.number, change.what) for change in compare(before, now)]

    assert found == [(5, What.NEW), (1, What.LEFT_OUT), (2, What.GONE), (3, What.BUILT)]


def test_settled_questions_come_last() -> None:
    asked = replace(THING, question="Shall it stay? I would build it.")
    before = parts(asked, replace(asked, number=2), replace(THING, number=3))
    now = parts(
        replace(THING, note="Settled"),
        replace(THING, number=2, name="Renamed", note="Settled"),
        replace(THING, number=3, note="Better"),
    )

    assert [change.number for change in compare(before, now)] == [2, 3, 1]
