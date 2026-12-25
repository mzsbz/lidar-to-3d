"""The small house is what the tests of the rebuild take it for."""

from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene

from lidar_to_3d import ply
from rebuild import surface
from rebuild.building import Building, turn


@pytest.fixture(scope="module")
def scan(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return scene.write_scan(tmp_path_factory.mktemp("scan") / "house.ply")


def test_the_size_of_the_house() -> None:
    walls = scene.things()["walls"].vertices

    assert walls.min(axis=0).tolist() == [-3, 0, 0]
    assert walls.max(axis=0).tolist() == [3, 8, 6]


def test_every_thing_faces_outwards() -> None:
    """The volume of what is inside is positive: closed bodies, and the open ones as shells."""
    for name in ("bells", "tree"):
        a, b, c = np.moveaxis(scene.things()[name].vertices[scene.things()[name].triangles], 1, 0)
        volume = np.einsum("ij,ij->", a, np.cross(b, c)) / 6
        radius, count = (0.3, 2) if name == "bells" else (1.2, 1)
        assert volume == pytest.approx(count * 4 / 3 * np.pi * radius**3, rel=0.02)
    ledge = scene.things()["ledge"]
    normals = surface.Surface(ledge.vertices, ledge.triangles).normals
    assert (
        np.einsum("ij,ij->i", normals, ledge.vertices[ledge.triangles[:, 0]] - [0, 0, 2.9]) > 0
    ).all()


@pytest.mark.parametrize(
    ("name", "axis", "at", "least", "most"),
    [("ledge", 2, 3.0, 20, 99), ("walls", 1, 0.0, 100, 1000), ("walls", 0, -3.0, 100, 1000)],
)
def test_points_in_each_square(name: str, axis: int, at: float, least: int, most: int) -> None:
    points = scene.things()[name].points
    points = np.delete(points[np.abs(points[:, axis] - at) < 1e-9], axis, axis=1)

    _, counts = np.unique(np.floor(points / 0.2), axis=0, return_counts=True)

    assert least <= counts.min() and counts.max() <= most


def test_the_scan_is_turned_and_away_from_the_origin(scan: Path) -> None:
    header = ply.read_header(scan)
    (whole,) = ply.pieces(scan, header, [(header.size, scan.stat().st_size)], [header.points])
    positions, colours = ply.read(scan, header, whole)

    assert np.linalg.norm(positions, axis=1).min() > 100
    back = positions @ turn(scene.FRONT).T - scene.ORIGIN
    np.testing.assert_allclose(back, scene.points(), atol=1e-9)
    assert colours is not None
    np.testing.assert_array_equal(colours, scene.colours())
    # The middle of the front, seen from the middle of the house, is in the direction 44.3.
    x, y, _ = scene.to_scan(np.array([0, 0, 0])) - scene.to_scan(np.array([0, 4, 0]))
    assert np.degrees(np.arctan2(y, x)) == pytest.approx(44.3)


def test_the_building_records_this_scan(scan: Path) -> None:
    frame = Building.read(scene.FOLDER).frame

    assert (frame.points, frame.bytes) == (len(scene.points()), scan.stat().st_size)
    assert (frame.front, frame.origin) == (scene.FRONT, scene.ORIGIN)


def test_the_model_reads_back(tmp_path: Path) -> None:
    building = Building.read(scene.FOLDER)
    model = surface.read_model(scene.write_model(tmp_path / "house.glb"))

    placed = surface.in_frame(model, building.frame).corners

    expected = np.concatenate([t.vertices[t.triangles] for t in scene.things().values()])
    np.testing.assert_allclose(placed, expected, atol=1e-4)
