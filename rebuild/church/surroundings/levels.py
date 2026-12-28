"""How high the ground is at any place, from the measured tables of heights. NumPy alone.

Each surface has a table of its own or a part of one, because beside a kerb or a step two heights
lie within a few centimetres, and a table with places every half metre would mix them.
"""

from collections.abc import Callable, Sequence
from dataclasses import replace

import numpy as np

from rebuild.church.surroundings import plan
from rebuild.heights import Heights

type Rectangle = tuple[float, float, float, float]  # x and y of two corners
# Of each step: the y of its lip, and how high it is at its left and at its right end.
type Treads = Sequence[tuple[float, float, float]]

# Places on the paving where the table is wrong by 4 to 16 cm. The command takes the lowest layer
# of 25 points, and there so many strays of the scanner lie below the ground, while hundreds to
# thousands lie on it. So they are filled in from around them, which comes within a centimetre or
# two of those.
_HOLLOWS: tuple[Rectangle, ...] = ((14.9, 5.9, 17.1, 8.6), (-16.6, 4.4, -15.4, 6.1))
_DRAWN_DOWN = (
    (14.5, 5.5), (17.0, 5.0), (13.0, 7.5), (13.0, 8.0), (13.5, 8.0), (13.5, 9.5), (13.5, 10.0),
    (13.5, 10.5), (17.0, 11.0), (17.5, 11.0), (18.0, 10.5), (16.5, 16.5), (16.0, 17.0),
    (16.5, 17.5), (13.5, 18.0), (14.0, 18.0), (17.5, 19.0), (17.0, 19.5), (18.0, 20.5),
    (12.5, 22.0), (11.5, 42.5), (11.5, 43.5), (12.0, 44.5), (17.5, 46.5), (14.5, 47.0),
    (6.5, 48.5), (-15.0, 6.5), (-16.5, 11.0), (-14.5, 12.5), (-14.0, 19.5), (-13.5, 20.0),
    (-14.0, 24.5), (-16.0, 24.5), (-16.0, 27.0), (-13.5, 27.0), (-15.5, 32.5), (-11.0, 46.5),
    (-12.5, 46.5), (-13.5, 47.5), (-12.0, 48.0), (-11.5, 49.5),
)  # fmt: skip
# Here the end of the right path counts too.
_BESIDE_THE_PATH = ((10.0, 32.5), (10.5, 32.5))
# The edge of the ground as a closed line, and how far behind it no height of the table is needed.
_EDGE, _BEYOND = (*plan.EDGE, plan.EDGE[0]), 1.5
# The round kerb of the tree.
_KERB: Rectangle = (16.3, 2.3, 17.7, 3.7)
# Inside the church and its paths, where a few heights belong to doorsteps and weeds, and beside the
# left path, where some belong to its edge.
_INSIDE: tuple[Rectangle, ...] = (
    (-12.8, -1.1, 12.8, 4.9), (-11.9, 4.9, 11.9, 32.3), (-9.9, 32.3, 9.9, 48.1),
    (-12.1, 5.4, -11.9, 7.1),
)  # fmt: skip
# In the last 36 cm the paving rises to what stands on it: at each x and y of its foot by so many
# millimetres more than the table says, whose places are too far apart for it. The steps have none,
# but at their right end 5, so that they stand 5 cm deep in it. To the end of the ramp it falls.
_RISES_OVER = 0.36
_RISES: tuple[Sequence[tuple[float, float, float]], ...] = (
    # The platform, left and right of the steps.
    ((-13.05, 5.1, 3), (-13.05, 1.6, 7), (-13.05, -1.33, 6), (-12.0, -1.33, 3), (-10.0, -1.33, 16),
     (-8.0, -1.33, 28), (-6.0, -1.33, 18), (-5.1, -1.33, 8)),
    ((3.6, -4.01, 0), (4.2, -4.01, 5), (4.89, -4.0, 5)),
    ((5.0, -1.36, 14), (8.0, -1.36, 10), (12.98, -1.36, 8), (12.98, 4.6, 5)),
    # The left path and the right one, the ramp and its end.
    ((-12.06, 5.2, 18), (-12.05, 6.5, 20), (-12.04, 8.2, 34), (-12.02, 9.6, 10), (-12.01, 12.0, 14),
     (-12.0, 18.0, 12), (-11.99, 20.0, 19), (-12.0, 23.8, 14), (-12.0, 25.8, 21), (-12.0, 27.7, 14),
     (-12.02, 29.7, 0), (-12.02, 32.6, -5)),
    ((11.94, 11.2, 43), (11.94, 14.0, 40), (11.93, 20.0, 38), (11.94, 22.0, 36), (11.94, 23.8, 29),
     (11.94, 28.6, 29), (11.95, 29.7, 6), (11.95, 32.6, 12)),
    ((12.98, 4.7, -7), (12.95, 6.8, 0), (12.95, 7.9, 12), (12.93, 11.1, 8)),
    ((12.0, 11.13, -20), (12.9, 11.13, -20)),
    # The rear wing, from its front right corner around the back.
    ((9.96, 32.7, 14), (9.96, 41.0, 18), (9.96, 45.0, 17), (9.95, 48.16, 10), (9.0, 48.16, 36),
     (7.0, 48.17, 68), (5.0, 48.17, 55), (3.0, 48.18, 47), (1.0, 48.18, 36), (-1.0, 48.18, 50),
     (-3.0, 48.19, 52), (-5.0, 48.19, 50), (-7.0, 48.2, 40), (-9.0, 48.2, 24), (-10.05, 48.2, 5),
     (-10.04, 47.0, -1), (-10.03, 43.0, 4), (-10.02, 37.0, 7), (-10.0, 32.7, 11)),
    # The round kerb.
    tuple((x, y, 50) for x, y in (*plan.ring(), plan.ring()[0])),
)  # fmt: skip
# The groove across the left path: its middle, half its width at the top and at the bottom, and how
# deep it is.
GROOVE, GROOVE_WIDE, GROOVE_FLAT = 30.44, 0.058, 0.045
# It falls outwards: how deep it is, by the distance from the middle of the church.
_GROOVE_X, _GROOVE_DEEP = (11.05, 11.4, 11.8, 12.0), (0.023, 0.044, 0.051, 0.055)
# The top of the round kerb is flat: how high it is at a place, and how it slopes to x and y.
RING_TOP = ((16.94, 2.94), 0.287, (-0.050, 0.032))

# The edge: its heights are smoothed over about 2 metres, and the ground follows within 1.5 metres.
_SMOOTH = 17  # corners of the edge
_FOLLOWS = 1.5

# The stairs behind the church: where each lip is, along y, and how high the tread behind it.
TREADS_LEFT: Treads = (
    (51.71, 2.475, 2.460), (52.28, 2.605, 2.605), (52.84, 2.745, 2.745), (53.39, 2.920, 2.885),
    (53.96, 3.060, 3.060), (54.51, 3.205, 3.205), (55.08, 3.385, 3.385),
)  # fmt: skip
TREADS_RIGHT: Treads = (
    (51.80, 2.300, 2.300), (52.37, 2.450, 2.450), (52.93, 2.590, 2.590), (53.48, 2.730, 2.730),
    (54.05, 2.900, 2.900), (54.60, 3.050, 3.050), (55.17, 3.230, 3.230),
)  # fmt: skip
# How high the paving is before them. The table has no place of its own there.
_BEFORE = ((plan.STAIRS_LEFT, 2.292), (plan.STAIRS_RIGHT, 2.130))
SQUARE = (-2.65, 51.87, -1.95, 52.64)
SQUARE_TOP = 2.862
KERB_HIGH = 0.08  # above the paving before it
_RIM_X, _RIM_Z = (-10.0, -8.0, -4.5, -2.3, 3.0, 10.0), (3.395, 3.405, 3.395, 3.370, 3.335, 3.250)
# How far the rim stands out of the bank.
_RIM_X_OUT = (-10.0, -9.5, -8.5, -3.0, -1.0, 0.5, 1.5, 5.5, 7.5, 9.5, 10.0)
_RIM_OUT = (0.20, 0.15, 0.05, 0.05, 0.04, 0.07, 0.10, 0.11, 0.13, 0.24, 0.26)


class Ground:
    """The paving, the lawns, the bank and the path above it."""

    def __init__(self, table: Heights) -> None:
        drawn = [(x - 0.1, y - 0.1, x + 0.1, y + 0.1) for x, y in (*_DRAWN_DOWN, *_BESIDE_THE_PATH)]
        self._whole = _without(_across_the_church(table), [*_HOLLOWS, _KERB, *drawn])
        # From the last row before the kerb, and before the stairs, each goes on as it did.
        self._yard = _without(
            _rows(self._whole, -10, 52.5), [(-10.2, 50.7, 10.2, 60), (-13.2, 51.2, 13.2, 60)]
        )
        self._bank = _without(
            _rows(self._whole, 46, 58), [(-9.8, 30, 9.7, 50.9), (-2.9, 51.6, -1.6, 52.9)]
        )
        ring = self._whole.at(plan.RING_OF_EDGE)
        kernel = np.hanning(_SMOOTH) / np.hanning(_SMOOTH).sum()
        half = _SMOOTH // 2
        smooth = np.convolve(np.concatenate([ring[-half:], ring, ring[:half]]), kernel, "valid")
        self._edge = np.append(smooth, smooth[0])

    def edge(self, along: np.ndarray) -> np.ndarray:
        """The height of the edge itself."""
        return np.interp(along, plan.ALONG_EDGE, self._edge)

    def yard(self, places: np.ndarray) -> np.ndarray:
        """The paving, and the lawns beside it."""
        return self._calm(places, self._paved)

    def bank(self, places: np.ndarray) -> np.ndarray:
        return self._calm(places, self._soil)

    def upper(self, places: np.ndarray) -> np.ndarray:
        """The path above the bank."""
        return self._calm(places, self._trodden)

    def kerb(self, places: np.ndarray) -> np.ndarray:
        """The top of the kerb at the foot of the bank. It follows the paving, but not each of
        its bumps."""
        _, along = plan.along(places, plan.KERB)
        steps = np.arange(-2.0, 2.01, 0.25)
        shares = np.cos(steps / 2.5 * np.pi / 2) ** 2
        near = [self._paved(plan.at(plan.KERB, along + step)) for step in steps]
        return np.average(near, axis=0, weights=shares) + KERB_HIGH

    def _calm(self, places: np.ndarray, own: Callable[[np.ndarray], np.ndarray]) -> np.ndarray:
        """Heights that go over into those of the edge."""
        nearest, along, away = plan.to_edge(places)
        share = 1 - _step(away / _FOLLOWS)
        return own(places) + share * (self.edge(along) - own(nearest))

    def _paved(self, places: np.ndarray) -> np.ndarray:
        result = self._yard.at(places) + _rise(places)
        x, y = places.T
        for (left, right), high in _BEFORE:
            beside = np.maximum(left - x, x - right)
            result += (high - result) * _step((y - 51.15) / 0.4) * (1 - _step(beside / 0.3))
        return result

    def _soil(self, places: np.ndarray) -> np.ndarray:
        x, y = places.T
        result = self._bank.at(places)
        between = (x > plan.STAIRS_LEFT[1] - 0.1) & (x < plan.STAIRS_RIGHT[0] + 0.1)
        # It rises from the back of the kerb, and in its last half metre straight to the rim's foot.
        behind = _kerb_behind(places)
        kerb = self.kerb(places) - 0.006
        share = _step(behind / 0.4)
        result = np.where(between, kerb + share * (result - kerb), result)
        start = self._bank.at(np.column_stack([x, np.full(len(x), 54.5)]))
        foot = rim(x) - np.interp(x, _RIM_X_OUT, _RIM_OUT)
        straight = start + np.clip((y - 54.5) / 0.49, 0, 1) * (foot - start)
        result = np.where(between & (y > 54.5), straight, result)
        # Beside the stairs it goes along with their treads, and it stays below the square.
        for (left, right), treads in (
            (plan.STAIRS_LEFT, TREADS_LEFT), (plan.STAIRS_RIGHT, TREADS_RIGHT),
        ):  # fmt: skip
            away = np.maximum(left - x, x - right)
            low = np.minimum(result, tread(treads, y) - 0.015)
            result = np.where(away < 0.4, low + _step(away / 0.4) * (result - low), result)
        x0, y0, x1, y1 = SQUARE
        away = np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1))
        low = np.minimum(result, SQUARE_TOP - 0.012)
        return np.where(away < 0.2, low + _step(away / 0.2) * (result - low), result)

    def _trodden(self, places: np.ndarray) -> np.ndarray:
        x, y = places.T
        result = self._whole.at(np.column_stack([x, np.maximum(y, 55.5)]))
        # Beyond the stairs the beds go over into it without a rim.
        outside = np.maximum(plan.STAIRS_LEFT[0] - x, x - plan.STAIRS_RIGHT[1])
        bed = self._soil(np.column_stack([x, np.full(len(x), plan.RIM)]))
        sloping = bed + _step((y - plan.RIM) / 0.46) * (result - bed)
        result = np.where(outside > 0, sloping, result)
        top = np.where(
            x < plan.STAIRS_LEFT[1], TREADS_LEFT[-1][1],
            np.where(x > plan.STAIRS_RIGHT[0], TREADS_RIGHT[-1][1], rim(x)),
        )  # fmt: skip
        low = np.minimum(result, top - 0.012)
        near = (1 - _step((y - 55.2) / 0.4)) * (outside < 0)
        return result + near * (low - result)


class Raised:
    """One of the two paths along the nave: how high its cement is.

    The table has places along the wall. Outside of it the cement falls on as it did, and inside it
    goes on level into the wall. The numbers without a name are x away from the middle of the
    church, or y.
    """

    def __init__(
        self,
        table: Heights,
        sign: int,
        doors: Sequence[tuple[float, float, Sequence[tuple[float, float]]]],
        behind: Sequence[tuple[float, float]],
        groove: float | None = None,
    ) -> None:
        self._table = table.filled()
        self._sign = sign
        self._doors = doors  # from y to y, and there how high it is at each x
        self._behind = behind  # the same behind the nave
        self._groove = groove
        ends = [table.first[0], table.first[0] + table.spacing * (table.metres.shape[0] - 1)]
        self._outer = max(abs(end) for end in ends)

    def at(self, places: np.ndarray) -> np.ndarray:
        x, y = np.abs(places[:, 0]), places[:, 1]
        near = self._of(np.minimum(x, self._outer), y)
        last, before = (self._of(np.full(len(x), self._outer - d), y) for d in (0.0, 0.25))
        result = near + (last - before) / 0.25 * np.maximum(x - self._outer, 0)
        at, high = np.array(self._behind).T
        corner = np.interp(x, at, high) - np.interp(11.0, at, high)
        result += np.where(x < 11.0, corner * _step((y - 31.9) / 0.2), 0)
        for start, end, levels in self._doors:
            at, high = np.array(levels).T
            there = _step((np.minimum(y - start, end - y) + 0.12) / 0.12)
            share = there * _step((at[-1] - x) / (at[-1] - at[-2]))
            result += share * (np.interp(x, at, high) - result)
        if self._groove is not None:
            share = (GROOVE_WIDE - np.abs(y - self._groove)) / (GROOVE_WIDE - GROOVE_FLAT)
            deep = np.interp(x, _GROOVE_X, _GROOVE_DEEP)
            result -= deep * np.clip(share, 0, 1)
        return result

    def _of(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return self._table.at(np.column_stack([self._sign * np.maximum(x, 11.0), y]))


def rim(x: np.ndarray) -> np.ndarray:
    """The top of the rim of the bank."""
    return np.interp(x, _RIM_X, _RIM_Z)


def tread(treads: Treads, y: np.ndarray) -> np.ndarray:
    """How high the stairs are. Before the first lip that is the height of the first tread."""
    lips, *sides = np.array(treads).T
    heights = np.mean(sides, axis=0)
    return heights[np.clip(np.searchsorted(lips, y, "right") - 1, 0, len(lips) - 1)]


def _rise(places: np.ndarray) -> np.ndarray:
    """How much higher the paving is near a foot. At a corner the larger of two rises counts."""
    result = np.zeros(len(places))
    for corners in _RISES:
        line, high = np.array(corners, float)[:, :2], np.array(corners, float)[:, 2] / 1000
        lowest, highest = line.min(axis=0) - _RISES_OVER, line.max(axis=0) + _RISES_OVER
        near = np.flatnonzero(((places > lowest) & (places < highest)).all(axis=1))
        lengths = np.linalg.norm(np.diff(line, axis=0), axis=1)
        away, along = plan.along(places[near], line)
        there = np.interp(along, np.concatenate([[0], np.cumsum(lengths)]), high)
        there *= np.clip(1 - away / _RISES_OVER, 0, 1) ** 1.5
        result[near] = np.where(np.abs(there) > np.abs(result[near]), there, result[near])
    return result


def _kerb_behind(places: np.ndarray) -> np.ndarray:
    """How far a place lies behind the front of the kerb of the bank."""
    return np.maximum(plan.away(places, plan.KERB) - 0.1, 0)


def _without(table: Heights, places: Sequence[Rectangle]) -> Heights:
    """The table filled again, as if nothing had been measured in these rectangles."""
    x, y = table.places.T
    hidden = np.zeros(len(x), bool)
    for x0, y0, x1, y1 in places:
        hidden |= (x > x0) & (x < x1) & (y > y0) & (y < y1)
    metres = np.where(hidden.reshape(table.metres.shape), np.nan, table.metres)
    # Only the rows with holes and one beside them, because a small table is filled more quickly.
    rows = np.flatnonzero(np.isnan(metres).any(axis=0))
    some = slice(max(rows[0] - 1, 0), rows[-1] + 2)
    metres[:, some] = replace(table, metres=metres[:, some]).filled().metres
    return replace(table, metres=metres)


def _rows(table: Heights, start: float, end: float) -> Heights:
    """Only what lies between these y."""
    y = table.first[1] + table.spacing * np.arange(table.metres.shape[1])
    some = (y >= start) & (y <= end)
    first = (table.first[0], float(y[some][0]))
    return replace(table, first=first, metres=table.metres[:, some])


def _across_the_church(table: Heights) -> Heights:
    """The table with a straight line from left to right in each row where the church stands, and
    level on from the last height where the ground has ended, which is quicker than to fill such
    large holes."""
    x, y = table.places.T
    beyond = plan.is_outside(table.places) & (plan.away(table.places, _EDGE) > _BEYOND)
    inside = beyond & np.isnan(table.metres).ravel()
    for x0, y0, x1, y1 in _INSIDE:
        inside |= (x > x0) & (x < x1) & (y > y0) & (y < y1)
    inside = inside.reshape(table.metres.shape)
    metres = np.where(inside, np.nan, table.metres)
    across = table.first[0] + table.spacing * np.arange(len(metres))
    for row in np.flatnonzero(inside.any(axis=0)):
        some, known = inside[:, row], np.isfinite(metres[:, row])
        if known.any():
            metres[some, row] = np.interp(across[some], across[known], metres[known, row])
    return replace(table, metres=metres)


def _step(share: np.ndarray) -> np.ndarray:
    """From 0 to 1 without a bend at its ends."""
    share = np.clip(share, 0, 1)
    return share * share * (3 - 2 * share)
