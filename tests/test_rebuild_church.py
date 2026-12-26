"""The real church's parts list and rough shapes fit together. Needs neither scan nor Blender."""

from datetime import date

import numpy as np
import pytest

from rebuild.building import CHURCH, Building
from rebuild.parts import Entry, PartsList, Region
from rebuild.volumes import Volumes

# What the user settled before the list was written: it is not built, but it is on the list.
LEFT_OUT = ["car", "people", "poles", "signs", "scanned trees", "the main door"]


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
    """The scan shows them swung inwards. That was corrected after the user's review, whose day
    stays until the user approves the changed list."""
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


def test_the_nave_has_the_shared_dimensions(volumes: Volumes) -> None:
    shared = volumes.module
    lower, upper = corners(volumes, Region.NAVE, "Rough nave walls")

    assert lower[0] == pytest.approx(shared.NAVE_LEFT)
    assert upper[0] == pytest.approx(shared.NAVE_RIGHT_TOP)
    assert upper[1] == pytest.approx(shared.NAVE_BACK)
    assert corners(volumes, Region.NAVE, "Rough nave roof")[1][2] == pytest.approx(
        shared.NAVE_RIDGE
    )


def test_the_right_wall_of_the_nave_leans_outwards(volumes: Volumes) -> None:
    """The scan shows about 15 cm, and the user wants it kept."""
    assert 0.10 < volumes.module.NAVE_RIGHT_TOP - volumes.module.NAVE_RIGHT < 0.20


def test_the_rear_wing_has_the_shared_dimensions(volumes: Volumes) -> None:
    shared = volumes.module
    lower, upper = corners(volumes, Region.REAR_WING, "Rough rear wing walls")

    assert (lower[0], upper[0]) == pytest.approx((shared.WING_LEFT, shared.WING_RIGHT))
    assert upper[1] == pytest.approx(shared.WING_BACK)
    roof = corners(volumes, Region.REAR_WING, "Rough rear wing roof")[1]
    assert roof[2] == pytest.approx(shared.WING_RIDGE)


def test_the_front_wall_is_at_the_front(volumes: Volumes) -> None:
    lower, upper = corners(volumes, Region.FRONT, "Rough front wall")

    assert lower[1] == pytest.approx(volumes.module.FRONT)
    assert abs(volumes.module.FRONT) < 0.05  # the frame puts it at zero
    assert corners(volumes, Region.FRONT, "Rough gable")[1][2] == pytest.approx(
        volumes.module.GABLE_TOP
    )
    assert upper[2] < volumes.module.GABLE_TOP


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_tower_has_its_shared_dimensions(volumes: Volumes, side: str) -> None:
    tower = getattr(volumes.module, f"{side.upper()}_TOWER")
    lower, upper = corners(volumes, Region.TOWERS, f"Rough {side} shaft")

    np.testing.assert_allclose([*lower[:2], *upper[:2]], tower.shaft)
    assert corners(volumes, Region.TOWERS, f"Rough {side} spire")[1][2] == pytest.approx(tower.tip)


def test_the_right_tower_is_lower_than_the_left(volumes: Volumes) -> None:
    left, right = volumes.module.LEFT_TOWER, volumes.module.RIGHT_TOWER

    assert 0.15 < left.tip - right.tip < 0.35


def test_the_ground_rises_towards_the_back(volumes: Volumes) -> None:
    ground = next(s for s in volumes.rough[Region.SURROUNDINGS] if s.name == "Rough ground")
    front = ground.vertices[ground.vertices[:, 1] == ground.vertices[:, 1].min()]
    back = ground.vertices[ground.vertices[:, 1] == ground.vertices[:, 1].max()]

    assert front[:, 2].max() < 0 < 1 < back[:, 2].max()
