"""How each material of the kit is made. Runs in Blender only."""

from collections.abc import Callable
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import Material, glass, ground, metals, paint, plaster, stone
from rebuild.for_blender.nodes import Nodes, srgb
from rebuild.for_blender.site import RefusedError
from rebuild.tables import one_of

# Stands for white plaster until the kit has it. It is no material of the church.
WHITE = "plain white"


def _plain_white() -> Any:
    result = bpy.data.materials.new(WHITE)
    Nodes(result).finish(srgb(222, 220, 214), 0.9)
    return result


# By the names of kit.Material.
MAKERS: dict[str, Callable[[], Any]] = {
    Material.RED_PLASTER: lambda: plaster.make(plaster.RED),
    Material.WHITE_PLASTER: lambda: plaster.make(plaster.WHITE),
    Material.BLUE_PLASTER: lambda: plaster.make(plaster.BLUE),
    Material.CREAM_PLASTER: lambda: plaster.make(plaster.CREAM),
    Material.CEMENT: stone.cement,
    Material.SANDSTONE: stone.sandstone,
    Material.ROOF_TILE: stone.tile,
    Material.PAINTED_WOOD: paint.wood,
    Material.FLAKED_WOOD: paint.flaked_wood,
    Material.PAINTED_METAL: paint.metal,
    Material.BLUE_METAL: paint.blue_metal,
    Material.RUSTY_METAL: paint.rusty_metal,
    Material.BARE_METAL: metals.bare,
    Material.BRONZE: metals.bronze,
    Material.CLEAR_GLASS: glass.clear,
    Material.DARK_GLASS: glass.dark,
    Material.COLOURED_GLASS: glass.coloured,
    Material.ASPHALT: ground.asphalt,
    Material.EARTH: ground.earth,
    Material.GRASS: ground.grass,
    WHITE: _plain_white,
}


def get(name: str) -> Any:
    """Make it, or find it if the file has it already."""
    if name not in MAKERS:
        there_are = f"It has to be {one_of(MAKERS)}" if MAKERS else "It has none yet"
        raise RefusedError(f"the kit has no material '{name}'. {there_are}")
    made = bpy.data.materials.get(name)
    if made is None:
        made = MAKERS[name]()
        made.name = name
    return made
