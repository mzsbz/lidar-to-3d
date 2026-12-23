"""Which side is outside, on scenes whose normals follow from how they are made.

They go in as if just estimated: at an edge they lean towards the other side of it, and the
sign of each is drawn at random.
"""

import numpy as np
import open3d as o3d
import pytest
import shapes

from lidar_to_3d import facing


def blended(surface: shapes.Surface) -> shapes.Surface:
    """The surface with normals that are averages over the 30 nearest points, and not exact."""
    points, normals = surface
    positions = o3d.core.Tensor.from_numpy(points.astype(np.float32))
    search = o3d.core.nns.NearestNeighborSearch(positions)
    search.knn_index()
    nearest = search.knn_search(positions, 30)[0].numpy()
    means = normals[nearest].mean(axis=1)
    means += np.random.default_rng(5).normal(size=means.shape) * 0.01
    return points, means / np.linalg.norm(means, axis=1, keepdims=True)


def with_random_signs(normals: np.ndarray) -> np.ndarray:
    return normals * np.random.default_rng(3).choice([-1, 1], (len(normals), 1))


def rough(points: np.ndarray) -> np.ndarray:
    return points + np.random.default_rng(4).normal(size=points.shape) * 0.05


def share_right(surface: shapes.Surface, size: float = 1) -> tuple[float, bool]:
    """The share of points that face the right way, and whether the outside is clear."""
    points, normals = blended(surface)
    turned, is_clear = facing.outward(rough(points) * size, with_random_signs(normals), size)
    np.testing.assert_allclose(np.abs((turned * normals).sum(axis=1)), 1)  # only turned round
    return float(((turned * normals).sum(axis=1) > 0).mean()), is_clear


def floating_squares() -> shapes.Surface:
    squares = [
        shapes.patch((30 * i + 10, 80, 30), (width, 0, 0), (0, width, 0), (0, 0, 1), seed=i)
        for i, width in enumerate([6, 7, 8, 10, 14, 20])
    ]
    return shapes.join(shapes.floor(200), *squares)


@pytest.mark.parametrize(
    "surface",
    [
        shapes.floor(100),
        shapes.ball((0, 0, 0), 30),
        shapes.town(),
        floating_squares(),
    ],
    ids=["floor", "ball", "town", "floating squares"],
)
@pytest.mark.parametrize("size", [0.001, 1, 1000])
def test_the_surface_faces_outward(surface: shapes.Surface, size: float) -> None:
    right, is_clear = share_right(surface, size)

    assert right >= 0.99
    assert is_clear


def test_every_floating_square_faces_up() -> None:
    points, normals = blended(floating_squares())
    turned, _ = facing.outward(rough(points), with_random_signs(normals), 1)

    assert (turned[points[:, 2] > 15][:, 2] > 0).mean() >= 0.99


@pytest.mark.parametrize("degrees", range(0, 180, 10))
def test_a_facade_alone_faces_one_way_and_is_not_clear(degrees: float) -> None:
    points, normals = shapes.patch((0, 0, 0), (100, 0, 0), (0, 0, 60), (0, -1, 0))
    surface = shapes.turned(points, degrees), shapes.turned(normals, degrees)

    right, is_clear = share_right(surface)

    assert right in (0, 1)
    assert not is_clear


def test_a_hidden_box_faces_one_way() -> None:
    outer = shapes.box((0, 0, 0), (100, 100, 80))
    inner = shapes.box((30, 30, 25), (40, 40, 30))
    points, normals = blended(shapes.join(outer, inner))

    turned, _ = facing.outward(rough(points), with_random_signs(normals), 1)

    right = (turned * normals).sum(axis=1) > 0
    count = len(outer[0])
    assert right[:count].mean() >= 0.99
    assert max(right[count:].mean(), 1 - right[count:].mean()) >= 0.99


@pytest.mark.parametrize(
    "points",
    [[(1, 2, 3)], [(0, 0, 0), (1, 1, 1)], [(i, i / 2, 0) for i in range(100)]],
    ids=["one point", "two points", "a line"],
)
def test_too_little_for_a_surface_does_not_fail(points) -> None:
    normals = np.tile([0.0, 0.0, -1.0], (len(points), 1))

    turned, _ = facing.outward(np.array(points, dtype=float), normals, 1)

    np.testing.assert_array_equal(turned, -normals)


def test_the_signs_that_go_in_do_not_matter() -> None:
    points, normals = blended(shapes.town())
    signed = with_random_signs(normals)

    first, _ = facing.outward(points, signed, 1)
    second, _ = facing.outward(points, -signed, 1)

    np.testing.assert_array_equal(first, second)
