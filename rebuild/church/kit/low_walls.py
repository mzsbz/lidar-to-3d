"""Low walls that hide the edge of a roof, with a moulding on top, piers and corner blocks.

Runs in Blender only.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rebuild.church.kit.objects import below, made
from rebuild.for_blender.site import RefusedError
from rebuild.shapes import lofted
from rebuild.volumes import Shape

type Pair = tuple[float, float]
type Place = tuple[float, float, float]

_WITHIN = 0.1  # how far the back of a pier lies behind the face of its wall


@dataclass(frozen=True)
class Pier:
    """A piece that stands out of the wall. With `behind` it is a corner block."""

    at: float  # its middle, along the wall from the first point of its line
    wide: float
    proud: float  # how far it stands out of the wall's face
    behind: float | None = None  # how far its back lies behind that face, if one sees the back
    above: float = 0.0  # how much higher it is than the wall
    material: str | None = None  # None: that of the wall


@dataclass(frozen=True)
class LowWall:
    """Its moulding hangs below the wall, and that of each pier below the pier."""

    wall: Any
    piers: tuple[Any, ...]


def low_wall(
    line: Sequence[Place],
    deep: float,
    high: float,
    top: Sequence[Pair],
    material: str,
    top_material: str | None = None,
    piers: Sequence[Pier] = (),
) -> LowWall:
    """A wall whose upper edge follows a line of measured places.

    The line is the upper edge of the wall's face, without what the moulding stands out. It runs
    around the building against the clock as seen from above, straight from one place to the next.
    `top` is the moulding: how far it stands out of the face, and how high it is, counted from the
    line, from its lower edge to 0. It goes around the sides of a pier, and around a corner block.
    """
    edge = _Line(np.array(line, float))
    for number, pier in enumerate(piers, 1):
        if pier.wide > edge.length:
            raise RefusedError(
                f"pier {number} of a low wall is {pier.wide:g} m wide, but the wall is only "
                f"{edge.length:g} m long"
            )
        if not 0 <= pier.at <= edge.length:
            raise RefusedError(
                f"pier {number} of a low wall stands {pier.at:g} m from its start, but the wall "
                f"is {edge.length:g} m long"
            )
    foot = top[0][1]
    body = _along(edge, [(-deep, -high), (0, -high), (0, foot), (-deep, foot)])
    moulding = _along(edge, [(-deep, foot), *top, (-deep, top[-1][1])])
    levels = [(0.0, -high), (0.0, foot)]
    blocks = [(_block(edge, pier, levels), _block(edge, pier, top)) for pier in piers]
    top_material = top_material or material
    return LowWall(
        _thing("Low wall", (body, moulding), material, top_material),
        tuple(
            _thing("Pier", shapes, pier.material or material, top_material)
            for pier, shapes in zip(piers, blocks, strict=True)
        ),
    )


def _thing(name: str, shapes: tuple[Shape, Shape], material: str, top_material: str) -> Any:
    thing, moulding = made(shapes[0], material), made(shapes[1], top_material)
    thing.name, moulding.name = name, "Moulding"
    below(thing, moulding)
    return thing


class _Line:
    """Places along the upper edge of a wall."""

    def __init__(self, points: np.ndarray) -> None:
        self.points = points
        runs = np.diff(points[:, :2], axis=0)
        lengths = np.linalg.norm(runs, axis=1)
        self.starts = np.append(0, np.cumsum(lengths))
        self.length = float(self.starts[-1])
        ways = runs / lengths[:, None]
        self.ways = np.column_stack([ways, np.zeros(len(ways))])
        self.asides = np.column_stack([ways[:, 1], -ways[:, 0], np.zeros(len(ways))])

    def at(self, along: np.ndarray | float) -> np.ndarray:
        return np.stack([np.interp(along, self.starts, axis) for axis in self.points.T], axis=-1)

    def run(self, along: float) -> int:
        """The number of the piece of the line at a place."""
        found = np.searchsorted(self.starts, along, side="right") - 1
        return int(np.clip(found, 0, len(self.ways) - 1))


def _along(line: _Line, section: Sequence[Pair]) -> Shape:
    """An upright section along the line, with a mitre where it turns."""
    before, after = (line.asides[i] for i in _beside(len(line.points)))
    aside = (before + after) / (1 + (before * after).sum(axis=1, keepdims=True))
    out, up = np.array(section, float).T
    rings = line.points[:, None] + out[None, :, None] * aside[:, None]
    rings[:, :, 2] += up
    return lofted("Low wall", rings)


def _beside(count: int) -> tuple[list[int], list[int]]:
    """The pieces of a line before and after each of its points."""
    return [max(i - 1, 0) for i in range(count)], [min(i, count - 2) for i in range(count)]


def _block(line: _Line, pier: Pier, levels: Sequence[Pair]) -> Shape:
    """A pier, or its moulding, from one level to the next: how far out, and how high."""
    run = line.run(pier.at)
    way, aside = line.ways[run], line.asides[run]
    half, rings = pier.wide / 2, []
    for out, up in levels:
        # Whatever is within the wall does not stand out.
        back = -_WITHIN if pier.behind is None else -pier.behind - out
        front, side = pier.proud + out, half + out
        corners = [(-side, back), (-side, front), (side, front), (side, back)]
        ring = np.array([line.at(pier.at) + a * way + b * aside for a, b in corners])
        ring[:, 2] = line.at(pier.at + np.array([a for a, _ in corners]))[:, 2] + up + pier.above
        rings.append(ring)
    return lofted("Pier", rings)
