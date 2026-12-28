"""The rebuild against the parts list and the scan, on church files made without Blender."""

import json
import re
import shutil
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from PIL import Image
from rebuild_church import Made, built_house, changed, moved
from rebuild_scene import Vector

from lidar_to_3d import LidarTo3dError
from rebuild import blueprint, checks, rooms, surface
from rebuild.__main__ import main
from rebuild.assembly import Church
from rebuild.blueprint import Blueprint
from rebuild.box import Box
from rebuild.building import Building, Room
from rebuild.checks import (
    EntryResult,
    Pictures,
    RegionResult,
    Report,
    RoomResult,
    State,
    ThingResult,
)
from rebuild.parts import Action, Check, Entry, PartsList, Reason, Region, Seen
from rebuild.thin import Squares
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


# --- the mean surface of a relief that the scan cannot show


def sheet(z: float, waves: float = 0.0, long: float = 0.2) -> scene.Surface:
    """The upper side of the small house's roof, with waves along x that are so high and long."""
    half, start, end = scene.WIDTH / 2, 0.4, 7.5
    x, y = np.meshgrid(np.linspace(-half, half, 481), [start, end])
    height = z + waves / 2 * np.sin(2 * np.pi * x / long)
    left = np.arange(480)
    a, b, c, d = left, left + 1, left + 482, left + 481
    triangles = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return scene.Surface(
        np.stack([x, y, height], axis=-1).reshape(-1, 3), triangles, np.empty((0, 3))
    )


def tiled(
    too_low: float = 0.0, waves: float = 0.04, says_so: bool = True, long: float = 0.2
) -> list[Made]:
    z = 4.0 - too_low
    mean = sheet(z) if says_so else None
    return changed(built_house(), "Roof", shape=sheet(z, waves, long), mean=mean)


def test_a_roof_with_waves_is_measured_at_its_mean_surface() -> None:
    found = thing(examine(tiled()), "Roof")

    assert found.state is State.OK
    assert found.median is not None and found.median < 0.001
    # The church still has the waves.
    church = churches.church(tiled())
    number = [part.name for part in church.parts].index("Roof")
    heights = church.triangles_of(number)[:, :, 2]
    assert [heights.min(), heights.max()] == pytest.approx([3.98, 4.02], abs=1e-4)


def test_a_roof_whose_mean_surface_is_too_low_fails() -> None:
    found = thing(examine(tiled(too_low=0.03)), "Roof")

    assert found.state is State.FAILED
    assert found.median == pytest.approx(0.03, abs=0.0005)


def test_a_part_that_states_no_mean_surface_is_measured_as_it_is_built() -> None:
    found = thing(examine(tiled(says_so=False)), "Roof")

    assert found.median is not None and 0.005 < found.median < 0.02


@pytest.mark.parametrize(
    ("too_low", "waves", "says_so", "state"),
    [
        (0.0, 0.14, True, State.OK),
        (0.0, 0.14, False, State.FAILED),
        (0.04, 0.04, True, State.FAILED),
    ],
)
def test_a_thin_surface_is_measured_at_the_mean_surface(
    too_low: float, waves: float, says_so: bool, state: State
) -> None:
    points = scene.points()
    is_on_roof = (np.abs(points[:, 2] - 4) < 1e-6) & (points[:, 1] > 0.4)
    few = np.random.default_rng(2).random(len(points)) < 0.25
    points = points[~is_on_roof | few]

    report = examine(tiled(too_low, waves, says_so, long=1.0), points=points)

    (found,) = [
        thin for thin in report.thin if (thin.surface.entry, thin.surface.facing) == (8, "up")
    ]
    assert found.surface.squares > 500
    assert found.state is state


# --- grass, which is no ground


def lawn(too_low: float, says_so: bool = True) -> ThingResult:
    """What the report says of a lawn that lies too low, with blades of up to 6 cm."""
    soil = scene.slab((0, 0, -1, 10, 10, -too_low), cells=1)
    feet = np.random.default_rng(3).uniform(0.1, 9.9, (20_000, 2))
    x, y = np.repeat(feet, 3, axis=0).T
    x += np.tile([0, 0.004, 0.002], len(feet))
    blades = scene.Surface(
        np.column_stack([x, y, np.tile([0, 0, 0.06], len(feet)) - too_low]),
        np.arange(3 * len(feet)).reshape(-1, 3),
        np.empty((0, 3)),
    )
    level = scene.Surface(
        np.array([(0, 0, -too_low), (10, 0, -too_low), (10, 10, -too_low), (0, 10, -too_low)]),
        np.array([(0, 1, 2), (0, 2, 3)]),
        np.empty((0, 3)),
    )
    house = [
        Made("Lawn", "front", soil, 1),
        Made(
            "Grass",
            "front",
            blades,
            seen="invented",
            parent="Lawn",
            mean=level if says_so else None,
        ),
    ]
    places = np.random.default_rng(4).uniform(0.5, 9.5, (20_000, 2))
    points = np.column_stack([places, np.zeros(len(places))]).astype(np.float32)
    zones = {name: [Box.of([100 * i, 0, -2, 100 * i + 10, 10, 5])] for i, name in enumerate(Region)}
    entry = Entry(1, "Lawn", Region.FRONT, Action.BUILD, Seen.SEEN, [Box.of([0, 0, -1, 10, 10, 0])])
    report = checks.examine(
        PartsList([entry], [], None),
        Volumes(ModuleType("volumes"), zones, {}),
        [],
        churches.church(house),
        [points],
    )
    return thing(report, "Lawn")


def test_grass_does_not_hide_a_lawn_that_is_too_low() -> None:
    found = lawn(0.1)

    assert found.state is State.FAILED
    assert found.median == pytest.approx(0.1, abs=0.0005)
    assert lawn(0.0).state is State.OK
    # Without its mean surface the blades themselves would be measured, and be nearer.
    assert (lawn(0.1, says_so=False).median or 1) < 0.09


# --- rooms into which no light may fall

# Up to just below the roof, because one sees a gap below it only from about its height.
ROOM = Room("hall", Region.NAVE, Box.of([-2.5, 1.0, 0.5, 2.5, 7.0, 3.88]))


def hollow(hole: bool = False, gap: bool = False, pane: bool = True) -> list[Made]:
    """The small house with walls 10 cm thick, whose window goes through the right one."""
    y, low, z = (scene.WINDOWS[0][i] for i in (1, 2, 5))
    top = 3.88 if gap else 3.9  # along one metre of the right wall
    walls = [
        (-3, 0.4, 0, -2.9, 7.5, 3.9),
        (-3, 0.4, 0, 3, 0.5, 3.9),
        (-3, 7.4, 0, 3, 7.5, 3.9),
        (2.9, 0.4, 0, 3, y, 3.9),
        (2.9, y, 0, 3, y + 0.8, low),
        (2.9, y, z, 3, y + 0.8, 3.9),
        (2.9, y + 0.8, 0, 3, 3, 3.9),
        (2.9, 3, 0, 3, 4, top),
        (2.9, 4, 0, 3, 7.5, 3.9),
    ]
    roof = [(-3, 0.4, 3.9, 3, 7.5, 4)]
    if hole:  # 10 by 10 cm
        roof = [
            (-3, 0.4, 3.9, 1, 7.5, 4),
            (1.1, 0.4, 3.9, 3, 7.5, 4),
            (1, 0.4, 3.9, 1.1, 5, 4),
            (1, 5.1, 3.9, 1.1, 7.5, 4),
        ]
    shapes = {
        name: scene.join([scene.slab(box, cells=1) for box in boxes])
        for name, boxes in (("Side walls", walls), ("Roof", roof))
    }
    house = [replace(made, shape=shapes.get(made.name, made.shape)) for made in built_house()]
    return house if pane else [made for made in house if made.name != "Window 1"]


def of_rooms(house: list[Made], *closed: Room, only: Region | None = None) -> Report:
    cloud = [scene.points().astype(np.float32)]
    return checks.examine(PARTS, VOLUMES, (), churches.church(house), cloud, only, closed)


def test_a_room_with_a_hole_in_its_roof() -> None:
    report = of_rooms(hollow(hole=True), ROOM)

    (found,) = report.rooms
    assert (found.room, found.region, found.state) == ("hall", Region.NAVE, State.FAILED)
    assert found.rays >= rooms.HOLE_FROM
    np.testing.assert_allclose(found.holes, [[1.05, 5.05, 3.95]], atol=0.12)
    assert report.open == of_rooms(hollow(hole=True)).open + 1
    (line,) = [line for line in checks.summary(report, PARTS) if "hall" in line]
    where = ", ".join(f"{value:.2f}" for value in found.holes[0])
    assert re.search(rf"hall: failed: {found.rays:,} of 2,000,000 rays .*{where}", line)


def test_a_closed_room() -> None:
    report = of_rooms(hollow(), ROOM)

    assert report.rooms == [RoomResult("hall", Region.NAVE, State.OK, 0, [])]
    assert "  hall: ok: closed" in checks.summary(report, PARTS)


def test_a_room_whose_window_has_no_pane() -> None:
    (found,) = of_rooms(hollow(pane=False), ROOM).rooms

    assert found.state is State.FAILED
    x, y, z = found.holes[0]
    assert 2.8 < x < 3.2 and 0.9 < y < 1.9 and 1.3 < z < 2.7


def test_a_room_with_a_gap_between_wall_and_roof() -> None:
    (found,) = of_rooms(hollow(gap=True), ROOM).rooms

    assert found.state is State.FAILED
    x, y, z = found.holes[0]
    assert 2.8 < x < 3.2 and 2.9 < y < 4.1 and z == pytest.approx(3.89, abs=0.1)


def test_a_room_with_several_holes_names_each() -> None:
    (found,) = of_rooms(hollow(hole=True, gap=True), ROOM).rooms

    x = sorted(hole[0] for hole in found.holes)
    assert x == pytest.approx([1.05, 3.0], abs=0.15)


def test_a_few_rays_out_of_a_room_are_named_and_not_judged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(rooms, "RAYS", 100_000)

    report = of_rooms(hollow(hole=True), ROOM)

    (found,) = report.rooms
    assert found.state is State.OK
    assert 0 < found.rays < rooms.HOLE_FROM and len(found.holes) == 1
    (line,) = [line for line in checks.summary(report, PARTS) if "hall" in line]
    assert "hall: ok: " in line and "too few for a hole" in line


def test_a_room_of_a_rough_region_is_measured_and_not_judged() -> None:
    house = [made for made in built_house() if made.region != "nave"]
    shell = scene.slab((-3, 0.4, 0, 3, 7.5, 4), "u", cells=1)

    house.append(Made("Rough nave", "nave", shell, rough=True))
    report = of_rooms(house, ROOM)

    (found,) = report.rooms
    assert found.state is State.ROUGH and found.rays > 100_000
    assert report.open == of_rooms(house).open


def test_a_check_of_one_region_looks_at_its_rooms_alone() -> None:
    back = Room("back", Region.REAR_WING, Box.of([-2, 7.6, 1, 2, 7.9, 2]))

    named = [
        [found.room for found in of_rooms(hollow(), ROOM, back, only=only).rooms]
        for only in (None, Region.NAVE, Region.FRONT)
    ]

    assert named == [["hall", "back"], ["hall"], []]


def test_a_report_with_rooms_reads_back(tmp_path: Path) -> None:
    report = of_rooms(hollow(hole=True), ROOM)
    report.write(tmp_path / "checks.json")

    assert Report.read(tmp_path / "checks.json") == report


def test_a_report_from_before_there_were_rooms_is_refused(tmp_path: Path) -> None:
    file = tmp_path / "checks.json"
    examine(built_house()).write(file)
    saved = json.loads(file.read_text())
    del saved["rooms"]
    file.write_text(json.dumps(saved))

    with pytest.raises(LidarTo3dError, match="earlier version"):
        Report.read(file)


def test_a_building_without_rooms_is_checked_as_before() -> None:
    building = Building.read(scene.FOLDER)
    report = examine(built_house())

    assert building.rooms == [] and report.rooms == [] and report.open == 0
    assert "room" not in "\n".join(checks.summary(report, PARTS)).lower()


# --- the search for the nearest surface


def marked_wall() -> list[Made]:
    """A wall that faces the front, with 1,600 marks of 1 cm on it, 12 triangles each."""
    places = [(0.025 * i, 0.025 * j) for i in range(40) for j in range(40)]
    marks = [
        scene.slab((x + 0.005, -0.004, z + 0.005, x + 0.015, 0.002, z + 0.015), cells=1)
        for x, z in places
    ]
    return [
        Made("Wall", "front", scene.slab((0, 0, 0, 1, 0.3, 1), cells=1), 1),
        Made("Marks", "front", scene.join(marks), 1),
    ]


def two_walls() -> list[Made]:
    """They meet at x 1 in one plane."""
    return [
        Made("Left wall", "front", scene.slab((0, 0, 0, 1, 0.3, 1), cells=1), 1),
        Made("Right wall", "front", scene.slab((1, 0, 0, 2, 0.3, 1), cells=1), 2),
    ]


def plain_search(squares: Squares, church: Church, place: np.ndarray) -> tuple[np.ndarray, int]:
    """The nearest place and its part, from a look at every triangle.

    Of those that are as near the lowest `kind` counts, and far from the wall only those that
    touch each other there.
    """
    kind = squares.solid._kind
    assert kind is not None
    corners = church.surface.corners
    there, away = surface.closest(corners, np.tile(place, (len(corners), 1)))
    if away.min() > surface.SETTLED:
        nearest = np.tile(there[away.argmin()], (len(corners), 1))
        there, away = surface.closest(corners, nearest)
    tied = np.flatnonzero(away <= away.min() + surface.TOUCHING)
    chosen = tied[np.lexsort([away[tied], kind[tied]])[0]]
    return there[chosen], int(church.part_of[chosen])


@pytest.mark.parametrize(
    ("house", "lower", "upper"),
    [
        (marked_wall, (0.1, -0.02, 0.1), (0.9, 0.02, 0.9)),
        (two_walls, (0.998, -0.02, 0.1), (1.002, 0.02, 0.9)),
        (marked_wall, (-1.0, -3.0, -1.0), (2.0, -0.05, 2.0)),
        (two_walls, (0.99, -3.0, 0.1), (1.01, -0.05, 0.9)),
    ],
    ids=["many marks", "a shared edge", "far from marks", "far from a shared edge"],
)
def test_the_search_finds_what_a_look_at_every_triangle_finds(
    house: Callable[[], list[Made]], lower: Vector, upper: Vector
) -> None:
    church = churches.church(house())
    squares = Squares(church)
    places = np.random.default_rng(5).uniform(lower, upper, (150, 3))
    if house is two_walls:  # many of them exactly before the shared edge
        places[:, 0] = np.round(places[:, 0] * 500) / 500
    places = places.astype(np.float32)
    # From afar a place moves by more than its distance changes, and Open3D has single precision.
    is_far = places[:, 1].max() < -surface.SETTLED

    there, triangle, distance = squares.solid.nearest(places)

    expected = [plain_search(squares, church, place) for place in places]
    exact = 1e-3 if is_far else 2e-5
    np.testing.assert_allclose(there, [place for place, _ in expected], atol=exact)
    assert church.part_of[triangle].tolist() == [part for _, part in expected]
    away = np.linalg.norm(places - np.array([place for place, _ in expected]), axis=1)
    np.testing.assert_allclose(distance, away, atol=2e-5)


def test_the_search_measures_few_of_the_triangles_in_its_lists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    solid = Squares(churches.church(marked_wall())).solid
    generator = np.random.default_rng(5)
    places = generator.uniform((0.1, -0.01, 0.1), (0.9, 0.0, 0.9), (2_000, 3)).astype(np.float32)
    cells, measure = solid._cells, surface.closest
    assert cells is not None
    listed = sum(len(row) for row, _ in cells.near(places))
    measured = []

    def counted(corners: np.ndarray, there: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        measured.append(len(there))
        return measure(corners, there)

    monkeypatch.setattr(surface, "closest", counted)
    solid.nearest(places)

    assert listed > 100 * len(places)
    assert sum(measured) < listed / 10


def test_the_search_has_the_same_lists_when_they_are_made_in_pieces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    church = churches.church([*marked_wall(), *two_walls()])
    whole = Squares(church).solid._cells
    monkeypatch.setattr(surface, "_PIECE", 1_000)
    pieces = Squares(church).solid._cells

    assert whole is not None and pieces is not None
    assert len(whole._triangle) > 10_000
    for name in ("_names", "_first", "_count", "_triangle"):
        np.testing.assert_array_equal(getattr(whole, name), getattr(pieces, name))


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


GRASS = "The points lie on blades of grass"


@pytest.mark.parametrize(
    ("off", "is_open", "said"),
    [
        (0.018, False, f"failed, with the reason, which reaches to 2.5 cm: {GRASS}: median 1.8"),
        (0.1, True, f"failed, and the reason reaches only to 2.5 cm: {GRASS}: median 10.0"),
    ],
)
def test_a_reason_reaches_as_far_as_it_says(
    tmp_path: Path, off: float, is_open: bool, said: str
) -> None:
    reason = Reason(Check.DISTANCE, GRASS, entry=2, reaches=0.025)

    report = signs({"First sign": off}, reasons=(reason,))
    report.write(tmp_path / "checks.json")
    report = Report.read(tmp_path / "checks.json")

    assert thing(report, "First sign").state is State.FAILED
    assert report.open == signs().open + is_open
    assert report.not_needed == []
    (line,) = [line for line in checks.summary(report, PARTS_OF_SIGNS) if "'First sign'" in line]
    assert said in line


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


def test_a_hole_in_a_room_makes_the_command_fail(
    house: Path, tmp_path: Path, files: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    text = (house / "building.toml").read_text()
    room = '[[room]]\nname = "hall"\nregion = "nave"\nbox = [-2.5, 1.0, 0.5, 2.5, 7.0, 3.5]\n'
    (house / "building.toml").write_text(f"{text}\n{room}")
    out, options = checked(house, tmp_path, files, hollow(hole=True))

    assert main(options) == 1
    assert "  hall: failed: " in capsys.readouterr().out

    churches.write(churches.church(hollow()), out)
    assert main(options) == 0
    assert "  hall: ok: closed" in capsys.readouterr().out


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
