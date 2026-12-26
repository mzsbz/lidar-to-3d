"""Asphalt, earth and grass, as they look from a few metres. Runs in Blender only.

Where each colour comes from:

- asphalt: the forecourt to the right of the steps, x 5 to 8 and y -8.5 to -6.5
- earth: the bare end of the lawn on the right, x 14.8 to 16.8 and y 41.6 to 43.2
- grass: the same lawn, x 15.0 to 17.5 and y 36.5 to 39.0

Every stone, tuft and blade is invented. Blades that stand up belong to the region.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import srgb


def asphalt() -> Any:
    """Worn to its stones, with thin red dust in broad drifts."""
    result = bpy.data.materials.new("Asphalt")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(1.3, 502, 8, 0.62)
    mottle = s.clouds(14, 503, 6, 0.64)
    stones = s.clouds(60, 504, 4, 0.66)
    grain = s.clouds(260, 505, 2, 0.5)
    drift = s.total(s.clouds(0.35, 501, 3, 0.5), s.times(patch, 0.7))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(144, 137, 135), srgb(121, 114, 112))
    dust = s.total(s.clouds(0.6, 506, 8, 0.62, warp=0.4), s.times(mottle, 0.3))
    colour = s.veil(colour, srgb(162, 145, 134), dust, 0.0, 3.0, 0.4)
    colour = s.shaken(colour, s.times(mottle, 0.055), s.times(stones, 0.09), s.times(grain, 0.03))
    # Single light stones, and holes where one is missing.
    colour = n.mix(s.times(n.step(stones, 2.2, 2.7), 0.55), colour, srgb(196, 188, 178))
    colour = s.scale(colour, n.step(stones, -2.1, -2.8, 1.0, 0.68))
    height = s.total(s.times(patch, 0.0015), s.times(stones, 0.0003), s.times(grain, 0.00005))
    n.finish(colour, 0.95, n.bump(height, 1.0), Specular_IOR_Level=0.2)
    return result


def earth() -> Any:
    """Trodden red earth, dry on top."""
    result = bpy.data.materials.new("Earth")
    s = Patterns(result)
    patch, crumbs, colour = _soil(s)
    n = s.n
    height = s.total(s.times(patch, 0.005), s.times(crumbs, 0.0006))
    n.finish(colour, 0.97, n.bump(height, 1.0), Specular_IOR_Level=0.1)
    return result


def grass() -> Any:
    """Short, patchy grass: green, dry, and earth between."""
    result = bpy.data.materials.new("Grass")
    s = Patterns(result)
    n = s.n
    patch, crumbs, colour = _soil(s)
    tufts = s.clouds(9, 542, 6, 0.62)
    blades = s.clouds(120, 543, 4, 0.66, warp=0.8)
    grown = s.total(s.clouds(0.7, 541, 5, 0.55), s.times(tufts, 0.5), s.times(blades, 0.2))
    green = s.total(s.clouds(0.9, 544, 5, 0.55), s.times(tufts, 0.5))
    leaf = n.mix(n.step(green, -1.8, 1.8), srgb(183, 173, 139), srgb(150, 152, 113))
    leaf = s.shaken(leaf, s.times(tufts, 0.055), s.times(blades, 0.1))
    cover = n.step(grown, -2.6, 1.0, 0.55, 0.97)
    # Dry stalks lie on the earth between.
    colour = n.mix(cover, n.mix(0.55, colour, srgb(182, 172, 140)), leaf)
    height = s.total(
        s.times(patch, 0.004),
        s.times(crumbs, 0.0008),
        s.times(s.times(tufts, cover), 0.004),
        s.times(s.times(blades, cover), 0.0015),
    )
    n.finish(colour, 0.95, n.bump(height, 1.0), Specular_IOR_Level=0.1)
    return result


def _soil(s: Patterns) -> tuple[Any, Any, Any]:
    """Clouds of decimetres, crumbs, and the colour of earth."""
    n = s.n
    patch = s.clouds(1.8, 522, 8, 0.62)
    crumbs = s.clouds(55, 523, 6, 0.7)
    drift = s.total(s.clouds(0.5, 521, 3, 0.5), s.times(patch, 0.8))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(212, 175, 149), srgb(192, 151, 125))
    dry = s.total(s.clouds(3.3, 524, 6, 0.58), s.times(crumbs, 0.2))
    colour = s.veil(colour, srgb(208, 186, 170), dry, -0.6, 3.0, 0.55)
    colour = s.shaken(colour, s.times(patch, 0.02), s.times(crumbs, 0.055))
    return patch, crumbs, colour
