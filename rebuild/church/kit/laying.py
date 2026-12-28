"""Where each small stone of a paving lies. With NumPy alone.

The plain is laid in columns of arcs, as a mason lays it who works from side to side. `plain` says
in which stone a place lies. The material asks it for every pixel, and borders.py for the places
beside a border, where it lays the light stones and the grey ones next to them. So both speak of the
same stones. That is why `plain` counts with `math` and `random` of the caller.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

type Pair = tuple[float, float]

# What a paving stores on its mesh for the material. Of every place: how far it is across and along
# the columns, and how large a stone is as a share of the usual one.
COURSE = "course"
# Of the stones that are laid one by one: how far a place lies inside of its stone, in metres; and a
# number for each stone, 0 to 1. It is 0 on the plain.
INSET, LAID = "stone_inset", "stone_laid"
# Of each stone as well: whether it is a light one, and 0 dark and ochre to 1 pale.
LIGHT, TONE = "stone_light", "stone_tone"

USUAL = 0.06  # metres: how large a stone is, for which the material is made
COLUMN = 2.9  # metres: how wide one column of arcs is
RADIUS = 2.25  # metres: of an arc. At the side of its column a row runs at 40 degrees
_ROW, _STONE = 0.24, 0.46  # how much rows and stones differ in size, as a share of one
_LEAN = 0.15  # how much a joint between two stones of a row leans
# Small waves in the rows: along which axis they push, how far, how long they are across and along
# the columns, all in metres, and where they begin.
_WAVES = (
    (1, 0.0065, 0.83, 1.9, 0.3), (1, 0.0050, 0.47, -1.3, 2.1), (1, 0.0040, -1.6, 0.71, 4.4),
    (1, 0.0030, 0.31, 0.9, 1.2), (0, 0.0060, 1.7, 0.77, 5.0), (0, 0.0045, -1.1, 0.43, 0.9),
)  # fmt: skip
_OVER = 0.15  # metres: how far beside its column a row is still worked out


# --- the plain


def plain(n: Any, across: Any, along: Any, size: float) -> tuple[Any, ...]:
    """The stone of the plain in which a place lies, and where in it.

    `across` and `along` count in metres across and along the columns. It returns three whole
    numbers that name the stone; how far the place is from its middle, along the row and across
    it, each followed by how far the stone reaches there; and the angle by which its row leans.

    Two columns meet at nearly a right angle. A stone of the left one that has its middle on its
    own side is there as a whole, and the right one fills what is left.
    """
    m = n.math
    across, along = _strayed(n, across, along)
    left = m("FLOOR", m("SUBTRACT", m("DIVIDE", across, COLUMN), 0.5))
    aside = m("SUBTRACT", across, m("MULTIPLY", m("ADD", left, 0.5), COLUMN))
    is_left, one = _of_column(n, left, aside, along, size)
    _, two = _of_column(n, m("ADD", left, 1), m("SUBTRACT", aside, COLUMN), along, size)
    return tuple(
        m("ADD", b, m("MULTIPLY", is_left, m("SUBTRACT", a, b)))
        for a, b in zip(one, two, strict=True)
    )


def _strayed(n: Any, across: Any, along: Any) -> tuple[Any, Any]:
    """No row of a mason runs as smoothly as an arc: some waves of half a metre."""
    m = n.math
    result = [across, along]
    for axis, far, long_across, long_along, begin in _WAVES:
        turn = m("MULTIPLY_ADD", across, 2 * np.pi / long_across, begin)
        turn = m("MULTIPLY_ADD", along, 2 * np.pi / long_along, turn)
        result[axis] = m("MULTIPLY_ADD", m("SINE", turn), far, result[axis])
    return result[0], result[1]


def _of_column(
    n: Any, column: Any, aside: Any, along: Any, size: float
) -> tuple[Any, tuple[Any, ...]]:
    """The same for one column, and whether the stone's middle lies in it."""
    m = n.math
    reach = COLUMN / 2 + _OVER
    aside = m("MAXIMUM", m("MINIMUM", aside, reach), -reach)
    # Equal arcs, one behind the other. Each row begins a little later than it should.
    shift = m("MULTIPLY", column, 0.37)
    arc = m("SQRT", m("SUBTRACT", RADIUS**2, m("MULTIPLY", aside, aside)))
    behind = m("ADD", m("DIVIDE", m("SUBTRACT", along, arc), size), shift)

    def start(row: Any) -> Any:
        return m("ADD", row, m("MULTIPLY", n.random(column, row, 0), _ROW))

    row = m("FLOOR", behind)
    row = m("SUBTRACT", row, m("LESS_THAN", behind, start(row)))
    low, high = start(row), start(m("ADD", row, 1))
    # Around the middle of the row's own arc, so that the joints stand upright on it.
    middle = m("MULTIPLY", m("ADD", low, high), 0.5)
    ahead = m("SUBTRACT", along, m("MULTIPLY", m("SUBTRACT", middle, shift), size))
    lean = m("ARCTAN2", aside, ahead)
    way = m("SQRT", m("ADD", m("MULTIPLY", aside, aside), m("MULTIPLY", ahead, ahead)))
    off = m("SUBTRACT", way, RADIUS)
    first = m("MULTIPLY", n.random(column, row, 1), 40)
    place = m("ADD", m("MULTIPLY", lean, RADIUS / size), first)
    tilted = m("DIVIDE", off, size)

    def joint(stone: Any) -> tuple[Any, Any]:
        """Where it is in the middle of the row, and at the place."""
        found = n.random(m("ADD", m("MULTIPLY", column, 64), 32), row, stone)
        upright = m("ADD", stone, m("MULTIPLY_ADD", found, _STONE, _LEAN))
        turn = m("SUBTRACT", m("FRACT", m("MULTIPLY", found, 37)), 0.5)
        return upright, m("ADD", upright, m("MULTIPLY", m("MULTIPLY", turn, 2 * _LEAN), tilted))

    stone = m("FLOOR", place)
    stone = m("SUBTRACT", stone, m("LESS_THAN", place, joint(stone)[1]))
    (from_middle, from_here), (to_middle, to_here) = joint(stone), joint(m("ADD", stone, 1))
    centre = m("SUBTRACT", m("MULTIPLY", m("ADD", from_middle, to_middle), 0.5), first)
    there = m("MULTIPLY", m("SINE", m("MULTIPLY", centre, size / RADIUS)), RADIUS)
    is_own = m("LESS_THAN", there, COLUMN / 2)
    own = m("SUBTRACT", place, m("MULTIPLY", m("ADD", from_here, to_here), 0.5))
    half = m("MULTIPLY", m("SUBTRACT", to_here, from_here), size / 2)
    thick = m("MULTIPLY", m("SUBTRACT", high, low), size / 2)
    return is_own, (
        column,
        row,
        stone,
        m("MULTIPLY", own, size),
        half,
        off,
        m("MULTIPLY", thick, m("COSINE", lean)),
        lean,
    )


_SUMS: dict[str, Callable[[Any, Any, Any], Any]] = {
    "ADD": lambda a, b, _: a + b,
    "SUBTRACT": lambda a, b, _: a - b,
    "MULTIPLY": lambda a, b, _: a * b,
    "DIVIDE": lambda a, b, _: a / b,
    "MULTIPLY_ADD": lambda a, b, c: a * b + c,
    "MINIMUM": lambda a, b, _: np.minimum(a, b),
    "MAXIMUM": lambda a, b, _: np.maximum(a, b),
    "LESS_THAN": lambda a, b, _: (a < b).astype(float),
    "FLOOR": lambda a, _, __: np.floor(a),
    "FRACT": lambda a, _, __: a - np.floor(a),
    "SQRT": lambda a, _, __: np.sqrt(a),
    "SINE": lambda a, _, __: np.sin(a),
    "COSINE": lambda a, _, __: np.cos(a),
    "ARCTAN2": lambda a, b, _: np.arctan2(a, b),
}


class Arrays:
    """What `plain` needs, for many places at once."""

    def math(self, operation: str, a: Any, b: Any = 0.0, c: Any = 0.0) -> Any:
        return _SUMS[operation](a, b, c)

    def random(self, a: Any, b: Any, c: Any) -> np.ndarray:
        """What Blender's node White Noise gives for three whole numbers, 0 to 1.

        Half is added to each, here and in the material, because 0 has two ways to be written.
        """
        given = np.broadcast_arrays(a, b, c)
        x, y, z = (np.asarray(value + 0.5, np.float32).view(np.uint32) for value in given)
        return _hashed(x, y, z).astype(float) / 0xFFFFFFFF


def _hashed(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Bob Jenkins' final mix (lookup3), as Blender uses it for three numbers."""

    def turned(value: np.ndarray, by: int) -> np.ndarray:
        return (value << np.uint32(by)) | (value >> np.uint32(32 - by))

    begin = np.uint32((0xDEADBEEF + (3 << 2) + 13) & 0xFFFFFFFF)
    with np.errstate(over="ignore"):
        a, b, c = begin + x, begin + y, begin + z
        c = (c ^ b) - turned(b, 14)
        a = (a ^ c) - turned(c, 11)
        b = (b ^ a) - turned(a, 25)
        c = (c ^ b) - turned(b, 16)
        a = (a ^ c) - turned(c, 4)
        b = (b ^ a) - turned(a, 14)
        c = (c ^ b) - turned(b, 24)
    return c


@dataclass(frozen=True)
class Course:
    """Which way the columns run, and how far they stray. `heading` is what lies across them, in
    degrees from x towards y."""

    heading: float = 0.0
    seed: int = 0

    # How far they stray across and along, and over how many metres. Slow enough for a mesh that
    # knows them every 25 cm only.
    _STRAY = (
        ((0.28, 11.0), (0.06, 4.3), (0.012, 1.7)),
        ((0.12, 11.0), (0.04, 4.7), (0.016, 2.4), (0.007, 1.3)),
    )

    def at(self, places: np.ndarray) -> np.ndarray:
        """How far each place is across and along the columns, in metres."""
        cos, sin = np.cos(np.radians(self.heading)), np.sin(np.radians(self.heading))
        turned = places @ np.array([[cos, -sin], [sin, cos]])
        random = np.random.default_rng(self.seed)
        for axis, waves in enumerate(self._STRAY):
            for far, long in waves:
                ways, begins = random.uniform(0, 2 * np.pi, (2, 3))
                for way, begin in zip(ways, begins, strict=True):
                    wave = np.array([np.cos(way), np.sin(way)]) * 2 * np.pi / long
                    turned[:, axis] += far / np.sqrt(3) * np.sin(places @ wave + begin)
        return turned
