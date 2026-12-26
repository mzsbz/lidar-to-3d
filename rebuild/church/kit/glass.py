"""Clear and coloured panes. Runs in Blender only.

The church has no inside, so nothing could be seen through a pane. Both kinds are therefore dark
bodies with a smooth, slightly wavy skin that mirrors the sky, which is what a window looks like by
day from outside.

Where each colour comes from:

- clear glass: the lower panes of the middle window of the front
- coloured glass: the fan at the top of the same window

The waves and the dust are invented.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import Colour, srgb


def clear() -> Any:
    return _pane("Clear glass", srgb(60, 70, 84), srgb(76, 90, 92), 401)


def coloured() -> Any:
    """Violet, as in the fans of the front."""
    return _pane("Coloured glass", srgb(64, 53, 98), srgb(74, 66, 132), 421)


def _pane(name: str, dark: Colour, light: Colour, seed: int) -> Any:
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    depth = s.total(s.clouds(1.6, seed, 4, 0.5), s.times(s.clouds(7, seed + 1, 4, 0.55), 0.4))
    colour = n.mix(n.step(depth, -1.8, 1.8), dark, light)
    dust = s.total(s.clouds(3, seed + 2, 5, 0.55), s.times(s.clouds(60, seed + 3, 3, 0.6), 0.12))
    colour = s.veil(colour, srgb(150, 146, 138), dust, 0.0, 3.4, 0.22)
    rough = n.step(dust, -1.0, 3.0, 0.06, 0.3)
    wave = n.bump(s.clouds(3, seed + 4, 1, 0.4), 0.0005)
    n.finish(colour, rough, wave, IOR=1.52, Specular_IOR_Level=0.6)
    return result
