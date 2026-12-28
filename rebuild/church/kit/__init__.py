"""The materials and repeated parts that the church's regions share.

This file and the list of samples can be read without Blender. The rest runs in Blender only.
Nothing here reads a region.
"""

from enum import StrEnum
from typing import Any


class Material(StrEnum):
    """The names of the materials. Each gets a maker in materials.py and a sample."""

    RED_PLASTER = "red plaster"
    WHITE_PLASTER = "white plaster"
    BLUE_PLASTER = "blue plaster"
    LIGHT_BLUE_PLASTER = "light blue plaster"
    CREAM_PLASTER = "cream plaster"
    CEMENT = "cement"
    SANDSTONE = "sandstone"
    ROOF_TILE = "roof tile"
    PAINTED_WOOD = "painted wood"
    FLAKED_WOOD = "flaked wood"
    PAINTED_METAL = "painted metal"
    BLUE_METAL = "blue metal"
    RUSTY_METAL = "rusty metal"
    BARE_METAL = "bare metal"
    BRONZE = "bronze"
    CLEAR_GLASS = "clear glass"
    DARK_GLASS = "dark glass"
    LIGHT_GLASS = "light glass"
    COLOURED_GLASS = "coloured glass"
    ASPHALT = "asphalt"
    EARTH = "earth"
    GRASS = "grass"
    PAVING = "paving"


def material(name: str) -> Any:
    """The material of this name. The first call in a file makes it, the next ones return it."""
    from rebuild.church.kit import materials

    return materials.get(name)
