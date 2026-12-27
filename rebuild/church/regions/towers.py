"""Both towers.

Each file of towers/ builds some of them, from the measures of one tower after the other.
rebuild/README.md says what these scripts may do.
"""

from rebuild.church.towers import (
    belfry,
    bells,
    crown,
    irons,
    left,
    mouldings,
    right,
    shaft,
    vanes,
    wear,
    windows,
)
from rebuild.for_blender.site import Site


def build(site: Site) -> None:
    for tower in (left.MEASURES, right.MEASURES):
        shaft.build(site, tower)
        windows.build(site, tower)
        mouldings.build(site, tower)
        belfry.build(site, tower)
        bells.build(site, tower)
        crown.build(site, tower)
        irons.build(site, tower)
        vanes.build(site, tower)
        wear.build(site, tower)
