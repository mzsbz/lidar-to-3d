"""Laying the surface flat: every triangle has a place, and the image is used evenly and well."""

import flat
import numpy as np
import open3d as o3d
import pytest

from lidar_to_3d import LidarTo3dError, unwrapping

type Surface = tuple[np.ndarray, np.ndarray]


def of(mesh: o3d.geometry.TriangleMesh) -> Surface:
    return np.asarray(mesh.vertices).astype(np.float32), np.asarray(mesh.triangles)


def two_triangles() -> Surface:
    corners = np.array([(0, 0, 0), (2, 0, 0), (2, 0, 3), (0, 0, 3)], dtype=np.float32)
    return corners, np.array([(0, 1, 2), (0, 2, 3)])


def ball(radius: float = 1) -> Surface:
    vertices, triangles = of(o3d.geometry.TriangleMesh.create_sphere(1, 20))
    return vertices * radius, triangles


def box() -> Surface:
    return of(o3d.geometry.TriangleMesh.create_box(3, 1, 2))


def rough(columns: int, rows: int, step: float) -> Surface:
    """A floor of squares cut in two, with every corner moved by a tenth of their width."""
    x, y = np.meshgrid(np.arange(columns + 1), np.arange(rows + 1))
    corners = np.column_stack([x.ravel(), y.ravel(), np.zeros(x.size)])
    corners += np.random.default_rng(0).normal(size=corners.shape) * 0.1
    first = (np.arange(rows)[:, None] * (columns + 1) + np.arange(columns)).ravel()
    above = first + columns + 1
    triangles = np.concatenate(
        [np.column_stack([first, first + 1, above]), np.column_stack([first + 1, above + 1, above])]
    )
    return (corners * step).astype(np.float32), triangles


def floor() -> Surface:
    return rough(224, 224, 0.1)


def street() -> Surface:
    return rough(1000, 10, 1)


SHAPES = [two_triangles, ball, box, floor, street]


def with_xatlas(surface: Surface, size: int) -> unwrapping.Unwrapped:
    return unwrapping.with_xatlas(unwrapping.prepare(*surface), size)


def filled(uvs: np.ndarray) -> float:
    return float(flat.areas(uvs.astype(np.float64)).sum())


def check(surface: Surface, uvs: np.ndarray, size: int) -> None:
    """What both methods must do."""
    vertices, triangles = surface
    assert uvs.shape == (len(triangles), 3, 2)
    assert uvs.dtype == np.float32
    assert np.isfinite(uvs).all()
    assert uvs.min() >= 0
    assert uvs.max() <= 1
    patch = flat.patches(triangles, uvs)
    owner = flat.rasterise(vertices, triangles, uvs, size).owner
    shown = np.where(owner >= 0, patch[owner], -1)
    chosen, weights = flat.random_places(flat.areas(vertices[triangles]), 100_000)
    places = (weights[:, :, None] * uvs[chosen]).sum(axis=1)
    blended = shown[flat.around(places, size)]
    assert not ((blended >= 0) & (blended != patch[chosen][:, None])).any()


@pytest.mark.parametrize("size", [512, 2048])
@pytest.mark.parametrize("shape", SHAPES)
def test_every_triangle_has_its_place_and_no_seam_can_show(shape, size: int) -> None:
    surface = shape()

    unwrapped = with_xatlas(surface, size)

    check(surface, unwrapped.uvs, size)
    assert not unwrapped.is_tight
    # The width of a pixel on the surface, where the surface is 5 % and 95 % through.
    vertices, triangles = surface
    areas = flat.areas(vertices[triangles].astype(np.float64))
    widths = np.sqrt(areas / flat.areas(unwrapped.uvs.astype(np.float64)))
    order = np.argsort(widths)
    share = np.cumsum(areas[order]) / areas.sum()
    low, high = widths[order][np.searchsorted(share, [0.05, 0.95])]
    assert high < 2 * low


@pytest.mark.parametrize("radius", [0.001, 1, 100])
def test_the_size_of_a_shape_does_not_matter(radius: float) -> None:
    uvs = with_xatlas(ball(radius), 2048).uvs

    assert np.isfinite(uvs).all()
    assert filled(uvs) >= 0.4


def test_a_long_narrow_surface_does_not_leave_the_image_empty() -> None:
    assert filled(with_xatlas(street(), 2048).uvs) >= 0.4


def separate(count: int) -> Surface:
    """Small triangles that do not touch, so that each is a patch."""
    generator = np.random.default_rng(0)
    corners = generator.random((count, 1, 3)) * 50 + generator.normal(size=(count, 3, 3)) * 0.3
    return corners.reshape(-1, 3).astype(np.float32), np.arange(count * 3).reshape(-1, 3)


def test_an_image_too_small_for_the_patches_is_noticed() -> None:
    assert with_xatlas(separate(60_000), 512).is_tight
    assert not with_xatlas(separate(20_000), 512).is_tight


def ball_with_bad_triangles() -> Surface:
    """The last three have no area: a corner twice, all corners in one place, all on a line."""
    vertices, triangles = ball()
    count = len(vertices)
    more = [(1, 0, 0), (1, 0, 0), (1, 0, 0), (0, 0, 2), (0, 0, 3), (0, 0, 4)]
    bad = [(5, 5, 9), (count, count + 1, count + 2), (count + 3, count + 4, count + 5)]
    return (
        np.concatenate([vertices, np.array(more, dtype=np.float32)]),
        np.concatenate([triangles, np.array(bad)]),
    )


def check_bad_triangles_left_out(uvs: np.ndarray) -> None:
    assert np.isnan(uvs[-3:]).all()
    assert np.isfinite(uvs[:-3]).all()


def test_triangles_without_area_are_left_out() -> None:
    check_bad_triangles_left_out(with_xatlas(ball_with_bad_triangles(), 512).uvs)


def test_a_surface_without_area_is_an_error() -> None:
    vertices, triangles = ball_with_bad_triangles()

    with pytest.raises(LidarTo3dError, match=r"no triangle .* has an area"):
        unwrapping.prepare(vertices, triangles[-3:])


@pytest.mark.parametrize(("triangles", "seconds"), [(2, 60), (1_000_000, 300), (4_000_000, 1020)])
def test_the_time_limit(triangles: int, seconds: int) -> None:
    assert unwrapping.time_limit(triangles) == seconds
