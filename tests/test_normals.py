"""One smooth normal for each vertex, whatever the triangles around it look like."""

import numpy as np
import pytest
from test_unwrapping import ball

from lidar_to_3d import normals


def lengths(directions: np.ndarray) -> np.ndarray:
    return np.linalg.norm(directions.astype(np.float64), axis=1)


def degrees_apart(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    first, second = first.astype(np.float64), second.astype(np.float64)
    cosine = (first * second).sum(axis=1) / lengths(first) / lengths(second)
    return np.degrees(np.arccos(cosine.clip(-1, 1)))


def test_a_ball_faces_outward() -> None:
    vertices, triangles = ball()

    found = normals.smooth(vertices, triangles)

    assert found.dtype == np.float32
    assert found.shape == vertices.shape
    assert degrees_apart(found, vertices).max() < 2


def test_a_plane_faces_one_way() -> None:
    random = np.random.default_rng(0)
    x, y = np.meshgrid(np.arange(20.0), np.arange(20.0))
    moved = random.uniform(-0.4, 0.4, (2, 400))
    vertices = np.column_stack([x.ravel() + moved[0], y.ravel() + moved[1], np.full(400, 7.0)])
    first = (np.arange(19)[:, None] * 20 + np.arange(19)).ravel()
    triangles = np.concatenate(
        [
            np.column_stack([first, first + 1, first + 21]),
            np.column_stack([first, first + 21, first + 20]),
        ]
    )

    found = normals.smooth(vertices.astype(np.float32), triangles)

    np.testing.assert_allclose(found, np.tile((0, 0, 1), (400, 1)), atol=1e-6)


def test_a_tiny_folded_triangle_does_not_turn_its_corners() -> None:
    """It faces down and leans, in the middle of a plane that faces up."""
    small = [(0, 0, 0), (0.01, 0, 0), (0, 0.01, 0.005)]
    vertices = np.array([*small, (-1, -1, 0), (1, -1, 0), (0, 1, 0)], dtype=np.float32)
    around = [(3, 4, 0), (4, 1, 0), (4, 5, 1), (5, 2, 1), (5, 3, 2), (3, 0, 2)]
    triangles = np.array([(0, 2, 1), *around])

    found = normals.smooth(vertices, triangles)

    assert degrees_apart(found[:3], np.tile((0, 0, 1), (3, 1))).max() < 1


def test_where_triangles_cancel_the_largest_one_counts() -> None:
    """Two back to back, and a pair of which one is much larger and tilted."""
    vertices = np.array(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (5, 0, 0), (5, 0, 1), (5, 3, 0), (5, 1, 0)],
        dtype=np.float32,
    )
    back_to_back = [(0, 1, 2), (2, 1, 0)]
    # At corner 3 these add up to nothing: areas 3 on one side, and 1 and 2 on the other.
    unequal = [(3, 5, 4), (4, 6, 3), (4, 6, 3), (4, 6, 3)]

    found = normals.smooth(vertices, np.array(back_to_back + unequal))

    assert np.abs(found[:3, 2]) == pytest.approx(1)
    np.testing.assert_allclose(found[3], (1, 0, 0), atol=1e-6)


@pytest.mark.parametrize("size", [1e-30, 1e-6, 1, 1e15, 1e30])
def test_every_normal_has_the_length_1(size: float) -> None:
    random = np.random.default_rng(0)
    vertices = (random.uniform(-size, size, (700, 3))).astype(np.float32)
    vertices[10:20] = vertices[10]  # triangles between these have no area
    triangles = random.integers(0, 600, (500, 3))  # some vertices have no triangle
    without_area = [(0, 0, 0), (1, 1, 2), (10, 11, 12), (620, 621, 620)]
    back_to_back = [(630, 631, 632), (632, 631, 630)]
    triangles = np.concatenate([triangles, without_area, back_to_back])

    found = normals.smooth(vertices, triangles)

    np.testing.assert_allclose(lengths(found), 1, atol=1e-6)
    np.testing.assert_array_equal(found[650:], np.tile((0, 0, 1), (50, 1)))
    np.testing.assert_array_equal(found[620:622], np.tile((0, 0, 1), (2, 1)))
