"""An upright box, the one shape in which places are given."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Self

import numpy as np

type Position = tuple[float, float, float]


@dataclass(frozen=True)
class Box:
    """From one corner up to, but not including, the other, so that neighbours share no point."""

    lower: Position
    upper: Position

    @classmethod
    def of(cls, numbers: Sequence[float]) -> Self:
        """From x, y, z of the lower and then of the upper corner."""
        x0, y0, z0, x1, y1, z1 = map(float, numbers)
        return cls((x0, y0, z0), (x1, y1, z1))

    @classmethod
    def around(cls, points: np.ndarray) -> Self:
        """The smallest that reaches to all of them."""
        return cls.of([*points.min(axis=0), *points.max(axis=0)])

    @property
    def is_solid(self) -> bool:
        """Whether it has a finite size above zero along every axis."""
        return bool(np.isfinite(self.numbers).all() and (self.size > 0).all())

    @property
    def numbers(self) -> list[float]:
        return [*self.lower, *self.upper]

    @property
    def size(self) -> np.ndarray:
        return np.subtract(self.upper, self.lower)

    @property
    def middle(self) -> np.ndarray:
        return np.add(self.lower, self.upper) / 2

    def grown(self, by: float) -> "Box":
        return Box.of([*np.subtract(self.lower, by), *np.add(self.upper, by)])

    def within(self, other: "Box") -> "Box | None":
        """What both share, if it is more than a border."""
        lower, upper = np.maximum(self.lower, other.lower), np.minimum(self.upper, other.upper)
        return Box.of([*lower, *upper]) if (lower < upper).all() else None

    def holds(self, points: np.ndarray) -> np.ndarray:
        """Which of the points are inside."""
        # As arrays of doubles: a plain number would be rounded to the points' precision.
        return ((points >= np.array(self.lower)) & (points < np.array(self.upper))).all(axis=1)

    def overlaps(self, other: "Box") -> bool:
        """Whether they share more than a border."""
        lower = np.maximum(self.lower, other.lower)
        return bool((lower < np.minimum(self.upper, other.upper)).all())
