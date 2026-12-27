"""What lies on the long walls of the nave: their tones, their scored lines, and what was traced
from the scan. Runs in Blender only.

Entries 85, 86, 88 and 212 of the parts list, and the marks that belong to the walls (81 and 82),
to the bands at their foot (84) and to the narrow moulding (103).
"""

from collections.abc import Sequence
from typing import Any

from rebuild.church.kit import cracks, plaster, red_wall, traced, worn_plaster
from rebuild.church.kit.worn_plaster import Spot, Wash
from rebuild.church.nave import lines, right_tones
from rebuild.for_blender.nodes import srgb
from rebuild.for_blender.site import Site
from rebuild.views import Side

# Dust and dirt from the ground, on the blocks below the frames of the doors. As in plaster.Tint.
_FEET = (
    (9.12, 1.25, 0.25, 0.14, -0.6, -1.0, 0.7), (9.2, 1.70, 0.2, 0.2, 0.0, -0.1, 0.1),
    (26.32, 1.40, 0.3, 0.2, -1.0, -0.9, 0.9), (26.42, 1.62, 0.15, 0.14, -0.6, -0.3, 0.6),
    (26.30, 1.90, 0.3, 0.2, 0.0, 0.0, 0.1), (27.74, 1.40, 0.3, 0.16, -0.8, -1.0, 0.8),
    (27.84, 1.60, 0.14, 0.12, -0.6, -0.4, 0.6), (27.75, 1.90, 0.3, 0.25, 0.0, 0.0, 0.1),
)  # fmt: skip
_CELL = 0.05  # metres: 4 pixels of the nearest film camera, which has 80 for each metre


def on_the_right(site: Site, wall: Any, bands: Sequence[Any], string: Any) -> None:
    tints = [plaster.Tint(*values) for values in (*right_tones.TINTS, *red_wall.TINTS)]
    plaster.tint([wall, *bands], Side.RIGHT, tints)
    for thing in (wall, *bands):
        thing.data.materials[0] = worn_plaster.flaked()
    reach = right_tones.ORANGE_REACH
    spots = [Spot(y, z, reach, reach, share) for y, z, share in right_tones.ORANGE]
    worn_plaster.orange([wall, *bands], Side.RIGHT, spots)
    worn_plaster.ochre([wall], Side.RIGHT, [Spot(*values) for values in right_tones.OCHRE])
    washes = [Wash(*values) for values in right_tones.WASHES]
    worn_plaster.wash([wall, *bands], Side.RIGHT, washes)
    lines.on_the_right_wall(site, wall)
    things = [wall, *bands, string]
    walls = {82: [wall], 84: bands, 103: [string]}
    traced.put(site, things, ["nave-right"], walls, plaster.crack(), _CELL)


def openings_on_the_right(
    site: Site,
    frames: Sequence[Any],
    slabs: Sequence[Any],
    ring: Any,
    doors: Sequence[Any],
    feet: Sequence[Any],
    leaves: Sequence[Any],
) -> None:
    """What wear left on the white frames, the slabs of the balconies, and the doors with the blocks
    at their feet."""
    plaster.tint(feet, Side.RIGHT, [plaster.Tint(*values) for values in _FEET])
    white = {91: frames, 93: slabs, 96: [*doors, *feet], 102: [ring]}
    things = [thing for some in white.values() for thing in some]
    for thing in things:
        thing.data.materials[0] = worn_plaster.worn_white()
    chips = [Spot(*values) for values in right_tones.CHIPS]
    worn_plaster.chip([*doors, *feet], Side.RIGHT, chips)
    traced.put(site, things, ["nave-right-frames"], white, plaster.crack(plaster.WHITE))
    dark = cracks.material("Joint in painted wood", srgb(128, 112, 102))
    traced.put(site, leaves, ["nave-right-doors"], {97: leaves}, dark)
