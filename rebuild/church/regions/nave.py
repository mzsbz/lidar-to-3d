"""The nave: both long sides, the large roof and the back wall above the rear wing.

Each file of nave/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.nave import (
    back,
    doors,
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


def build(site: Site) -> None:
    long_walls = walls.build(site)
    back.build(site)
    strings = top.build(site)
    roof.build(site)
    _right(site)
    paint.on_the_right(site, *long_walls[Side.RIGHT], strings[Side.RIGHT])


def _right(site: Site) -> None:
    """Everything in the openings of the right wall, and the small things on it."""
    side, own = Side.RIGHT, right_openings
    frames, _, slabs = windows.build(site, side, own.WINDOWS, own.SLAB)
    ring = windows.round_window(site, side, own.ROUND_WINDOW)
    door_frames, feet, leaves = doors.build(site, side, own.DOORS)
    paint.openings_on_the_right(site, frames, slabs, ring, door_frames, feet, leaves)
    doors.bolt(site, side, own.DOORS[0])
    small.mouths(site, side, right.BAND, own.MOUTHS)
    small.irons(site, side, right.FACE, own.IRONS, own.IRON)
    small.nails(site, side, right.FACE, own.NAILS)
    small.hooks(site, side, own.HOOKS, own.WINDOWS)
