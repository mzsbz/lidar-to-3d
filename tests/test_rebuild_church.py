"""The real church's parts list, volumes and scripts fit together. Needs no scan."""

from collections import Counter
from collections.abc import Iterator
from dataclasses import astuple, is_dataclass
from datetime import date
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from rebuild import assembly, rooms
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
from rebuild.parts import Entry, PartsList, Region
from rebuild.surface import Solid, Surface
from rebuild.volumes import Volumes

# What the user settled before the list was written: it is not built, but it is on the list.
LEFT_OUT = ["car", "people", "poles", "signs", "scanned trees", "the main door"]

# So that the whole church stays quick to build and to draw.
MOST_TRIANGLES = {Region.FRONT: 500_000}
IN_WORK = [Region.NAVE, Region.REAR_WING]  # some of their entries are not built yet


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


def tables(thing: object) -> Iterator[tuple[float, ...]]:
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
            yield from tables(row)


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
        for numbers in tables(value)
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
    """They stand 16 cm further out than the front, so their inner ends are seen beside it."""
    lip = max(out for out, _ in volumes.module.CORNICE_PROFILE)
    left = corners(volumes, Region.TOWERS, "Rough left cornice")[1][0]
    right = corners(volumes, Region.TOWERS, "Rough right cornice")[0][0]

    # Not closer, because the shafts lean and the numbers of a tower are those at half its height.
    assert left == pytest.approx(volumes.module.LEFT_TOWER.shaft[2] + lip, abs=0.16)
    assert right == pytest.approx(volumes.module.RIGHT_TOWER.shaft[0] - lip, abs=0.16)


def test_the_gable_reaches_into_the_bell_chambers(volumes: Volumes) -> None:
    shared = volumes.module
    left, right = shared.LEFT_TOWER.belfry[2], shared.RIGHT_TOWER.belfry[0]
    lower, upper = corners(volumes, Region.FRONT, "Rough gable")

    assert (left, right) == pytest.approx((-7.555, 7.705), abs=0.03)  # they lean by 3 cm
    assert (lower[0], upper[0]) == pytest.approx(shared.GABLE_REACH)
    assert shared.GABLE_REACH.left < left - 0.05
    assert shared.GABLE_REACH.right > right + 0.05


def test_the_plinths_end_where_the_blue_band_meets_them(volumes: Volumes) -> None:
    shared = volumes.module
    left = corners(volumes, Region.TOWERS, "Rough left plinth")[1][0]
    right = corners(volumes, Region.TOWERS, "Rough right plinth")[0][0]

    assert (left, right) == pytest.approx(shared.PLINTH_SIDE)
    assert shared.LEFT_TOWER.shaft[2] < left < -7.0
    assert 7.0 < right < shared.RIGHT_TOWER.shaft[0]


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_tower_has_its_shared_dimensions(volumes: Volumes, side: str) -> None:
    tower = getattr(volumes.module, f"{side.upper()}_TOWER")
    lower, upper = corners(volumes, Region.TOWERS, f"Rough {side} shaft")

    np.testing.assert_allclose([*lower[:2], *upper[:2]], tower.shaft)
    assert corners(volumes, Region.TOWERS, f"Rough {side} spire")[1][2] == pytest.approx(tower.tip)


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
