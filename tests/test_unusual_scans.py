"""The installed command on a long street and on an object of a few millimetres.

Both are generated, and the colours of their points tell the place. So the image can be checked
against the formula that made the scan, without the colour cloud.
"""

import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import flat
import gltf
import models
import numpy as np
import open3d as o3d
import pytest
import scans
from test_colouring import read_obj

from lidar_to_3d.ingest import WorkingCloud
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.texturing import TexturedMesh

SIZE = 2048

LENGTH, WIDTH = 1000, 10  # metres
KERB = 0.15
BOX_FROM, BOX_TO, BOX_LONG, BOX_HIGH, BOX_EVERY = 1.8, 3.6, 4, 1.5, 25


def ground(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return 0.1 * np.sin(np.pi * y / WIDTH) + 0.15 * np.sin(x / 3) * np.sin(y * 1.3)


def street() -> np.ndarray:
    """A pavement on each side, and a parked box every 25 m."""
    random = np.random.default_rng(0)
    x, y = random.random(1_000_000) * LENGTH, random.random(1_000_000) * WIDTH
    z = ground(x, y) + random.normal(size=len(x)) * 0.005
    z += KERB * ((y < 1.5) | (y > 8.5))
    z += BOX_HIGH * ((x % BOX_EVERY < BOX_LONG) & (y > BOX_FROM) & (y < BOX_TO))
    parts = [np.column_stack([x, y, z])]
    for start in range(0, LENGTH, BOX_EVERY):
        for side in (BOX_FROM, BOX_TO):
            along, up = random.random((2, 600))
            parts.append(
                np.column_stack([start + along * BOX_LONG, np.full(600, side), up * BOX_HIGH])
            )
        for end in (start, start + BOX_LONG):
            across, up = random.random((2, 600))
            y = BOX_FROM + across * (BOX_TO - BOX_FROM)
            parts.append(np.column_stack([np.full(600, end), y, up * BOX_HIGH]))
    return np.concatenate(parts)


def colour_of_the_street(places: np.ndarray) -> np.ndarray:
    """Red changes every 10 m, green grows along the street, blue tells the side."""
    x, y, _ = places.T
    red = np.where((x // 10) % 2 < 1, 220, 40)
    blue = np.where(y > WIDTH / 2, 200, 30)
    return np.column_stack([red, np.clip(x / LENGTH * 255, 0, 255), blue])


def near_a_border_of_the_street(places: np.ndarray) -> np.ndarray:
    x, y, _ = places.T
    from_change = np.abs((x + 5) % 10 - 5)
    return (from_change < 0.4) | (np.abs(y - WIDTH / 2) < 0.4)


def area_of_the_street() -> float:
    x, y = np.meshgrid(np.arange(0, LENGTH + 0.1, 0.1), np.arange(0, WIDTH + 0.1, 0.1))
    walls = 2 * (BOX_LONG + BOX_TO - BOX_FROM) * BOX_HIGH * LENGTH / BOX_EVERY
    return area_of_a_grid(np.stack([x, y, ground(x, y)], axis=2)) + walls + 2 * KERB * LENGTH


MIDDLE = np.array([0.02, 0.03, 0.01])
RADIUS = 0.003  # metres


def dented(directions: np.ndarray) -> np.ndarray:
    x, _, z = np.moveaxis(directions, -1, 0)
    radius = RADIUS * (1 + 0.12 * np.sin(4 * x) * np.sin(5 * z))
    return MIDDLE + directions * radius[..., None]


def small_object() -> np.ndarray:
    """A dented ball with a point about every 0.05 mm."""
    directions = np.random.default_rng(0).normal(size=(45_000, 3))
    return dented(directions / np.linalg.norm(directions, axis=1, keepdims=True))


def colour_of_the_small_object(places: np.ndarray) -> np.ndarray:
    return np.where(places > MIDDLE, 230, 25)


def near_a_border_of_the_small_object(places: np.ndarray) -> np.ndarray:
    return (np.abs(places - MIDDLE) < 0.03 * RADIUS).any(axis=1)


def area_of_the_small_object() -> float:
    along, up = np.meshgrid(np.linspace(0, 2 * np.pi, 721), np.linspace(0, np.pi, 361))
    ball = [np.sin(up) * np.cos(along), np.sin(up) * np.sin(along), np.cos(up)]
    return area_of_a_grid(dented(np.stack(ball, axis=2)))


def area_of_a_grid(places: np.ndarray) -> float:
    a, b, c, d = places[:-1, :-1], places[:-1, 1:], places[1:, :-1], places[1:, 1:]
    halves = (np.stack([a, b, c], axis=2), np.stack([b, d, c], axis=2))
    return sum(flat.areas(half.reshape(-1, 3, 3)).sum() for half in halves)


class Shape(NamedTuple):
    points: Callable[[], np.ndarray]
    colour: Callable[[np.ndarray], np.ndarray]
    near_a_border: Callable[[np.ndarray], np.ndarray]
    area: Callable[[], float]


STREET = Shape(street, colour_of_the_street, near_a_border_of_the_street, area_of_the_street)
SMALL_OBJECT = Shape(
    small_object,
    colour_of_the_small_object,
    near_a_border_of_the_small_object,
    area_of_the_small_object,
)


@pytest.mark.parametrize("shape", [STREET, SMALL_OBJECT], ids=["street", "small object"])
def test_an_unusual_scan(tmp_path: Path, shape: Shape) -> None:
    points = shape.points()
    colours = shape.colour(points).astype(np.uint8)
    scan = scans.write(
        tmp_path / "scan.ply", scans.columns(points, colours), "binary_little_endian"
    )

    options = ["--keep-work", "--texture-size", str(SIZE)]
    result = subprocess.run(
        ["lidar-to-3d", scan, "-o", tmp_path / "model.glb", *options],
        capture_output=True,
        text=True,
    )

    assert result.stderr == ""
    assert result.returncode == 0
    assert "Blender" not in result.stdout
    (work,) = tmp_path.glob("model-work-*")
    textured = TexturedMesh.at(work)
    vertices, triangles, uvs = read_obj(textured.path)
    mesh_vertices, mesh_triangles = Mesh.at(work).read()
    np.testing.assert_array_equal(vertices, mesh_vertices)
    np.testing.assert_array_equal(triangles, mesh_triangles)
    assert uvs.min() >= 0
    assert uvs.max() <= 1
    filled = flat.areas(uvs.astype(np.float64)).sum()
    print(f"filled: {filled:.1%}")
    assert filled >= 0.4

    corners = vertices[triangles].astype(np.float64)
    assert flat.areas(corners).sum() == pytest.approx(shape.area(), rel=0.1)
    middles = corners.mean(axis=1) + WorkingCloud.at(work).shift
    image = np.asarray(o3d.io.read_image(textured.path.with_name("colour.png")))[::-1]
    column, row = (uvs.astype(np.float64).mean(axis=1) * SIZE).astype(int).T
    apart = np.abs(image[row, column] - shape.colour(middles)).max(axis=1)
    inside = ~shape.near_a_border(middles)
    assert inside.mean() > 0.8
    right = (apart[inside] <= 2).mean()
    print(f"with the expected colour: {right:.3%}")
    assert right >= 0.999

    gltf.assert_valid(tmp_path / "model.glb")
    seen = models.read(tmp_path / "model.glb")
    places = models.to_scan(seen.positions + seen.moved_by)
    np.testing.assert_allclose(places, corners + WorkingCloud.at(work).shift, rtol=0, atol=1e-9)
