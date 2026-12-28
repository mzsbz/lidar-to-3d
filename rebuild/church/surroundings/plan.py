"""The lines of the ground, seen from above, in metres of the building. NumPy alone.

Measured in pictures and sections of the scan's points, with 100 to 500 pixels for each metre. All
lines of soil have the paving on their left, so that they follow each other around it.
"""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np

from rebuild.church.volumes import EDGE

type Pair = tuple[float, float]

STEP = 0.25  # metres between two corners along the edge

# Where the lawns begin. In the scan these are the outer lines of their kerbs, which are left out.
# Both run on beyond the edge.
_LAWN_RIGHT = [
    (19.40, 27.05), (18.95, 26.50), (18.55, 25.95), (17.95, 25.45), (17.50, 25.22), (17.00, 25.10),
    (16.50, 25.07), (16.00, 25.16), (15.55, 25.42), (15.15, 25.68), (14.75, 26.10), (14.42, 26.62),
    (14.22, 27.05), (14.10, 27.50), (14.12, 28.10), (14.27, 28.60), (14.47, 29.30), (14.67, 30.00),
    (14.82, 30.80), (14.92, 31.50), (14.97, 32.20), (14.92, 33.00), (14.82, 34.00), (14.62, 35.00),
    (14.27, 36.00), (14.02, 36.80), (13.77, 37.40), (13.42, 38.10), (13.22, 38.90), (13.14, 39.50),
    (13.16, 40.20), (13.31, 41.00), (13.55, 41.70), (13.93, 42.27), (14.50, 42.80), (15.20, 43.25),
    (16.20, 43.70), (17.20, 43.90), (18.20, 43.80), (19.10, 43.45), (19.60, 43.25),
]  # fmt: skip
_LAWN_LEFT = [
    (-16.80, 47.24), (-16.10, 47.00), (-15.50, 46.80), (-14.65, 46.40), (-14.25, 46.10),
    (-13.90, 45.70), (-13.72, 45.20), (-13.70, 44.80), (-13.85, 44.00), (-14.00, 43.30),
    (-14.15, 42.50), (-14.25, 41.50), (-14.30, 40.40), (-14.30, 39.00), (-14.25, 38.00),
    (-14.20, 37.00), (-14.15, 36.20), (-14.05, 35.60), (-13.90, 34.90), (-13.75, 34.30),
    (-13.60, 33.60), (-13.55, 33.00), (-13.60, 32.30), (-13.70, 31.85), (-13.85, 31.40),
    (-14.00, 31.10), (-14.30, 30.70), (-14.60, 30.40), (-15.03, 30.02), (-15.50, 29.75),
    (-15.95, 29.50), (-16.90, 28.97),
]  # fmt: skip
# The beds beyond the stairs behind the church, also up to where their kerbs stood.
_BED_RIGHT = [
    (19.40, 47.08), (18.60, 47.10), (17.00, 47.15), (15.80, 47.20), (15.00, 47.30), (14.40, 47.60),
    (13.95, 48.10), (13.60, 48.70), (13.38, 49.30), (13.28, 49.90), (13.20, 50.50), (13.13, 51.00),
    (13.07, 51.35), (13.02, 51.95),
]  # fmt: skip
_BED_LEFT = [
    (-13.05, 51.95), (-13.12, 51.68), (-13.20, 51.40), (-13.40, 51.13), (-13.70, 50.95),
    (-14.20, 50.85), (-14.80, 50.78), (-15.60, 50.72), (-16.40, 50.66),
]  # fmt: skip
# The front face of the kerb of the bank, from the right stairs to the left ones.
_KERB = [
    (9.975, 51.92), (9.95, 51.60), (9.84, 51.25), (9.64, 50.99), (9.30, 50.79), (8.80, 50.70),
    (6.00, 50.69), (-2.30, 50.69), (-8.00, 50.68), (-8.60, 50.70), (-9.30, 50.76), (-9.68, 50.95),
    (-9.94, 51.22), (-10.06, 51.60), (-10.095, 51.83),
]  # fmt: skip

STAIRS_LEFT = (-13.07, -10.07)  # their sides
STAIRS_RIGHT = (9.95, 13.03)
RIM = 55.04  # y: the middle of the rim of the bank. Behind it lies the upper path

# How far the ground runs in under what stands on it, and the soil over the paving.
UNDER = 0.10
LAP = 0.30

# The foot of the church with its raised paths, its ramp and its low step, as far inside as the
# paving runs in under it. Its corners go around with the clock.
_FOOT = [
    (-12.95, -1.23), (-4.86, -1.23), (-4.86, -3.75), (-4.60, -3.90), (4.50, -3.92), (4.79, -3.60),
    (4.79, -1.26), (12.88, -1.24), (12.86, 11.02), (11.85, 11.02), (11.85, 32.55), (9.88, 32.62),
    (9.84, 48.06), (-9.94, 48.10), (-9.89, 32.60), (-11.93, 32.55), (-11.95, 5.04), (-12.94, 5.09),
]  # fmt: skip


def _ring_of_edge() -> tuple[np.ndarray, np.ndarray]:
    """The edge with corners every STEP metres, and how far along each lies."""
    corners = np.array(EDGE, float)
    places = []
    for a, b in zip(corners, np.roll(corners, -1, axis=0), strict=True):
        count = round(float(np.linalg.norm(b - a)) / STEP)
        places.append(a + (b - a) * np.arange(count)[:, None] / count)
    ring = np.concatenate(places)
    lengths = np.linalg.norm(np.roll(ring, -1, axis=0) - ring, axis=1)
    return ring, np.concatenate([[0], np.cumsum(lengths)])


RING_OF_EDGE, ALONG_EDGE = _ring_of_edge()
_AROUND = float(ALONG_EDGE[-1])


def to_edge(places: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The nearest place on the edge, how far along it that is, and how far away."""
    corners = np.array(EDGE, float)
    nearest, along, away = np.empty_like(places), np.empty(len(places)), np.full(len(places), 1e9)
    start = 0.0
    for a, b in zip(corners, np.roll(corners, -1, axis=0), strict=True):
        length = float(np.linalg.norm(b - a))
        share = np.clip((places - a) @ (b - a) / length**2, 0, 1)
        there = a + share[:, None] * (b - a)
        distance = np.linalg.norm(places - there, axis=1)
        is_nearer = distance < away
        nearest[is_nearer], away[is_nearer] = there[is_nearer], distance[is_nearer]
        along[is_nearer] = start + share[is_nearer] * length
        start += length
    return nearest, along, away


def _stretch(start: Pair, end: Pair) -> list[Pair]:
    """The corners of the edge between two places on it, against the clock."""
    _, along, _ = to_edge(np.array([start, end]))
    first, last = float(along[0]), float(along[1])
    if last < first:
        last += _AROUND
    result = []
    for turn in (0.0, _AROUND):
        for place, at in zip(RING_OF_EDGE, ALONG_EDGE[:-1] + turn, strict=True):
            if first + 0.02 < at < last - 0.02:
                result.append((float(place[0]), float(place[1])))
    return result


def beside(line: Sequence[Pair], by: float) -> list[Pair]:
    """The same line, this far to its right."""
    points = np.array(line, float)
    ways = np.diff(points, axis=0)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    ways = np.concatenate([ways[:1], ways, ways[-1:]])
    middle = ways[:-1] + ways[1:]
    middle /= (middle * ways[1:]).sum(axis=1)[:, None]
    moved = points + by * np.stack([middle[:, 1], -middle[:, 0]], axis=1)
    return [(float(x), float(y)) for x, y in moved]


def _rounded(line: Sequence[Pair]) -> list[Pair]:
    """The same line with its corners cut off twice, so that a bend looks round."""
    points = np.array(line, float)
    for _ in range(2):
        a, b = points[:-1], points[1:]
        near = np.minimum(0.25, 0.12 / np.linalg.norm(b - a, axis=1))[:, None]
        cut = np.stack([a + near * (b - a), b - near * (b - a)], axis=1).reshape(-1, 2)
        points = np.concatenate([points[:1], cut[1:-1], points[-1:]])
    return [(float(x), float(y)) for x, y in points]


def _within(line: Sequence[Pair]) -> list[Pair]:
    """What of a line lies inside the edge. An end that lay outside now lies on it."""
    corners = np.array(EDGE, float)
    ways = np.roll(corners, -1, axis=0) - corners
    inwards = np.stack([-ways[:, 1], ways[:, 0]], axis=1)
    points = np.array(line, float)
    result: list[Pair] = []
    for p, q in pairwise(points):
        deep, further = ((p - corners) * inwards).sum(axis=1), inwards @ (q - p)
        # Where the way crosses the five lines, into the inside or out of it.
        enters = [-d / f for d, f in zip(deep, further, strict=True) if f > 0]
        leaves = [-d / f for d, f in zip(deep, further, strict=True) if f < 0]
        first, last = max([0.0, *enters]), min([1.0, *leaves])
        if first < last:
            ends = [p + (q - p) * share for share in (first, last)]
            result += [(float(x), float(y)) for x, y in (ends[1:] if result else ends)]
    return result


def _uneven(line: Sequence[Pair], by: float, seed: int) -> list[Pair]:
    """A line that strays to both sides, as the edge of trodden earth does. That is invented."""
    points = np.array(line, float)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    at = np.arange(0, lengths[-1], 0.09)
    smooth = np.stack([np.interp(at, lengths, values) for values in points.T], axis=1)
    kernel = np.hanning(9) / np.hanning(9).sum()
    smooth[4:-4] = np.stack([np.convolve(v, kernel, "valid") for v in smooth.T], axis=1)
    random = np.random.default_rng(seed)
    stray = np.zeros(len(at))
    for every, share in ((13, 0.6), (5, 0.45), (2, 0.25)):
        knots = random.uniform(-1, 1, len(at) // every + 2)
        stray += share * np.interp(np.arange(len(at)), np.arange(len(knots)) * every, knots)
    ways = np.gradient(smooth, axis=0)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    moved = smooth + by * stray[:, None] * np.stack([ways[:, 1], -ways[:, 0]], axis=1)
    return [(float(x), float(y)) for x, y in moved]


def _soil(line: Sequence[Pair], seed: int) -> list[Pair]:
    """A lawn inside the edge: its line back, and then along the edge."""
    border = _within(_uneven(line, 0.035, seed))[::-1]
    return [*border, *_stretch(border[-1], border[0])]


LAWN_LEFT = _soil(_LAWN_LEFT, 1)
LAWN_RIGHT = _soil(_LAWN_RIGHT, 2)


def _bed_left() -> list[Pair]:
    side = STAIRS_LEFT[0] + 0.012
    border = _within(_uneven(_BED_LEFT, 0.025, 3))[::-1]
    border = [place for place in border if place[0] < side - 0.02]
    top = _within([(side, RIM), (-17.0, RIM)])
    return [*border, (side, border[-1][1] + 0.1), *top, *_stretch(top[-1], border[0])]


def _bed_right() -> list[Pair]:
    side = STAIRS_RIGHT[1] - 0.012
    border = _within(_uneven(_BED_RIGHT, 0.025, 4))[::-1]
    border = [place for place in border if place[0] > side + 0.02]
    top = _within([(19.0, RIM), (side, RIM)])
    return [
        (side, border[0][1] + 0.1), *border, *_stretch(border[-1], top[0]), *top,
    ]  # fmt: skip


BED_LEFT = _bed_left()
BED_RIGHT = _bed_right()
KERB = _rounded(_KERB)
# Between the stairs, from the middle of the kerb to that of the rim.
_KERB_BACK = beside(KERB, 0.07)
BANK = [
    *_KERB_BACK[::-1],
    (STAIRS_RIGHT[0] + 0.012, 51.93), (STAIRS_RIGHT[0] + 0.012, RIM),
    (STAIRS_LEFT[1] - 0.012, RIM), (STAIRS_LEFT[1] - 0.012, 51.84),
]  # fmt: skip


def _upper_path() -> list[Pair]:
    # It begins in the middle of the rim, and behind the stairs in what is left of them there.
    left, right = 55.185, 55.275
    front = _within([
        (-17.0, RIM), (STAIRS_LEFT[0] + 0.005, RIM), (STAIRS_LEFT[0] + 0.005, left),
        (STAIRS_LEFT[1] - 0.005, left), (STAIRS_LEFT[1] - 0.005, RIM),
        (STAIRS_RIGHT[0] + 0.005, RIM), (STAIRS_RIGHT[0] + 0.005, right),
        (STAIRS_RIGHT[1] - 0.005, right), (STAIRS_RIGHT[1] - 0.005, RIM), (19.0, RIM),
    ])  # fmt: skip
    return [*front, *_stretch(front[-1], front[0])]


UPPER_PATH = _upper_path()


def _paving() -> list[Pair]:
    lawn_right, lawn_left, bed_right, bed_left = (
        _within(beside(line, LAP)) for line in (_LAWN_RIGHT, _LAWN_LEFT, _BED_RIGHT, _BED_LEFT)
    )
    bed_right = [place for place in bed_right if place[1] < 51.6]
    bed_left = [place for place in bed_left if place[0] < -13.25]
    kerb = [place for place in beside(KERB, 0.06) if place[1] < 51.7]
    return [
        *_stretch(lawn_left[-1], lawn_right[0]), *lawn_right,
        *_stretch(lawn_right[-1], bed_right[0]), *bed_right,
        (13.15, 51.98), (9.90, 51.98), *kerb, (-10.15, 51.90), (-13.15, 51.90),
        *bed_left, *_stretch(bed_left[-1], lawn_left[0]), *lawn_left,
    ]  # fmt: skip


PAVING = _paving()


# The round kerb, whose outer face is seen from the left over the front to the right. At the back
# the scan has two pieces of its inner face, and the outer one is 10 cm behind them.
_RING = [
    (16.98, 2.505), (17.10, 2.525), (17.20, 2.570), (17.28, 2.635), (17.345, 2.740),
    (17.385, 2.870), (17.420, 3.020), (17.410, 3.190), (17.345, 3.340), (17.220, 3.460),
    (17.060, 3.530), (16.880, 3.545), (16.700, 3.525), (16.530, 3.450), (16.420, 3.320),
    (16.375, 3.160), (16.395, 3.000), (16.450, 2.870), (16.530, 2.745), (16.640, 2.640),
    (16.780, 2.560), (16.880, 2.520),
]  # fmt: skip


def ring(inwards: float = 0.0) -> list[Pair]:
    """The round kerb without corners, or a line this far inside of it."""
    points = np.array(_RING, float)
    middle = (points.min(axis=0) + points.max(axis=0)) / 2
    x, y = (points - middle).T
    turn = 2 * np.pi * np.arange(64) / 64
    away = np.interp(turn, np.arctan2(y, x), np.hypot(x, y), period=2 * np.pi)
    away = (np.roll(away, 1) + 2 * away + np.roll(away, -1)) / 4 - inwards
    x, y = middle[:, None] + away * np.stack([np.cos(turn), np.sin(turn)])
    return list(zip(x.tolist(), y.tolist(), strict=True))


HOLES = [_FOOT, ring(0.05)]


def is_outside(places: np.ndarray) -> np.ndarray:
    """Which places lie beyond the edge."""
    corners = np.array(EDGE, float)
    ways = np.roll(corners, -1, axis=0) - corners
    apart = places[:, None] - corners
    return (ways[:, 0] * apart[..., 1] - ways[:, 1] * apart[..., 0] < 0).any(axis=1)


def along(places: np.ndarray, line: Sequence[Pair] | np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How far each place is from a line, and how far along it the nearest place is."""
    apart, result = np.full(len(places), np.inf), np.zeros(len(places))
    start = 0.0
    for a, b in pairwise(np.array(line, float)):
        way = b - a
        length = float(np.linalg.norm(way))
        share = np.clip((places - a) @ way / max(length**2, 1e-12), 0, 1)
        distance = np.linalg.norm(places - a - share[:, None] * way, axis=1)
        nearer = distance < apart
        apart[nearer], result[nearer] = distance[nearer], start + share[nearer] * length
        start += length
    return apart, result


def away(places: np.ndarray, line: Sequence[Pair]) -> np.ndarray:
    return along(places, line)[0]


def at(line: Sequence[Pair], along: np.ndarray) -> np.ndarray:
    """The places so far along a line."""
    points = np.array(line, float)
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    start = np.concatenate([[0], np.cumsum(lengths)])
    return np.stack([np.interp(along, start, values) for values in points.T], axis=1)
