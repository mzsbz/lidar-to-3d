"""All builders of the kit in one place, as a region calls them. Runs in Blender only.

A builder returns objects in a hierarchy of their own. The region gives the topmost one to
`hand_over` with its entry and its mark, and everything below comes along.
"""

from rebuild.church.kit.balconies import balcony
from rebuild.church.kit.doors import Leaf, Panel, Strip, door, leaf
from rebuild.church.kit.mouldings import Broken, moulding
from rebuild.church.kit.objects import Spot, hand_over
from rebuild.church.kit.relief import arc
from rebuild.church.kit.roofs import tiled_roof
from rebuild.church.kit.windows import (
    Bar,
    Disc,
    Frame,
    Plate,
    chords,
    diamonds,
    round_window,
    window,
)

# Each one needs a sample.
BUILDERS = (window, round_window, balcony, door, leaf, moulding, tiled_roof)

__all__ = [
    "BUILDERS",
    "Bar",
    "Broken",
    "Disc",
    "Frame",
    "Leaf",
    "Panel",
    "Plate",
    "Spot",
    "Strip",
    "arc",
    "balcony",
    "chords",
    "diamonds",
    "door",
    "hand_over",
    "leaf",
    "moulding",
    "round_window",
    "tiled_roof",
    "window",
]
