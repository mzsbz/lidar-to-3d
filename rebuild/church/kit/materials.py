"""How each material of the kit is made. Runs in Blender only."""

from collections.abc import Callable
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import Material, plaster
from rebuild.for_blender.site import RefusedError
from rebuild.tables import one_of

# By the names of kit.Material.
MAKERS: dict[str, Callable[[], Any]] = {
    Material.RED_PLASTER: lambda: plaster.make(plaster.RED),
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
