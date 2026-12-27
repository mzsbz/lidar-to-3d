"""Painted wood and painted metal, all slightly aged. Runs in Blender only.

How worn a thing is comes from the caller. He chooses the material, and puts the places that the
scan shows on the thing with `marks.put`, as on a wall. What the two numbers of an outline mean on
painted wood:

| Mark | `tone` 0 | 1 | `edge` 0 | 1 |
| --- | --- | --- | --- | --- |
| faded | the paint is off, dark brown | light brown | sharp | worn |
| stain | thin grey dirt | beige dust | sharp | fades out over 45 cm |

A crack, or a joint with dirt in it, is a line, for which `crack` is the material.

Wood and white metal that were painted not long ago are made lighter and cleaner with `freshen`.

Where each colour comes from:

- painted wood: the side door near the right tower, y 7.95 to 8.95 and z 2.55 to 4.1. It is in the
  shade there, and its blue cast was taken out by comparing it with the front windows in the sun.
  The main door has the same paint, as the user decided. The places without paint and the dust:
  the foot of the rear side door on the right
- flaked wood: the frames of the lower windows of the rear wing. Its flakes and cracks are invented
- fresh paint: the front windows in the same sun as a wall of 246. Their boards have 232 to 245,
  and the bars and the handrails of their balconies 220 to 248 without a tint
- painted metal: the railing of the ramp beside the right tower, and those on the steps in the sun
- blue metal: the post of the handrail on the left stairs, 59, 62, 146 beside steps of 222, 217,
  225 in the same light, and the bar of the cross on the gable, 88, 92, 168
- rusty metal: the flat handrail of the third window of the right nave wall, 131, 128, 140 beside a
  frame of 199, 214, 248. Its bars are too thin to tell, because a thin thing takes the colour of
  what is behind it in the scan. Where the rust lies is invented

Grain, grime, and the chips of the metals are invented.
"""

from dataclasses import dataclass
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender import attributes
from rebuild.for_blender.marks import EDGE
from rebuild.for_blender.nodes import Colour, srgb
from rebuild.outlines import Mark

_FRESH = "fresh"


def freshen(*things: Any, share: float = 1.0) -> None:
    """Nearly as white as the walls, and hardly dirty. A smaller share is nearer to old paint."""
    for thing in things:
        values = np.full(len(thing.data.vertices), share, float)
        attributes.write(thing.data, _FRESH, "FLOAT", "POINT", values)


def bare(*things: Any, tone: float) -> None:
    """Wood that has no paint at all, such as old beams. The tone is that of a faded place."""
    for thing in things:
        for name, value in ((Mark.FADED, 1.0), (f"{Mark.FADED}_tone", tone)):
            values = np.full(len(thing.data.vertices), value, float)
            attributes.write(thing.data, str(name), "FLOAT", "POINT", values)


def wood() -> Any:
    """Smooth old paint, whole except where it is marked."""
    return _wood("Painted wood", is_flaked=False)


def flaked_wood() -> Any:
    """The same paint, with thin cracks up and down, and a few flakes off along the wood."""
    return _wood("Flaked wood", is_flaked=True)


def _wood(name: str, is_flaked: bool) -> Any:
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    patch = s.clouds(1.6, 202, 6, 0.58)
    mottle = s.clouds(19, 203, 6, 0.64)
    fibre = s.clouds(1, 204, 4, 0.6, (120, 120, 3.5))  # the wood shows through the paint
    drift = s.total(s.clouds(0.5, 201, 3, 0.5), s.times(patch, 0.6))
    fresh = n.attribute(_FRESH)
    old = n.mix(n.step(drift, -2.0, 2.0), srgb(229, 227, 220), srgb(216, 214, 208))
    new = n.mix(n.step(drift, -2.0, 2.0), srgb(238, 237, 233), srgb(231, 230, 225))
    colour = n.mix(fresh, old, new)
    run = s.total(s.clouds(1, 205, 6, 0.6, (11, 11, 0.6)), s.times(patch, 0.5))
    grimy = s.times(n.subtract(1, s.times(fresh, 0.7)), 0.3)
    colour = s.veil(colour, srgb(194, 188, 178), run, 0.4, 3.2, grimy)
    colour = _dirty(s, colour, s.total(s.times(patch, 0.05), s.times(mottle, 0.02)))
    colour = s.shaken(colour, s.times(mottle, 0.008), s.times(fibre, 0.006))
    off = _peeled(s)
    brown = n.mix(n.attribute(f"{Mark.FADED}_tone"), srgb(122, 102, 88), srgb(178, 157, 134))
    brown = s.shaken(brown, s.times(mottle, 0.06), s.times(fibre, 0.03))
    colour = n.mix(s.times(off, 0.9), colour, brown)
    height = s.total(s.times(patch, 0.0004), s.times(fibre, 0.00005))
    if is_flaked:
        # Hair cracks along the wood, only in places.
        where = s.clouds(1.3, 206, 5, 0.6, (1, 1, 0.6))
        hair = n.math("ABSOLUTE", s.clouds(1, 207, 3, 0.55, (17, 17, 0.5)))
        hair = s.times(n.step(hair, 0.05, 0.0), n.step(where, 0.7, 1.7))
        colour = n.mix(s.times(hair, 0.45), colour, srgb(150, 142, 132))
        flakes = s.total(
            s.clouds(1, 208, 7, 0.68, (24, 24, 7), warp=0.3),
            s.times(where, 0.75),
            s.times(fibre, 0.25),
        )
        flakes = n.step(flakes, 3.35, 3.8)
        bare = n.mix(n.step(fibre, -1.5, 1.5), srgb(170, 160, 149), srgb(132, 122, 112))
        colour = n.mix(s.times(flakes, 0.9), colour, bare)
        height = n.add(height, s.times(hair, -0.0003))
        off = n.larger(off, flakes)
    rough = n.mix(off, (0.5, 0.5, 0.5), (0.9, 0.9, 0.9))
    height = n.add(height, s.times(off, -0.0005))
    n.finish(colour, rough, n.bump(height, 1.0), Specular_IOR_Level=0.35)
    return result


def _peeled(s: Patterns) -> Any:
    """Where the paint has come off. It breaks along the wood, and crumbs of it are left."""
    n = s.n
    edge = n.attribute(f"{Mark.FADED}_edge")
    fray = s.total(
        s.times(s.clouds(1, 211, 4, 0.6, (60, 60, 22)), 0.003),
        s.times(s.clouds(1, 212, 4, 0.6, (190, 190, 80)), 0.0015),
    )
    depth = s.total(n.subtract(n.attribute(Mark.FADED), EDGE), fray)
    # Half of a worn edge lies outside, so that a place is as large as its outline.
    worn = s.between(edge, 0.002, 0.03)
    off = n.step(depth, s.times(worn, -0.5), s.times(worn, 0.5))
    left = n.step(s.clouds(1, 213, 5, 0.65, (70, 70, 30)), 1.6, 2.1)
    # The larger the place, the fewer crumbs are left in its middle.
    left = s.times(left, n.step(depth, 0.03, 0.006))
    return s.times(off, n.subtract(1, left))


def _dirty(s: Patterns, colour: Any, uneven: Any) -> Any:
    """Dust from the ground, and old dirt."""
    n = s.n
    tone, edge = (n.attribute(f"{Mark.STAIN}_{key}") for key in ("tone", "edge"))
    depth = n.subtract(n.attribute(Mark.STAIN), EDGE)
    # Uneven only where the edge is soft enough to show it.
    depth = n.add(depth, s.times(uneven, edge))
    share = n.step(depth, 0.0, s.between(edge, 0.004, 0.45))
    most = n.step(tone, 0.2, 0.7, 0.5, 0.58)
    dirt = n.mix(n.step(tone, 0.1, 0.6), srgb(112, 106, 106), srgb(188, 171, 146))
    return n.mix(s.times(share, most), colour, dirt)


def crack() -> Any:
    """For the lines of `marks.put`: dark, and closed in places."""
    name = "Crack in paint"
    result = bpy.data.materials.get(name)
    if result is not None:
        return result
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    left = n.step(s.clouds(28, 214, 5, 0.7), -1.6, 1.4, 0.25, 0.85)
    through = n.node("ShaderNodeBsdfTransparent", {"Color": (1, 1, 1)})
    dark = n.node("ShaderNodeBsdfTransparent", {"Color": srgb(150, 136, 128)})
    n.node_output(n.node("ShaderNodeMixShader", {0: left, 1: through, 2: dark}))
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
    fresh: Colour | None = None  # painted not long ago, for those that `freshen` can change


def metal() -> Any:
    """White paint, with grime, and brown rust where it has chipped."""
    white = _Coat(
        srgb(218, 215, 208),
        srgb(192, 188, 180),
        srgb(150, 140, 129),
        srgb(170, 138, 115),
        2.8,
        0.55,
        srgb(236, 235, 232),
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
    chip = s.total(s.clouds(30, 226, 5, 0.62, warp=0.3), s.times(patch, 0.8))
    grimy = coat.grimy
    if coat.fresh is not None:
        fresh = n.attribute(_FRESH)
        colour = n.mix(fresh, colour, coat.fresh)
        grimy = s.times(n.subtract(1, s.times(fresh, 0.8)), grimy)
        chip = n.subtract(chip, s.times(fresh, 0.5))
    colour = s.veil(colour, coat.grime, grime, 0.2, 2.8, grimy)
    # Rust runs a little out of every chip.
    colour = s.veil(colour, coat.rust_run, chip, coat.chipped - 1.2, coat.chipped + 0.4, 0.4)
    off = n.step(chip, coat.chipped, coat.chipped + 0.35)
    rust = n.mix(n.step(grain, -1.5, 1.5), srgb(122, 88, 69), srgb(92, 71, 61))
    colour = n.mix(s.times(off, 0.9), colour, rust)
    height = s.total(s.times(mottle, 0.00012), s.times(off, -0.0004), s.times(grain, 0.00003))
    rough = n.mix(off, (0.45, 0.45, 0.45), (0.9, 0.9, 0.9))
    n.finish(colour, rough, n.bump(height, 1.0), Specular_IOR_Level=0.4)
    return result
