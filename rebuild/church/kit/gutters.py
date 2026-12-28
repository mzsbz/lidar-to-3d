"""The mortar between the lowest tiles of a roof and a low wall in front of them. Blender only."""

import numpy as np

from rebuild.church.kit.bodies import floor
from rebuild.church.kit.faces import Face
from rebuild.church.kit.runs import Run
from rebuild.volumes import Shape

_INWARDS = 0.10  # how far it goes on below the tiles
_INTO = 0.19  # where it ends behind the lip of the low wall, which is in the middle of the wall
_UNDER = 0.055  # how far it stays below the mean height of the tiles there
_STEP = 0.05  # it rises from the one to the other just before the ends of the tiles
_THICK = 0.25


def gutter(
    eaves: float, tiles: Face, mortar: Face, low_wall: Run, ends: tuple[float, float]
) -> Shape:
    """It begins at `eaves`, the x where the tiles end, and goes on outwards into the low wall.

    `tiles` and `mortar` say in millimetres how high each lies at places of x and y. `ends` are the
    first and the last y.
    """
    sign = 1 if eaves > 0 else -1

    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        level = mortar.at(x, y)
        below = np.minimum(level, tiles.at(np.full_like(y, eaves), y)) - _UNDER
        return np.where(sign * (x - eaves) < -_STEP / 2, below, level)

    inner = eaves - sign * _INWARDS
    at = [ends[0], *(row[0] for row in low_wall.rows if ends[0] < row[0] < ends[1]), ends[1]]
    outer = sign * (low_wall.corners(at)[:, -1, 0] - _INTO)
    outline = [(inner, ends[0]), *zip(outer.tolist(), at, strict=True), (inner, ends[1])]
    if sign < 0:
        outline.reverse()  # against the clock
    lines = [[(x, ends[0]), (x, ends[1])] for x in (eaves, eaves - sign * _STEP)]
    bottom = min(map(min, mortar.rows)) / 1000 - _THICK
    return floor("Gutter", outline, top, bottom, lines=lines)
