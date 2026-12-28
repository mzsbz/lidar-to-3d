"""The real church's parts list, volumes and scripts fit together. Needs no scan."""

from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import astuple, fields, is_dataclass
from datetime import date
from importlib import import_module
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from rebuild import assembly, outlines, rooms
from rebuild.box import Box
from rebuild.building import CHURCH, Building, Room
from rebuild.church.front.faces import WALL
from rebuild.church.kit.faces import Face
from rebuild.church.nave import left as nave_left
from rebuild.church.nave import (
    left_lines,
    left_openings,
    left_tones,
    right_lines,
    right_openings,
    right_tones,
)
from rebuild.church.nave import middle as nave_back
from rebuild.church.nave import right as nave_right
from rebuild.church.rear_wing import left as wing_left
from rebuild.church.rear_wing import left_lines as wing_left_lines
from rebuild.church.rear_wing import left_openings as wing_left_openings
from rebuild.church.rear_wing import left_tones as wing_left_tones
from rebuild.church.rear_wing import middle as wing_back
from rebuild.church.rear_wing import right as wing_right
from rebuild.church.rear_wing import right_lines as wing_right_lines
from rebuild.church.rear_wing import right_openings as wing_right_openings
from rebuild.church.rear_wing import right_tones as wing_right_tones
from rebuild.church.towers.measures import Measures
from rebuild.church.volumes import AXIS_AT
from rebuild.parts import Entry, PartsList, Region
from rebuild.surface import Solid, Surface
from rebuild.views import Side
from rebuild.volumes import Volumes

# What the user settled before the list was written: it is not built, but it is on the list.
LEFT_OUT = ["car", "people", "poles", "signs", "scanned trees", "the main door"]

# So that the whole church stays quick to build and to draw.
MOST_TRIANGLES = {Region.FRONT: 500_000, Region.TOWERS: 700_000}
IN_WORK = [Region.NAVE, Region.REAR_WING]  # built, but not yet held to the list and to a limit
MOST_OF_ALL = 3_200_000  # with the rough shapes of the surroundings


@pytest.fixture(scope="module")
def parts() -> PartsList:
    return PartsList.read(Building.read(CHURCH).parts)


@pytest.fixture(scope="module")
def volumes() -> Volumes:
    return Volumes.read(Building.read(CHURCH).volumes)


def corners(volumes: Volumes, region: Region, prefix: str = "") -> tuple[np.ndarray, np.ndarray]:
    """The lowest and the highest x, y and z of a region's rough shapes with such a name."""
    shapes = [shape for shape in volumes.rough[region] if shape.name.startswith(prefix)]
    assert shapes, f"no rough shape of '{region}' is called '{prefix}...'"
    vertices = np.concatenate([shape.vertices for shape in shapes])
    return vertices.min(axis=0), vertices.max(axis=0)


def test_the_list_has_things_to_build_in_every_region(parts: PartsList) -> None:
    for region in Region:
        assert [entry for entry in parts.entries if entry.is_built and entry.region is region]


def test_the_church_records_three_rooms() -> None:
    assert Building.read(CHURCH).rooms == [
        Room("nave", Region.NAVE, Box.of([-9.5, 6, 2, 9.5, 31, 10.7])),
        Room("rear-wing-low", Region.REAR_WING, Box.of([-8.5, 33, 2, 8.5, 46.5, 6.8])),
        Room("rear-wing-upper", Region.REAR_WING, Box.of([-3.8, 33, 8, 3.8, 46.5, 11.6])),
    ]


def test_no_light_falls_into_a_room_of_the_rough_church(volumes: Volumes) -> None:
    shapes = [shape for region in Region for shape in volumes.rough[region]]
    starts = np.cumsum([0, *(len(shape.vertices) for shape in shapes)])
    triangles = [s.triangles + start for s, start in zip(shapes, starts, strict=False)]
    church = Surface(np.concatenate([s.vertices for s in shapes]), np.concatenate(triangles))

    for room in Building.read(CHURCH).rooms:
        assert rooms.leaving(room, Solid(church)) == (0, [])


def test_the_list_names_what_is_left_out(parts: PartsList) -> None:
    names = " ".join(entry.name.lower() for entry in parts.entries if not entry.is_built)

    assert [word for word in LEFT_OUT if word not in names] == []


def test_the_car_on_the_list_stands_in_front_of_the_church_and_is_left_out(
    parts: PartsList,
) -> None:
    (car,) = [entry for entry in parts.entries if entry.name == "Car"]

    assert not car.is_built
    assert all(place.upper[1] < 0 for place in car.places)  # the front is at zero


def test_every_place_on_the_list_is_a_solid_box(parts: PartsList) -> None:
    flat = [(e.number, p.numbers) for e in parts.entries for p in e.places if not p.is_solid]

    assert flat == []


def test_every_name_on_the_list_is_used_once(parts: PartsList) -> None:
    names = [entry.name for entry in parts.entries]

    assert sorted(names) == sorted(set(names))


def test_an_invented_or_doubtful_entry_on_the_list_says_why(parts: PartsList) -> None:
    def is_unexplained(entry: Entry) -> bool:
        return entry.is_built and entry.seen != "seen" and not entry.note

    assert [entry.number for entry in parts.entries if is_unexplained(entry)] == []


def test_the_leaves_of_the_main_door_are_partly_seen(parts: PartsList) -> None:
    """The scan shows them swung inwards. The user approved the corrected entry on the day that the
    list has, so that day did not move."""
    entry = parts.find(13)

    assert entry is not None
    assert (entry.name, entry.seen) == ("Leaves of the main door", "partly seen")
    for said in ("left one", "right one", "tall diamond", "small diamond", "white", "closed"):
        assert said in entry.note.lower()
    assert parts.reviewed == date(2026, 12, 26)


def test_what_is_built_lies_in_the_zone_of_its_region(parts: PartsList, volumes: Volumes) -> None:
    outside = [
        (entry.number, entry.name, place.numbers)
        for entry in parts.entries
        if entry.is_built
        for place in entry.places
        if not any(zone.holds(place.middle[None])[0] for zone in volumes.zones[entry.region])
    ]

    assert outside == []


def test_whatever_is_built_lies_in_a_close_view(parts: PartsList) -> None:
    """The pictures of whole sides carry too many numbers to tell one part from the next."""
    close = [view for view in Building.read(CHURCH).views if view.region is not None]
    unseen = [
        (entry.number, entry.name, place.numbers)
        for entry in parts.entries
        if entry.is_built
        for place in entry.places
        if not any(view.box.holds(place.middle[None])[0] for view in close)
    ]

    assert unseen == []


def test_no_part_of_the_church_is_hidden_by_what_is_left_out(parts: PartsList) -> None:
    """Points in a left-out box do not count, so a thing in its middle would not be checked."""
    hidden = [
        (entry.number, entry.name, left_out.numbers)
        for entry in parts.entries
        if entry.is_built and entry.region is not Region.SURROUNDINGS
        for place in entry.places
        for left_out in parts.left_out
        if left_out.holds(place.middle[None])[0]
    ]

    assert hidden == []


def test_every_region_has_rough_shapes_that_face_outwards(volumes: Volumes) -> None:
    for region in Region:
        assert volumes.rough[region]
        for shape in volumes.rough[region]:
            assert shape.is_closed, shape.name
            assert shape.volume > 0, shape.name


def test_the_zones_do_not_overlap(volumes: Volumes) -> None:
    zones = [zone for boxes in volumes.zones.values() for zone in boxes]
    shared = [
        (zone.numbers, other.numbers)
        for i, zone in enumerate(zones)
        for other in zones[:i]
        if zone.overlaps(other)
    ]

    assert shared == []


def section(volumes: Volumes, prefix: str, along: int, at: float) -> np.ndarray:
    """The corners of the rough shapes with such a name at a place along x (0) or y (1)."""
    shapes = [s for shapes in volumes.rough.values() for s in shapes if s.name.startswith(prefix)]
    assert shapes, f"no rough shape is called '{prefix}...'"
    corners_ = np.concatenate([shape.vertices for shape in shapes])
    found = corners_[np.abs(corners_[:, along] - at) < 1e-6]
    assert len(found), f"'{prefix}...' has no section at {at:g}"
    return found


SIDES = [("left", -1), ("right", 1)]


@pytest.mark.parametrize(("side", "outwards"), SIDES)
@pytest.mark.parametrize(
    ("name", "shape"),
    [
        ("NAVE_WALLS", "Rough nave wall"),
        ("WING_WALLS", "Rough rear wing wall"),
        ("WING_UPPER_WALLS", "Rough upper wall"),
    ],
)
def test_a_long_wall_follows_its_measured_places(
    volumes: Volumes, name: str, shape: str, side: str, outwards: int
) -> None:
    """How far the wall is from the middle, low and high, at several places along it."""
    walls = getattr(volumes.module, name)
    for y, *faces in getattr(walls, side):
        corners_ = section(volumes, f"{shape}, {side}", 1, y)
        for height, face in zip(walls.heights, faces, strict=True):
            level = corners_[np.abs(corners_[:, 2] - height) < 1e-6]
            assert (level[:, 0] * outwards).max() == pytest.approx(face)


def test_the_right_wall_of_the_nave_leans_outwards(volumes: Volumes) -> None:
    """By 7 to 17 cm on 6.5 m, and the user wants it kept. The left wall stands upright."""
    walls = volumes.module.NAVE_WALLS
    lean = {side: [high - low for _, low, high in getattr(walls, side)] for side, _ in SIDES}

    assert 0.06 < min(lean["right"]) < 0.10 < 0.16 < max(lean["right"]) < 0.18
    assert max(map(abs, lean["left"])) < 0.04


@pytest.mark.parametrize(("side", "outwards"), SIDES)
@pytest.mark.parametrize(
    ("name", "shape"),
    [
        ("NAVE_CORNICE", "Rough cornice of the nave"),
        ("NAVE_LOW_WALLS", "Rough low wall of the nave"),
        ("WING_CORNICE", "Rough cornice of the rear wing"),
        ("WING_LOW_WALLS", "Rough low wall of the rear wing"),
        ("WING_UPPER_CORNICE", "Rough upper cornice"),
        ("WING_UPPER_LOW_WALLS", "Rough upper low wall"),
    ],
)
def test_a_lip_lies_where_it_was_measured(
    volumes: Volumes, name: str, shape: str, side: str, outwards: int
) -> None:
    for y, out, up in getattr(getattr(volumes.module, name), side):
        corners_ = section(volumes, f"{shape}, {side}", 1, y)
        lip = corners_[(corners_[:, 0] * outwards).argmax()]
        assert (lip[0] * outwards, corners_[:, 2].max()) == pytest.approx((out, up))


def long_rows(thing: object) -> Iterator[tuple[float, ...]]:
    """The numbers of every table of three or more in a thing, however deep it lies, without signs.

    Each comes a second time with its rows the other way round, as a mirrored one would have them.
    """
    if is_dataclass(thing) and not isinstance(thing, type):
        thing = astuple(thing)
    if isinstance(thing, tuple | list):
        for rows in (thing, thing[::-1]):
            numbers = tuple(abs(number) for number in flat(rows))
            if len(numbers) > 2:
                yield numbers
        for row in thing:
            yield from long_rows(row)


def flat(thing: object) -> list[float]:
    if isinstance(thing, tuple | list):
        return [number for part in thing for number in flat(part)]
    return [float(thing)] if isinstance(thing, int | float) else []


def measures(module: ModuleType) -> dict[tuple[float, ...], str]:
    """The tables in a file of measures, and the name under which each one stands there."""
    return {
        numbers: name
        for name, value in vars(module).items()
        if name.isupper()
        for numbers in long_rows(value)
    }


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (nave_left, nave_right),
        (left_openings, right_openings),
        (left_lines, right_lines),
        (left_tones, right_tones),
        (wing_left, wing_right),
        (wing_left_openings, wing_right_openings),
        (wing_left_lines, wing_right_lines),
        (wing_left_tones, wing_right_tones),
    ],
    ids=[
        *("nave", "openings of the nave", "lines of the nave", "tones of the nave"),
        *("wing", "openings of the wing", "lines of the wing", "tones of the wing"),
    ],
)
def test_the_two_sides_share_no_table(left: ModuleType, right: ModuleType) -> None:
    """Each side was measured. So nothing in one is a copy of the other, mirrored or not."""
    one, other = measures(left), measures(right)
    assert len(one) > 100 and len(other) > 100

    assert [(one[same], other[same]) for same in one.keys() & other.keys()] == []


@pytest.mark.parametrize("side", ["left", "right"])
def test_the_shared_numbers_are_those_of_the_finer_tables(volumes: Volumes, side: str) -> None:
    shared = volumes.module
    nave, wing = {"left": (nave_left, wing_left), "right": (nave_right, wing_right)}[side]

    for name, face in (
        ("NAVE_WALLS", nave.FACE),
        ("WING_WALLS", wing.FACE),
        ("WING_UPPER_WALLS", wing.UPPER_FACE),
    ):
        walls = getattr(shared, name)
        for y, *out in getattr(walls, side):
            there = [float(face.at(y, z)) for z in walls.heights]
            assert out == pytest.approx(there, abs=0.005), f"{name} at y {y}"
    for name, run in (
        ("NAVE_CORNICE", nave.CORNICE),
        ("NAVE_LOW_WALLS", nave.LOW_WALL),
        ("WING_CORNICE", wing.CORNICE),
        ("WING_LOW_WALLS", wing.LOW_WALL),
        ("WING_UPPER_CORNICE", wing.UPPER_CORNICE),
        ("WING_UPPER_LOW_WALLS", wing.UPPER_LOW_WALL),
    ):
        for y, *lip in getattr(getattr(shared, name), side):
            assert lip == pytest.approx(run.corners([y])[0, -1].tolist(), abs=0.005), (
                f"{name} at y {y}"
            )
    sign = -1 if side == "left" else 1
    for name, face, x in (
        ("NAVE_BACK", nave_back.FACE, 10.7),
        ("WING_BACK", wing_back.FACE, 9.3),
    ):
        wall = getattr(shared, name)
        there = [float(face.at(sign * x, z)) for z in wall.heights]
        assert getattr(wall, side) == pytest.approx(there, abs=0.005), name


def test_the_nave_is_lower_on_the_right_and_rises_to_the_back(volumes: Volumes) -> None:
    left, right = volumes.module.NAVE_CORNICE

    for (y, _, high), (other, _, low) in zip(left, right, strict=True):
        assert y == pytest.approx(other, abs=0.6)
        assert 0.24 < high - low < 0.30
    for run in (left, right):
        heights = [up for *_, up in run]
        assert heights == sorted(heights)
        assert 0.10 < heights[-1] - heights[0] < 0.15


@pytest.mark.parametrize(
    ("name", "shape"), [("NAVE", "Rough nave roof"), ("WING", "Rough rear wing roof")]
)
def test_a_ridge_goes_through_its_measured_heights(volumes: Volumes, name: str, shape: str) -> None:
    ridge = getattr(volumes.module, f"{name}_RIDGE")
    place = getattr(volumes.module, f"{name}_RIDGE_AT")
    for y, height in ridge:
        top = section(volumes, shape, 1, y)
        top = top[np.isclose(top[:, 2], top[:, 2].max())]
        assert top[0, 2] == pytest.approx(height)
        assert top[:, 0].mean() == pytest.approx(place)


@pytest.mark.parametrize(
    ("name", "shape"),
    [("NAVE_BACK", "Rough back wall of the nave"), ("WING_BACK", "Rough back wall of the wing")],
)
def test_a_back_wall_leans_as_measured(volumes: Volumes, name: str, shape: str) -> None:
    back = getattr(volumes.module, name)
    (body,) = [s for shapes in volumes.rough.values() for s in shapes if s.name == shape]
    for side, outwards in SIDES:
        end = body.vertices[:, 0].max() if outwards > 0 else body.vertices[:, 0].min()
        corners_ = section(volumes, shape, 0, end)
        face = np.array(sorted({(z, y) for _, y, z in corners_ if y > back.left[0] - 0.4}))
        assert np.interp(back.heights, *face.T) == pytest.approx(getattr(back, side))


def test_walls_and_roofs_run_into_what_stands_beside_them(volumes: Volumes) -> None:
    """Design 6 of the change rebuild-nave. A gap between two bodies would let light in."""
    shared = volumes.module
    chambers = [
        corners(volumes, Region.TOWERS, f"Rough {side} belfry")[end][0]
        for side, end in (("left", 1), ("right", 0))
    ]
    for side, _ in SIDES:
        tower = corners(volumes, Region.TOWERS, f"Rough {side} shaft")[1]
        wall = corners(volumes, Region.NAVE, f"Rough nave wall, {side}")[0]
        assert wall[1] < tower[1] - 0.15  # it leans to the front by 10 cm
        start = corners(volumes, Region.REAR_WING, f"Rough rear wing wall, {side}")[0]
        assert start[1] < min(shared.NAVE_BACK.left + shared.NAVE_BACK.right) - 0.05
    between = corners(volumes, Region.NAVE, "Rough nave roof between the towers")
    assert between[0][0] < chambers[0] - 0.04
    assert between[1][0] > chambers[1] + 0.04
    assert between[0][1] < shared.GABLE_BACK - 0.02
    # The roofs of the wing end inside the nave's back wall, and those of the nave too.
    assert corners(volumes, Region.REAR_WING, "Rough rear wing roof")[0][1] < 31.90
    assert 31.70 < corners(volumes, Region.NAVE, "Rough nave roof")[1][1] < 31.90


def at_end(volumes: Volumes, name: str, end: float) -> np.ndarray:
    """The corners of a rough shape of the front that lie at one of its ends."""
    (shape,) = [shape for shape in volumes.rough[Region.FRONT] if shape.name == name]
    return shape.vertices[np.isclose(shape.vertices[:, 0], end)]


@pytest.mark.parametrize("side", ["left", "right"])
def test_the_front_wall_leans_as_measured(volumes: Volumes, side: str) -> None:
    shared = volumes.module
    end = shared.FRONT_REACH * (-1 if side == "left" else 1)
    face = np.array(sorted({(z, y) for _, y, z in at_end(volumes, "Rough front wall", end)}))
    front = [face[face[:, 0] == z, 1].min() for z in sorted(set(face[:, 0]))]

    assert np.interp(shared.FRONT.heights, sorted(set(face[:, 0])), front) == pytest.approx(
        getattr(shared.FRONT, side)
    )
    assert all(abs(y) < 0.07 for y in getattr(shared.FRONT, side))  # the frame puts it at zero
    assert front[0] > front[-1]  # it leans forward


@pytest.mark.parametrize(("end", "x"), [(0, -7.2), (-1, 7.2)])
def test_the_large_cornice_has_its_shared_profile(volumes: Volumes, end: int, x: float) -> None:
    """The towers continue it, so its profile and its height at both ends are shared."""
    shared = volumes.module
    out, up = np.array(shared.CORNICE_PROFILE).T
    foot = shared.CORNICE_RUN[end]
    corners_ = at_end(volumes, "Rough cornice of the front", x)

    assert foot[0] == x
    assert corners_[:, 2].min() == pytest.approx(foot[1])
    assert corners_[:, 2].max() == pytest.approx(foot[1] + up.max())
    wall = shared.FRONT.left[1] if end == 0 else shared.FRONT.right[1]
    assert corners_[:, 1].min() == pytest.approx(wall - out.max())


@pytest.mark.parametrize("name", ["CORNICE_PROFILE", "STRING_PROFILE"])
def test_a_profile_leaves_the_wall_and_rises(volumes: Volumes, name: str) -> None:
    profile = np.array(getattr(volumes.module, name))

    assert profile[0].tolist() == [0, 0]
    assert profile[:, 0].argmax() >= len(profile) - 2  # its nose is on top
    assert profile[:, 1].argmax() == len(profile) - 1
    assert np.diff(profile[:, 1]).min() > -0.01  # only a drip falls back


def test_the_whole_front_falls_to_the_right(volumes: Volumes) -> None:
    shared = volumes.module
    falls = {
        name: getattr(shared, name).left - getattr(shared, name).right
        for name in ("BAND_TOP", "GABLE_FOOT_TOP", "GABLE_MOULDING")
    }
    falls |= {
        name: getattr(shared, name)[0][1] - getattr(shared, name)[-1][1]
        for name in ("STRING_RUN", "CORNICE_RUN")
    }
    falls["platform"] = shared.platform_top(-7.2, -0.5) - shared.platform_top(7.2, -0.5)

    assert {name: fall for name, fall in falls.items() if not 0.07 < fall < 0.17} == {}


def test_the_gable_stands_behind_the_wall(volumes: Volumes) -> None:
    shared = volumes.module
    lower, upper = corners(volumes, Region.FRONT, "Rough gable")

    assert upper[1:].tolist() == pytest.approx([shared.GABLE_BACK, shared.GABLE_TOP])
    assert lower[1] == pytest.approx(min(shared.GABLE_INSIDE))
    for side in ("left", "right"):
        inside, outside = (
            getattr(face, side) for face in (shared.GABLE_INSIDE, shared.GABLE_OUTSIDE)
        )
        assert getattr(shared.GABLE_FOOT, side) < inside < outside < shared.GABLE_BACK


def test_the_platform_has_its_shared_heights(volumes: Volumes) -> None:
    """Both towers stand on it."""
    shared = volumes.module
    lower, upper = corners(volumes, Region.FRONT, "Rough platform")
    x0, y0, x1, y1 = shared.PLATFORM

    assert [*lower[:2], *upper[:2]] == pytest.approx([x0, y0, x1, y1])
    assert upper[2] == pytest.approx(shared.platform_top(x0 + 1.1, y1), abs=0.02)
    # The strip beside the left tower lies a step higher than the one in front of it.
    assert 0.07 < shared.platform_top(-12.5, 0.0) - shared.platform_top(-12.5, -0.4) < 0.11
    # Beside the right one it dips and rises again towards the ramp.
    right = [shared.platform_top(12.5, y) for y in (-0.3, 1.5, 4.7)]
    assert right[0] - right[1] > 0.03 and right[2] - right[1] > 0.2


def test_the_cornices_of_the_towers_return_over_the_front(volumes: Volumes) -> None:
    """They stand further out than the front's, so their inner ends are seen beside it."""
    shared = volumes.module
    lip = max(out for out, _ in shared.CORNICE_PROFILE)
    left = corners(volumes, Region.TOWERS, "Rough left cornice")[1][0]
    right = corners(volumes, Region.TOWERS, "Rough right cornice")[0][0]
    _, (left_side, _), *_ = shared.LEFT_TOWER.shaft.corners(shared.CORNICE_RUN[0][1])
    (right_side, _), *_ = shared.RIGHT_TOWER.shaft.corners(shared.CORNICE_RUN[-1][1])

    assert left == pytest.approx(left_side + lip, abs=0.03)
    assert right == pytest.approx(right_side - lip, abs=0.03)
    # How far they reach over the front: 45 cm at the left, and less at the right, which leans away.
    assert shared.FRONT_EDGE + left == pytest.approx(0.45, abs=0.03)
    assert shared.FRONT_EDGE - right == pytest.approx(0.30, abs=0.03)


def test_the_gable_reaches_into_the_bell_chambers(volumes: Volumes) -> None:
    shared = volumes.module
    lower, upper = corners(volumes, Region.FRONT, "Rough gable")

    assert (lower[0], upper[0]) == pytest.approx(shared.GABLE_REACH)
    for z in (11.7, 13.6):  # from the foot of the chambers to where the gable ends
        _, (left, _), *_ = shared.LEFT_TOWER.belfry.corners(z)
        (right, _), *_ = shared.RIGHT_TOWER.belfry.corners(z)
        assert shared.GABLE_REACH.left < left - 0.05
        assert shared.GABLE_REACH.right > right + 0.05


def test_the_plinths_end_where_the_blue_band_meets_them(volumes: Volumes) -> None:
    shared = volumes.module
    left = corners(volumes, Region.TOWERS, "Rough left plinth")[1][0]
    right = corners(volumes, Region.TOWERS, "Rough right plinth")[0][0]

    assert (left, right) == pytest.approx(shared.PLINTH_SIDE)
    assert shared.LEFT_TOWER.shaft.corners(shared.LEFT_TOWER.plinth)[1][0] < left < -7.0
    assert 7.0 < right < shared.RIGHT_TOWER.shaft.corners(shared.RIGHT_TOWER.plinth)[0][0]


# Where the faces of the towers lie, read off sections: the height, then x or y at two of them.
FACES = {
    ("left", "shaft", "front"): ((3.0, -0.065), (10.0, -0.164)),
    ("left", "shaft", "left"): ((3.0, -11.745), (10.0, -11.750)),
    ("left", "shaft", "back"): ((3.0, 4.504), (10.0, 4.404)),
    ("left", "shaft", "right"): ((3.0, -7.223), (10.0, -7.207)),
    ("left", "belfry", "front"): ((13.0, 0.124), (16.7, 0.041)),
    ("left", "belfry", "left"): ((13.0, -11.427), (16.7, -11.461)),
    ("left", "belfry", "back"): ((13.0, 4.014), (16.7, 3.968)),
    ("left", "belfry", "right"): ((15.0, -7.560), (16.7, -7.557)),
    ("right", "shaft", "front"): ((3.0, -0.100), (10.0, -0.191)),
    ("right", "shaft", "right"): ((3.0, 11.729), (10.0, 11.851)),
    ("right", "shaft", "back"): ((3.0, 4.426), (10.0, 4.342)),
    ("right", "shaft", "left"): ((3.0, 7.203), (10.0, 7.337)),
    ("right", "belfry", "front"): ((13.0, 0.121), (16.5, 0.048)),
    ("right", "belfry", "right"): ((13.0, 11.559), (16.5, 11.649)),
    ("right", "belfry", "back"): ((13.0, 3.979), (16.5, 3.961)),
    ("right", "belfry", "left"): ((13.0, 7.690), (16.5, 7.730)),
}


@pytest.mark.parametrize(("tower", "part", "face"), FACES)
def test_each_face_of_a_tower_lies_where_it_was_measured(
    volumes: Volumes, tower: str, part: str, face: str
) -> None:
    """Halfway between its two corners, because it also turns a little."""
    walls = getattr(getattr(volumes.module, f"{tower.upper()}_TOWER"), part)
    start = ["front", "right", "back", "left"].index(face)
    axis = 1 if face in ("front", "back") else 0
    for z, place in FACES[tower, part, face]:
        around = walls.corners(z)
        ends = around[start], around[(start + 1) % 4]
        # The faces are flat within 1 cm.
        assert (ends[0][axis] + ends[1][axis]) / 2 == pytest.approx(place, abs=0.01)


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_tower_has_its_shared_dimensions(volumes: Volumes, side: str) -> None:
    tower = getattr(volumes.module, f"{side.upper()}_TOWER")

    for part, walls in (("shaft", tower.shaft), ("belfry", tower.belfry)):
        lower, upper = corners(volumes, Region.TOWERS, f"Rough {side} {part}")
        for z in (lower[2], upper[2]):
            (shape,) = [
                shape
                for shape in volumes.rough[Region.TOWERS]
                if shape.name == f"Rough {side} {part}"
            ]
            there = shape.vertices[np.isclose(shape.vertices[:, 2], z), :2]
            np.testing.assert_allclose(there, walls.corners(z), atol=1e-9)
    assert corners(volumes, Region.TOWERS, f"Rough {side} spire")[1][2] == pytest.approx(tower.tip)


def test_the_towers_lean_each_in_its_own_way(volumes: Volumes) -> None:
    """The right one spreads: its shaft and its bell chamber are wider above than below."""
    left, right = volumes.module.LEFT_TOWER, volumes.module.RIGHT_TOWER
    for one, other in ((left.shaft, right.shaft), (left.belfry, right.belfry)):
        for plane, twin in zip(one[1:], other[1:], strict=True):
            assert plane.up != twin.up and abs(plane.at) != abs(twin.at)

    assert right.shaft.right.up > 0.015 and right.belfry.right.up > 0.02
    assert abs(left.shaft.left.up) < 0.003
    for tower in (left, right):
        assert tower.shaft.front.up < -0.01 and tower.belfry.front.up < -0.015  # they lean forward


def test_an_uneven_face_goes_through_its_measured_places() -> None:
    face = Face(-1.0, 2.0, (0.5, 1.0), ((0, 30, 0), (10, 20, 60)))

    assert face.at(-0.5, 3.0) == pytest.approx(0.030)
    assert face.at(0.0, 2.0) == pytest.approx(0.060)
    np.testing.assert_allclose(face.at(np.array([-1.0, -0.5]), 2.0), [0.010, 0.020])
    assert face.at(5.0, 0.0) == pytest.approx(0.060)  # beyond its places as at the last one


def test_an_uneven_face_has_no_bend_at_its_places() -> None:
    near = np.array([-0.001, 0.001])
    slopes = np.diff(WALL.at(0.4 + near[:, None] + [-0.001, 0.001], 6.0), axis=1) / 0.002

    assert slopes[0] == pytest.approx(slopes[1], abs=1e-3)


def numbers_in(thing: object) -> list[float]:
    """All numbers of a table, one after the other."""
    if isinstance(thing, tuple | list):
        return [number for part in thing for number in numbers_in(part)]
    return [float(thing)] if isinstance(thing, int | float) else []


def tables(thing: object, name: str) -> dict[str, list[float]]:
    """Every table of three numbers or more in the measures of a tower, by where it stands."""
    if is_dataclass(thing):
        parts = {field.name: getattr(thing, field.name) for field in fields(thing)}
    elif isinstance(thing, Mapping):
        parts = {str(key): value for key, value in thing.items()}
    else:
        numbers = numbers_in(thing)
        return {name: numbers} if len(numbers) > 2 else {}
    return {
        where: table
        for part, value in parts.items()
        for where, table in tables(value, f"{name}.{part}").items()
    }


def test_the_measures_of_the_towers_share_no_table() -> None:
    """The right tower was measured and not copied, mirrored or moved from the left one."""
    left, right = (
        tables(import_module(f"rebuild.church.towers.{side}").MEASURES, side)
        for side in ("left", "right")
    )
    assert len(left) > 20 and len(right) > 20

    copied = [
        (one, other)
        for one, table in left.items()
        for other, twin in right.items()
        if len(table) == len(twin)
        and (np.allclose(np.abs(table), np.abs(twin)) or np.allclose(np.diff(table), np.diff(twin)))
    ]
    assert copied == []


@pytest.fixture(params=["left", "right"])
def tower(request: pytest.FixtureRequest) -> Measures:
    return import_module(f"rebuild.church.towers.{request.param}").MEASURES


def test_each_corner_of_a_bell_chamber_has_sixteen_stones(tower: Measures) -> None:
    """Counted on every corner. They are short and long in turn, and about 30 cm high."""
    assert len(tower.belfry.corners) == 4
    for stones in tower.belfry.corners.values():
        heights = np.diff(stones.joints)
        assert len(heights) == 16
        assert np.all((heights > 0.22) & (heights < 0.36))
        assert np.all(np.subtract(stones.long, stones.short) > 0.14)
        # The highest ends at the narrow moulding, and the lowest in the edge around the foot.
        assert min(z for _, z in tower.belfry.string.foot[Side.FRONT]) < stones.joints[-1] + 0.1
        assert tower.belfry.foot < stones.joints[0] < tower.belfry.foot + 0.85


def test_the_joints_of_the_stones_are_not_alike(tower: Measures) -> None:
    """Some are plain to see and some hardly show. Only what the points show is in the measures."""
    seen = [groove for stones in tower.belfry.corners.values() for groove in stones.grooves]
    assert len(seen) >= 8
    assert all(1 <= groove.number <= 15 for groove in seen)
    assert all(3 <= groove.wide <= 15 and 0.04 <= groove.dark <= 0.5 for groove in seen)
    assert np.ptp([groove.wide for groove in seen]) >= 5
    assert max(groove.dark for groove in seen) > 2 * min(groove.dark for groove in seen)


def test_no_two_marks_on_the_towers_are_alike(parts: PartsList) -> None:
    """No copy, also not a turned one, and no row of them at equal distances."""
    walls = outlines.read_all(Building.read(CHURCH).outlines, parts)
    towers = {name: wall for name, wall in walls.items() if name.startswith(("left-", "right-"))}
    assert len(towers) == 10
    shapes = []
    for name, wall in towers.items():
        middles = []
        for mark in wall.outlines:
            points = np.array(mark.points or mark.line)
            middles.append(points.mean(axis=0))
            shapes.append((f"{name} {mark.number}", points - points.mean(axis=0)))
        for one, two, three in zip(middles, middles[1:], middles[2:], strict=False):
            assert np.linalg.norm((three - two) - (two - one)) > 0.01, name
    for i, (one, shape) in enumerate(shapes):
        for other, twin in shapes[:i]:
            if len(shape) == len(twin):
                for way in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                    away = np.abs(np.sort(shape * way, axis=0) - np.sort(twin, axis=0))
                    assert away.max() > 0.002, f"{one} is a copy of {other}"


def test_a_bell_has_a_wall_from_its_rim_to_its_top(tower: Measures) -> None:
    bells = tower.bells
    for bell in (bells.front, bells.rear, *(bowl for bowls in bells.bowls for bowl in bowls)):
        outside, inside = np.array(bell.outside), np.array(bell.inside)
        assert np.all(np.diff(outside[:, 1]) > 0) and np.all(np.diff(inside[:, 1]) > 0)
        up = np.linspace(inside[0, 1], inside[-3, 1], 50)
        wall = np.interp(up, *outside.T[::-1]) - np.interp(up, *inside.T[::-1])
        assert np.all((wall > 0.006) & (wall < 0.08))
        assert outside[-1, 1] > inside[-1, 1] + 0.01


def test_nothing_on_the_bell_beams_floats(tower: Measures) -> None:
    """Every board and yoke lies on one beam at least, and hardly higher than the others."""
    beams = np.array([boxes[0] for boxes in tower.bells.beams])
    middles, tops = (beams[:, 0] + beams[:, 3]) / 2, beams[:, 5]

    for board, *blocks in tower.bells.boards:
        across = (middles > board.ends[0]) & (middles < board.ends[1])
        falls = board.falls * (middles - sum(board.ends) / 2)
        gaps = (min(z for _, z in board.under) - falls - tops)[across]
        for block in blocks:
            foot = min(z for _, z in block.under)
            below = (middles > block.ends[0]) & (middles < block.ends[1])
            assert foot <= tops[below].item()
            gaps[below[across]] -= foot + block.thick - tops[below]
        assert gaps.min() < 0.003 and gaps.max() < 0.01
    for yoke in tower.bells.yokes:
        x, z = np.array(yoke.bar).T
        assert x.min() < middles[0] and x.max() > middles[1]
        for middle, top in zip(middles[:2], tops[:2], strict=True):
            assert z[np.abs(x - middle) < 0.2].min() < top + 0.003


def test_the_clappers_hang_on_their_bells(tower: Measures) -> None:
    bell, clapper, rod = tower.bells.front, tower.bells.clapper, tower.bells.rod
    top = clapper.foot[2] + clapper.profile[-1][1]
    if rod:
        assert rod[0][2] < top
        top = rod[-1][2]

    assert top > bell.rim[2] + bell.inside[-1][1]


def test_the_gables_rise_from_level_corners(tower: Measures) -> None:
    gables = tower.gables
    for number, side in enumerate((Side.FRONT, Side.RIGHT, Side.BACK, Side.LEFT)):
        (_, left), (_, tip), (_, right) = gables.lines[side]
        ends = gables.corners[number], gables.corners[(number + 1) % 4]
        assert np.allclose((left, right), ends, atol=0.06)
        assert 1.4 < tip - (left + right) / 2 < 1.55
        rights = [right for right, _ in gables.lines[side]]
        assert np.all(np.diff(rights) > 1.05)
        assert np.all(np.diff([row[0] for row in gables.strays[side]]) > 0)


def test_a_rod_stands_on_its_ball_and_the_ball_on_its_spire(tower: Measures) -> None:
    ball, rod = tower.ball, tower.rod

    assert abs(tower.spire.rings[-1][0] - ball.middle[2]) < ball.radius
    assert np.linalg.norm(np.subtract(rod.lower[0], ball.middle)) < ball.radius
    assert np.linalg.norm(np.subtract(rod.lower[1], ball.middle)) > ball.radius
    assert rod.upper[0][2] < rod.lower[-1][2]


def test_a_vane_hangs_on_its_rod(tower: Measures) -> None:
    vane, rod = tower.vane, tower.rod
    foot, top = rod.lower[0][2], rod.upper[-1][2]

    assert len(vane.collars) >= 2
    assert foot < min(vane.collars) and max(vane.collars) < top
    # The figure hangs between two collars that lie 10 cm apart, and over the ball.
    low, high = sorted(vane.collars)[-2:]
    assert 0.08 < high - low < 0.13
    assert low - 0.05 < vane.foot + 1.0 < high + 0.05
    assert vane.foot + 0.72 > tower.ball.middle[2] + tower.ball.radius


def test_a_board_on_a_roof_leads_from_the_drum_to_a_corner() -> None:
    left, right = (
        import_module(f"rebuild.church.towers.{side}").MEASURES for side in ("left", "right")
    )
    assert left.plank is None  # the scan shows one on the right tower only
    upper, lower = np.array(right.plank.ends)

    # It begins beside the drum and ends at the back right corner of the gabled cornices.
    lean = np.array(right.shared.axis_lean) * (upper[2] - AXIS_AT)
    out = (upper[:2] - right.shared.axis - lean).sum() / np.sqrt(2)
    assert 0 < out - right.drum.rings[0][1] < 0.1
    assert lower[2] - right.plank.thick == pytest.approx(right.gables.corners[2], abs=0.08)


def test_a_conductor_goes_down_without_a_gap(tower: Measures) -> None:
    wire = tower.conductor
    for places in (wire.spire, wire.drum, wire.chamber, wire.shaft):
        assert np.all(np.diff([up for _, up, _ in places]) <= 0)
    for above, below, gap in (
        (wire.spire, wire.drum, 0.03),
        (wire.drum, wire.chamber, 0.8),  # the roof lies between them
        (wire.chamber, wire.shaft, 0.2),
    ):
        assert 0 <= above[-1][1] - below[0][1] < gap
    # It hangs in front of the bell chamber and never goes into its wall.
    assert min(out for _, _, out in wire.chamber) > 0.01


def test_a_clamp_reaches_from_the_wall_to_the_wire(tower: Measures) -> None:
    wire = tower.conductor
    way = np.array([*wire.chamber, *wire.shaft])[::-1]
    for clamp in wire.clamps:
        assert clamp.way[0][2] < 0 < clamp.way[-1][2]
        if clamp.holds is None:
            continue
        right, up, out = clamp.holds
        assert np.interp(up, way[:, 1], way[:, 0]) == pytest.approx(right, abs=0.012)
        assert np.interp(up, way[:, 1], way[:, 2]) == pytest.approx(out, abs=0.012)
        assert min(np.linalg.norm(np.subtract(place, clamp.holds)) for place in clamp.way) < 0.003
    for up in wire.added:
        assert up > wire.chamber[0][1]  # only where the scan does not show the real ones


def test_the_right_tower_is_lower_than_the_left(volumes: Volumes) -> None:
    left, right = volumes.module.LEFT_TOWER, volumes.module.RIGHT_TOWER

    assert 0.15 < left.tip - right.tip < 0.35


def test_the_ground_rises_towards_the_back(volumes: Volumes) -> None:
    ground = next(s for s in volumes.rough[Region.SURROUNDINGS] if s.name == "Rough ground")
    front = ground.vertices[ground.vertices[:, 1] == ground.vertices[:, 1].min()]
    back = ground.vertices[ground.vertices[:, 1] == ground.vertices[:, 1].max()]

    assert front[:, 2].max() < 0 < 1 < back[:, 2].max()


@pytest.mark.blender
def test_every_region_that_is_modelled_is_complete(parts: PartsList, tmp_path: Path) -> None:
    church = assembly.build(Building.read(CHURCH), tmp_path / "out")

    assert church.built == [*MOST_TRIANGLES, *IN_WORK]
    assert len(church.part_of) <= MOST_OF_ALL
    for region, most in MOST_TRIANGLES.items():
        numbers = [i for i, part in enumerate(church.parts) if part.region == region]
        own = [church.parts[i] for i in numbers]
        things = {(part.entry, part.thing) for part in own}
        wanted = [entry for entry in parts.entries if entry.is_built and entry.region is region]
        assert Counter(entry for entry, _ in things if entry is not None) == {
            entry.number: entry.count for entry in wanted
        }
        assert [part.name for part in own if part.entry is not None and not part.materials] == []
        assert np.isin(church.part_of, numbers).sum() <= most
