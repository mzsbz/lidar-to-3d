"""The nave: both long sides, the large roof and the back wall above the rear wing.

Each file of nave/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from typing import Any

from rebuild.church.nave import (
    back,
    doors,
    left,
    left_openings,
    paint,
    right,
    right_openings,
    roof,
    small,
    top,
    walls,
    windows,
)
from rebuild.for_blender.site import Site
from rebuild.views import Side

type Whites = dict[str, Any]  # what wear has to be put on, by the arguments of paint.openings


def build(site: Site) -> None:
    long_walls = walls.build(site)
    back.build(site)
    strings = top.build(site)
    roof.build(site)
    whites = fill_openings(site)
    paint.on_the_left(site, *long_walls[Side.LEFT], strings[Side.LEFT])
    paint.on_the_right(site, *long_walls[Side.RIGHT], strings[Side.RIGHT])
    for side, own in whites.items():
        paint.openings(site, side, **own)


def fill_openings(site: Site) -> dict[Side, Whites]:
    """The windows and the doors of both long walls, and the small things on these walls."""
    whites = {
        Side.LEFT: _openings(site, Side.LEFT, left_openings),
        Side.RIGHT: _openings(site, Side.RIGHT, right_openings),
    }
    front, rear = left_openings.DOORS
    step = doors.step(site, Side.LEFT, front, left_openings.DOORSTEP)
    whites[Side.LEFT]["steps"] = [step]
    doors.bolt(site, Side.LEFT, front, left_openings.BOLT)
    doors.hasp(site, Side.LEFT, rear, left_openings.HASP, left_openings.STAPLE)
    doors.bolt(site, Side.RIGHT, right_openings.DOORS[0], right_openings.BOLT)
    _left(site, left_openings)
    _right(site, right_openings)
    return whites


def _openings(site: Site, side: Side, own: Any) -> Whites:
    frames, _, slabs = windows.build(site, side, own.WINDOWS)
    ring = windows.round_window(site, side, own.ROUND_WINDOW)
    door_frames, feet, leaves = doors.build(site, side, own.DOORS)
    small.hooks(site, side, own.HOOKS, own.WINDOWS)
    return {
        "frames": frames, "slabs": slabs, "ring": ring,
        "doors": door_frames, "feet": feet, "leaves": leaves, "steps": [],
    }  # fmt: skip


def _left(site: Site, own: Any) -> None:
    side = Side.LEFT
    small.mouths(site, side, left.BAND, own.MOUTHS)
    small.nails(site, side, left.FACE, own.NAILS, own.NAIL, 117)
    small.wire(site, side, left.FACE, own.WIRE, own.WIRE_NAIL, own.WIRE_THICK)


def _right(site: Site, own: Any) -> None:
    side = Side.RIGHT
    small.mouths(site, side, right.BAND, own.MOUTHS)
    small.irons(site, side, right.FACE, own.IRONS, own.IRON)
    small.nails(site, side, right.FACE, own.NAILS, own.NAIL, 261)
