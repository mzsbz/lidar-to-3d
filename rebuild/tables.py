"""Reads the TOML files of a building, and says what is wrong with them."""

import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError, explained
from rebuild.box import Box


class Table:
    """One table of a file. Every value is asked for once, and :meth:`end` refuses the rest."""

    def __init__(self, values: object, where: str) -> None:
        if not isinstance(values, dict):
            raise LidarTo3dError(f"{where} has to be a table")
        self.where = where
        self._values: dict[str, Any] = dict(values)

    @classmethod
    def read(cls, path: Path) -> "Table":
        with explained(f"{path} could not be read"):
            content = path.read_bytes()
        try:
            return cls(tomllib.loads(content.decode()), str(path))
        except ValueError as error:  # damaged TOML, or not UTF-8
            raise LidarTo3dError(f"{path} is not valid TOML: {error}") from None

    def refuse(self, problem: str) -> LidarTo3dError:
        return LidarTo3dError(f"{self.where}: {problem}")

    def has(self, key: str) -> bool:
        return key in self._values

    def take(self, key: str, kind: type | tuple[type, ...], what: str) -> Any:
        """The value of a key, which has to be there and of this type."""
        if key not in self._values:
            raise self.refuse(f"'{key}' is missing")
        value = self._values.pop(key)
        # For Python, true is a whole number as well.
        if not isinstance(value, kind) or isinstance(value, bool):
            raise self.refuse(f"'{key}' has to be {what}, and it is {value!r}")
        return value

    def text(self, key: str) -> str:
        value = self.take(key, str, "a text")
        if not value.strip():
            raise self.refuse(f"'{key}' is empty")
        return value

    def whole(self, key: str) -> int:
        return self.take(key, int, "a whole number")

    def number(self, key: str) -> float:
        value = float(self.take(key, (int, float), "a number"))
        if not np.isfinite(value):
            raise self.refuse(f"'{key}' has to be finite")
        return value

    def above_zero(self, key: str) -> float:
        value = self.number(key)
        if value <= 0:
            raise self.refuse(f"'{key}' has to be above zero, and it is {value:g}")
        return value

    def numbers(self, key: str, count: int) -> list[float]:
        return self._as_numbers(self.take(key, list, f"a list of {count} numbers"), key, count)

    def _as_numbers(self, values: object, key: str, count: int) -> list[float]:
        fits = (
            isinstance(values, list)
            and len(values) == count
            and all(isinstance(v, int | float) and not isinstance(v, bool) for v in values)
        )
        if not fits or not np.isfinite(values).all():  # pyright: ignore[reportArgumentType, reportCallIssue]
            raise self.refuse(f"'{key}' has to be a list of {count} numbers, and it is {values!r}")
        return [float(v) for v in values]  # pyright: ignore[reportGeneralTypeIssues]

    def _as_box(self, values: object, key: str) -> Box:
        box = Box.of(self._as_numbers(values, key, 6))
        if not box.is_solid:
            raise self.refuse(
                f"'{key}' has a box without a size, {values!r}. It needs x, y, z of the lower "
                "corner and then of the upper one"
            )
        return box

    def box(self, key: str) -> Box:
        return self._as_box(self.take(key, list, "a list of 6 numbers"), key)

    def boxes(self, key: str) -> list[Box]:
        return [self._as_box(v, key) for v in self.take(key, list, "a list of boxes")]

    def word[Word](self, key: str, words: Iterable[Word]) -> Word:
        """One member of a vocabulary."""
        value = self.text(key)
        allowed = list(words)
        for word in allowed:
            if value == str(word):
                return word
        raise self.refuse(f"'{key}' is {value!r}, and it has to be {one_of(map(str, allowed))}")

    def table(self, key: str) -> "Table":
        return Table(self.take(key, dict, "a table"), f"{self.where}, [{key}]")

    def tables(self, key: str) -> list["Table"]:
        """Of a list that may be missing, each with its position, counted from 1."""
        if key not in self._values:
            return []
        rows = self.take(key, list, "a list of tables")
        return [Table(row, f"{self.where}, [[{key}]] {i}") for i, row in enumerate(rows, 1)]

    def end(self) -> None:
        """Refuse every key that was not asked for."""
        for key in self._values:
            raise self.refuse(f"'{key}' is not a known key")


def one_of(words: Iterable[str]) -> str:
    """For a message: `'a', 'b' or 'c'`."""
    *others, last = (f"'{word}'" for word in words)
    return f"{', '.join(others)} or {last}" if others else last
