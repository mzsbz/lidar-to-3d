"""Uneven walls and curves through tables of measured places. NumPy alone.

The numbers of a wall stay with its region, such as those in `front/faces.py`.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property

import numpy as np


@dataclass(frozen=True)
class Face:
    """A wall that is not flat. Beyond its last places it goes on as it is there.

    `rows` say in millimetres where it lies along y, at places of x and z. Between the places it is
    a smooth surface.
    """

    left: float  # the first x
    foot: float  # the lowest z
    step: tuple[float, float]  # from one place to the next, along x and z
    rows: Sequence[Sequence[int]]  # from the highest to the lowest

    def at(self, x: np.ndarray | float, z: np.ndarray | float) -> np.ndarray:
        """Where the face lies along y, in metres."""
        beyond = self._beyond
        high, wide = len(self.rows), len(self.rows[0])
        column, u = _between((np.asarray(x) - self.left) / self.step[0], wide)
        row, v = _between((np.asarray(z) - self.foot) / self.step[1], high)
        # All 16 places around at once. A tower asks 300,000 times for a few places each.
        most = max(u.ndim, v.ndim)
        along, up = _fitted(_weights(u)[_ALONG], most), _fitted(_weights(v)[_UP], most)
        around = beyond[row + _fitted(_UP, most), column + _fitted(_ALONG, most)]
        return np.add.reduce(along * up * around, axis=0)

    @cached_property
    def _beyond(self) -> np.ndarray:
        """The rows in metres, from the lowest, with one more place on every side."""
        rows = np.array(self.rows[::-1], float) / 1000
        return np.pad(rows, 1, mode="reflect", reflect_type="odd")


def curve(at: np.ndarray, places: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Values for more places, on a curve without a bend through those of a table."""
    slope = np.gradient(values, places, axis=0)
    before = np.clip(np.searchsorted(places, at, side="right") - 1, 0, len(places) - 2)
    step = np.diff(places)[before]
    t = (at - places[before]) / step
    weights = (
        2 * t**3 - 3 * t**2 + 1,
        (t**3 - 2 * t**2 + t) * step,
        3 * t**2 - 2 * t**3,
        (t**3 - t**2) * step,
    )
    parts = (values[before], slope[before], values[before + 1], slope[before + 1])
    return sum(
        (
            w.reshape(-1, *[1] * (values.ndim - 1)) * part
            for w, part in zip(weights, parts, strict=True)
        ),
        np.zeros((len(at), *values.shape[1:])),
    )


def _between(place: np.ndarray, count: int) -> tuple[np.ndarray, np.ndarray]:
    """The place before it, and the share of the way to the next one."""
    inside = np.minimum(np.maximum(place, 0), count - 1)
    before = np.minimum(inside.astype(int), count - 2)
    return before, inside - before


_ALONG, _UP = np.repeat(np.arange(4), 4), np.tile(np.arange(4), 4)


def _fitted(of_each: np.ndarray, most: int) -> np.ndarray:
    """Numbers for each of the 16 places, ready to meet those of places with so many axes."""
    missing = most + 1 - of_each.ndim
    if not missing:
        return of_each
    return of_each.reshape(len(of_each), *[1] * missing, *of_each.shape[1:])


def _weights(t: np.ndarray) -> np.ndarray:
    """Of the four places around, for a curve through all of them without a bend."""
    square, cube = t**2, t**3
    return np.array(
        [
            (-cube + 2 * square - t) / 2,
            (3 * cube - 5 * square + 2) / 2,
            (-3 * cube + 4 * square + t) / 2,
            (cube - square) / 2,
        ]
    )
