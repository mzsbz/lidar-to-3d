"""What lies on the walls of the rear wing: their tones, their scored lines, and what was traced
from the scan. Runs in Blender only.

Entries 159 to 161, 204, 214 and 266 of the parts list, and the marks that belong to the walls (119
to 121) and to the frames of the windows (128).
"""

from collections.abc import Sequence
from types import ModuleType
from typing import Any

from rebuild.church.kit import plaster, traced, worn_plaster
from rebuild.church.kit.worn_plaster import Spot, Wash
from rebuild.church.rear_wing import back_tones, left_tones, lines, right_tones, upper_tones
from rebuild.for_blender.site import Site
from rebuild.views import Side

# How long the faces at the edge of a mark are, in metres. No film camera has more than 62 pixels
# for each metre here.
_CELL = 0.05
_FINE = 0.035  # on the frames, whose marks are small
_TONES: dict[Side, ModuleType] = {
    Side.LEFT: left_tones,
    Side.RIGHT: right_tones,
    Side.BACK: back_tones,
}
_PAINTS = {
    Side.LEFT: worn_plaster.splashed,
    Side.RIGHT: worn_plaster.rolled,
    Side.BACK: worn_plaster.shaded,
}
# The patch of strong orange right below the border of the net of cracks.
_ORANGE = (
    Spot(8.18, 4.00, 0.10, 0.07, 1), Spot(8.33, 4.06, 0.11, 0.07, 1),
    Spot(8.50, 4.09, 0.11, 0.07, 1), Spot(7.85, 3.88, 0.12, 0.05, 0.8),
)  # fmt: skip
_ENTRIES = {Side.LEFT: 119, Side.RIGHT: 119, Side.BACK: 120}


def on_the_wall(site: Site, wall: Any, side: Side, beside: Sequence[Any] = ()) -> None:
    """`beside` are things that some of the marks go over as well."""
    own = _TONES[side]
    tints = [*own.TINTS, *own.HIDDEN_TINTS]
    plaster.tint([wall], side, [plaster.Tint(*values) for values in tints])
    wall.data.materials[0] = _PAINTS[side]()
    worn_plaster.wash([wall], side, [Wash(*values) for values in own.WASHES])
    orange = [*own.ORANGE, *own.HIDDEN_ORANGE]
    reach = own.ORANGE_REACH
    spots = [Spot(y, z, reach, reach, share) for y, z, share in orange]
    worn_plaster.orange([wall], side, [*spots, *_ORANGE] if side is Side.BACK else spots)
    if side is not Side.BACK:  # it has no scored lines
        lines.on_the_wall(site, wall, side)
    marks = [f"rear-wing-{side}"]
    things = [wall, *beside]
    traced.put(site, things, marks, {_ENTRIES[side]: [wall]}, plaster.crack(), _CELL, whole=(161,))


def on_the_upper_wall(site: Site, wall: Any, side: Side) -> None:
    """It has the paint of the low wall below it."""
    reach = upper_tones.REACH
    tints = [*upper_tones.TINTS[side], *upper_tones.HIDDEN_TINTS[side]]
    spots = [plaster.Tint(y, z, reach, reach, *tone) for y, z, *tone in tints]
    plaster.tint([wall], side, spots)
    wall.data.materials[0] = _PAINTS[side]()
    traced.put(site, [wall], [f"rear-wing-{side}-upper"], {121: [wall]}, plaster.crack(), _CELL)


def on_the_frames(site: Site, frames: Sequence[Any], side: Side) -> None:
    """The boards lost their paint where they stand on the strip, and are cracked."""
    for frame in frames:
        frame.data.materials[0] = worn_plaster.worn_white()
    marks = [f"rear-wing-{side}-frames"]
    traced.put(site, frames, marks, {128: frames}, plaster.crack(plaster.WHITE), _FINE)
