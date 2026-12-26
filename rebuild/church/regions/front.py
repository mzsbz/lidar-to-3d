"""The front: the wall between the towers, curved gable, clock, cross, windows, door and steps.

Each file of front/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.front import clock, cross, gable, moulding, steps, wall
from rebuild.for_blender.site import Site


def build(site: Site) -> None:
    wall.build(site)
    gable.build(site)
    moulding.build(site)
    clock.build(site)
    cross.build(site)
    steps.build(site)
