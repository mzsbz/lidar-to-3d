"""Which side is outside, on scenes whose normals follow from how they are made.

They go in as if just estimated: at an edge they lean towards the other side of it, and the
sign of each is drawn at random.
"""

import numpy as np
import open3d as o3d
import pytest
import shapes

from lidar_to_3d import facing

# Each seed picks two thirds of the points of a surface with this many in a square of one measure.
SEEDS = [0, 1, 2]
DENSITY = 2.25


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


def scanned(
    surface: shapes.Surface, seed: int, tilt: float = 0, is_turned: bool = False
) -> tuple[np.ndarray, shapes.Surface]:
    """Which points face the right way, and the points as they were before tilting and turning.

    The seed picks the points, the noise, the signs and the angle about the vertical axis.
    """
    generator = np.random.default_rng([7, seed])
    level = shapes.two_thirds(surface, generator)
    angle = generator.uniform(0, 360) if is_turned else 0
    points, normals = (shapes.turned(shapes.tilted(part, tilt), angle) for part in blended(level))
    noise = generator.normal(size=points.shape) * 0.05
    signs = generator.choice([-1, 1], (len(points), 1))
    faced, _ = facing.outward(points + noise, normals * signs, 1)
    return (faced * normals).sum(axis=1) > 0, level


def check_the_underside(right: np.ndarray, level: shapes.Surface, least: float) -> None:
    check_the_part(right, level[1][:, 2] < -0.7, least)


def check_the_part(right: np.ndarray, part: np.ndarray, least: float) -> None:
    assert right[part].mean() >= least
    assert right[~part].mean() >= 0.98


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize(
    ("ring", "step", "dome", "least"),
    [(25, 4, 8, 0.99), (0, 0, 14, 0.95)],
    ids=["flat ring", "one dome"],
)
def test_the_hollow_underside_of_a_figurine_faces_down(
    ring: float, step: float, dome: float, least: float, seed: int
) -> None:
    right, level = scanned(shapes.figurine(ring, step, dome, DENSITY), seed)

    check_the_underside(right, level, least)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("tilt", [0, 1, 5, 20])
@pytest.mark.parametrize(
    ("size", "is_turned"),
    [((300, 300, 30), False), ((150, 150, 150), False), ((120, 120, 15), True)],
    ids=["large box", "cube", "small box, turned"],
)
def test_the_underside_of_a_box_faces_down(
    size: tuple[float, float, float], is_turned: bool, tilt: float, seed: int
) -> None:
    right, level = scanned(shapes.box((0, 0, 0), size, DENSITY), seed, tilt, is_turned)

    check_the_underside(right, level, 0.95)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("size", [(60, 60, 10), (120, 120, 15)], ids=["60 wide", "120 wide"])
def test_the_underside_of_a_small_box_along_the_axes_faces_down(
    size: tuple[float, float, float], seed: int
) -> None:
    right, level = scanned(shapes.box((0, 0, 0), size, DENSITY), seed)

    check_the_underside(right, level, 0.98)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize(
    ("thickness", "is_turned"), [(8, False), (5, True)], ids=["8 thick", "5 thick, turned"]
)
def test_the_underside_of_a_thin_plate_faces_down(
    thickness: float, is_turned: bool, seed: int
) -> None:
    plate = shapes.box((0, 0, 0), (100, 100, thickness), DENSITY)

    right, level = scanned(plate, seed, is_turned=is_turned)

    check_the_underside(right, level, 0.98)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("tilt", [0, 20])
def test_the_lower_half_of_a_lens_with_a_thin_edge_faces_down(tilt: float, seed: int) -> None:
    right, (_, normals) = scanned(shapes.lens(3, DENSITY), seed, tilt)

    check_the_part(right, normals[:, 2] < 0, 0.98)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("is_turned", [False, True], ids=["along the axes", "turned"])
def test_the_sides_of_a_thin_wall_face_away_from_each_other(is_turned: bool, seed: int) -> None:
    right, (_, normals) = scanned(shapes.thin_wall(5, DENSITY), seed, is_turned=is_turned)

    check_the_part(right, np.abs(normals[:, 1]) > 0.7, 0.99)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize(
    ("width", "height", "least"),
    [(100, 12, 0.99), (200, 20, 0.99), (300, 20, 0.8)],
    ids=["roof of 100", "roof of 200", "roof of 300"],
)
def test_ground_under_a_roof_faces_up(width: float, height: float, least: float, seed: int) -> None:
    right, (points, _) = scanned(shapes.roofed_ground(width, height, DENSITY), seed)

    is_under = (points[:, :2] > 50) & (points[:, :2] < 50 + width)
    covered = is_under.all(axis=1) & (points[:, 2] < height)
    assert right[covered].mean() >= least
    assert right[~covered].mean() >= 0.99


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


def test_two_points_at_the_same_place_are_compared_by_their_normals_alone() -> None:
    points = np.array([(1.0, 2.0, 3.0), (1.0, 2.0, 3.0)])
    normals = np.array([(0.0, 0.0, 1.0), (0.0, 0.6, -0.8)])

    with np.errstate(all="raise"):
        influence = facing._influence(points, normals, np.array([[1], [0]]))

    np.testing.assert_allclose(influence, [[-0.64], [-0.64]])


def test_the_signs_that_go_in_do_not_matter() -> None:
    points, normals = blended(shapes.town())
    signed = with_random_signs(normals)

    first, _ = facing.outward(points, signed, 1)
    second, _ = facing.outward(points, -signed, 1)

    np.testing.assert_array_equal(first, second)
