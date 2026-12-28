"""The rear wing: its low and its upper part, three roofs and the back gable.

Each file of rear_wing/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.rear_wing import (
    corner,
    cross,
    edges,
    gable,
    left,
    middle,
    paint,
    pipes,
    roofs,
    round_window,
    small,
    strip,
    upper_pipes,
    upper_windows,
    walls,
    windows,
)
from rebuild.for_blender.site import Site
from rebuild.views import Side


def build(site: Site) -> None:
    lower, upper = walls.build(site)
    strip.build(site)
    edges.build(site)
    gable.build(site)
    cross.build(site)
    round_window.build(site, middle.FACE)
    roofs.build(site)
    cement = corner.wedge(site, left.FACE)
    for side, wall in lower.items():
        paint.on_the_wall(site, wall, side, [cement] if side is Side.LEFT else [])
    for side, wall in upper.items():
        paint.on_the_upper_wall(site, wall, side)
    for side, own, _ in walls.SIDES:
        openings = walls.OPENINGS[side]
        frames, _ = windows.build(site, side, own.FACE, openings.WINDOWS)
        paint.on_the_frames(site, frames, side)
        pipes.build(site, side, own.FACE, openings.PIPES, openings.ENDS, openings.HOLES)
        upper_windows.build(site, side, own.UPPER_FACE)
        upper_pipes.build(site, side, own.UPPER_FACE)
    small.build(site, middle.FACE)
