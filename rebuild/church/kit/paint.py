"""Painted wood and painted metal, both white and slightly aged. Runs in Blender only.

Where each colour comes from:

- painted wood: the side door near the right tower, y 7.95 to 8.95 and z 2.55 to 4.1. It is in the
  shade there, and its blue cast was taken out by comparing it with the front windows in the sun.
  The main door has the same paint, as the user decided.
- painted metal: the railing of the ramp beside the right tower, and those on the steps in the sun

Every single spot, crack and chip is invented, since the scan shows some, but too few to copy.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import srgb


def wood() -> Any:
    """Smooth old paint. Thin cracks run up and down, and a few flakes are off."""
    result = bpy.data.materials.new("Painted wood")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(1.6, 202, 6, 0.58)
    mottle = s.clouds(19, 203, 6, 0.64)
    fibre = s.clouds(1, 204, 4, 0.6, (120, 120, 3.5))  # the wood shows through the paint
    drift = s.total(s.clouds(0.5, 201, 3, 0.5), s.times(patch, 0.6))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(229, 227, 220), srgb(216, 214, 208))
    run = s.total(s.clouds(1, 205, 6, 0.6, (11, 11, 0.6)), s.times(patch, 0.5))
    colour = s.veil(colour, srgb(194, 188, 178), run, 0.4, 3.2, 0.45)
    colour = s.shaken(colour, s.times(mottle, 0.008), s.times(fibre, 0.006))
    # Hair cracks along the wood, only in places.
    where = s.clouds(1.3, 206, 5, 0.6, (1, 1, 0.6))
    hair = n.math("ABSOLUTE", s.clouds(1, 207, 3, 0.55, (17, 17, 0.5)))
    hair = s.times(n.step(hair, 0.05, 0.0), n.step(where, 0.7, 1.7))
    colour = n.mix(s.times(hair, 0.45), colour, srgb(150, 142, 132))
    # Flakes, long along the wood.
    off = s.total(
        s.clouds(1, 208, 7, 0.68, (24, 24, 7), warp=0.3), s.times(where, 0.75), s.times(fibre, 0.25)
    )
    off = n.step(off, 3.25, 3.7)
    bare = n.mix(n.step(fibre, -1.5, 1.5), srgb(170, 160, 149), srgb(132, 122, 112))
    colour = n.mix(s.times(off, 0.9), colour, bare)
    height = s.total(
        s.times(patch, 0.0004),
        s.times(fibre, 0.00005),
        s.times(off, -0.0005),
        s.times(hair, -0.0003),
    )
    rough = n.mix(off, (0.5, 0.5, 0.5), (0.9, 0.9, 0.9))
    n.finish(colour, rough, n.bump(height, 1.0), Specular_IOR_Level=0.35)
    return result


def metal() -> Any:
    """White paint on iron, with grime, and brown rust where it has chipped."""
    result = bpy.data.materials.new("Painted metal")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(3.1, 222, 6, 0.6)
    mottle = s.clouds(38, 223, 6, 0.66)
    grain = s.clouds(260, 224, 2, 0.5)
    drift = s.total(s.clouds(0.9, 221, 3, 0.5), s.times(patch, 0.7))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(218, 215, 208), srgb(192, 188, 180))
    grime = s.total(s.clouds(9, 225, 7, 0.64), s.times(patch, 0.5))
    colour = s.veil(colour, srgb(150, 140, 129), grime, 0.2, 2.8, 0.55)
    chip = s.total(s.clouds(30, 226, 5, 0.62, warp=0.3), s.times(patch, 0.8))
    # Rust runs a little out of every chip.
    colour = s.veil(colour, srgb(170, 138, 115), chip, 1.6, 3.2, 0.4)
    off = n.step(chip, 2.8, 3.15)
    rust = n.mix(n.step(grain, -1.5, 1.5), srgb(122, 88, 69), srgb(92, 71, 61))
    colour = n.mix(s.times(off, 0.9), colour, rust)
    height = s.total(s.times(mottle, 0.00012), s.times(off, -0.0004), s.times(grain, 0.00003))
    rough = n.mix(off, (0.45, 0.45, 0.45), (0.9, 0.9, 0.9))
    n.finish(colour, rough, n.bump(height, 1.0), Specular_IOR_Level=0.4)
    return result
