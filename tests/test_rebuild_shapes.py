"""Shapes along a path: a profile with mitred corners, and a tube."""

import numpy as np
import pytest

from lidar_to_3d import LidarTo3dError
from rebuild.shapes import lofted, swept, tube
from rebuild.volumes import Shape

# 20 cm outwards and 10 cm high, with a step. Its centre is worked out below.
PROFILE = ((0, 0), (0.1, 0), (0.1, 0.06), (0.2, 0.06), (0.2, 0.1), (0, 0.1))
AREA = 0.2 * 0.1 - 0.1 * 0.06
CENTRE = (0.1 * 0.06 * 0.05 + 0.2 * 0.04 * 0.1) / AREA  # how far outwards it is


def assert_sound(shape: Shape) -> None:
    """Closed, facing outwards, with flat faces, and every corner is used."""
    assert shape.is_closed
    assert shape.volume > 0
    assert set(np.concatenate([list(face) for face in shape.faces])) == set(
        range(len(shape.vertices))
    )
    for face in shape.faces:
        corners = shape.vertices[list(face)]
        flat = np.linalg.svd(corners - corners.mean(axis=0), compute_uv=False)
        assert flat[2] < 1e-9


def extent(shape: Shape) -> list[float]:
    return [*shape.vertices.min(axis=0), *shape.vertices.max(axis=0)]


def has_corner(shape: Shape, *place: float) -> bool:
    return bool((np.abs(shape.vertices - place).max(axis=1) < 0.001).any())


# --- a profile


def test_a_straight_moulding() -> None:
    """The first number of the profile is to the right of the way, the second one up."""
    shape = swept("sill", PROFILE, [(0, 0, 3), (2, 0, 3)])

    assert_sound(shape)
    assert extent(shape) == pytest.approx([0, -0.2, 3, 2, 0, 3.1], abs=0.001)
    assert shape.volume == pytest.approx(2 * AREA)


@pytest.mark.parametrize("is_backwards", [False, True])
def test_around_a_corner_of_90_degrees(is_backwards: bool) -> None:
    profile = PROFILE[::-1] if is_backwards else PROFILE

    shape = swept("cornice", profile, [(0, 0, 3), (3, 0, 3), (3, 2, 3)])

    assert_sound(shape)
    assert extent(shape) == pytest.approx([0, -0.2, 3, 3.2, 2, 3.1], abs=0.001)
    # Both runs meet in one mitre: one ring of corners there, on the line that halves the angle.
    assert len(shape.vertices) == 3 * len(PROFILE)
    for out, up in PROFILE:
        assert has_corner(shape, 3 + out, -out, 3 + up)
    # Without a gap and without overlapping: as much as both runs up to the mitre.
    assert shape.volume == pytest.approx(AREA * (3 + 2 + 2 * CENTRE))


def test_around_an_inner_corner() -> None:
    shape = swept("cornice", PROFILE, [(0, 0, 3), (3, 0, 3), (3, -2, 3)])

    assert_sound(shape)
    assert has_corner(shape, 2.8, -0.2, 3.1)
    assert shape.volume == pytest.approx(AREA * (3 + 2 - 2 * CENTRE))


def test_around_a_corner_of_135_degrees() -> None:
    turn = np.radians(45)
    end = (3 + 2 * np.cos(turn), 2 * np.sin(turn), 3)

    shape = swept("cornice", PROFILE, [(0, 0, 3), (3, 0, 3), end])

    assert_sound(shape)
    longer = np.tan(turn / 2)
    assert has_corner(shape, 3 + 0.2 * longer, -0.2, 3.1)
    assert has_corner(shape, end[0] + 0.2 * np.sin(turn), end[1] - 0.2 * np.cos(turn), 3.1)
    assert shape.volume == pytest.approx(AREA * (3 + 2 + 2 * CENTRE * longer))


def test_a_closed_path() -> None:
    """Against the clock from above the profile is outside, and there are no ends."""
    path = [(0, 0, 3), (3, 0, 3), (3, 2, 3), (0, 2, 3)]

    shape = swept("cornice", PROFILE, path, is_closed=True)

    assert_sound(shape)
    assert extent(shape) == pytest.approx([-0.2, -0.2, 3, 3.2, 2.2, 3.1], abs=0.001)
    assert len(shape.faces) == 4 * len(PROFILE)
    assert shape.volume == pytest.approx(AREA * (2 * 3 + 2 * 2 + 8 * CENTRE))


def test_a_gable() -> None:
    """The path lies in the wall, and the second number of the profile points out of it."""
    path = [(-2, 0, 5), (0, 0, 7), (2, 0, 5)]

    shape = swept("gable", ((-0.1, 0), (0, 0), (0, 0.3), (-0.1, 0.3)), path, normal=(0, -1, 0))

    assert_sound(shape)
    assert extent(shape)[1::3] == pytest.approx([-0.3, 0], abs=0.001)
    # To the right of the way over the gable is below, so -0.1 is above it.
    assert has_corner(shape, 0, 0, 7 + 0.1 * np.sqrt(2))
    assert shape.volume == pytest.approx(0.1 * 0.3 * (2 * np.sqrt(8) + 2 * 0.05))


def test_a_short_run_between_two_corners() -> None:
    """What the inner corner takes from it, the outer one adds."""
    path = [(0, 0, 0), (3, 0, 0), (3, -0.1, 0), (5, -0.1, 0)]

    shape = swept("cornice", PROFILE, path)

    assert_sound(shape)
    assert shape.volume == pytest.approx(AREA * (3 + 0.1 + 2))


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ([(0, 0, 0), (3, 0, 0), (1, 0, 0)], "'cornice' turns back on itself at point 2"),
        ([(0, 0, 0), (3, 0, 0), (0, 0.1, 0)], "'cornice' turns back on itself at point 2"),
        ([(0, 0, 0), (3, 0, 0), (3, 0, 0)], "'cornice' has the same point twice, 2 and 3"),
        ([(0, 0, 0)], "'cornice' needs a path of at least 2 points"),
        ([(0, 0, 0), (3, 0, 1)], "'cornice' does not lie in a plane"),
        (
            [(0, 0, 0), (3, 0, 0), (3, -0.3, 0), (0, -0.3, 0)],
            "'cornice' is too thick for its bends between points 2 and 3",
        ),
    ],
)
def test_an_impossible_path(path: list[tuple[float, float, float]], message: str) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        swept("cornice", PROFILE, path)


@pytest.mark.parametrize(
    ("profile", "message"),
    [
        (((0, 0), (1, 0)), "'cornice' needs a profile of at least 3 points"),
        (((0, 0), (1, 0), (2, 0)), "'cornice' has a profile without an area"),
    ],
)
def test_an_impossible_profile(profile: tuple[tuple[float, float], ...], message: str) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        swept("cornice", profile, [(0, 0, 0), (3, 0, 0)])


# --- a tube


def test_a_bent_tube() -> None:
    shape = tube("rail", [(0, 0, 0), (0, 0, 2), (1, 0, 2)], 0.03, sides=16)

    assert_sound(shape)
    assert extent(shape) == pytest.approx([-0.03, -0.03, 0, 1, 0.03, 2.03], abs=0.001)
    area = 16 / 2 * 0.03**2 * np.sin(2 * np.pi / 16)
    assert shape.volume == pytest.approx(area * 3)


def test_a_tube_that_bends_out_of_its_plane() -> None:
    """It is as thick on every run, and does not twist."""
    path = np.array([(0, 0, 0), (0, 0, 2), (1, 0, 2.5), (1, 1.5, 2), (2, 2, 0)], float)

    shape = tube("rail", path.tolist(), 0.03, sides=12)

    assert_sound(shape)
    rings = shape.vertices.reshape(len(path), 12, 3)
    for ring, following, start, end in zip(rings, rings[1:], path, path[1:], strict=False):
        way = (end - start) / np.linalg.norm(end - start)
        for corners in (ring, following):
            off = (corners - start) - ((corners - start) @ way)[:, None] * way
            np.testing.assert_allclose(np.linalg.norm(off, axis=1), 0.03, atol=1e-9)
        sideways = np.cross(following - ring, way)
        np.testing.assert_allclose(sideways, 0, atol=1e-9)


def test_a_usual_tube_looks_round() -> None:
    shape = tube("rail", [(0, 0, 0), (0, 0, 1)], 0.03)

    around = [face for face in shape.faces if len(face) == 4]
    # The kit shades faces as one round surface that meet at less than 28 degrees.
    assert 360 / len(around) < 28


def test_a_tube_along_an_arch() -> None:
    angle = np.linspace(0, np.pi, 25)
    path = np.column_stack([np.cos(angle), 0 * angle, np.sin(angle)]).tolist()

    shape = tube("arch", path, 0.02)

    assert_sound(shape)
    # The ends are square to the first and last run, which lean by half a step.
    low = -0.02 * np.sin(np.pi / 24 / 2)
    assert extent(shape) == pytest.approx([-1.02, -0.02, low, 1.02, 0.02, 1.02], abs=0.001)


@pytest.mark.parametrize(
    ("path", "radius", "message"),
    [
        ([(0, 0, 0), (0, 0, 1), (0.05, 0, 1), (0.05, 0, 0)], 0.03, "'rail' is too thick for its"),
        ([(0, 0, 0), (0, 0, 1), (0, 0, 0.5)], 0.03, "'rail' turns back on itself at point 2"),
        ([(0, 0, 0), (0, 0, 1)], 0, "'rail' has a radius of 0"),
        ([(0, 0, 0), (0, 0, 1)], -0.1, "'rail' has a radius of -0.1"),
    ],
)
def test_an_impossible_tube(
    path: list[tuple[float, float, float]], radius: float, message: str
) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        tube("rail", path, radius)


# --- outlines above each other


@pytest.mark.parametrize("is_from_the_top", [False, True])
def test_outlines_above_each_other(is_from_the_top: bool) -> None:
    square = np.array([(0, 0, 0), (2, 0, 0), (2, 1, 0), (0, 1, 0)], float)
    rings = [square + np.array(shift) for shift in ((0, 0, 0), (0, 0, 1), (0.5, 0, 3))]

    shape = lofted("block", rings[::-1] if is_from_the_top else rings)

    assert_sound(shape)
    assert shape.volume == pytest.approx(2 * 1 * 3)


def test_outlines_around_a_hole() -> None:
    angle = np.arange(8) * np.pi / 4
    section = np.array([(3, 0), (4, 0), (4, 1), (3, 1)], float)
    rings = [np.stack([r * np.cos(angle), r * np.sin(angle), 0 * angle + z], 1) for r, z in section]

    shape = lofted("ring", rings, is_closed=True)

    assert_sound(shape)
    eighth = np.sin(np.pi / 4) / 2  # how much of a square on the radius each side covers
    assert shape.volume == pytest.approx(8 * eighth * (4**2 - 3**2))
