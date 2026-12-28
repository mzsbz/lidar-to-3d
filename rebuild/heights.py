"""The heights of the ground at even places, as a table in millimetres that Git can compare.

`python -m rebuild heights` measures one. A place without enough points of the scan has no height
in it. Blender's own Python reads this file as well, so it needs nothing but NumPy.
"""

from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path

import numpy as np

from lidar_to_3d import explained
from rebuild.tables import Table

_EMPTY = "."
_STILL = 1e-5  # metres: a filled sheet that moves less than this is finished
_MOST_ROUNDS = 5_000
_FASTER = 1.9  # how far each round goes beyond the mean of the neighbours. From 2 on it never ends


@dataclass(frozen=True)
class Heights:
    first: tuple[float, float]  # x and y of the place at the front left
    spacing: float  # metres from one place to the next, along both
    metres: np.ndarray  # one row for each x, one column for each y, NaN without a height

    @cached_property
    def places(self) -> np.ndarray:
        """The x and y of every place, in the order of `metres.ravel()`."""
        x, y = (
            first + self.spacing * np.arange(count)
            for first, count in zip(self.first, self.metres.shape, strict=True)
        )
        return np.stack(np.meshgrid(x, y, indexing="ij"), axis=-1).reshape(-1, 2)

    def at(self, places: np.ndarray) -> np.ndarray:
        """The height at any x and y, between the four places around it.

        Outside of the table it is that of the border. NaN where one of the four has none.
        """
        share, corner = self._cells(np.asarray(places, dtype=float))
        (i, j), (u, v) = corner.T, share.T
        table = self.metres
        near = table[i, j] * (1 - v) + table[i, j + 1] * v
        far = table[i + 1, j] * (1 - v) + table[i + 1, j + 1] * v
        return near * (1 - u) + far * u

    def _cells(self, places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """How far each place lies into its cell, from 0 to 1, and the first corner of the cell."""
        last = np.array(self.metres.shape) - 1
        steps = np.clip((places - self.first) / self.spacing, 0, last)
        corner = np.minimum(steps.astype(np.int64), last - 1)
        return steps - corner, corner

    def filled(self) -> "Heights":
        """With a smooth sheet in every hole, from what lies around it. The rest stays."""
        is_hole = np.isnan(self.metres)
        if is_hole.all():
            raise ValueError("a table without any height cannot be filled")
        table = self.metres.copy()
        while (still := np.isnan(table)).any():  # a start: from the border of each hole inwards
            around = np.stack(_neighbours(table))
            known = ~np.isnan(around)
            count = known.sum(axis=0)
            mean = np.where(known, around, 0).sum(axis=0) / np.maximum(count, 1)
            table = np.where(still & (count > 0), mean, table)
        # Then every place in a hole becomes the mean of its neighbours. Black and white squares
        # take turns, so that each one sees the newest state of the others.
        i, j = np.indices(table.shape)
        for _ in range(_MOST_ROUNDS):
            most = 0.0
            for colour in (0, 1):
                some = is_hole & ((i + j) % 2 == colour)
                change = _FASTER * (np.mean(_neighbours(table), axis=0) - table)[some]
                table[some] += change
                most = max(most, np.abs(change).max(initial=0))
            if most < _STILL:
                break
        return replace(self, metres=table)

    def write(self, path: Path, made_with: str) -> None:
        """One line for each y, in whole millimetres."""
        across, _ = self.metres.shape
        rows = [
            [_EMPTY if np.isnan(value) else str(round(value * 1000)) for value in row]
            for row in self.metres.T.tolist()
        ]
        width = max(len(text) for row in rows for text in row) + 1
        x, y = map(float, self.first)
        step = f"{self.spacing:g} m"
        lines = [
            f"# Heights of the ground in millimetres. {across} places every {step} from left to "
            "right, and a row for each",
            f"# {step} from the front to the back. A dot: the scan has too few points there.",
            f"# Made with: {made_with}",
            f"spacing = {float(self.spacing)}",
            f"first = [{x}, {y}]",
            'rows = """',
            *(" ".join(text.rjust(width) for text in row) for row in rows),
            '"""',
        ]
        with explained(f"{path} could not be written"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n")

    @classmethod
    def read(cls, path: Path) -> "Heights":
        table = Table.read(path)
        spacing = table.above_zero("spacing")
        x, y = table.numbers("first", 2)
        rows = [line.split() for line in table.take("rows", str, "a text").splitlines()]
        table.end()
        rows = [row for row in rows if row]
        if not rows:
            raise table.refuse("it has no heights")
        for number, row in enumerate(rows, 1):
            if len(row) != len(rows[0]):
                raise table.refuse(
                    f"row {number} has {len(row)} places, and the first one has {len(rows[0])}"
                )
        metres = [[_metres(table, text) for text in row] for row in rows]
        return cls((x, y), spacing, np.array(metres).T)


def read_all(folder: Path) -> dict[str, Heights]:
    """Every table by the name of its file. A building without the folder has none."""
    return {path.stem: Heights.read(path) for path in sorted(folder.glob("*.toml"))}


def _metres(table: Table, text: str) -> float:
    if text == _EMPTY:
        return np.nan
    try:
        return int(text) / 1000
    except ValueError:
        raise table.refuse(f"'{text}' is neither a whole number nor a dot") from None


def _neighbours(table: np.ndarray) -> list[np.ndarray]:
    """The four beside each place. Beyond the border the sheet goes on as it came."""
    wide = np.pad(table, 1, constant_values=np.nan)
    middle = (slice(1, -1), slice(1, -1))
    result = []
    for axis in (0, 1):
        before, after = np.roll(wide, 1, axis)[middle], np.roll(wide, -1, axis)[middle]
        # At the border the missing neighbour lies on the line through the other two.
        result += [
            np.where(np.isnan(before), 2 * table - after, before),
            np.where(np.isnan(after), 2 * table - before, after),
        ]
    return result
