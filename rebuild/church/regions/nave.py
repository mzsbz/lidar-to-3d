"""The nave: both long sides, the large roof and the back wall above the rear wing.

Each file of nave/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.nave import back, roof, top, walls
from rebuild.for_blender.site import Site


def build(site: Site) -> None:
    walls.build(site)
    back.build(site)
    top.build(site)
    roof.build(site)
