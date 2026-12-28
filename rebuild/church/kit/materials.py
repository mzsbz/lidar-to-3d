"""How each material of the kit is made. Runs in Blender only."""

from collections.abc import Callable
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import Material, glass, ground, metals, paint, plaster, stone
from rebuild.for_blender.site import RefusedError
from rebuild.tables import one_of

# By the names of kit.Material.
MAKERS: dict[str, Callable[[], Any]] = {
    Material.RED_PLASTER: lambda: plaster.make(plaster.RED),
    Material.WHITE_PLASTER: lambda: plaster.make(plaster.WHITE),
    Material.BLUE_PLASTER: lambda: plaster.make(plaster.BLUE),
    Material.LIGHT_BLUE_PLASTER: lambda: plaster.make(plaster.LIGHT_BLUE),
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
    Material.LIGHT_GLASS: glass.light,
    Material.COLOURED_GLASS: glass.coloured,
    Material.ASPHALT: ground.asphalt,
    Material.EARTH: ground.earth,
    Material.GRASS: ground.grass,
    Material.PAVING: ground.paving,
}


def get(name: str) -> Any:
    """Make it, or find it if the file has it already."""
    if name not in MAKERS:
        raise RefusedError(f"the kit has no material '{name}'. It has to be {one_of(MAKERS)}")
    made = bpy.data.materials.get(name)
    if made is None:
        made = MAKERS[name]()
        made.name = name
    return made
