"""Cement, sandstone and roof tile. Runs in Blender only.

Where each colour comes from:

- cement: the front of the platform to the right of the steps, x 6.6 to 9.0. It is in the shade
  there, and its blue cast was taken out by comparing it with the steps in the sun.
- sandstone: the left side of the frame of the main door, 1.6 to 3.2 m high, beside a white wall
- roof tile: the right side of the nave roof, x 3.0 to 4.6 and y 13.0 to 14.2

What the scan does not show and is invented here: grain, pores, small lumps and every single spot.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender.nodes import srgb

# What a roof stores on its tiles, so that each can have a tone of its own.
LOW, TONE = "low", "tone"
# What it stores on its mortar: how much dust of the tiles lies on the cement, from 0 to 1.
DUST = "dust"


def cement() -> Any:
    """Old light cement: cloudy, washed down in broad soft streaks, with a little earth on it."""
    result = bpy.data.materials.new("Cement")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(2.6, 102, 8, 0.6)
    mottle = s.clouds(21, 103, 6, 0.66)
    grain = s.clouds(180, 104, 3, 0.6)
    drift = s.total(s.clouds(0.6, 101, 3, 0.5), s.times(patch, 0.7))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(218, 215, 208), srgb(197, 193, 185))
    upright = n.step(n.math("ABSOLUTE", s.upward), 0.7, 0.3)
    run = s.total(s.clouds(1, 105, 5, 0.55, (4.5, 4.5, 0.4)), s.times(patch, 0.4))
    colour = s.veil(colour, srgb(172, 167, 158), run, 0.0, 2.8, s.times(upright, 0.5))
    # The trowel went from side to side.
    trowel = s.clouds(1, 106, 6, 0.65, (2.2, 2.2, 26))
    earth = s.total(s.clouds(1.4, 107, 9, 0.68, warp=0.4), s.times(mottle, 0.35))
    colour = s.veil(colour, srgb(186, 163, 140), earth, 0.9, 3.0, 0.45)
    # What looks up is walked on, or washed clean by the rain.
    colour = n.mix(s.times(n.step(s.upward, 0.4, 0.9), 0.35), colour, srgb(216, 212, 203))
    trowelled = s.times(trowel, upright)
    thick = n.step(s.total(patch, s.times(mottle, 0.6)), -2.2, 2.2, 0.6, 1)
    dust = s.times(n.attribute(DUST), thick)
    colour = n.mix(dust, colour, srgb(173, 127, 108))
    colour = s.shaken(
        colour, s.times(mottle, 0.016), s.times(grain, 0.02), s.times(trowelled, 0.016)
    )
    pits = s.clouds(95, 108, 1, 0.4)
    colour = s.scale(colour, n.step(pits, 2.4, 3.2, 1.0, 0.78))
    height = s.total(
        s.times(patch, 0.0006),
        s.times(mottle, 0.00012),
        s.times(trowelled, 0.0002),
        s.times(grain, 0.00003),
        n.step(pits, 2.3, 3.1, 0.0, -0.0008),
    )
    n.finish(colour, 0.93, n.bump(height, 1.0), Specular_IOR_Level=0.2)
    return result


def sandstone() -> Any:
    """Smooth dressed stone in soft tones of sand, washed paler from above."""
    result = bpy.data.materials.new("Sandstone")
    s = Patterns(result)
    n = s.n
    patch = s.clouds(3.4, 122, 7, 0.58)
    mottle = s.clouds(26, 123, 5, 0.62)
    grain = s.clouds(240, 124, 3, 0.6)
    drift = s.total(s.clouds(0.9, 121, 3, 0.5), s.times(patch, 0.7))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(216, 198, 179), srgb(199, 179, 160))
    pale = s.total(s.clouds(1, 125, 6, 0.6, (5, 5, 1.1)), s.times(patch, 0.4))
    colour = s.veil(colour, srgb(222, 210, 196), pale, 0.0, 2.6, 0.6)
    rust = s.total(s.clouds(1.7, 126, 7, 0.62, warp=0.5), s.times(patch, 0.4))
    colour = s.veil(colour, srgb(208, 172, 137), rust, 0.6, 3.0, 0.4)
    grime = s.total(s.clouds(4.3, 127, 8, 0.66), s.times(mottle, 0.4))
    colour = s.veil(colour, srgb(162, 146, 134), grime, 0.9, 3.4, 0.4)
    colour = s.shaken(colour, s.times(mottle, 0.02), s.times(grain, 0.04))
    height = s.total(s.times(patch, 0.0005), s.times(mottle, 0.0001), s.times(grain, 0.00003))
    n.finish(colour, 0.9, n.bump(height, 1.0), Specular_IOR_Level=0.25)
    return result


def tile() -> Any:
    """Red clay with a pale bloom on the rolls and dark dirt in the hollows between them.

    A roof stores two numbers on its tiles: `low`, 0 on top of a roll to 1 in the hollow, and
    `tone`, -1 to 1, one for each tile. Where they are missing, the tile is plain.
    """
    result = bpy.data.materials.new("Roof tile")
    s = Patterns(result)
    n = s.n
    low, tone = n.attribute(LOW), n.attribute(TONE)
    patch = s.clouds(1.1, 142, 7, 0.62)
    mottle = s.clouds(17, 143, 6, 0.66)
    grain = s.clouds(160, 144, 3, 0.6)
    fired = s.total(s.times(tone, 1.1), s.times(patch, 0.5), s.times(mottle, 0.25))
    colour = n.mix(n.step(fired, -2.2, 2.2), srgb(200, 134, 107), srgb(222, 164, 136))
    # The bloom, thicker where the tile was baked paler and thinner towards the hollows.
    bloom = s.total(s.times(mottle, 0.5), s.times(patch, 0.5), s.times(low, -2.0))
    colour = s.veil(colour, srgb(238, 193, 168), bloom, -1.9, 1.2, 0.75)
    dirt = s.total(s.times(low, 3.0), s.times(mottle, 0.2), s.times(patch, 0.3))
    colour = s.veil(colour, srgb(112, 63, 50), dirt, 0.85, 3.2, 0.9)
    # Here and there black growth spread over some tiles.
    growth = s.total(s.clouds(0.8, 145, 8, 0.66, warp=0.4), s.times(mottle, 0.4), s.times(low, 0.5))
    colour = s.veil(colour, srgb(92, 74, 68), growth, 1.5, 4.0, 0.6)
    colour = s.shaken(colour, s.times(mottle, 0.025), s.times(grain, 0.025))
    height = s.total(s.times(mottle, 0.0002), s.times(grain, 0.00004))
    n.finish(colour, 0.9, n.bump(height, 1.0), Specular_IOR_Level=0.2)
    return result
