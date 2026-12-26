"""The front: the wall between the towers, curved gable, clock, cross, windows, door and steps.

Each file of front/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.front import wall
from rebuild.for_blender.site import Site


def build(site: Site) -> None:
    wall.build(site)
