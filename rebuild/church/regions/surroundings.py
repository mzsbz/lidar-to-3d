"""The surroundings: the ground up to its clean edge, the raised paths with their railings, the
grass, and what stands behind the church.

Each file of surroundings/ builds some of it. rebuild/README.md says what these scripts may do.
"""

from rebuild.church.surroundings import behind, grass, paths, railings, soil
from rebuild.church.surroundings.levels import Ground
from rebuild.for_blender.site import Site


def build(site: Site) -> None:
    ground = Ground(site.heights("ground"))
    soil.build(site, ground)
    paths.build(site, ground)
    behind.build(site, ground)
    railings.build(site)
    grass.weeds(site)
