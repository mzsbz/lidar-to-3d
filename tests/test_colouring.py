"""The colour of every pixel, and the finished files.

What each pixel shows comes from the plain rasteriser, and the nearest point from comparing
all pairs.
"""

import re
from pathlib import Path

import flat
import numpy as np
import open3d as o3d
import pytest
import scene
from test_unwrapping import Surface, ball, ball_with_bad_triangles, with_xatlas

from lidar_to_3d import LidarTo3dError, colouring
from lidar_to_3d.ingest import ColourCloud
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.texturing import TexturedMesh

SIZE = 512


def painted(surface: Surface, uvs: np.ndarray, points, colours, size: int = SIZE) -> np.ndarray:
    """The image with its rows from the bottom, like V."""
    points, colours = np.array(points, dtype=np.float32), np.array(colours, dtype=np.uint8)
    image = colouring.paint(*surface, uvs, points, colours, size)
    assert image.shape == (size, size, 3)
    assert image.dtype == np.uint8
    return image[::-1]


def nearest(places: np.ndarray, points: np.ndarray) -> np.ndarray:
    """The number of the point nearest to each place, by comparing all pairs."""
    return np.concatenate(
        [
            ((part[:, None] - points[None]) ** 2).sum(axis=2).argmin(axis=1)
            for part in np.array_split(places, len(places) // 2000 + 1)
        ]
    )


def on_a_ball(count: int) -> np.ndarray:
    points = np.random.default_rng(1).normal(size=(count, 3))
    return points / np.linalg.norm(points, axis=1, keepdims=True)


def random_colours(count: int) -> np.ndarray:
    """None is black."""
    return np.random.default_rng(2).integers(1, 256, (count, 3))


@pytest.fixture(scope="module")
def a_ball() -> tuple[Surface, np.ndarray, flat.Flat]:
    surface = ball()
    uvs = with_xatlas(surface, SIZE).uvs
    return surface, uvs, flat.rasterise(*surface, uvs, SIZE)


@pytest.fixture(scope="module")
def random_ball(a_ball) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The image, the points and their colours."""
    surface, uvs, _ = a_ball
    points, colours = on_a_ball(2000), random_colours(2000)
    return painted(surface, uvs, points, colours), points, colours


def test_a_pixel_has_the_colour_of_the_nearest_point(a_ball, random_ball) -> None:
    _, _, seen = a_ball
    image, points, colours = random_ball

    expected = colours[nearest(seen.positions[seen.covered], points)]

    assert (image[seen.covered] == expected).all(axis=1).mean() >= 0.999


def test_a_closed_gap_has_the_colours_around_it(a_ball) -> None:
    surface, uvs, seen = a_ball
    points, colours = on_a_ball(2000), random_colours(2000)
    outside = points[:, 2] < 0.8
    points, colours = points[outside], colours[outside]

    image = painted(surface, uvs, points, colours)

    gap = image[seen.covered & (seen.positions[:, :, 2] > 0.85)]
    around = colours[points[:, 2] > 0.65]
    assert len(gap) > 1000
    assert set(map(tuple, gap.tolist())) <= set(map(tuple, around.tolist()))


def test_a_cloud_of_one_point_colours_everything(a_ball) -> None:
    surface, uvs, _ = a_ball

    assert (painted(surface, uvs, [(5, 5, 5)], [(7, 80, 200)]) == (7, 80, 200)).all()


def rectangle() -> tuple[Surface, np.ndarray]:
    """It fills the image."""
    triangles = np.array(scene.TRIANGLES)
    corners = np.array(scene.VERTICES, dtype=np.float32)
    return (corners, triangles), np.array(scene.UVS, dtype=np.float32)[triangles]


def test_points_far_apart_give_areas_of_one_colour() -> None:
    """A square metre with a point every 10 cm, and pixels of 1 mm."""
    places = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], dtype=np.float32)
    triangles = np.array(scene.TRIANGLES)
    corners = np.column_stack([places, np.zeros(4, dtype=np.float32)])
    columns, rows = (axis.ravel() for axis in np.meshgrid(*[np.arange(50, 1000, 100)] * 2))
    points = np.column_stack([columns / 1000, rows / 1000, np.zeros(len(rows))])
    colours = random_colours(len(points))

    image = painted((corners, triangles), places[triangles], points, colours, 1000)

    for column, row, colour in zip(columns, rows, colours, strict=True):
        around = image[row - 49 : row + 49, column - 49 : column + 49]
        assert (around == colour).all()


def small_and_large() -> tuple[Surface, np.ndarray]:
    """A large triangle, and far from it on the surface a small one that covers no pixel."""
    corners = [(0, 0, 0), (9, 0, 0), (0, 9, 0), (50, 0, 0), (50.01, 0, 0), (50, 0.01, 0)]
    places = [(0, 0), (0.25, 0), (0, 0.25), (300.6, 200.6), (300.9, 200.6), (300.6, 200.9)]
    uvs = np.array(places, dtype=np.float32)
    uvs[3:] /= SIZE
    triangles = np.arange(6).reshape(2, 3)
    return (np.array(corners, dtype=np.float32), triangles), uvs[triangles]


def test_a_patch_that_covers_no_pixel_gets_the_one_it_lies_on() -> None:
    surface, uvs = small_and_large()
    assert (flat.rasterise(*surface, uvs, SIZE).owner != 1).all()

    image = painted(surface, uvs, [(3, 3, 0), (50, 0, 0)], [(200, 0, 0), (0, 0, 200)])

    assert image[200, 300].tolist() == [0, 0, 200]
    # It reaches eight pixels further, and does not touch the large triangle.
    assert image[200, 308].tolist() == [0, 0, 200]
    assert image[10, 10].tolist() == [200, 0, 0]


def test_a_small_patch_does_not_take_a_pixel_from_another() -> None:
    surface, uvs = small_and_large()
    uvs[1] -= np.array([290, 190], dtype=np.float32) / SIZE

    image = painted(surface, uvs, [(3, 3, 0), (50, 0, 0)], [(200, 0, 0), (0, 0, 200)])

    assert (image == (200, 0, 0)).all()


@pytest.mark.parametrize("turned", [False, True])
def test_a_long_patch_narrower_than_a_pixel_keeps_its_colours(turned: bool) -> None:
    """Three pixels from a large patch, whose colour must not spread onto it."""
    corners = [(0, 0, 0), (9, 0, 0), (0, 9, 0), (50, 0, 0), (90, 0, 0), (90, 1, 0)]
    places = [(0, 0), (200, 0), (0, 200), (10.6, -3.3), (50.6, -3.3), (50.6, -3.0)]
    uvs = np.array(places, dtype=np.float32)
    uvs[:, 1] += 10
    uvs = (uvs[:, ::-1] if turned else uvs) / SIZE
    triangles = np.arange(6).reshape(2, 3)
    surface = np.array(corners, dtype=np.float32), triangles
    assert (flat.rasterise(*surface, uvs[triangles], SIZE).owner != 1).all()
    points = [(3, 3, 0), (60, 0, 0), (80, 0, 0)]
    colours = [(200, 0, 0), (0, 0, 200), (0, 200, 0)]

    image = painted(surface, uvs[triangles], points, colours)

    weights = np.random.default_rng(0).dirichlet([1, 1, 1], 1000)
    rows, columns = flat.around(weights @ uvs[3:], SIZE)
    assert (image[rows, columns] != (200, 0, 0)).any(axis=2).all()
    x = (weights @ surface[0][3:])[:, 0]
    assert (image[rows, columns][x < 67] == (0, 0, 200)).all()
    assert (image[rows, columns][x > 73] == (0, 200, 0)).all()


def test_blending_pixels_never_shows_another_patch(a_ball, random_ball) -> None:
    (vertices, triangles), uvs, seen = a_ball
    image, _, _ = random_ball
    patch = flat.patches(triangles, uvs)
    code = image.astype(np.int64) @ (1, 256, 65536)

    def named(patches: np.ndarray, codes: np.ndarray) -> np.ndarray:
        """One number for a colour in a patch."""
        return patches * 2**24 + codes

    own = np.unique(named(patch[seen.owner[seen.covered]], code[seen.covered]))
    chosen, weights = flat.random_places(flat.areas(vertices[triangles]), 100_000)
    rows, columns = flat.around((weights[:, :, None] * uvs[chosen]).sum(axis=1), SIZE)

    assert np.isin(named(patch[chosen][:, None], code[rows, columns]), own).all()


def test_pixels_far_from_every_patch_have_the_average_colour(a_ball, random_ball) -> None:
    _, _, seen = a_ball
    image, _, _ = random_ball
    far = ~seen.covered
    for _ in range(12):  # diagonal steps, so more than the eight pixels in any direction
        grown = ~far
        for axis in (0, 1):
            for step in (-1, 1):
                grown = grown | np.roll(grown, step, axis)
        far = ~grown

    average = image[seen.covered].mean(axis=0)

    assert far.sum() > 100
    assert (np.abs(image[far] - average) <= 1).all()


def test_no_pixel_is_black(random_ball) -> None:
    image, _, _ = random_ball

    assert (image > 0).all()


def built(folder: Path, surface: Surface, size: int) -> tuple[TexturedMesh, float]:
    work = folder / "work"
    work.mkdir()
    mesh = Mesh.write(work, *surface)
    points = on_a_ball(500).astype(np.float32)
    cloud = ColourCloud.write(work, points, random_colours(500).astype(np.uint8), scene.NO_SHIFT)
    np.save(work / "uvs.npy", with_xatlas(surface, size).uvs)
    textured = TexturedMesh.at(work)
    textured.path.parent.mkdir(exist_ok=True)
    return textured, colouring.build(mesh, cloud, work / "uvs.npy", size, textured)


def read_obj(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Its positions and UVs in single precision, for each corner of each triangle."""
    lines: dict[str, list[list[str]]] = {"v": [], "vt": [], "f": []}
    for line in path.read_text().splitlines():
        kind, *words = line.split()
        lines.setdefault(kind, []).append(words)
    vertices = np.array(lines["v"], dtype=np.float32)
    uvs = np.array(lines["vt"], dtype=np.float32)
    corners = np.array([[word.split("/") for word in face] for face in lines["f"]], dtype=int) - 1
    return vertices, corners[:, :, 0], uvs[corners[:, :, 1]]


@pytest.mark.parametrize("size", [512, 700])
def test_the_finished_files(tmp_path: Path, size: int) -> None:
    surface = ball_with_bad_triangles()
    vertices, triangles = surface

    textured, _ = built(tmp_path, surface, size)

    textured.check()
    image = np.asarray(o3d.io.read_image(textured.path.with_name("colour.png")))
    assert image.shape == (size, size, 3)
    assert image.dtype == np.uint8
    found_vertices, found_triangles, uvs = read_obj(textured.path)
    np.testing.assert_array_equal(found_vertices, vertices)
    np.testing.assert_array_equal(found_triangles, triangles)
    assert uvs.min() >= 0
    assert uvs.max() <= 1
    assert re.findall("^mtllib (.*)$", textured.path.read_text(), re.M) == ["mesh.mtl"]
    material = textured.path.with_suffix(".mtl").read_text()
    assert re.findall("^map_Kd (.*)$", material, re.M) == ["colour.png"]


def test_a_triangle_without_area_gets_the_place_of_its_neighbour(tmp_path: Path) -> None:
    vertices, triangles = ball_with_bad_triangles()

    textured, _ = built(tmp_path, (vertices, triangles), SIZE)

    _, _, uvs = read_obj(textured.path)
    middles = vertices[triangles].mean(axis=1)
    for bad in range(len(triangles) - 3, len(triangles)):
        distances = np.linalg.norm(middles[:-3] - middles[bad], axis=1)
        # Around a pole of the ball, several are equally near.
        neighbours = uvs[:-3][distances < distances.min() + 1e-4].mean(axis=1)
        assert len(neighbours) < 50
        assert (uvs[bad] == uvs[bad][0]).all()
        assert np.abs(neighbours - uvs[bad][0]).max(axis=1).min() < 1e-6


def test_the_width_of_a_pixel_on_the_surface(tmp_path: Path) -> None:
    """The rectangle of 2 by 3 m fills the image, so a pixel covers 2/512 by 3/512 m."""
    mesh = scene.mesh(tmp_path)
    _, uvs = rectangle()
    np.save(tmp_path / "uvs.npy", uvs)
    textured = TexturedMesh.at(tmp_path)
    textured.path.parent.mkdir()

    width = colouring.build(
        mesh, scene.colour_cloud(tmp_path), tmp_path / "uvs.npy", SIZE, textured
    )

    assert width == pytest.approx(6**0.5 / 512)


@pytest.mark.parametrize("name", ["colour.png", "mesh.obj", "mesh.mtl"])
def test_a_full_disk_is_reported_with_the_file(tmp_path: Path, name: str) -> None:
    folder = tmp_path / "work" / "textured-mesh"
    folder.mkdir(parents=True)
    (folder / name).symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=f"{name}.*(No space left on device|is incomplete)"):
        built_in_place(tmp_path / "work")


def built_in_place(work: Path) -> None:
    mesh = scene.mesh(work)
    _, uvs = rectangle()
    np.save(work / "uvs.npy", uvs)
    colouring.build(mesh, scene.colour_cloud(work), work / "uvs.npy", 512, TexturedMesh.at(work))


@pytest.mark.parametrize("width", [8, 500])
def test_an_image_that_open3d_could_not_write_is_noticed(tmp_path: Path, width: int) -> None:
    """For the small one, Open3D's writer reports success."""
    (tmp_path / "colour.png").symlink_to("/dev/full")
    noise = np.random.default_rng(0).integers(0, 256, (width, width, 3), dtype=np.uint8)

    with pytest.raises(LidarTo3dError, match=r"colour\.png.* is incomplete"):
        colouring.write_image(tmp_path / "colour.png", noise)
