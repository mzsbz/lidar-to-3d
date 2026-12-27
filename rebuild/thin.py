"""Squares of the rebuild's surface, how well the scan shows each, and the thinly scanned ones.

The distance to the nearest surface misses a wrong ledge, because a point below a ledge that is too
high is nearest to the wall behind it. So a point that no surface explains is held against every
surface around it, in the direction in which that surface faces.
"""

from dataclasses import dataclass

import numpy as np

from rebuild.assembly import Church
from rebuild.parts import Facing, Region
from rebuild.surface import Solid

SQUARE = 0.2  # metres along each side
TRUSTED = 100  # points in a square from which on it is trusted
THIN = 20  # points from which on it is measured
EXPLAINED = 0.02  # metres: nearer points belong to the surface
REACH = 0.2  # metres in which other points look for a surface
OFF = 0.03  # metres from which on a point says that the surface is wrong
JUDGED = 5  # squares from which on a thin surface has to be right

# Along the direction a surface faces, squares of one part are kept apart in layers. The shift
# keeps the border of a layer away from round numbers, where flat surfaces like to be.
_LAYER, _SHIFT = 1.0, 0.317

# Edges like to be at multiples of 20 cm, where squares begin. So a square begins 0.02 mm earlier,
# and rounding does not decide on which side of its border an edge is.
_NUDGE = 1e-4

_WITHOUT_ORDER = 64  # how many small tables are kept before they are added up

# How many bits each number has in the name of a square, and what makes it positive.
_BITS = {"part": 18, "facing": 3, "layer": 12, "first": 15, "second": 15}
_ZERO = {"part": 0, "facing": 0, "layer": 2**11, "first": 2**14, "second": 2**14}


@dataclass(frozen=True)
class ThinSurface:
    """The thin squares of one entry that face the same way."""

    entry: int | None  # None for the rough shapes of a region
    region: Region
    facing: Facing
    squares: int
    off: int
    reach: dict[str, list[float]]  # where the squares are, along the two other axes

    @property
    def is_small(self) -> bool:
        return self.squares < JUDGED

    @property
    def is_wrong(self) -> bool:
        return self.off > self.squares / 2


class Squares:
    """Counts, for each square, the points that belong to it and those that are off."""

    def __init__(self, church: Church) -> None:
        # A relief that the scan cannot show is measured at its mean surface.
        church = self._church = church.measured
        normals = church.surface.normals
        # At exactly 45 degrees rounding would decide, and two triangles of one plane could
        # differ. So the upright axis goes first there, then y.
        self._axis = np.argmax(np.abs(normals) + np.array([0, 1e-5, 2e-5]), axis=1)
        self._along = normals[np.arange(len(normals)), self._axis]
        self._facing = 2 * self._axis + (self._along > 0)
        # Which of several equally near surfaces counts must not depend on the order of the parts.
        parts = sorted(
            range(len(church.parts)),
            key=lambda i: (church.parts[i].entry or 0, church.parts[i].name),
        )
        self.solid = Solid(church.surface, 6 * np.argsort(parts)[church.part_of] + self._facing)
        self._tables: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []

    def add(self, points: np.ndarray, found: tuple[np.ndarray, np.ndarray, np.ndarray]) -> None:
        """Count points. `found` is what `solid.nearest` gave for them."""
        there, triangle, distance = found
        near = distance <= EXPLAINED
        names = [self._name(triangle[near], there[near])]
        off = [np.zeros(len(names[0]), dtype=bool)]
        others = points[~near]
        if len(others):
            for axis in range(3):
                for sign in (-1, 1):
                    hit, length, triangle = self.solid.hits(others, axis, sign, REACH)
                    faces = self._axis[triangle] == axis
                    hit, length, triangle = hit[faces], length[faces], triangle[faces]
                    there = others[hit].astype(np.float64)
                    there[:, axis] += sign * length
                    names.append(self._name(triangle, there))
                    off.append(length * np.abs(self._along[triangle]) > OFF)
        name = np.concatenate(names)
        self._tables.append(_summed(name, np.ones(len(name)), np.concatenate(off)))
        if len(self._tables) > _WITHOUT_ORDER:
            self._tables = [self._total()]

    def _total(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if not self._tables:
            return np.empty(0, np.int64), np.empty(0, np.int64), np.empty(0, np.int64)
        name, count, off = (np.concatenate(part) for part in zip(*self._tables, strict=True))
        return _summed(name, count, off)

    def _name(self, triangle: np.ndarray, there: np.ndarray) -> np.ndarray:
        """One number for each square: its part, where it faces and where it is."""
        axis = self._axis[triangle]
        rows = np.arange(len(triangle))
        numbers = {
            "part": self._church.part_of[triangle],
            "facing": self._facing[triangle],
            "layer": np.floor(there[rows, axis] / _LAYER + _SHIFT),
            "first": np.floor(there[rows, np.where(axis == 0, 1, 0)] / SQUARE + _NUDGE),
            "second": np.floor(there[rows, np.where(axis == 2, 1, 2)] / SQUARE + _NUDGE),
        }
        result = np.zeros(len(triangle), dtype=np.int64)
        for key, bits in _BITS.items():
            number = numbers[key].astype(np.int64) + _ZERO[key]
            if len(number) and not 0 <= number.min() <= number.max() < 2**bits:
                raise ValueError(f"the {key} of a square does not fit into its {bits} bits")
            result = result << bits | number
        return result

    def table(self) -> dict[str, np.ndarray]:
        """Every square with a point: its numbers, its points, and how many of them are off."""
        name, count, off = self._total()
        result = {"count": count, "off": off}
        for key in reversed(_BITS):
            result[key] = (name & (2 ** _BITS[key] - 1)) - _ZERO[key]
            name = name >> _BITS[key]
        return result

    def surfaces(self) -> list[ThinSurface]:
        """Every thin surface, the largest first."""
        table = self.table()
        thin = (table["count"] >= THIN) & (table["count"] < TRUSTED)
        table = {key: values[thin] for key, values in table.items()}
        is_off = table["off"] > table["count"] / 2
        groups: dict[tuple[int | None, Region | None, int], list[int]] = {}
        parts = self._church.parts
        for i, (number, facing) in enumerate(zip(table["part"], table["facing"], strict=True)):
            part = parts[number]
            # One entry is one surface wherever it is; rough shapes have only their region.
            region = Region(part.region) if part.entry is None else None
            groups.setdefault((part.entry, region, int(facing)), []).append(i)
        result = []
        for (entry, _, facing), members in groups.items():
            reach = {}
            others = [axis for axis in range(3) if axis != facing // 2]
            for axis, key in zip(others, ("first", "second"), strict=True):
                cells = table[key][members]
                ends = cells.min() * SQUARE, (cells.max() + 1) * SQUARE
                reach["xyz"[axis]] = [round(float(end), 1) for end in ends]
            result.append(
                ThinSurface(
                    entry=entry,
                    region=Region(parts[table["part"][members[0]]].region),
                    facing=list(Facing)[facing],
                    squares=len(members),
                    off=int(is_off[members].sum()),
                    reach=reach,
                )
            )
        # The rest of the key only makes the order the same every time.
        return sorted(result, key=lambda s: (-s.squares, s.entry or 0, s.region, s.facing))

    def most_points(self) -> dict[int, int]:
        """For each entry the points in its best square."""
        table = self.table()
        result: dict[int, int] = {}
        for number, count in zip(table["part"], table["count"], strict=True):
            entry = self._church.parts[number].entry
            if entry is not None:
                result[entry] = max(result.get(entry, 0), int(count))
        return result


def _summed(
    name: np.ndarray, count: np.ndarray, off: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    names, which = np.unique(name, return_inverse=True)

    def total(values: np.ndarray) -> np.ndarray:
        return np.bincount(which, weights=values, minlength=len(names)).astype(np.int64)

    return names, total(count), total(off)
