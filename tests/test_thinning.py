"""The averages of the clouds against a reference that is slow, exact and obvious.

The reference is a loop over the points with fractions and a dictionary: no arrays, no
numbering of the cubes, no pieces and no buckets. For both to agree on every border,
coordinates are multiples of 1/1024 m and the longest side is 125 m, so that the cubes are
1/32 and 1/64 m wide and nothing is rounded.
"""

import math
from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest
import scans

from lidar_to_3d import ingest, ply
from lidar_to_3d.ingest import CropBox

type Point = tuple[Fraction, ...]


def reference(
    positions: np.ndarray,
    colours: np.ndarray | None,
    limit: int,
    edge: Fraction,
    with_colour_only: bool = False,
) -> dict[tuple[int, ...], tuple[Point, tuple[int, ...]]]:
    """The average position and the 8-bit colour of the points in each cube.

    With `with_colour_only`, points that are exactly black do not count.
    """
    points = [tuple(Fraction(value) for value in row) for row in positions.tolist()]
    paints = colours.tolist() if colours is not None else [()] * len(points)
    low = [min(axis) for axis in zip(*points, strict=True)]
    cubes = defaultdict(list)
    for point, paint in zip(points, paints, strict=True):
        if with_colour_only and paint == [0, 0, 0]:
            continue
        cube = tuple(math.floor((p - q) / edge) for p, q in zip(point, low, strict=True))
        cubes[cube].append((point, paint))
    result = {}
    for cube, members in cubes.items():
        position = tuple(sum(axis) / Fraction(len(members)) for axis in _columns(members, 0))
        colour = tuple(
            round(Fraction(sum(channel) * 255, len(members) * limit))
            for channel in _columns(members, 1)
        )
        result[cube] = position, colour
    return result


def _columns(members: list, part: int) -> list[tuple]:
    return list(zip(*(member[part] for member in members), strict=True))


def test_the_reference_on_one_point() -> None:
    found = reference(np.array([[1.5, 2.0, -3.0]]), np.array([[1, 2, 3]]), 255, Fraction(1))

    assert found == {(0, 0, 0): ((Fraction(3, 2), 2, -3), (1, 2, 3))}


def test_the_reference_on_cubes_worked_out_by_hand() -> None:
    # Cubes of 1 m that start at 10: two points in the first, a border point and another in
    # the second, one alone further up.
    positions = np.array([[10, 0, 0], [10.5, 0, 0.5], [11, 0, 0], [11.75, 0.25, 0], [10, 0, 2]])
    colours = np.array([[10, 0, 0], [20, 1, 255], [0, 0, 0], [3, 0, 100], [7, 8, 9]])

    assert reference(positions, colours, 255, Fraction(1)) == {
        (0, 0, 0): ((Fraction(41, 4), 0, Fraction(1, 4)), (15, 0, 128)),
        (1, 0, 0): ((Fraction(91, 8), Fraction(1, 8), 0), (2, 0, 50)),
        (0, 0, 2): ((10, 0, 2), (7, 8, 9)),
    }


def test_the_reference_without_black_points() -> None:
    # The first cube has both kinds, the second only a black point.
    positions = np.array([[10, 0, 0], [10.5, 0, 0.5], [11, 0, 0]])
    colours = np.array([[0, 0, 0], [20, 1, 255], [0, 0, 0]])

    assert reference(positions, colours, 255, Fraction(1), with_colour_only=True) == {
        (0, 0, 0): ((Fraction(21, 2), 0, Fraction(1, 2)), (20, 1, 255)),
    }


def test_the_reference_scales_16_bits_after_averaging() -> None:
    positions = np.zeros((3, 3))
    colours = np.array([[65535, 32896, 0], [65535, 32896, 0], [65535, 32896, 385]])

    ((_, colour),) = reference(positions, colours, 65535, Fraction(1)).values()

    # 385 / 3 / 257 is just below one half.
    assert colour == (255, 128, 0)


@dataclass(frozen=True)
class Case:
    seed: int
    origin: tuple[int, int, int] = (-60, 7, -3)
    points: int = 1500
    clusters: int = 300
    limit: int | None = 255  # the brightest colour; None for a scan without colours
    detail: float | None = None
    cropped: bool = False
    black: float = 0  # the share of points without a colour

    def scan(self, path: Path) -> tuple[np.ndarray, np.ndarray | None, CropBox | None]:
        """Write the scan. Returns the points to use, their colours and the box."""
        random = np.random.default_rng(self.seed)
        centres = random.integers(0, [125 * 1024, 60 * 1024, 30 * 1024], (self.clusters, 3))
        steps = centres[random.integers(0, self.clusters, self.points)]
        steps = np.clip(steps + random.integers(-20, 21, steps.shape), 0, 125 * 1024)
        steps[0], steps[-1] = 0, (125 * 1024, 5, 5)
        used = np.ones(len(steps), dtype=bool)
        box = None
        if self.cropped:
            outside = steps[random.random(self.points) < 0.3] + [0, 0, 1 + 125 * 1024]
            steps = np.concatenate([outside, steps])
            used = np.arange(len(steps)) >= len(outside)
            order = random.permutation(len(steps))
            steps, used = steps[order], used[order]
            x, y, z = self.origin
            # The first and last point lie on its faces.
            box = CropBox(self.origin, (x + 125, y + 125, z + 125))
        positions = np.array(self.origin) + steps / 1024
        colours = None
        if self.limit is not None:
            colours = random.integers(0, self.limit, steps.shape, endpoint=True)
            colours[random.random(len(steps)) < self.black] = 0
        kind = "uchar" if self.limit == 255 else "ushort"
        scans.write(path, scans.columns(positions, colours, colour_kind=kind))
        return positions[used], None if colours is None else colours[used], box


CASES = {
    "near zero": Case(1),
    "survey": Case(2, origin=(500_000, 4_100_000, 812)),
    "many points per cube": Case(3, points=3000, clusters=10),
    "16 bits": Case(4, limit=65535),
    "no colours": Case(5, limit=None),
    "cropped": Case(6, cropped=True),
    "detail": Case(7, detail=0.125),
    "a third is black": Case(8, black=1 / 3),
    "a third is black, 16 bits": Case(9, limit=65535, black=1 / 3),
    "a third is black, cropped": Case(10, cropped=True, black=1 / 3),
}


@pytest.mark.parametrize("case", CASES.values(), ids=CASES)
@pytest.mark.parametrize("small", [False, True], ids=["one piece", "small pieces"])
def test_the_clouds_are_those_of_the_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: Case, small: bool
) -> None:
    if small:
        monkeypatch.setattr(ply, "PIECE_BYTES", 5000)
        monkeypatch.setattr(ingest, "POINTS_PER_BUCKET", 100)
    positions, colours, box = case.scan(tmp_path / "scan.ply")
    edge = Fraction(case.detail or 1 / 32)

    working, coloured = ingest.run(tmp_path / "scan.ply", box, case.detail, tmp_path)

    expected = reference(positions, colours, case.limit or 1, edge)
    assert len(expected) < len(positions) * 0.9  # there is something to average
    compare(working, expected, with_colours=False)
    if colours is None:
        assert coloured is None
    else:
        assert coloured is not None
        assert coloured.shift == working.shift
        fine = reference(positions, colours, case.limit or 1, edge / 2, with_colour_only=True)
        everywhere = reference(positions, colours, case.limit or 1, edge / 2)
        assert len(everywhere) > len(expected)
        assert (len(fine) < len(everywhere)) is (case.black > 0)
        compare(coloured, fine, with_colours=True)


def compare(cloud, expected: dict, with_colours: bool) -> None:
    """The same points in any order: positions to one step of single precision."""
    read = cloud.read()
    found = np.asarray(read.points)
    assert len(found) == len(expected)
    shift = [Fraction(value) for value in cloud.shift]
    wanted = np.array(
        [
            [float(value - offset) for value, offset in zip(position, shift, strict=True)]
            for position, _ in expected.values()
        ],
        dtype=np.float32,
    )
    distances = np.abs(found[:, None] - wanted[None]).max(axis=2)
    partner = distances.argmin(axis=1)
    assert sorted(partner) == list(range(len(expected)))
    steps = np.spacing(np.abs(wanted[partner]))
    assert (np.abs(found - wanted[partner]) <= steps).all()
    if with_colours:
        wanted_colours = np.array([colour for _, colour in expected.values()])
        np.testing.assert_array_equal(
            np.rint(np.asarray(read.colors) * 255), wanted_colours[partner]
        )


def test_the_order_of_the_points_does_not_matter(tmp_path: Path) -> None:
    case = replace(CASES["survey"], points=400, clusters=40)
    positions, colours, _ = case.scan(tmp_path / "scan.ply")
    assert colours is not None
    scans.write(tmp_path / "scan.ply", scans.columns(positions[::-1], colours[::-1]))

    working, coloured = ingest.run(tmp_path / "scan.ply", None, None, tmp_path)

    compare(working, reference(positions, colours, 255, Fraction(1, 32)), with_colours=False)
    assert coloured is not None
    compare(coloured, reference(positions, colours, 255, Fraction(1, 64)), with_colours=True)
