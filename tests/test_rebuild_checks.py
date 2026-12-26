"""The rebuild against the parts list and the scan, on church files made without Blender."""

import json
import re
import shutil
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from PIL import Image
from rebuild_church import Made, built_house, changed, moved

from lidar_to_3d import LidarTo3dError
from rebuild import blueprint, checks
from rebuild.__main__ import main
from rebuild.blueprint import Blueprint
from rebuild.box import Box
from rebuild.building import Building
from rebuild.checks import EntryResult, Pictures, RegionResult, Report, State, ThingResult
from rebuild.parts import Action, Check, Entry, PartsList, Reason, Region, Seen
from rebuild.volumes import Volumes

PARTS = PartsList.read(scene.FOLDER / "parts.toml")
VOLUMES = Volumes.read(scene.FOLDER / "volumes.py")


def examine(
    house: list[Made],
    parts: PartsList = PARTS,
    reasons: tuple[Reason, ...] = (),
    points: np.ndarray | None = None,
) -> Report:
    cloud = scene.points() if points is None else points
    church = churches.church(house)
    return checks.examine(parts, VOLUMES, reasons, church, [cloud.astype(np.float32)])


def entry(report: Report, number: int) -> EntryResult:
    (found,) = [result for result in report.entries if result.number == number]
    return found


def region(report: Report, name: str) -> RegionResult:
    (found,) = [result for result in report.regions if result.region == name]
    return found


def with_entry(number: int, **changes: object) -> PartsList:
    """The list of the small house with one entry changed."""
    entries = [replace(e, **changes) if e.number == number else e for e in PARTS.entries]
    return replace(PARTS, entries=entries)


def test_the_house_as_it_should_be() -> None:
    report = examine(built_house())

    assert report.open == 0
    assert {r.number: r.state for r in report.entries} == {
        **dict.fromkeys([1, 2, 3, 4, 6, 7, 8, 10, 11], State.OK),
        5: State.LEFT_OUT,
    }
    assert [r.state for r in report.regions] == [State.OK] * 4 + [State.ROUGH]
    assert all((r.median or 0) < 0.002 for r in report.regions)


# --- the parts list


def test_a_missing_conductor() -> None:
    report = examine([made for made in built_house() if made.name != "Conductor"])

    found = entry(report, 3)
    assert found.state is State.FAILED
    assert found.problems == ["missing: nothing was built at -3.03, 2.03, 2.50"]
    # The distance does not notice.
    assert region(report, "nave").state is State.OK
    assert report.open == 1


def test_a_bell_in_the_wrong_place() -> None:
    house = built_house()
    bell = scene.ball(scene.BELLS[1], scene.BELL_RADIUS)

    report = examine(changed(house, "Bell 2", shape=moved(bell, y=-0.5)))

    (problem,) = entry(report, 2).problems
    assert problem == (
        "misplaced: 'Bell 2' for place 2 of 2, at 1.50, 1.40, 5.00: 0.50 m too far to the front"
    )


def test_every_direction_and_side_is_measured() -> None:
    body = scene.slab((-3.0, 7.7, 0, 3.8, 8.6, 5.0), cells=1)

    (problem,) = entry(examine(changed(built_house(), "Back wall", shape=body)), 11).problems

    assert problem.endswith(
        ": 0.40 m too far to the right, 0.40 m too far to the back, 0.50 m too far to the top, "
        "its width is 6.80 m instead of 6.00 m, its depth is 0.90 m instead of 0.50 m, "
        "its height is 5.00 m instead of 4.00 m"
    )


@pytest.mark.parametrize(("off", "is_right"), [(0.1, True), (0.11, False)])
def test_ten_centimetres_are_allowed(off: float, is_right: bool) -> None:
    bell = scene.ball(scene.BELLS[0], scene.BELL_RADIUS)

    report = examine(changed(built_house(), "Bell 1", shape=moved(bell, z=off)))

    assert (entry(report, 2).state is State.OK) == is_right


@pytest.mark.parametrize(("depth", "is_right"), [(7.7, True), (7.9, False)])
def test_a_long_side_may_differ_by_a_tenth(depth: float, is_right: bool) -> None:
    middle = (0.4 + 7.5) / 2
    walls = scene.slab((-3, middle - depth / 2, 0, 3, middle + depth / 2, 3.9), cells=1)

    report = examine(changed(built_house(), "Side walls", shape=walls))

    assert (entry(report, 7).state is State.OK) == is_right


def test_an_entry_can_allow_more() -> None:
    bell = scene.ball(scene.BELLS[0], scene.BELL_RADIUS)
    house = changed(built_house(), "Bell 1", shape=moved(bell, x=0.3))

    assert entry(examine(house), 2).state is State.FAILED
    assert entry(examine(house, with_entry(2, within=0.5)), 2).state is State.OK


def test_a_forgotten_window() -> None:
    report = examine([made for made in built_house() if made.name != "Window 3"])

    assert entry(report, 4).problems == [
        "missing: nothing was built for place 3 of 5, at 3.03, 4.20, 2.00"
    ]


def test_a_window_too_many() -> None:
    extra = Made("Window 6", "nave", scene.slab((3, 3.3, 1.4, 3.06, 3.7, 2.6), cells=1), 4)

    report = examine([*built_house(), extra])

    assert entry(report, 4).problems == [
        "too many: 'Window 6' has no place on the list, which has 5"
    ]


def test_a_detail_belongs_to_its_thing() -> None:
    """It is no second thing, and it counts for the size."""
    bar = scene.slab((3.05, 1.3, 1.4, 3.07, 1.5, 3.5), cells=1)
    house = [*built_house(), Made("Bar", "nave", bar, parent="Window 1")]

    (problem,) = entry(examine(house), 4).problems

    assert "'Window 1' for place 1 of 5" in problem and "its height is 2.10 m" in problem


def test_as_many_things_as_possible_get_a_place_that_fits() -> None:
    """The nearest pair alone would leave a thing without a place that fits it."""
    fits = [[True, True], [True, False]]
    assert checks._match(fits, [[0.01, 0.05], [0.04, 0.09]]) == {0: 1, 1: 0}


def test_what_is_left_out_must_not_be_built() -> None:
    tree = Made("New tree", "nave", scene.ball(scene.TREE, 1.0), 5)

    report = examine([*built_house(), tree])

    found = entry(report, 5)
    assert found.state is State.FAILED
    assert found.problems == ["'New tree' was built, and the list leaves it out"]
    assert "  5 Tree: failed" in checks.summary(report, PARTS)


@pytest.mark.parametrize("number", [9, 12], ids=["retired", "unknown"])
def test_a_number_that_the_list_does_not_know(number: int) -> None:
    thing = Made("Weather vane", "nave", scene.slab((0, 4, 4, 0.1, 4.1, 5), cells=1), number)

    report = examine([*built_house(), thing])

    assert [(stray.part, stray.entry) for stray in report.strays] == [("Weather vane", number)]
    assert report.open == 1
    line = f"  'Weather vane': failed: the list has no entry {number}"
    assert line in checks.summary(report, PARTS)


@pytest.mark.parametrize(("count", "state"), [(5, State.FAILED), (20, State.OK)])
def test_an_entry_called_seen_has_points(count: int, state: State) -> None:
    vane = Entry(
        12, "Vane", Region.NAVE, Action.BUILD, Seen.SEEN, [Box.of([0, 4, 5, 0.1, 4.1, 5.1])]
    )
    parts = replace(PARTS, entries=[*PARTS.entries, vane])
    house = [*built_house(), Made("Vane", "nave", scene.slab((0, 4, 5, 0.1, 4.1, 5.1)), 12)]
    front = np.column_stack(
        [np.linspace(0.01, 0.09, count), np.full(count, 4.0), np.full(count, 5.05)]
    )
    zones = {**VOLUMES.zones, Region.NAVE: [*VOLUMES.zones[Region.NAVE], Box.of(
        [-1, 3.5, 4.5, 1, 5, 6])]}  # fmt: skip
    volumes = replace(VOLUMES, zones=zones)

    cloud = np.concatenate([scene.points(), front]).astype(np.float32)
    report = checks.examine(parts, volumes, [], churches.church(house), [cloud])

    found = entry(report, 12)
    assert found.state is state
    if state is State.FAILED:
        (problem,) = found.problems
        assert "the scan hardly shows it" in problem and problem.endswith("the best has 5")


# --- the distance


def plate(distances: np.ndarray, extra: list[Entry] | None = None, rough: bool = False) -> Report:
    """The report on one large level plate, with a point at each of these distances above it."""
    generator = np.random.default_rng(1)
    places = generator.uniform(0.5, 9.5, (len(distances), 2))
    points = np.column_stack([places, distances]).astype(np.float32)
    shape = scene.slab((0, 0, -1, 10, 10, 0), cells=1)
    made = [Made("Plate", "front", shape, None if rough else 1, rough=rough)]
    zones = {name: [Box.of([100 * i, 0, -2, 100 * i + 10, 10, 5])] for i, name in enumerate(Region)}
    plate = Entry(
        1, "Plate", Region.FRONT, Action.BUILD, Seen.PARTLY, [Box.of([0, 0, -1, 10, 10, 0])]
    )
    return checks.examine(
        PartsList([plate, *(extra or [])], [], None),
        Volumes(ModuleType("volumes"), zones, {}),
        [],
        churches.church(made),
        [points],
    )


@pytest.mark.parametrize(
    ("most", "share", "state"),
    [
        (0.007, 0.86, State.OK),
        (0.007, 0.84, State.FAILED),
        (0.0098, 0.86, State.OK),
        (0.0102, 0.86, State.FAILED),
    ],
)
def test_the_limits_of_a_region(most: float, share: float, state: State) -> None:
    distances = np.full(10_000, most)
    distances[round(10_000 * share) :] = 0.03

    found = region(plate(distances), "front")

    assert found.state is state
    assert found.median == pytest.approx(most, abs=0.0001)
    assert found.near == pytest.approx(share)
    assert found.points == 10_000


def test_a_wall_that_was_not_built_counts_against_its_region() -> None:
    distances = np.full(10_000, 0.001)
    distances[8_000:] = 3.0

    found = region(plate(distances), "front")

    assert found.state is State.FAILED
    assert (found.median or 1) < 0.002
    assert found.near == 0.8


def test_the_nearest_surface_may_be_in_another_region() -> None:
    """The front wall's back belongs to the front, and its points to the zone of the towers."""
    report = examine([made for made in built_house() if not made.name.startswith("Bell")])

    assert (region(report, "towers").near or 0) > 0.8


def test_the_place_of_a_left_out_thing_does_not_count() -> None:
    distances = np.full(9_000, 0.007)
    tree = Entry(2, "Tree", Region.FRONT, Action.LEAVE_OUT, Seen.SEEN, [Box.of([2, 2, 1, 8, 8, 4])])
    leaves = np.linspace(1.5, 3.5, 100_000)
    is_in_tree = np.random.default_rng(1).uniform(0.5, 9.5, (len(leaves) + 9_000, 2))[9_000:]
    is_in_tree = ((is_in_tree > 2) & (is_in_tree < 8)).all(axis=1)

    without = region(plate(distances, [tree]), "front")
    with_tree = region(plate(np.concatenate([distances, leaves]), [tree]), "front")
    not_listed = region(plate(np.concatenate([distances, leaves])), "front")

    assert with_tree.points == without.points + np.count_nonzero(~is_in_tree)
    assert not_listed.points == 109_000 and not_listed.state is State.FAILED


def test_a_region_is_the_same_with_and_without_the_tree() -> None:
    """The tree has a third of the region's points here, in the middle of the house."""
    box = Box.of([-1, 3, 1, 1, 5, 3])
    parts = with_entry(5, places=[box])
    nave = scene.points()[VOLUMES.zones[Region.NAVE][0].holds(scene.points())]
    tree = np.random.default_rng(1).uniform(box.lower, box.upper, (len(nave) // 2, 3))

    house = built_house()
    without = region(examine(house, parts, points=nave), "nave")
    with_tree = region(examine(house, parts, points=np.concatenate([nave, tree])), "nave")

    assert with_tree == without
    assert without.points == len(nave)
    # Where the tree is not on the list, it counts.
    not_listed = region(examine(house, points=np.concatenate([nave, tree])), "nave")
    assert not_listed.state is State.FAILED


# --- the distance of each thing

SIGNS = {"First sign": 3.0, "Second sign": 7.0}  # where they stand along x
PARTS_OF_SIGNS = PartsList(
    [
        Entry(
            1, "Plate", Region.FRONT, Action.BUILD, Seen.PARTLY, [Box.of([0, 0, -1, 10, 10, 0])]
        ),
        Entry(
            2, "Signs", Region.FRONT, Action.BUILD, Seen.SEEN,
            [Box.of([x, 4, 1, x + 0.2, 5, 2]) for x in SIGNS.values()],
        ),
    ],
    [],
    None,
)  # fmt: skip


def signs(
    off: dict[str, float] | None = None,
    counts: tuple[int, int] = (100, 100),
    seen: Seen = Seen.SEEN,
    reasons: tuple[Reason, ...] = (),
    far: float = 0.0,
    rough: bool = False,
) -> Report:
    """A large plate as entry 1, and on it two upright signs as entry 2, which face to the left.

    `off` says how far a sign was built too far to the right. The scan has `counts` points on
    their faces, of which a share `far` lies 5 cm in front of them.
    """
    generator = np.random.default_rng(3)
    level = np.column_stack([generator.uniform(0.5, 9.5, (9_800, 2)), np.zeros(9_800)])
    clouds = [level]
    made = [
        Made("Plate", "front", scene.slab((0, 0, -1, 10, 10, 0), cells=1), None if rough else 1)
    ]
    for (name, x), count in zip(SIGNS.items(), counts, strict=True):
        face = np.column_stack(
            [np.full(count, x), *generator.uniform((4.1, 1.1), (4.9, 1.9), (count, 2)).T]
        )
        face[: round(far * count), 0] -= 0.05
        clouds.append(face)
        shape = scene.slab((x, 4, 1, x + 0.2, 5, 2), cells=1)
        shape = moved(shape, x=(off or {}).get(name, 0.0))
        made.append(Made(name, "front", shape, None if rough else 2, str(seen)))
    if rough:
        made = [replace(part, rough=True) for part in made]
    zones = {name: [Box.of([100 * i, 0, -2, 100 * i + 10, 10, 5])] for i, name in enumerate(Region)}
    plate, both = PARTS_OF_SIGNS.entries
    return checks.examine(
        replace(PARTS_OF_SIGNS, entries=[plate, replace(both, seen=seen)]),
        Volumes(ModuleType("volumes"), zones, {}),
        reasons,
        churches.church(made),
        [np.concatenate(clouds).astype(np.float32)],
    )


def thing(report: Report, name: str) -> ThingResult:
    (found,) = [result for result in report.things if result.thing == name]
    return found


@pytest.mark.parametrize("seen", [Seen.SEEN, Seen.PARTLY])
def test_a_small_thing_in_a_large_region_fails_alone(seen: Seen) -> None:
    report = signs({"First sign": 0.03}, seen=seen)

    front = region(report, "front")
    assert front.state is State.OK and front.points == 10_000
    found = thing(report, "First sign")
    assert (found.entry, found.points, found.state) == (2, 100, State.FAILED)
    assert found.median == pytest.approx(0.03, abs=0.0002)
    assert found.near == 0
    assert report.open == signs(seen=seen).open + 1
    (line,) = [line for line in checks.summary(report, PARTS_OF_SIGNS) if "'First sign'" in line]
    assert line.startswith("  2 Signs, 'First sign': failed: median 3.00 cm, 0% within 2 cm, 100 ")


def test_only_the_thing_that_is_off_fails() -> None:
    report = signs({"Second sign": 0.03})

    assert thing(report, "First sign").state is State.OK
    assert thing(report, "Second sign").state is State.FAILED
    assert thing(report, "Plate").state is State.OK


@pytest.mark.parametrize(("off", "state"), [(0.0098, State.OK), (0.0102, State.FAILED)])
def test_the_limit_of_a_thing(off: float, state: State) -> None:
    assert thing(signs({"First sign": off}), "First sign").state is state


@pytest.mark.parametrize(("count", "state"), [(0, State.FEW), (99, State.FEW), (100, State.FAILED)])
def test_a_thing_with_few_points_is_listed(count: int, state: State) -> None:
    report = signs({"First sign": 0.03}, counts=(count, 100))

    found = thing(report, "First sign")
    assert (found.points, found.state) == (count, state)
    assert (found.median is None) == (count == 0)
    fails = [result.thing for result in report.things if result.state is State.FAILED]
    assert fails == (["First sign"] if state is State.FAILED else [])


def test_an_invented_thing_is_not_judged() -> None:
    report = signs({"First sign": 0.03}, seen=Seen.INVENTED)

    found = thing(report, "First sign")
    assert (found.state, found.points) == (State.INVENTED, 100)
    assert report.open == signs(seen=Seen.PARTLY).open == 4  # the regions without points


def test_a_rough_region_has_no_thing_to_judge() -> None:
    report = signs({"First sign": 0.03}, rough=True)

    assert region(report, "front").state is State.ROUGH
    assert report.things == []
    assert report.open == signs(seen=Seen.PARTLY).open == 4  # the regions without points


def test_the_share_of_a_thing_is_shown_and_not_judged() -> None:
    found = thing(signs(far=0.4), "First sign")

    assert found.state is State.OK
    assert found.near == pytest.approx(0.6)


def test_a_detail_counts_for_its_thing() -> None:
    """The points on a bar in front of the window are those of the window."""
    bar = Made(
        "Bar", "nave", scene.slab((3.06, 1.0, 1.4, 3.1, 1.8, 2.6), cells=1), parent="Window 1"
    )
    face = np.random.default_rng(1).uniform((3.1, 1.05, 1.45), (3.1, 1.75, 2.55), (500, 3))

    before = examine(built_house())
    after = examine([*built_house(), bar], points=np.concatenate([scene.points(), face]))

    assert [found.thing for found in after.things] == [found.thing for found in before.things]
    assert thing(after, "Window 1").points >= 500


DOOR = "It stood open in the scan and is built closed"


def test_the_distance_of_a_thing_can_have_a_reason() -> None:
    report = signs(
        {"First sign": 0.03, "Second sign": 0.02}, reasons=(Reason(Check.DISTANCE, DOOR, entry=2),)
    )

    # One reason is for all things of its entry.
    for name in SIGNS:
        assert (thing(report, name).state, thing(report, name).reason) == (State.FAILED, DOOR)
    assert not [
        found for found in report.things if found.state is State.FAILED and not found.reason
    ]
    assert report.not_needed == []
    lines = "\n".join(checks.summary(report, PARTS_OF_SIGNS))
    assert f"'First sign': failed, with the reason: {DOOR}: median 3.00 cm" in lines


def test_a_reason_that_no_thing_needs() -> None:
    reason = Reason(Check.DISTANCE, DOOR, entry=2)

    report = signs(reasons=(reason,))

    assert report.not_needed == [reason]
    line = "The reason for 'distance, 2' can be removed: nothing fails there."
    assert line in checks.summary(report, PARTS_OF_SIGNS)


# --- rough regions and reasons


def rough_house() -> list[Made]:
    none = np.empty((0, 3))
    return [
        Made(s.name, name, scene.Surface(s.vertices, s.triangles, none), rough=True)
        for name, shapes in VOLUMES.rough.items()
        for s in shapes
    ]


def test_rough_regions_are_measured_and_not_judged() -> None:
    report = examine(rough_house())

    assert report.open == 0
    assert [r.state for r in report.regions] == [State.ROUGH] * 5
    assert all(r.median is not None and r.points > 1000 for r in report.regions)
    states = {r.number: r.state for r in report.entries}
    assert states.pop(5) is State.LEFT_OUT
    assert set(states.values()) == {State.NOT_BUILT}
    assert {thin.state for thin in report.thin} == {State.ROUGH}


def test_a_reason_for_a_failure() -> None:
    house = [made for made in built_house() if made.name != "Conductor"]
    reason = Reason(Check.PARTS_LIST, "It fell down in a storm", entry=3)

    report = examine(house, reasons=(reason,))

    assert entry(report, 3).state is State.FAILED
    assert entry(report, 3).reason == "It fell down in a storm"
    assert report.open == 0 and report.not_needed == []
    lines = checks.summary(report, PARTS)
    assert "  3 Lightning conductor: failed, with the reason: It fell down in a storm" in lines


def test_a_reason_for_a_region() -> None:
    house = [made for made in built_house() if made.name not in ("Side walls", "Roof")]
    reason = Reason(Check.DISTANCE, "A tree hides this wall", region=Region.NAVE)

    report = examine(house, reasons=(reason,))

    found = region(report, "nave")
    assert (found.state, found.reason) == (State.FAILED, "A tree hides this wall")


def test_a_reason_that_is_not_needed() -> None:
    reasons = (
        Reason(Check.PARTS_LIST, "It fell down in a storm", entry=3),
        Reason(Check.DISTANCE, "A tree hides this wall", region=Region.NAVE),
    )

    report = examine(built_house(), reasons=reasons)

    assert report.not_needed == list(reasons)
    lines = checks.summary(report, PARTS)
    assert "The reason for 'parts list, 3' can be removed: nothing fails there." in lines
    assert "The reason for 'distance, nave' can be removed: nothing fails there." in lines


# --- the command


@pytest.fixture(scope="module")
def files(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    folder = tmp_path_factory.mktemp("files")
    return scene.write_scan(folder / "house.ply"), scene.write_model(folder / "house.glb")


@pytest.fixture
def house(tmp_path: Path) -> Path:
    return Path(shutil.copytree(scene.FOLDER, tmp_path / "house"))


def test_the_command_and_its_exit_code(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    options = ["check", "--building", str(house), "--out", str(out), "--without-pictures"]
    blueprint.make(Building.read(house), *files, out, with_pictures=False)
    churches.write(churches.church(built_house()), out)

    assert main(options) == 0
    assert "Nothing is left open." in capsys.readouterr().out
    assert Report.read(out / "checks.json") == examine(built_house())

    broken = [made for made in built_house() if made.name != "Conductor"]
    churches.write(churches.church(broken), out)
    assert main(options) == 1
    printed = capsys.readouterr().out
    assert "3 Lightning conductor: failed" in printed
    assert "1 failures have no reason." in printed

    (house / "reasons.toml").write_text(
        '[[reason]]\ncheck = "parts list"\nentry = 3\nwhy = "It fell down in a storm"\n'
    )
    assert main(options) == 0
    assert "with the reason: It fell down in a storm" in capsys.readouterr().out
    saved = Report.read(out / "checks.json")
    assert entry(saved, 3).reason == "It fell down in a storm"


def test_the_command_on_the_skeleton(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    options = ["check", "--building", str(house), "--out", str(out), "--without-pictures"]
    blueprint.make(Building.read(house), *files, out, with_pictures=False)
    churches.write(churches.church(rough_house()), out)

    assert main(options) == 0

    printed = capsys.readouterr().out
    for name in Region:
        assert re.search(rf"^  {name}: rough.*: median \d+\.\d cm, \d+% within 2 cm", printed, re.M)
    built = sum(each.is_built for each in PARTS.entries)
    assert f"  {State.OK}: 0\n  {State.NOT_BUILT}: {built}\n" in printed
    assert "Nothing is left open." in printed


def test_a_reason_for_a_thin_surface_lets_the_command_succeed(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    options = ["check", "--building", str(house), "--out", str(out), "--without-pictures"]
    blueprint.make(Building.read(house), *files, out, with_pictures=False)
    ledge = scene.slab((*scene.LEDGE[:5], scene.LEDGE[5] + 0.05), cells=1)
    churches.write(churches.church(changed(built_house(), "Ledge", shape=ledge)), out)

    assert main(options) == 1
    assert "1 Ledge on the front, facing up: failed: " in capsys.readouterr().out

    (house / "reasons.toml").write_text(
        '[[reason]]\ncheck = "thin surface"\nentry = 1\nfacing = "up"\nwhy = "Leaves lie on it"\n'
    )
    assert main(options) == 0
    printed = capsys.readouterr().out
    assert "1 Ledge on the front, facing up: failed, with the reason: Leaves lie on it" in printed


def test_a_thing_that_is_off_and_the_command(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    bell = moved(scene.ball(scene.BELLS[0], scene.BELL_RADIUS), y=0.04)
    out, options = checked(house, tmp_path, files, changed(built_house(), "Bell 1", shape=bell))

    assert main(options) == 1
    assert "  2 Bells, 'Bell 1': failed: median " in capsys.readouterr().out

    (house / "reasons.toml").write_text(
        '[[reason]]\ncheck = "distance"\nentry = 2\nwhy = "The wind moved it"\n'
    )
    assert main(options) == 0
    printed = capsys.readouterr().out
    assert "'Bell 1': failed, with the reason: The wind moved it: median " in printed
    saved = Report.read(out / "checks.json")
    assert thing(saved, "Bell 1").reason == "The wind moved it"
    assert thing(saved, "Bell 2").state is State.OK

    assert main([*options, "--region", "towers"]) == 0
    alone = Report.read(out / "checks-towers.json")
    assert [found.thing for found in alone.things] == ["Bell 1", "Bell 2"]
    assert main([*options, "--region", "front"]) == 0
    assert "Bell 1" not in capsys.readouterr().out.split("Only the region 'front'")[1]


def test_a_report_without_the_things_is_refused(tmp_path: Path) -> None:
    """One that an earlier version wrote."""
    file = tmp_path / "checks.json"
    examine(built_house()).write(file)
    saved = json.loads(file.read_text())
    del saved["things"]
    file.write_text(json.dumps(saved))

    with pytest.raises(LidarTo3dError, match=r"earlier version.*python -m rebuild check"):
        Report.read(file)


# --- one region


def checked(
    house: Path, tmp_path: Path, files: tuple[Path, Path], parts: list[Made]
) -> tuple[Path, list[str]]:
    """The output folder with a blueprint and this church, and the options of the command."""
    out = tmp_path / "out"
    blueprint.make(Building.read(house), *files, out, with_pictures=False)
    churches.write(churches.church(parts), out)
    return out, ["check", "--building", str(house), "--out", str(out), "--without-pictures"]


def test_a_region_alone_is_measured_as_in_the_whole_check(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    ledge = scene.slab((*scene.LEDGE[:5], scene.LEDGE[5] + 0.05), cells=1)
    out, options = checked(house, tmp_path, files, changed(built_house(), "Ledge", shape=ledge))
    assert main(options) == 1
    before = (out / "checks.json").read_bytes()
    whole = Report.read(out / "checks.json")
    capsys.readouterr()

    assert main([*options, "--region", "front"]) == 1

    assert (out / "checks.json").read_bytes() == before
    alone = Report.read(out / "checks-front.json")
    assert (whole.only, alone.only) == (None, Region.FRONT)
    assert alone.regions == [region(whole, "front")]
    assert alone.regions[0].points > 1000
    numbers = [each.number for each in PARTS.entries if each.region is Region.FRONT]
    assert alone.entries == [entry(whole, number) for number in numbers]
    surfaces = [thin for thin in whole.thin if thin.surface.region is Region.FRONT]
    assert alone.thin == surfaces and any(thin.state is State.FAILED for thin in surfaces)
    printed = capsys.readouterr().out
    assert printed.startswith("Only the region 'front' was checked, ")
    assert "checks-front.json" in printed
    assert "nave" not in printed


def test_a_region_alone_ignores_a_failure_in_another_region(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    broken = [made for made in built_house() if made.name != "Bell 1"]
    stray = Made("Vane", "towers", scene.slab((0, 4, 5, 0.1, 4.1, 5.1), cells=1), 99)
    _, options = checked(house, tmp_path, files, [*broken, stray])

    assert main(options) == 1
    assert main([*options, "--region", "towers"]) == 1
    printed = capsys.readouterr().out
    assert "2 Bells: failed" in printed
    assert "'Vane': failed" in printed

    assert main([*options, "--region", "front"]) == 0
    printed = capsys.readouterr().out
    assert "failed" not in printed
    assert "Nothing is left open." in printed


def test_a_region_alone_uses_only_its_own_reasons(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    broken = [made for made in built_house() if made.name not in ("Bell 1", "Door handle")]
    _, options = checked(house, tmp_path, files, broken)
    (house / "reasons.toml").write_text(
        '[[reason]]\ncheck = "parts list"\nentry = 2\nwhy = "It was sold"\n'
        '[[reason]]\ncheck = "distance"\nregion = "nave"\nwhy = "A tree hides it"\n'
        '[[reason]]\ncheck = "parts list"\nentry = 10\nwhy = "It fell off"\n'
    )

    assert main([*options, "--region", "front"]) == 0

    printed = capsys.readouterr().out
    assert "with the reason: It fell off" in printed
    # That of the towers is needed, and only the whole check can tell for the nave.
    assert "can be removed" not in printed


def test_a_region_that_does_not_exist(
    house: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ["check", "--building", str(house), "--out", str(tmp_path / "out")]
    with pytest.raises(SystemExit) as caught:
        main([*options, "--region", "roof"])

    assert caught.value.code == 2
    message = capsys.readouterr().err
    assert "'roof'" in message
    assert all(str(each) in message for each in Region)


def test_the_check_refuses_a_blueprint_of_another_frame(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    blueprint.make(Building.read(house), *files, out, with_pictures=False)
    churches.write(churches.church(built_house()), out)
    file = house / "building.toml"
    file.write_text(file.read_text().replace("front = 44.3", "front = 44.4"))

    assert main(["check", "--building", str(house), "--out", str(out)]) == 1

    assert "python -m rebuild blueprint --scan" in capsys.readouterr().err
    assert not (out / "checks.json").exists()


def test_a_missing_report_is_explained(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="python -m rebuild check"):
        Report.read(tmp_path / "checks.json")


# --- the pictures


def alpha(path: Path) -> np.ndarray:
    return np.array(Image.open(path))[:, :, 3] > 127


@pytest.mark.blender
def test_pictures_of_the_house_and_of_a_copy_of_its_scan(
    house: Path, tmp_path: Path, files: tuple[Path, Path]
) -> None:
    building, out = Building.read(house), tmp_path / "out"
    made: Blueprint = blueprint.make(building, *files, out)
    shutil.copy(made.scan_file, out / "church.blend")
    pictures = Pictures(out)

    assert pictures.draw(building, made) == 4

    for camera in building.cameras:
        scan, rebuild = (alpha(pictures.path(of, camera.name, True)) for of in ("scan", "rebuild"))
        assert 0.05 < scan.mean() < 0.95
        assert np.mean(scan != rebuild) < 0.01
        colour = np.array(Image.open(pictures.path("scan", camera.name, False)))
        assert len(np.unique(colour[colour[:, :, 3] == 255], axis=0)) > 5
    # A house that stands elsewhere would show.
    scan = alpha(pictures.path("scan", "front", True))
    assert np.mean(scan != np.roll(scan, 4, axis=1)) > 0.01

    # The scan's pictures are drawn again only for a camera that changed.
    assert pictures.draw(building, made) == 0
    file = house / "building.toml"
    file.write_text(file.read_text().replace("lens = 28", "lens = 35"))
    assert pictures.draw(Building.read(house), made) == 2
    record = json.loads(pictures.record.read_text())
    assert record["cameras"]["street"]["lens"] == 35
