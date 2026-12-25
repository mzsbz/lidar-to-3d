"""Thinly scanned surfaces are measured in the direction in which they face."""

from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from rebuild_church import Made, built_house, changed, moved
from rebuild_scene import Surface

from rebuild import blueprint, checks
from rebuild.__main__ import main
from rebuild.assembly import Church
from rebuild.box import Box
from rebuild.building import Building
from rebuild.checks import Report, State, ThinResult
from rebuild.parts import Action, Check, Entry, Facing, PartsList, Reason, Region, Seen
from rebuild.points import CUBE
from rebuild.surface import Solid
from rebuild.thin import Squares, ThinSurface
from rebuild.volumes import Volumes

PARTS = PartsList.read(scene.FOLDER / "parts.toml")
VOLUMES = Volumes.read(scene.FOLDER / "volumes.py")


def measured(church: Church, *cubes: np.ndarray) -> Squares:
    solid = Solid(church.surface)
    squares = Squares(church, solid)
    for points in cubes:
        points = points.astype(np.float32)
        squares.add(points, solid.nearest(points))
    return squares


def the_one(surfaces: list[ThinSurface], entry: int, facing: Facing) -> ThinSurface:
    (found,) = [s for s in surfaces if (s.entry, s.facing) == (entry, facing)]
    return found


def spread(count: int, x: float, y: float, seed: int = 0) -> np.ndarray:
    """Points in the square of 20 cm that begins here, at height zero."""
    places = np.random.default_rng([seed, count]).uniform(0.02, 0.18, (count, 2))
    return np.column_stack([places + np.array([x, y]), np.zeros(count)])


def test_squares_by_their_number_of_points() -> None:
    plate = churches.church([Made("Plate", "front", scene.slab((0, 0, -1, 2, 2, 0)), 1)])
    counts = [100, 99, 20, 19]
    points = [spread(count, 0.4 * (i + 1), 0.8) for i, count in enumerate(counts)]

    squares = measured(plate, np.concatenate(points))

    table = squares.table()
    assert dict(zip(table["first"].tolist(), table["count"].tolist(), strict=True)) == {
        2: 100, 4: 99, 6: 20, 8: 19,
    }  # fmt: skip
    # The first is trusted, the next two are thin, and the last is not measured.
    (thin,) = squares.surfaces()
    assert (thin.squares, thin.off, thin.facing) == (2, 0, Facing.UP)
    assert thin.reach == {"x": [0.8, 1.4], "y": [0.8, 1.0]}


def curved_ledge(rise: float) -> Surface:
    """The ledge of the small house, which rises towards the wall behind it."""
    straight = scene.slab(scene.LEDGE, cells=1)
    vertices = straight.vertices.copy()
    vertices[(vertices[:, 1] == 0) & (vertices[:, 2] == 3.0), 2] += rise
    return Surface(vertices, straight.triangles, straight.points)


def examine(house: list[Made], reasons: tuple[Reason, ...] = ()) -> Report:
    cloud = scene.points().astype(np.float32)
    return checks.examine(PARTS, VOLUMES, reasons, churches.church(house), [cloud])


def ledge(report: Report) -> ThinResult:
    (found,) = [t for t in report.thin if (t.surface.entry, t.surface.facing) == (1, Facing.UP)]
    return found


def test_a_ledge_that_curves_up_fails_although_its_region_passes() -> None:
    house = changed(built_house(), "Ledge", shape=curved_ledge(0.13))

    report = examine(house)

    assert report.regions[0].region is Region.FRONT and report.regions[0].state is State.OK
    found = ledge(report)
    assert found.state is State.FAILED and found.surface.is_wrong
    assert found.surface.squares > 5
    line = f"{found.surface.off} of {found.surface.squares} squares are more than 3 cm off"
    assert any(
        text.startswith("  1 Ledge on the front, facing up: failed") and line in text
        for text in checks.summary(report, PARTS)
    )

    reason = Reason(Check.THIN_SURFACE, "Leaves lie on it", entry=1, facing=Facing.UP)
    assert ledge(examine(house, (reason,))).reason == "Leaves lie on it"


def test_a_ledge_that_follows_the_points_passes() -> None:
    higher = moved(scene.slab(scene.LEDGE, cells=1), z=0.018)

    found = ledge(examine(changed(built_house(), "Ledge", shape=higher)))

    assert found.state is State.OK
    assert (found.surface.squares, found.surface.off) == (60, 0)


def shelf(squares: int, off: int, reasons: tuple[Reason, ...] = ()) -> Report:
    """A shelf of so many squares, some of them 5 cm too high, before a well scanned wall."""
    wall = scene.slab((-1, 0, 0, 3, 0.4, 2))
    boards = [
        Made(
            f"Board {i}",
            "front",
            scene.slab((0.2 * i, -0.2, 0.9, 0.2 * (i + 1), 0, 1.05 if i < off else 1.0), "b"),
            None,
            parent="Shelf",
        )
        for i in range(squares)
    ]
    made = [Made("Wall", "front", wall, 1), Made("Shelf", "front", None, 2), *boards]
    points = [
        wall.points,
        *(spread(50, 0.2 * i, -0.2, i) + np.array([0, 0, 1]) for i in range(squares)),
    ]
    place = Box.of([0, -0.2, 0.9, 0.2 * squares, 0, 1.0])
    parts = PartsList(
        [
            Entry(
                1, "Wall", Region.FRONT, Action.BUILD, Seen.SEEN, [Box.of([-1, 0, 0, 3, 0.4, 2])]
            ),
            Entry(2, "Shelf", Region.FRONT, Action.BUILD, Seen.SEEN, [place]),
        ],
        [],
        None,
    )
    zones = {name: [Box.of([100 * i - 5, -5, -5, 100 * i + 5, 5, 5])]
             for i, name in enumerate(Region)}  # fmt: skip
    rough = [
        Made(f"Rough {name}", name, scene.slab((100, 0, 0, 101, 1, 1), cells=1), rough=True)
        for name in list(Region)[1:]
    ]
    return checks.examine(
        parts,
        Volumes(ModuleType("volumes"), zones, {}),
        reasons,
        churches.church([*made, *rough]),
        [np.concatenate(points).astype(np.float32)],
    )


def top_of_the_shelf(report: Report) -> ThinResult:
    (found,) = [t for t in report.thin if (t.surface.entry, t.surface.facing) == (2, Facing.UP)]
    return found


def test_four_squares_are_listed_as_small() -> None:
    report = shelf(4, 4)

    found = top_of_the_shelf(report)
    assert found.state is State.SMALL
    assert (found.surface.off, found.surface.squares) == (4, 4)
    assert report.open == 0


@pytest.mark.parametrize(("squares", "off", "code"), [(4, 4, 0), (5, 3, 1)])
def test_only_five_squares_make_the_command_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, squares: int, off: int, code: int
) -> None:
    """The command ends with what this report says. The files that it reads are the house's."""
    files = scene.write_scan(tmp_path / "house.ply"), scene.write_model(tmp_path / "house.glb")
    blueprint.make(Building.read(scene.FOLDER), *files, tmp_path, with_pictures=False)
    churches.write(churches.church(built_house()), tmp_path)
    report = shelf(squares, off)
    monkeypatch.setattr(checks, "examine", lambda *_: report)
    options = ["--building", str(scene.FOLDER), "--out", str(tmp_path), "--without-pictures"]

    assert main(["check", *options]) == code

    surface = top_of_the_shelf(Report.read(tmp_path / "checks.json")).surface
    assert (surface.off, surface.squares) == (off, squares)


def test_a_small_surface_needs_no_reason() -> None:
    reason = Reason(Check.THIN_SURFACE, "It is small", entry=2, facing=Facing.UP)

    report = shelf(4, 4, (reason,))

    assert top_of_the_shelf(report).reason is None
    assert report.not_needed == [reason]


def test_five_squares_with_three_off_fail() -> None:
    report = shelf(5, 3)

    found = top_of_the_shelf(report)
    assert found.state is State.FAILED
    assert (found.surface.off, found.surface.squares) == (3, 5)
    assert report.open == 1


def test_a_reason_for_a_thin_surface() -> None:
    reason = Reason(Check.THIN_SURFACE, "Leaves lie on it", entry=2, facing=Facing.UP)

    report = shelf(5, 3, (reason,))

    found = top_of_the_shelf(report)
    assert (found.state, found.reason) == (State.FAILED, "Leaves lie on it")
    assert report.open == 0 and report.not_needed == []


def test_five_squares_with_two_off_pass() -> None:
    report = shelf(5, 2)

    found = top_of_the_shelf(report)
    assert report.open == 0

    assert found.state is State.OK
    assert (found.surface.off, found.surface.squares) == (2, 5)


@pytest.mark.parametrize(("off", "is_wrong"), [(0.0, False), (0.025, False), (0.035, True)])
def test_a_surface_at_45_degrees_is_measured_along_its_normal(off: float, is_wrong: bool) -> None:
    """Straight up, 2.5 cm along the normal are already 3.5 cm."""
    roof = Surface(
        np.array([[0, 0, 0], [2, 0, 0], [2, 2, 2], [0, 2, 2.0]]),
        np.array([[0, 1, 2], [0, 2, 3]]),
        np.empty((0, 3)),
    )
    generator = np.random.default_rng(0)
    x, y = generator.uniform(0.2, 1.8, (2, 3_200))  # 50 for each square seen from above
    normal = np.array([0, -1, 1]) / 2**0.5
    points = np.column_stack([x, y, y]) + off * normal

    squares = measured(churches.church([Made("Roof", "front", roof, 1)]), points)

    thin = the_one(squares.surfaces(), 1, Facing.UP)
    assert thin.squares >= 60
    assert thin.is_wrong == is_wrong
    assert thin.off == (0 if not is_wrong else thin.squares)


def test_the_way_the_points_are_divided_does_not_matter() -> None:
    church = churches.church(changed(built_house(), "Ledge", shape=curved_ledge(0.13)))
    points = scene.points()
    cube = np.floor(points / CUBE)
    _, which = np.unique(cube, axis=0, return_inverse=True)
    order = np.argsort(which, kind="stable")
    cubes = np.split(points[order], np.cumsum(np.bincount(which))[:-1])
    assert len(cubes) > 64  # so many that the counts are added up on the way

    whole, divided = measured(church, points), measured(church, *cubes)

    for key, values in whole.table().items():
        np.testing.assert_array_equal(values, divided.table()[key])
    assert whole.surfaces() == divided.surfaces()
