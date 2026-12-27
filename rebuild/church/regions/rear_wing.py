"""The rear wing: its low and its upper part, three roofs and the back gable.

Each file of rear_wing/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.rear_wing import (
    corner,
    edges,
    gable,
    left,
    middle,
    paint,
    pipes,
    roofs,
    small,
    strip,
    walls,
    windows,
)
from rebuild.for_blender.site import Site
from rebuild.views import Side


def build(site: Site) -> None:
    lower = walls.build(site)
    strip.build(site)
    edges.build(site)
    gable.build(site)
    roofs.build(site)
    cement = corner.wedge(site, left.FACE)
    for side, wall in lower.items():
        paint.on_the_wall(site, wall, side, [cement] if side is Side.LEFT else [])
    for side, own, _ in walls.SIDES:
        openings = walls.OPENINGS[side]
        frames, _ = windows.build(site, side, own.FACE, openings.WINDOWS)
        paint.on_the_frames(site, frames, side)
        pipes.build(site, side, own.FACE, openings.PIPES, openings.ENDS, openings.HOLES)
    small.build(site, middle.FACE)
