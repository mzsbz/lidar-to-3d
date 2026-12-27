"""The rear wing: its low and its upper part, three roofs and the back gable.

Each file of rear_wing/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.rear_wing import edges, gable, roofs, walls
from rebuild.for_blender.site import Site


def build(site: Site) -> None:
    walls.build(site)
    edges.build(site)
    gable.build(site)
    roofs.build(site)
