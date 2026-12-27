"""The lines scored into the long walls of the nave, to look like blocks of stone.

They belong to the walls (81 and 82). Runs in Blender only.
"""

from collections.abc import Sequence
from typing import Any

from rebuild.church.kit import plaster, red_wall
from rebuild.church.nave import left_lines, right_lines
from rebuild.for_blender.site import Site
from rebuild.views import Side

type Level = Sequence[tuple[float, float, float]]
type Upright = tuple[float, float, float, float]


def on_the_left_wall(site: Site, wall: Any) -> None:
    own = left_lines
    _score(site, wall, Side.LEFT, own.LEVEL, [*own.UPRIGHT, *own.HIDDEN])


def on_the_right_wall(site: Site, wall: Any) -> None:
    level = [*right_lines.LEVEL, *red_wall.LEVEL, red_wall.LEANING]
    upright = [*right_lines.UPRIGHT, *red_wall.UPRIGHT]
    _score(site, wall, Side.RIGHT, level, upright)


def _score(
    site: Site, wall: Any, side: Side, level: Sequence[Level], upright: Sequence[Upright]
) -> None:
    lines = [plaster.Scored(tuple(line)) for line in level]
    lines += [
        plaster.Scored(((y, foot, clear), (y, top, clear))) for y, foot, top, clear in upright
    ]
    name = f"Scored lines of the nave wall, {side}"
    site.add(plaster.score([wall], side, lines, name), name, parent=wall)
