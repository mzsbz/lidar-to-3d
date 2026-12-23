"""Laying the surface flat: every triangle has a place, and the image is used evenly and well."""

from collections.abc import Callable
from pathlib import Path

import flat
import numpy as np
import open3d as o3d
import pytest
import worker_tasks

from lidar_to_3d import LidarTo3dError, unwrapping
from lidar_to_3d.blender import BlenderError
from lidar_to_3d.meshing import Mesh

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
    """They lie 1.0, 1.5 and 2.8 pixels apart. Two are enough."""
    assert with_xatlas(separate(1500), 64).is_tight
    assert with_xatlas(separate(1500), 128).is_tight
    assert not with_xatlas(separate(1500), 512).is_tight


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


@pytest.fixture
def fallback(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    """Replace Blender's part, and record what it gets."""
    received = []

    def with_blender(prepared: Path, size: int, seconds: int) -> unwrapping.Unwrapped:
        received.append((len(unwrapping.Prepared.load(prepared).triangles), size, seconds))
        return FROM_BLENDER

    monkeypatch.setattr(unwrapping, "with_blender", with_blender)
    return received


FROM_BLENDER = unwrapping.Unwrapped(np.zeros((1, 3, 2), dtype=np.float32), False)


def write_ball(folder: Path) -> Mesh:
    return Mesh.write(folder, *ball_with_bad_triangles())


def test_xatlas_unwraps_as_long_as_it_works(tmp_path: Path, fallback, capfd) -> None:
    unwrapped = unwrapping.run(write_ball(tmp_path), 512, tmp_path)

    check_bad_triangles_left_out(unwrapped.uvs)
    assert fallback == []
    assert capfd.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("instead", "reason"),
    [
        (worker_tasks.hang, "xatlas did not finish within 2 s."),
        (worker_tasks.crash, "xatlas failed: the process that did the work broke down with the "),
        (worker_tasks.let_xatlas_raise, "xatlas failed: it reported 'no such chart'."),
        (
            worker_tasks.let_xatlas_return_nothing_usable,
            "xatlas failed: its result cannot be used: 1 image, and 90.0 % of the triangles have "
            "a place.",
        ),
    ],
)
def test_blender_unwraps_when_xatlas_does_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fallback, capfd, instead: Callable, reason: str
) -> None:
    limit = 2 if instead is worker_tasks.hang else 30
    monkeypatch.setattr(unwrapping, "time_limit", lambda _: limit)
    monkeypatch.setattr(unwrapping, "xatlas_alone", instead)

    assert unwrapping.run(write_ball(tmp_path), 512, tmp_path) is FROM_BLENDER

    assert fallback == [(len(ball()[1]), 512, limit)]
    printed, errors = capfd.readouterr()
    assert printed.startswith(reason)
    assert printed.endswith(" Blender unwraps the surface instead, so the texture is less sharp.\n")
    assert errors == ""


def test_a_bug_does_not_lead_to_the_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fallback
) -> None:
    monkeypatch.setattr(unwrapping, "xatlas_alone", worker_tasks.have_a_bug)

    with pytest.raises(ZeroDivisionError, match="a bug"):
        unwrapping.run(write_ball(tmp_path), 512, tmp_path)

    assert fallback == []


def test_a_mesh_that_nothing_can_unwrap_does_not_lead_to_the_fallback(
    tmp_path: Path, fallback
) -> None:
    vertices, triangles = ball_with_bad_triangles()
    mesh = Mesh.write(tmp_path, vertices, triangles[-3:])

    with pytest.raises(LidarTo3dError, match=r"no triangle .* has an area"):
        unwrapping.run(mesh, 512, tmp_path)
    mesh.path.write_bytes(b"solid roof")
    with pytest.raises(LidarTo3dError, match=r"mesh\.ply is damaged"):
        unwrapping.run(mesh, 512, tmp_path)

    assert fallback == []


@pytest.mark.parametrize(
    ("body", "reason"),
    [("echo no such island; exit 1", "no such island"), ("while :; do :; done", "within 2 s")],
)
def test_when_both_fail_the_reason_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str, reason: str
) -> None:
    blender = tmp_path / "blender"
    blender.write_text(f"#!/bin/sh\n{body}\n")
    blender.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(unwrapping, "time_limit", lambda _: 2)
    monkeypatch.setattr(unwrapping, "xatlas_alone", worker_tasks.hang)

    with pytest.raises(BlenderError, match=reason):
        unwrapping.run(write_ball(tmp_path), 512, tmp_path)


def with_blender(
    surface: Surface, size: int, folder: Path, seconds: int = 120
) -> unwrapping.Unwrapped:
    path = folder / "surface.npz"
    unwrapping.prepare(*surface).save(path)
    return unwrapping.with_blender(path, size, seconds)


@pytest.mark.blender
@pytest.mark.parametrize("size", [512, 2048])
@pytest.mark.parametrize("shape", SHAPES)
def test_blender_gives_every_triangle_its_place_as_well(tmp_path: Path, shape, size: int) -> None:
    surface = shape()

    unwrapped = with_blender(surface, size, tmp_path)

    check(surface, unwrapped.uvs, size)
    assert not unwrapped.is_tight


@pytest.mark.blender
@pytest.mark.parametrize("radius", [0.001, 100])
def test_the_size_of_a_shape_does_not_matter_to_blender(tmp_path: Path, radius: float) -> None:
    uvs = with_blender(ball(radius), 2048, tmp_path).uvs

    assert np.isfinite(uvs).all()
    assert filled(uvs) >= 0.4


@pytest.mark.blender
def test_blender_does_not_hang_on_triangles_without_area(tmp_path: Path) -> None:
    uvs = with_blender(ball_with_bad_triangles(), 512, tmp_path, seconds=30).uvs

    check_bad_triangles_left_out(uvs)


@pytest.mark.blender
@pytest.mark.parametrize(("size", "is_tight"), [(512, False), (256, True)])
def test_a_margin_that_does_not_fit_becomes_smaller(
    tmp_path: Path, size: int, is_tight: bool
) -> None:
    """A margin of 1 pixel fits at 512, which is 2 pixels between patches, and at 256 only 0.5."""
    unwrapped = with_blender(separate(20_000), size, tmp_path)

    assert unwrapped.is_tight == is_tight
    uvs = unwrapped.uvs
    assert uvs.min() >= 0
    assert uvs.max() <= 1
    assert (flat.areas(uvs.astype(np.float64)) > 0).all()
