"""The lines scored into the low side walls of the rear wing, to look like blocks of stone.

They belong to the walls (119). The back wall has none. Runs in Blender only.
"""

from typing import Any

from rebuild.church.kit import plaster
from rebuild.church.rear_wing import left_lines, right_lines
from rebuild.for_blender.site import Site
from rebuild.views import Side

_OWN = {Side.LEFT: left_lines, Side.RIGHT: right_lines}
# They are wider than on the nave. At 400 pixels for each metre, a clear line takes as much light as
# a black one of 3.6 mm on the left and of 4.6 mm on the right, both in the shade and in the sun.
_WIDE = {Side.LEFT: 1.5, Side.RIGHT: 1.8}


def on_the_wall(site: Site, wall: Any, side: Side) -> None:
    own = _OWN[side]
    lines = [plaster.Scored(tuple(line)) for line in own.LEVEL]
    lines += [
        plaster.Scored(((y, foot, clear), (y, top, clear)))
        for y, foot, top, clear in [*own.UPRIGHT, *own.HIDDEN]
    ]
    name = f"Scored lines of the rear wing, {side}"
    scored = plaster.score([wall], side, lines, name, wide=_WIDE[side])
    site.add(scored, name, parent=wall)
