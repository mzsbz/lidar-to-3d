"""The parts list is refused when something is wrong with it, with the entry and what to fix."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene

from lidar_to_3d import LidarTo3dError
from rebuild.parts import Action, Check, Facing, PartsList, Reason, Region, Seen, read_reasons
from rebuild.views import Side


def entry(number: int, **changes: str | None) -> str:
    """One entry as TOML. A key with None is left out."""
    values: dict[str, str | None] = {
        "number": str(number),
        "name": f'"Thing {number}"',
        "region": '"front"',
        "action": '"build"',
        "seen": '"seen"',
        "places": "[[0, 0, 0, 1, 1, 1]]",
        **changes,
    }
    return "[[part]]\n" + "".join(f"{k} = {v}\n" for k, v in values.items() if v is not None)


def read(folder: Path, *entries: str, retired: str = "[]", head: str = "") -> PartsList:
    path = folder / "parts.toml"
    path.write_text("\n".join([f"retired = {retired}", head, *entries]))
    return PartsList.read(path)


def test_the_list_of_the_small_house() -> None:
    parts = PartsList.read(scene.FOLDER / "parts.toml")

    assert parts.reviewed == date(2026, 12, 25)
    assert [entry.number for entry in parts.entries] == [1, 2, 3, 4, 5, 6, 7, 8, 10, 11]
    windows = parts.find(4)
    assert windows is not None
    assert windows.name == "Windows on the right side"
    assert (windows.region, windows.action, windows.seen) == (
        Region.NAVE,
        Action.BUILD,
        Seen.SEEN,
    )
    assert windows.count == 5
    np.testing.assert_allclose([p.numbers for p in windows.places], scene.WINDOWS)
    # The list and the scene agree.
    conductor, ledge = parts.find(3), parts.find(1)
    assert conductor is not None and conductor.places[0].numbers == list(scene.CONDUCTOR)
    assert ledge is not None and ledge.places[0].numbers == list(scene.LEDGE)


def test_a_left_out_thing_is_an_entry(tmp_path: Path) -> None:
    places = "[[0, 0, 0, 1, 1, 1], [2, 2, 2, 3, 3, 3]]"
    parts = read(tmp_path, entry(1), entry(2, action='"leave out"', places=places))

    car = parts.find(2)
    assert car is not None and not car.is_built
    assert [place.lower for place in parts.left_out] == [(0, 0, 0), (2, 2, 2)]


def test_what_is_optional(tmp_path: Path) -> None:
    parts = read(tmp_path, entry(1), entry(2, note='"Behind it"', within="0.5"))

    first, second = parts.entries
    assert (first.note, first.within, parts.reviewed) == ("", None, None)
    assert (second.note, second.within) == ("Behind it", 0.5)


def test_a_question_for_the_user(tmp_path: Path) -> None:
    question = '"Is it a lamp? I would build a lamp."'
    box = "[0, 0, 0, 2, 2, 2]"
    parts = read(
        tmp_path,
        entry(1),
        entry(2, question=question),
        entry(3, question=question, question_side='"left"', question_box=box),
    )

    plain, asked, framed = parts.entries
    assert (plain.question, plain.question_side, plain.question_box) == ("", None, None)
    assert (asked.question, asked.question_side) == ("Is it a lamp? I would build a lamp.", None)
    assert replace(asked, number=1, name="Thing 1", question="") == plain
    assert framed.question_side is Side.LEFT
    assert framed.question_box is not None and framed.question_box.upper == (2, 2, 2)


@pytest.mark.parametrize(
    "picture", [{"question_side": '"left"'}, {"question_box": "[0, 0, 0, 2, 2, 2]"}]
)
def test_a_picture_without_a_question_is_refused(tmp_path: Path, picture: dict[str, str]) -> None:
    (key,) = picture
    with pytest.raises(LidarTo3dError, match=f"entry 2: '{key}' .* 'question'"):
        read(tmp_path, entry(1), entry(2, **picture))


@pytest.mark.parametrize("key", ["name", "region", "action", "seen", "places"])
def test_what_is_missing_is_named_with_the_entry(tmp_path: Path, key: str) -> None:
    with pytest.raises(LidarTo3dError, match=f"entry 2: '{key}' is missing"):
        read(tmp_path, entry(1), entry(2, **{key: None}))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"places": "[]"}, "entry 2: 'places' is empty"),
        ({"places": "[[0, 0, 0, 1, 1]]"}, "entry 2: 'places' has to be a list of 6 numbers"),
        ({"places": "[[0, 0, 0, 1, 0, 1]]"}, "entry 2: 'places' has a box without a size"),
        ({"places": "[[0, 0, 0, 1, inf, 1]]"}, "entry 2: 'places' has to be a list of 6 numbers"),
        ({"region": '"tower"'}, "entry 2: 'region' is 'tower'"),
        ({"action": '"skip"'}, "entry 2: 'action' is 'skip'.*'build' or 'leave out'"),
        ({"name": '" "'}, "entry 2: 'name' is empty"),
        ({"within": "0"}, "entry 2: 'within' has to be above zero"),
        ({"count": "3"}, "entry 2: 'count' is not a known key"),
    ],
)
def test_what_is_wrong_is_named_with_the_entry(
    tmp_path: Path, changes: dict[str, str], message: str
) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        read(tmp_path, entry(1), entry(2, **changes))


def test_a_misspelled_word_is_answered_with_the_three_that_exist(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError) as failure:
        read(tmp_path, entry(1, seen='"partly"'))

    assert str(failure.value).endswith(
        "entry 1: 'seen' is 'partly', and it has to be 'seen', 'partly seen' or 'invented'"
    )


def test_a_number_that_disappears_is_named(tmp_path: Path) -> None:
    others = [entry(number) for number in range(1, 15) if number != 12]

    with pytest.raises(LidarTo3dError, match=r"number 12 is missing.*add 12 to 'retired'"):
        read(tmp_path, *others)

    assert len(read(tmp_path, *others, retired="[12]").entries) == 13


def test_a_number_that_is_used_twice_is_named(tmp_path: Path) -> None:
    entries = [entry(number) for number in range(1, 8)]

    with pytest.raises(LidarTo3dError, match="two entries have the number 7"):
        read(tmp_path, *entries, entry(7))


def test_a_retired_number_cannot_come_back(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="number 2 is retired"):
        read(tmp_path, entry(1), entry(2), retired="[2]")


def test_numbers_begin_at_1(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="begin at 1"):
        read(tmp_path, entry(0), entry(1))


@pytest.mark.parametrize(
    ("head", "message"),
    [("reviewed = true", "'reviewed' has to be a day"), ("revewed = 2026-12-27", "'revewed'")],
)
def test_the_day_of_the_review_is_a_day(tmp_path: Path, head: str, message: str) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        read(tmp_path, entry(1), head=head)


def test_an_empty_list_is_refused(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match=r"no \[\[part\]\]"):
        read(tmp_path)


REASONS = """
[[reason]]
check = "distance"
region = "rear_wing"
why = "A tree hides this wall"

[[reason]]
check = "parts list"
entry = 12
why = "The scan has a hole here"

[[reason]]
check = "thin surface"
entry = 12
facing = "up"
why = "Leaves lie on it"
"""


def test_reasons(tmp_path: Path) -> None:
    path = tmp_path / "reasons.toml"
    assert read_reasons(path) == []

    path.write_text(REASONS)

    assert read_reasons(path) == [
        Reason(Check.DISTANCE, "A tree hides this wall", region=Region.REAR_WING),
        Reason(Check.PARTS_LIST, "The scan has a hole here", entry=12),
        Reason(Check.THIN_SURFACE, "Leaves lie on it", entry=12, facing=Facing.UP),
    ]


def test_a_reason_for_the_distance_of_a_thing_names_its_entry(tmp_path: Path) -> None:
    path = tmp_path / "reasons.toml"
    path.write_text(REASONS.replace('region = "rear_wing"', "entry = 13"))

    reason = read_reasons(path)[0]

    assert reason == Reason(Check.DISTANCE, "A tree hides this wall", entry=13)
    assert reason.subject == (Check.DISTANCE, 13, None, None)


@pytest.mark.parametrize(("reaches", "is_refused"), [(0.025, False), (0.01, True)])
def test_how_far_a_reason_reaches(tmp_path: Path, reaches: float, is_refused: bool) -> None:
    path = tmp_path / "reasons.toml"
    path.write_text(REASONS.replace('region = "rear_wing"', f"entry = 13\nreaches = {reaches}"))

    if is_refused:
        with pytest.raises(LidarTo3dError, match=r"entry 13 reaches to 1 cm.*no failure"):
            read_reasons(path)
    else:
        assert read_reasons(path)[0].reaches == reaches


@pytest.mark.parametrize("subject", ["", 'region = "front"\nentry = 13'], ids=["none", "both"])
def test_a_reason_for_the_distance_of_a_region_or_a_thing(tmp_path: Path, subject: str) -> None:
    path = tmp_path / "reasons.toml"
    path.write_text(REASONS.replace('region = "rear_wing"', subject))

    with pytest.raises(LidarTo3dError, match=r"\[\[reason\]\] 1: .*'region' or an 'entry'"):
        read_reasons(path)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('why = "Leaves lie on it"', 'why = ""', r"\[\[reason\]\] 3: 'why' is empty"),
        ('facing = "up"\n', "", r"\[\[reason\]\] 3: 'facing' is missing"),
        ('region = "rear_wing"', 'region = "rear"', r"\[\[reason\]\] 1: 'region' is 'rear'"),
        ("entry = 12\nwhy", 'entry = 12\nfacing = "up"\nwhy', "'facing' is not a known key"),
        ('"thin surface"\nentry = 12\nfacing = "up"', '"parts list"\nentry = 12', "3 explains"),
    ],
)
def test_a_mistake_in_the_reasons(tmp_path: Path, old: str, new: str, message: str) -> None:
    path = tmp_path / "reasons.toml"
    assert old in REASONS
    path.write_text(REASONS.replace(old, new))

    with pytest.raises(LidarTo3dError, match=message):
        read_reasons(path)
