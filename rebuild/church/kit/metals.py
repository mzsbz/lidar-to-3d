"""Bare iron and bronze. Runs in Blender only.

Where each colour comes from:

- bare metal: the diagonal bars of the round window in the right nave wall
- bronze: the front bell of the left tower. It hangs in the shade, so all that is sure is that it is
  dark and brown.

The rust on the iron and the green of the bronze are invented.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import srgb


def bare() -> Any:
    """Old iron or lead, dull and grey, and a little brown."""
    result = bpy.data.materials.new("Bare metal")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(6, 301, 6, 0.6)
    mottle = s.clouds(55, 302, 6, 0.66)
    grain = s.clouds(300, 303, 2, 0.5)
    colour = n.mix(n.step(patch, -2.0, 2.0), srgb(122, 118, 114), srgb(98, 93, 90))
    rust = s.total(patch, s.times(mottle, 0.6))
    colour = s.veil(colour, srgb(112, 86, 72), rust, 0.4, 3.0, 0.45)
    colour = s.shaken(colour, s.times(mottle, 0.05), s.times(grain, 0.04))
    height = s.total(s.times(mottle, 0.00008), s.times(grain, 0.00002))
    n.finish(colour, 0.62, n.bump(height, 1.0), Metallic=0.45, Specular_IOR_Level=0.4)
    return result


def bronze() -> Any:
    """A bell that was never polished: brown, nearly black below, with a thin green veil."""
    result = bpy.data.materials.new("Bronze")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(7, 321, 6, 0.6)
    mottle = s.clouds(48, 322, 6, 0.64)
    grain = s.clouds(280, 323, 2, 0.5)
    colour = n.mix(n.step(patch, -2.0, 2.0), srgb(112, 93, 72), srgb(84, 69, 55))
    run = s.total(s.clouds(1, 324, 6, 0.62, (22, 22, 2.5)), s.times(patch, 0.4))
    colour = s.veil(colour, srgb(100, 106, 88), run, 0.5, 3.0, 0.4)
    dark = s.total(s.clouds(13, 325, 7, 0.64), s.times(mottle, 0.4))
    colour = s.veil(colour, srgb(60, 51, 46), dark, 0.0, 2.8, 0.6)
    colour = s.shaken(colour, s.times(mottle, 0.04), s.times(grain, 0.03))
    rough = n.step(s.total(run, mottle), -2.5, 2.5, 0.38, 0.62)
    height = s.total(s.times(patch, 0.0003), s.times(mottle, 0.00004))
    n.finish(colour, rough, n.bump(height, 1.0), Metallic=0.75, Specular_IOR_Level=0.5)
    return result
