"""What lies on the long walls of the nave: their tones, their scored lines, and what was traced
from the scan. Runs in Blender only.

Entries 85, 86, 88 and 212 of the parts list, and the marks that belong to the walls (81 and 82),
to the bands at their foot (84), to the narrow moulding (103), and to what fills the openings.
"""

from collections.abc import Sequence
from typing import Any

from rebuild.church.kit import cracks, plaster, red_wall, traced, worn_plaster
from rebuild.church.kit.worn_plaster import Spot, Wash
from rebuild.church.nave import left_tones, lines, right_tones
from rebuild.for_blender.nodes import srgb
from rebuild.for_blender.site import Site
from rebuild.views import Side

# Dust and dirt from the ground, on the blocks below the frames of the doors. As in plaster.Tint.
_FEET = {
    Side.RIGHT: (
        (9.12, 1.25, 0.25, 0.14, -0.6, -1.0, 0.7), (9.2, 1.70, 0.2, 0.2, 0.0, -0.1, 0.1),
        (26.32, 1.40, 0.3, 0.2, -1.0, -0.9, 0.9), (26.42, 1.62, 0.15, 0.14, -0.6, -0.3, 0.6),
        (26.30, 1.90, 0.3, 0.2, 0.0, 0.0, 0.1), (27.74, 1.40, 0.3, 0.16, -0.8, -1.0, 0.8),
        (27.84, 1.60, 0.14, 0.12, -0.6, -0.4, 0.6), (27.75, 1.90, 0.3, 0.25, 0.0, 0.0, 0.1),
    ),
    Side.LEFT: (
        (7.81, 1.44, 0.2, 0.10, -0.2, -0.5, 0.3), (7.81, 1.75, 0.25, 0.25, 0.0, 0.0, 0.0),
        (9.28, 1.47, 0.2, 0.10, -0.2, -0.5, 0.3), (9.28, 1.75, 0.25, 0.25, 0.0, 0.0, 0.0),
        (26.31, 1.50, 0.3, 0.10, -0.6, -0.8, 0.7), (26.22, 1.65, 0.14, 0.12, -0.4, -0.4, 0.5),
        (26.42, 1.62, 0.12, 0.10, -0.4, -0.3, 0.4), (26.31, 1.92, 0.3, 0.22, 0.0, 0.0, 0.1),
        (27.74, 1.50, 0.3, 0.10, -0.6, -0.9, 0.8), (27.67, 1.68, 0.12, 0.14, -0.4, -0.6, 0.7),
        (27.82, 1.66, 0.10, 0.12, -0.3, -0.5, 0.6), (27.75, 1.95, 0.3, 0.2, 0.0, 0.0, 0.1),
    ),
}  # fmt: skip
# The slab of the doorstep on the left takes less light than its base.
_STEP = ((8.7, 1.40, 2.0, 0.04, 0.9, -0.35, 0.0), (8.6, 1.28, 2.0, 0.05, 0.0, 0.0, 0.1))
_CELL = 0.05  # metres: 4 pixels of the nearest film camera, which has 80 for each metre


def on_the_left(site: Site, wall: Any, bands: Sequence[Any], string: Any) -> None:
    own = left_tones
    tints = [*own.TINTS, *own.HIDDEN_TINTS]
    _tone(Side.LEFT, wall, bands, tints, [*own.ORANGE, *own.HIDDEN_ORANGE], own)
    lines.on_the_left_wall(site, wall)
    walls = {81: [wall], 84: bands, 103: [string]}
    traced.put(site, [wall, *bands, string], ["nave-left"], walls, plaster.crack(), _CELL)


def on_the_right(site: Site, wall: Any, bands: Sequence[Any], string: Any) -> None:
    own = right_tones
    _tone(Side.RIGHT, wall, bands, [*own.TINTS, *red_wall.TINTS], own.ORANGE, own)
    lines.on_the_right_wall(site, wall)
    walls = {82: [wall], 84: bands, 103: [string]}
    traced.put(site, [wall, *bands, string], ["nave-right"], walls, plaster.crack(), _CELL)


def _tone(
    side: Side,
    wall: Any,
    bands: Sequence[Any],
    tints: Sequence[Sequence[float]],
    orange: Sequence[tuple[float, float, float]],
    own: Any,
) -> None:
    red = [wall, *bands]
    plaster.tint(red, side, [plaster.Tint(*values) for values in tints])
    for thing in red:
        thing.data.materials[0] = worn_plaster.flaked()
    reach = own.ORANGE_REACH
    spots = [Spot(y, z, reach, reach, share) for y, z, share in orange]
    worn_plaster.orange(red, side, spots)
    worn_plaster.ochre([wall], side, [Spot(*values) for values in own.OCHRE])
    worn_plaster.wash(red, side, [Wash(*values) for values in own.WASHES])


def openings(
    site: Site,
    side: Side,
    *,
    frames: Sequence[Any],
    slabs: Sequence[Any],
    ring: Any,
    doors: Sequence[Any],
    feet: Sequence[Any],
    leaves: Sequence[Any],
    steps: Sequence[Any],
) -> None:
    """What wear left on the white frames, the slabs of the balconies, the doors with the blocks at
    their feet, and the doorsteps."""
    plaster.tint(feet, side, [plaster.Tint(*values) for values in _FEET[side]])
    white = {91: frames, 93: slabs, 96: [*doors, *feet], 102: [ring]}
    things = [thing for some in white.values() for thing in some]
    for thing in things:
        thing.data.materials[0] = worn_plaster.worn_white()
    own = left_tones if side is Side.LEFT else right_tones
    chips = [Spot(*values) for values in own.CHIPS]
    worn_plaster.chip([*doors, *feet], side, chips)
    traced.put(site, things, [f"nave-{side}-frames"], white, plaster.crack(plaster.WHITE))
    plaster.tint(steps, side, [plaster.Tint(*values) for values in _STEP])
    for step in steps:
        step.data.materials[0] = worn_plaster.bare()
    dark = cracks.material("Joint in painted wood", srgb(128, 112, 102))
    traced.put(site, leaves, [f"nave-{side}-doors"], {97: leaves}, dark)
