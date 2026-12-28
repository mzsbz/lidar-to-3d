"""Measures the heights of the ground on the scan's points, one cube of them at a time.

It goes over the points three times: for the lowest layer at each place, for the heights near that
layer, and to compare the finished table with the points. For an edge it does so once more.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.box import Box
from rebuild.heights import Heights
from rebuild.points import Points

type Corner = tuple[float, float]

SQUARE = 0.2  # metres: the squares in which the points of the ground are counted
FEW = 20  # points in a square. With fewer the ground there counts as not seen
_ENOUGH = 25  # points at a place for a height
_THICK = 0.2  # metres: the lowest layer of points at a place
_NEAR = 0.1  # metres above and below the sheet in which a point belongs to the ground
_STANDS_OUT = 0.1  # metres off the plane through its neighbours: a place that is no ground
_BINS = 2**20  # more than there are heights in any histogram
_NINE_TENTHS = (0.05, 0.95)


@dataclass(frozen=True)
class Fit:
    """How well a table describes the ground at one place of the parts list."""

    median: float  # metres between the table and points that it was not made from
    near: float  # which share of the points there lies near the table, from 0 to 1
    scatter: float  # metres: over how much nine tenths of the points of one place scatter
    points: int


@dataclass(frozen=True)
class Side:
    """The squares of the ground on one side of the building, inside an edge."""

    name: str
    area: float  # square metres
    few: float  # the share of squares with fewer than FEW points, from 0 to 1
    none: float


@dataclass(frozen=True)
class Outside:
    """A corner of an edge that does not lie on scanned ground."""

    number: int  # from 1
    corner: Corner
    distance: float  # metres to the nearest square with enough points


@dataclass(frozen=True)
class Ground:
    """What counts as ground, and how it was measured."""

    points: Points
    zones: Sequence[Box]  # only points in these belong to the ground
    left_out: Sequence[Box]  # and none in these, which hide it
    bodies: Sequence[Box]  # nor in these, where something else is built in place of the ground
    heights: Heights
    _tested: Heights  # made from one half of the points and filled, to be compared with the other
    _scatter: np.ndarray  # for each place of the table

    @classmethod
    def measure(
        cls,
        points: Points,
        zones: Sequence[Box],
        left_out: Sequence[Box],
        bodies: Sequence[Box],
        spacing: float,
    ) -> "Ground":
        zones = [zone for zone in zones if zone.is_solid]
        if not zones:
            raise LidarTo3dError("the box holds no place that belongs to the ground")
        lower = np.min([zone.lower for zone in zones], axis=0)[:2]
        upper = np.max([zone.upper for zone in zones], axis=0)[:2]
        # At multiples of the spacing, so that a larger box gives the same places.
        first = np.ceil(np.round(lower / spacing, 6)).astype(int)
        size = np.floor(np.round(upper / spacing, 6)).astype(int) - first + 1
        if size.min() < 2:
            raise LidarTo3dError(f"the box is too small for places every {spacing:g} m")
        empty = Heights(
            (float(first[0] * spacing), float(first[1] * spacing)),
            spacing,
            np.full(tuple(size), np.nan),
        )
        without = [*left_out, *bodies]
        rough = _lowest_layer(points, zones, without, empty)
        if np.isnan(rough.metres).all():
            raise LidarTo3dError("the scan has no ground in this box")
        refined = _refined(points, zones, without, rough)
        return cls(points, zones, left_out, bodies, *refined)

    def fits(self, places: Sequence[Box]) -> list[Fit | None]:
        """For each place. None where the scan has hardly any points."""
        off, seen = _Histogram(), np.zeros(len(places), np.int64)
        near = _around(self.zones, self.heights)
        for some, is_test in _each(self.points, near, [*self.left_out, *self.bodies]):
            some = some[is_test]
            distance = np.abs(some[:, 2] - self._tested.at(some[:, :2]))
            for i in _touching(places, some):
                here = distance[places[i].holds(some)]
                seen[i] += len(here)
                here = here[here < _NEAR]
                off.add(np.full(len(here), i), np.round(here * 10_000).astype(np.int64))
        medians, close = off.quantiles(len(places), 0.5), off.totals(len(places))
        is_known = np.isfinite(self.heights.metres.ravel())
        result: list[Fit | None] = []
        for i, place in enumerate(places):
            here = _over_any([place], self.heights.places)
            scatter = self._scatter.ravel()[here & is_known]
            if close[i] < _ENOUGH or not len(scatter):
                result.append(None)
                continue
            result.append(
                Fit(
                    float(medians[i]) / 10_000,
                    float(close[i] / seen[i]),
                    float(np.median(scatter)),
                    int(seen[i]),
                )
            )
        return result

    def inside(self, edge: Sequence[Corner], building: Box) -> tuple[list[Side], list[Outside]]:
        """How much ground inside an edge the scan shows, and which corners it does not reach.

        This counts every point near the sheet. The boxes of left-out shrubs reach down into the
        ground, and without the points in them a well scanned place would seem to have none.
        """
        sheet = self.heights.filled()
        # A square of 20 cm lies in one cube, so no square is counted in pieces.
        corners = np.array(edge, dtype=float)
        lower = np.concatenate([[self.heights.places.min(axis=0)], corners]).min(axis=0)
        upper = np.concatenate([[self.heights.places.max(axis=0)], corners]).max(axis=0)
        first = np.floor(lower / SQUARE).astype(np.int64) - 1
        size = np.ceil(upper / SQUARE).astype(np.int64) + 1 - first
        counts = np.zeros(size, np.int64)
        for some, _ in _each(self.points, _around(self.zones, self.heights), self.bodies):
            some = some[np.abs(some[:, 2] - sheet.at(some[:, :2])) < SQUARE]
            i, j = (np.floor(some[:, :2] / SQUARE).astype(np.int64) - first).T
            fits = (i >= 0) & (i < size[0]) & (j >= 0) & (j < size[1])
            np.add.at(counts, (i[fits], j[fits]), 1)
        squares = np.indices(counts.shape).reshape(2, -1).T + first
        middles = (squares + 0.5) * SQUARE
        found = counts.ravel()
        is_seen = middles[found >= FEW]
        outside = []
        for number, corner in enumerate(edge, 1):
            if not len(is_seen):
                raise LidarTo3dError("the scan shows no ground around this edge")
            # To the border of the nearest square.
            apart = np.maximum(np.abs(is_seen - corner) - SQUARE / 2, 0)
            distance = float(np.linalg.norm(apart, axis=1).min())
            if distance > SQUARE:
                outside.append(Outside(number, corner, distance))
        at = np.column_stack([middles, sheet.at(middles)])
        is_ground = holds(edge, middles) & _in_any(self.zones, at)
        is_ground &= ~_over_any(self.bodies, middles)
        return _sides(middles[is_ground], found[is_ground], building), outside


def holds(edge: Sequence[Corner], places: np.ndarray) -> np.ndarray:
    """Which places lie inside a closed line of straight sides."""
    x, y = np.asarray(places, dtype=float).T
    corners = np.array(edge, dtype=float)
    inside = np.zeros(len(places), dtype=bool)
    for (x0, y0), (x1, y1) in zip(corners, np.roll(corners, -1, axis=0), strict=True):
        if y0 != y1:
            inside ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return inside


def _sides(middles: np.ndarray, counts: np.ndarray, building: Box) -> list[Side]:
    x, y = middles.T
    is_front, is_behind = y < building.lower[1], y >= building.upper[1]
    beside = ~is_front & ~is_behind
    is_left = x < building.middle[0]
    result = []
    for name, some in (
        ("Inside the edge", np.ones(len(middles), dtype=bool)),
        ("  before the building", is_front),
        ("  left of it", beside & is_left),
        ("  right of it", beside & ~is_left),
        ("  behind it", is_behind),
    ):
        here = counts[some]
        if len(here):
            few, none = float((here < FEW).mean()), float((here == 0).mean())
            result.append(Side(name, len(here) * SQUARE**2, few, none))
    return result


class _Histogram:
    """Whole numbers counted for each of many places. Only what occurs takes memory."""

    def __init__(self) -> None:
        self._keys: list[np.ndarray] = []
        self._counts: list[np.ndarray] = []

    def add(self, places: np.ndarray, values: np.ndarray) -> None:
        """The values have to be from 0 to _BINS."""
        keys, counts = np.unique(places * _BINS + values, return_counts=True)
        self._keys.append(keys)
        self._counts.append(counts)

    def sorted(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The place, the value and the count of everything that occurs."""
        if len(self._keys) != 1:
            keys, one = np.unique(
                np.concatenate([np.empty(0, np.int64), *self._keys]), return_inverse=True
            )
            counts = np.concatenate([np.empty(0, np.int64), *self._counts])
            self._keys = [keys]
            self._counts = [np.bincount(one, counts, len(keys)).astype(np.int64)]
        return self._keys[0] // _BINS, self._keys[0] % _BINS, self._counts[0]

    def totals(self, size: int) -> np.ndarray:
        places, _, counts = self.sorted()
        return np.bincount(places, counts, size).astype(np.int64)

    def quantiles(self, size: int, share: float) -> np.ndarray:
        """The value below which this share of each place's points lies. NaN without points."""
        _, values, counts = self.sorted()
        result = np.full(size, np.nan)
        totals = self.totals(size)
        some = totals > 0
        before = np.cumsum(totals) - totals
        at = np.searchsorted(np.cumsum(counts), before[some] + share * totals[some])
        result[some] = values[np.minimum(at, len(values) - 1)]
        return result


def _lowest_layer(
    points: Points, zones: Sequence[Box], without: Sequence[Box], table: Heights
) -> Heights:
    """The middle of the lowest layer with enough points. Leaves above it do not matter."""
    bottom = min(zone.lower[2] for zone in zones)
    centimetres = _Histogram()
    for some, _ in _each(points, zones, without):
        at, inside = _nearest(table, some)
        up = np.floor((some[inside, 2] - bottom) * 100).astype(np.int64)
        centimetres.add(at[inside], up)
    places, up, counts = centimetres.sorted()
    keys, total = places * _BINS + up, np.concatenate([[0], np.cumsum(counts)])
    start = np.arange(len(keys))
    end = np.searchsorted(keys, keys + round(_THICK * 100))
    is_enough = total[end] - total[start] >= _ENOUGH
    found, first = np.unique(places[is_enough], return_index=True)  # the lowest of each place
    start, end = start[is_enough][first], end[is_enough][first]
    middle = np.searchsorted(total[1:], (total[start] + total[end]) / 2)
    metres = np.full(table.metres.size, np.nan)
    metres[found] = bottom + (up[middle] + 0.5) / 100
    return _without_mounds(_with(table, metres))


def _refined(
    points: Points, zones: Sequence[Box], without: Sequence[Box], rough: Heights
) -> tuple[Heights, Heights, np.ndarray]:
    """The table of all points, a filled one that follows one half of them, and the scatter.

    The points of a place are compared with a plane that slopes as the ground around it does. So a
    place at the border, which has them on one side only, gets the height at its middle and not at
    theirs. The sheet between the places would not do: what one place is off would move the next.
    """
    sheet = rough.filled()
    size, flat = sheet.metres.size, sheet.metres.ravel()
    slopes = _plane_around(sheet.metres)[1:].reshape(2, -1).T / sheet.spacing
    everything, half = _Histogram(), _Histogram()
    for some, is_test in _each(points, _around(zones, sheet), without):
        at, inside = _nearest(sheet, some)
        some, at, is_test = some[inside], at[inside], is_test[inside]
        across = ((some[:, :2] - sheet.places[at]) * slopes[at]).sum(axis=1)
        off = some[:, 2] - flat[at] - across
        near = np.abs(off) < _NEAR
        at, is_test = at[near], is_test[near]
        values = np.round((off[near] + _NEAR) * 10_000).astype(np.int64)
        everything.add(at, values)
        half.add(at[~is_test], values[~is_test])

    def table(found: _Histogram, is_known: np.ndarray) -> np.ndarray:
        middle = found.quantiles(size, 0.5) / 10_000 - _NEAR
        return np.where(is_known, flat + middle, np.nan)

    result = _without_mounds(_with(sheet, table(everything, everything.totals(size) >= _ENOUGH)))
    if np.isnan(result.metres).all():
        raise LidarTo3dError("the scan has no ground in this box")
    is_known = np.isfinite(result.metres.ravel()) & (half.totals(size) > 0)
    low, high = (everything.quantiles(size, share) / 10_000 for share in _NINE_TENTHS)
    scatter = (high - low).reshape(sheet.metres.shape)
    return result, _with(sheet, table(half, is_known)).filled(), scatter


def _with(table: Heights, metres: np.ndarray) -> Heights:
    return Heights(table.first, table.spacing, metres.reshape(table.metres.shape))


def _without_mounds(table: Heights) -> Heights:
    """Without the places that stand out from their neighbours, the worst one of each group first.

    A neighbour of a spike stands out as well until the spike is gone.
    """
    metres = table.metres.copy()
    while True:
        off = np.nan_to_num(np.abs(metres - _plane_around(metres)[0]))
        most = np.max(_shifted(off, 0.0), axis=0)
        is_mound = (off > _STANDS_OUT) & (off >= most)
        if not is_mound.any():
            return _with(table, metres)
        metres[is_mound] = np.nan


# The places that are up to two steps away along both.
_STEPS = [(i, j) for i in range(-2, 3) for j in range(-2, 3) if i or j]


def _shifted(table: np.ndarray, beyond: float) -> np.ndarray:
    """For each of _STEPS the table's value that many places further."""
    wide = np.pad(table, 2, constant_values=beyond)
    rows, columns = table.shape
    return np.stack([wide[2 + i : 2 + i + rows, 2 + j : 2 + j + columns] for i, j in _STEPS])


def _plane_around(metres: np.ndarray) -> np.ndarray:
    """The plane through the neighbours of each place, or NaN if there are none.

    First its height there, then how much it rises to the next place along x and along y.
    """
    around = _shifted(metres, np.nan).reshape(len(_STEPS), -1).T
    known = ~np.isnan(around)
    terms = np.column_stack([np.ones(len(_STEPS)), np.array(_STEPS, dtype=float)])
    products = terms[:, :, None] * terms[:, None, :]
    # The small numbers keep the plane level along a direction in which there is no neighbour.
    normal = np.einsum("nk,kab->nab", known.astype(float), products) + np.diag([1e-9, 1e-6, 1e-6])
    right = np.einsum("nk,ka->na", np.where(known, around, 0), terms)
    plane = np.linalg.solve(normal, right[..., None])[..., 0].T
    return np.where(known.any(axis=1), plane, np.nan).reshape(3, *metres.shape)


def _each(
    points: Points, zones: Sequence[Box], without: Sequence[Box]
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The points of the ground and of what stands on it, and which half of them is for tests."""
    for places, _ in points.each_cube(zones):
        is_test = np.arange(len(places)) % 2 == 1
        wanted = _in_any(zones, places)
        places, is_test = places[wanted].astype(np.float64), is_test[wanted]
        wanted = ~_in_any(without, places)
        if wanted.any():
            yield places[wanted], is_test[wanted]


def _touching(boxes: Sequence[Box], places: np.ndarray) -> list[int]:
    """The numbers of the boxes that may hold some of the places."""
    if not len(places):
        return []
    lower, upper = places.min(axis=0), places.max(axis=0)
    return [
        i for i, box in enumerate(boxes) if (upper >= box.lower).all() and (lower < box.upper).all()
    ]


def _in_any(boxes: Sequence[Box], places: np.ndarray) -> np.ndarray:
    result = np.zeros(len(places), dtype=bool)
    for i in _touching(boxes, places):
        result |= boxes[i].holds(places)
    return result


def _over_any(boxes: Sequence[Box], places: np.ndarray) -> np.ndarray:
    """Which places, with only x and y, lie in a box as seen from above."""
    result = np.zeros(len(places), dtype=bool)
    for box in boxes:
        result |= ((places >= box.lower[:2]) & (places < box.upper[:2])).all(axis=1)
    return result


def _around(zones: Sequence[Box], sheet: Heights) -> list[Box]:
    """The parts of the zones that are near the sheet, so that fewer cubes are read."""
    low, high = np.nanmin(sheet.metres) - 2 * SQUARE, np.nanmax(sheet.metres) + 2 * SQUARE
    everywhere = Box.of([-np.inf, -np.inf, low, np.inf, np.inf, high])
    return [near for zone in zones if (near := zone.within(everywhere))]


def _nearest(table: Heights, places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The number of the table's place nearest to each point, and whether it has one."""
    steps = np.floor((places[:, :2] - table.first) / table.spacing + 0.5).astype(np.int64)
    inside = ((steps >= 0) & (steps < table.metres.shape)).all(axis=1)
    return steps[:, 0] * table.metres.shape[1] + steps[:, 1], inside
