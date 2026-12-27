"""The large cornices. Runs in Blender only.

Entry 47 of the parts list. Each goes around all four sides of its tower: towards the nave it
returns over the front wall.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church import kit
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Pair
from rebuild.church.towers.measures import ROUND, Cornice, Measures, Uneven
from rebuild.church.towers.walls import ends, run
from rebuild.for_blender.site import Site
from rebuild.views import Side

_EVERY = 0.2  # metres from one section to the next
_DEEP = 0.42  # how far its top reaches inwards, below the bell chamber
_CLEAR = 0.46  # from a corner to the next section, so that the mitre has room for that


def build(site: Site, tower: Measures) -> None:
    cornice = tower.cornice
    walls = Uneven(tower.shared.shaft, tower.shaft.frieze)
    # The frieze is as it is just below the cornice.
    height = min(z for places in cornice.foot.values() for _, z in places) - 0.05
    places = {}
    for side in ROUND:
        start, stop = (float(end[0]) for end in ends(walls, side, np.array([height])))
        count = round((stop - start - 2 * _CLEAR) / _EVERY) + 1
        places[side] = np.linspace(start + _CLEAR, stop - _CLEAR, count).tolist()
    shape = run("Cornice", walls, height, places, lambda side, x: _section(cornice, side, x))
    thing = made(shape, kit.Material.WHITE_PLASTER)
    site.add(thing, f"Large cornice of the {tower.name} tower", entry=47, seen="seen")


def _section(cornice: Cornice, side: Side, x: float) -> Sequence[Pair]:
    """Its outline there: how far it stands out from the frieze, and up."""
    places, heights = zip(*cornice.foot[side], strict=True)
    foot = float(np.interp(x, places, heights))
    further = higher = 0.0
    if side in cornice.lip:
        at, outs, ups = zip(*cornice.lip[side], strict=True)
        further, higher = (float(np.interp(x, at, row)) / 1000 for row in (outs, ups))
    # What the lip strays by, the upright face below it does not.
    under = [
        (out + float(np.interp(out, (0.31, 0.39), (0, further))),
         foot + up + float(np.interp(out, (0.31, 0.40), (0, higher))))
        for out, up in cornice.profile
    ]  # fmt: skip
    out, up = under[-1]
    # The mortar on top is not built yet. Its body reaches into the bell chamber.
    top = [(out - 0.005, up + 0.005), (-_DEEP, foot + 0.50), (-_DEEP, foot + 0.35)]
    return [(-0.05, foot), *under, *top, (-0.05, foot + 0.35)]
