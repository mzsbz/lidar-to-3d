"""Painted wood and painted metal, all slightly aged. Runs in Blender only.

Where each colour comes from:

- painted wood: the side door near the right tower, y 7.95 to 8.95 and z 2.55 to 4.1. It is in the
  shade there, and its blue cast was taken out by comparing it with the front windows in the sun.
  The main door has the same paint, as the user decided.
- painted metal: the railing of the ramp beside the right tower, and those on the steps in the sun
- blue metal: the post of the handrail on the left stairs, 59, 62, 146 beside steps of 222, 217,
  225 in the same light, and the bar of the cross on the gable, 88, 92, 168
- rusty metal: the flat handrail of the third window of the right nave wall, 131, 128, 140 beside a
  frame of 199, 214, 248. Its bars are too thin to tell, because a thin thing takes the colour of
  what is behind it in the scan. Where the rust lies is invented

At the foot of a door the paint has dust and large brown flakes, as on the rear side door on the
right. Every single spot, crack and chip is invented: the scan shows some, but too few to copy.
"""

from dataclasses import dataclass
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import Colour, srgb

# What the worn leaf of a door stores at its corners: 1 m less their height above its foot.
FOOT = "foot"


def wood() -> Any:
    """Smooth old paint. Thin cracks run up and down, and a few flakes are off.

    A worn door stores `foot`, which goes from 1 at its foot down to 0 one metre up. Where it is
    missing, nothing is worn by rain and dust from the ground.
    """
    result = bpy.data.materials.new("Painted wood")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(1.6, 202, 6, 0.58)
    mottle = s.clouds(19, 203, 6, 0.64)
    fibre = s.clouds(1, 204, 4, 0.6, (120, 120, 3.5))  # the wood shows through the paint
    drift = s.total(s.clouds(0.5, 201, 3, 0.5), s.times(patch, 0.6))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(229, 227, 220), srgb(216, 214, 208))
    run = s.total(s.clouds(1, 205, 6, 0.6, (11, 11, 0.6)), s.times(patch, 0.5))
    colour = s.veil(colour, srgb(194, 188, 178), run, 0.4, 3.2, 0.3)
    foot = n.attribute(FOOT)
    dust = s.total(foot, s.times(patch, 0.05), s.times(mottle, 0.02))
    colour = s.veil(colour, srgb(188, 171, 146), dust, 0.62, 1.03, 0.55)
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
    # Larger ones where the rain splashes up from the ground, but fewer on the last board.
    wet = s.times(n.step(foot, 0.55, 0.8), n.step(foot, 0.84, 0.92, 1.0, 0.3))
    peeled = s.total(s.clouds(1, 209, 6, 0.62, (9, 9, 7), warp=0.2), s.times(fibre, 0.05))
    peeled = n.step(s.total(peeled, s.times(wet, 2.4)), 3.1, 3.3)
    off = n.step(off, 3.35, 3.8)
    bare = n.mix(n.step(fibre, -1.5, 1.5), srgb(170, 160, 149), srgb(132, 122, 112))
    colour = n.mix(s.times(off, 0.9), colour, bare)
    brown = n.mix(n.step(mottle, -1.5, 1.5), srgb(172, 146, 126), srgb(146, 119, 101))
    colour = n.mix(s.times(peeled, 0.85), colour, brown)
    off = n.math("MAXIMUM", off, peeled)
    height = s.total(
        s.times(patch, 0.0004),
        s.times(fibre, 0.00005),
        s.times(off, -0.0005),
        s.times(hair, -0.0003),
    )
    rough = n.mix(off, (0.5, 0.5, 0.5), (0.9, 0.9, 0.9))
    n.finish(colour, rough, n.bump(height, 1.0), Specular_IOR_Level=0.35)
    return result


@dataclass(frozen=True)
class _Coat:
    """A paint on iron, and how much of it is left."""

    usual: Colour
    faded: Colour
    grime: Colour
    rust_run: Colour  # what the rust stains around it
    chipped: float  # above this many spreads of the clouds it is off: 3 hardly anywhere, 0 half
    grimy: float  # the largest share of the grime


def metal() -> Any:
    """White paint, with grime, and brown rust where it has chipped."""
    white = _Coat(
        srgb(218, 215, 208),
        srgb(192, 188, 180),
        srgb(150, 140, 129),
        srgb(170, 138, 115),
        2.8,
        0.55,
    )
    return _metal("Painted metal", white)


def blue_metal() -> Any:
    """Deep blue paint, a little bleached, with next to no rust."""
    blue = _Coat(
        srgb(52, 55, 124), srgb(76, 81, 146), srgb(84, 84, 116), srgb(88, 76, 96), 3.4, 0.35
    )
    return _metal("Blue metal", blue)


def rusty_metal() -> Any:
    """What years of rain have left of the white paint."""
    old = _Coat(
        srgb(186, 169, 154), srgb(158, 140, 125), srgb(118, 101, 89), srgb(146, 115, 97), 0.75, 0.75
    )
    return _metal("Rusty metal", old)


def _metal(name: str, coat: _Coat) -> Any:
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    patch = s.clouds(3.1, 222, 6, 0.6)
    mottle = s.clouds(38, 223, 6, 0.66)
    grain = s.clouds(260, 224, 2, 0.5)
    drift = s.total(s.clouds(0.9, 221, 3, 0.5), s.times(patch, 0.7))
    colour = n.mix(n.step(drift, -2.0, 2.0), coat.usual, coat.faded)
    grime = s.total(s.clouds(9, 225, 7, 0.64), s.times(patch, 0.5))
    colour = s.veil(colour, coat.grime, grime, 0.2, 2.8, coat.grimy)
    chip = s.total(s.clouds(30, 226, 5, 0.62, warp=0.3), s.times(patch, 0.8))
    # Rust runs a little out of every chip.
    colour = s.veil(colour, coat.rust_run, chip, coat.chipped - 1.2, coat.chipped + 0.4, 0.4)
    off = n.step(chip, coat.chipped, coat.chipped + 0.35)
    rust = n.mix(n.step(grain, -1.5, 1.5), srgb(122, 88, 69), srgb(92, 71, 61))
    colour = n.mix(s.times(off, 0.9), colour, rust)
    height = s.total(s.times(mottle, 0.00012), s.times(off, -0.0004), s.times(grain, 0.00003))
    rough = n.mix(off, (0.45, 0.45, 0.45), (0.9, 0.9, 0.9))
    n.finish(colour, rough, n.bump(height, 1.0), Specular_IOR_Level=0.4)
    return result
