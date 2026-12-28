"""Paving, asphalt, earth and grass, as they look from a few metres. Runs in Blender only.

Where each colour comes from:

- paving: the forecourt and the ways beside the church where the sun reaches, compared with the
  white of the platform in the same light
- asphalt: the forecourt to the right of the steps, x 5 to 8 and y -8.5 to -6.5
- earth: the bare end of the lawn on the right, x 14.8 to 16.8 and y 41.6 to 43.2
- grass: the same lawn, x 15.0 to 17.5 and y 36.5 to 39.0

Every stone, tuft and blade is invented. Blades that stand up belong to the region.

The paving needs a sheet from paving.py. It gets its marks from the scan as outlines, with
`marks.put`. What the two numbers of an outline mean on it:

| Mark | `tone` 0 | 0.5 | 1 | `edge` 0 | 1 |
| --- | --- | --- | --- | --- | --- |
| stain | dark dirt | red earth, then dust | slurry of lime | sharp | soft |
| faded: the stones are gone | dark hole | earth | pale earth | deep | filled |
| repair | dark mortar | grey | light cement | sharp | feathered |

A crack is a line and gets `crack()`. Writing is not shown.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import cracks, laying
from rebuild.church.kit.patterns import Marked, Patterns
from rebuild.for_blender.nodes import srgb
from rebuild.outlines import Mark

# What soil stores on its mesh, so that one sheet goes over from grass to bare earth. Without them
# it is patchy grass on red earth, without a leaf.
GROWN = "grown"  # -1 bare earth, 0 patchy, 1 thick grass
GREEN = "green"  # -1 dry as straw, 1 fresh
BROWN = "brown"  # 0 red earth, 1 brown
LITTER = "litter"  # 0 clean, 1 full of dry leaves
# And each blade of `blades`.
TINT, SHADE = "blade_tint", "blade_shade"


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
    colour, leaves = _littered(s, colour, crumbs)
    height = s.total(s.times(patch, 0.005), s.times(crumbs, 0.0006), s.times(leaves, 0.004))
    n.finish(colour, 0.97, n.bump(height, 1.0), Specular_IOR_Level=0.1)
    return result


def grass() -> Any:
    """Short, patchy grass: green, dry, and earth between. A lawn can store on its mesh where it is
    bare, dry or full of leaves, as `GROWN`, `GREEN`, `BROWN` and `LITTER`."""
    result = bpy.data.materials.new("Grass")
    s = Patterns(result)
    n = s.n
    patch, crumbs, colour = _soil(s)
    tufts = s.clouds(9, 542, 6, 0.62)
    blades = s.clouds(120, 543, 4, 0.66, warp=0.8)
    grown = s.total(s.clouds(0.7, 541, 5, 0.55), s.times(tufts, 0.5), s.times(blades, 0.2))
    green = s.total(s.clouds(0.9, 544, 5, 0.55), s.times(tufts, 0.5))
    fresh, thick = n.attribute(GREEN), n.attribute(GROWN)
    green = n.add(green, s.times(fresh, 2.4))
    leaf = n.mix(n.step(green, -1.8, 1.8), srgb(183, 173, 139), srgb(150, 152, 113))
    leaf = n.mix(s.times(n.step(fresh, 0.1, 1.0), 0.8), leaf, srgb(112, 129, 84))
    leaf = s.shaken(leaf, s.times(tufts, 0.055), s.times(blades, 0.1))
    # Where a mesh stores it, the grass ends in tufts and not in a soft shade.
    torn = s.total(s.clouds(3.1, 546, 7, 0.62, warp=0.3), s.times(tufts, 0.9), s.times(blades, 0.4))
    is_stored = n.step(n.math("ABSOLUTE", thick), 0.0, 0.1)
    grown = s.total(grown, s.times(thick, 3.6), s.times(torn, s.times(is_stored, 0.75)))
    cover = n.step(grown, -2.6, 1.0, n.step(thick, -0.45, 0.0, 0.0, 0.55), 0.97)
    # Dry stalks lie on the earth between.
    stalks = s.times(n.step(n.add(thick, s.times(tufts, 0.12)), -0.8, -0.05), 0.55)
    colour = n.mix(cover, n.mix(stalks, colour, srgb(182, 172, 140)), leaf)
    colour, leaves = _littered(s, colour, crumbs)
    height = s.total(
        s.times(patch, 0.004),
        s.times(crumbs, 0.0008),
        s.times(s.times(tufts, cover), 0.004),
        s.times(s.times(blades, cover), 0.0015),
        s.times(leaves, 0.004),
    )
    n.finish(colour, 0.95, n.bump(height, 1.0), Specular_IOR_Level=0.1)
    return result


def paving() -> Any:
    """Small stones of basalt with rounded edges, earth in their joints, and light ones between."""
    result = bpy.data.materials.new("Paving")
    s = _Paving(result)
    n = s.n
    colour = n.mix(s.joint, s.stones(), s.filling())
    earth = s.earth()
    colour = n.mix(earth, colour, s.soil)
    colour = n.mix(s.gone, colour, s.hole())
    stain, lies = s.stain()
    colour = n.mix(stain, colour, lies)
    repair = s.inside(Mark.REPAIR, (0.004, 0.012), (0.003, 0.04))
    colour = n.mix(repair, colour, s.mortar())
    colour = s.shaken(
        colour,
        s.times(n.attribute("tint_light"), 0.22),
        s.times(s.drift, 0.022),
        s.times(s.mottle, 0.018),
        s.times(s.grain, 0.02),
    )
    # Earth and mortar fill the joints up to the stones, and a missing stone leaves a hole.
    filled = n.larger(n.larger(earth, repair), s.times(stain, 0.6))
    height = s.total(
        s.times(s.relief(), n.subtract(1, s.times(filled, 0.85))),
        s.times(s.gone, n.add(s.deep, s.times(s.mottle, 0.0012))),
        s.times(s.mottle, 0.00012),
        s.times(s.grain, 0.00006),
    )
    normal = n.bump(height, 1.0, s.tilted(n.larger(filled, s.gone)))
    rough = n.mix(n.larger(s.joint, filled), n.vector(0.72, 0.72, 0.72), n.vector(0.95, 0.95, 0.95))
    n.finish(colour, rough, normal, Specular_IOR_Level=0.3)
    return result


class _Paving(Marked):
    """The paving, step by step from its stones to what lies on them. All lengths in metres."""

    def __init__(self, material: Any) -> None:
        super().__init__(material)
        n = self.n
        self.mottle = self.clouds(38, 552, 4, 0.62)
        self.grain = self.clouds(210, 553, 3, 0.62)
        self.crumbs = self.clouds(95, 554, 3, 0.6)
        self.drift = self.total(self.clouds(0.45, 551, 5, 0.6), self.clouds(2.3, 555, 4, 0.55))
        self.fray = n.add(self.clouds(9, 556, 4, 0.55), self.times(self.mottle, 0.5))
        self.is_laid = n.math("GREATER_THAN", n.attribute(laying.LAID), 0)
        self.is_light = n.attribute(laying.LIGHT)
        course = n.node("ShaderNodeAttribute", output="Vector", attribute_name=laying.COURSE)
        across, along, size = n.split(course)
        names, inset = self._plain(across, along)
        inset = self.blend(self.is_laid, self.times(inset, size), n.attribute(laying.INSET))
        # Four numbers for each stone.
        is_plain = n.subtract(1, self.is_laid)
        own = self.times(n.attribute(laying.LAID), 997)
        first, second, third = (self.times(name, is_plain) for name in names)
        self.lot = self._lots(n.add(first, own), second, third)
        # The edges are broken, and every joint has a width of its own.
        rough = self.total(self.times(self.mottle, 0.0006), self.times(self.crumbs, 0.0004))
        self.inset = self.total(inset, rough, self.times(self.lot[0], -0.0016))
        # Next to each other lie joints full of dust and joints that are only a dark line.
        usual = n.attribute("tint_joint")
        change = n.add(
            self.times(self.clouds(1.9, 557, 4, 0.6), 0.13),
            self.times(self.clouds(11, 559, 3, 0.5), 0.24),
        )
        free = n.subtract(1, n.math("ABSOLUTE", usual))
        self.pale = n.add(usual, self.times(change, free))
        # Mortar that fills one to the top covers the round edges of the stones as well.
        wide = n.add(
            n.step(self.pale, -1.0, 1.0, 0.0019, 0.0007), n.step(self.pale, 0.5, 1.0, 0.0, 0.0034)
        )
        self.joint = n.step(self.inset, n.add(wide, 0.0009), n.subtract(wide, 0.0009))
        dusty = self.total(self.clouds(1.1, 558, 6, 0.62), self.times(self.crumbs, 0.4))
        self.soil = n.mix(n.step(dusty, -2, 2), srgb(190, 165, 144), srgb(168, 141, 120))
        missing = n.math("LESS_THAN", self.lot[3], n.attribute("tint_missing"))
        lost = self.times(missing, n.step(self.inset, 0.0, 0.003))
        self.lost_edge = n.attribute(f"{Mark.FADED}_edge")
        torn = self.inside(Mark.FADED, (0.004, 0.016), (0.002, 0.03))
        self.gone = n.larger(lost, torn)
        self.deep = self.blend(torn, -0.012, self.between(self.lost_edge, -0.022, -0.004))

    def math(self, operation: str, a: Any, b: Any = 0.0, c: Any = 0.0) -> Any:
        """For `laying.plain`."""
        return self.n.math(operation, a, b, c)

    def random(self, a: Any, b: Any, c: Any) -> Any:
        """For `laying.plain`: the same numbers as `laying.Arrays` has."""
        place = self.n.vector(*(self.n.add(value, 0.5) for value in (a, b, c)))
        return self.n.node(
            "ShaderNodeTexWhiteNoise", {"Vector": place}, "Value", noise_dimensions="3D"
        )

    def _plain(self, across: Any, along: Any) -> tuple[list[Any], Any]:
        """Which stone of the plain it is, and how far inside of its rounded outline."""
        n = self.n
        *names, x, wide, y, deep, _ = laying.plain(self, across, along, laying.USUAL)
        gaps = [
            n.larger(n.subtract(_ROUND, n.subtract(reach, n.math("ABSOLUTE", at))), 0)
            for at, reach in ((x, wide), (y, deep))
        ]
        squares = n.add(*(self.times(gap, gap) for gap in gaps))
        return names, n.subtract(_ROUND, n.math("SQRT", squares))

    def _lots(self, a: Any, b: Any, c: Any) -> list[Any]:
        place = self.n.vector(a, self.n.add(b, 0.5), self.n.add(c, 0.5))
        value = self.n.node(
            "ShaderNodeTexWhiteNoise", {"Vector": place}, "Value", noise_dimensions="3D"
        )
        return [value, *self.n.split(value.node.outputs["Color"])]

    def stones(self) -> Any:
        """Grey-brown, one in thirty browner or darker. The light ones from ochre to cream."""
        n = self.n
        _, two, three, four = self.lot
        colour = n.mix(two, srgb(138, 132, 130), srgb(156, 148, 145))
        colour = n.mix(self.times(n.step(three, 0.92, 0.99), 0.6), colour, srgb(156, 132, 117))
        colour = n.mix(self.times(n.step(three, 0.07, 0.01), 0.5), colour, srgb(118, 114, 115))
        tone = n.add(n.attribute(laying.TONE), self.times(n.subtract(two, 0.5), 0.35))
        light = n.mix(n.step(tone, 0.0, 0.5), srgb(174, 144, 116), srgb(200, 173, 147))
        light = n.mix(n.step(tone, 0.5, 1.0), light, srgb(226, 208, 190))
        light = n.mix(self.times(n.step(three, 0.86, 0.97), 0.45), light, srgb(214, 164, 138))
        colour = n.mix(self.is_light, colour, light)
        # Feet have polished the middle, and dust stays along the edges.
        rim = self.times(n.step(self.inset, 0.0075, 0.002), n.step(self.pale, -1.0, 1.0, 0.05, 0.5))
        colour = n.mix(rim, colour, self.soil)
        # Speckled, and here and there scuffed pale.
        scuffs = self.times(n.step(self.fray, 0.6, 2.4), 0.07)
        speckles = self.times(self.crumbs, 0.034)
        # The middle is polished, and the edge that slopes keeps its dirt.
        worn = n.step(self.inset, 0.001, _ROUND, -0.055, 0.02)
        own = self.times(n.subtract(four, 0.5), 0.1)
        return self.shaken(colour, own, worn, scuffs, speckles)

    def filling(self) -> Any:
        """What lies in the joints: nothing but shade, then earth, then pale mortar."""
        n = self.n
        pale = n.add(self.pale, self.times(self.crumbs, 0.18))
        colour = n.mix(n.step(pale, -1.0, -0.1), srgb(76, 67, 61), srgb(158, 141, 128))
        colour = n.mix(n.step(pale, 0.2, 1.0), colour, srgb(202, 191, 180))
        # Little light reaches the bottom, unless mortar fills the joint.
        shade = n.step(self.pale, -0.6, 0.9, 0.66, 1.0)
        return self.scale(colour, n.step(self.inset, 0.0, 0.0028, shade, 1.0))

    def relief(self) -> Any:
        """How far a place lies below the top of its stone."""
        n = self.n
        deep = n.step(self.pale, -1.0, 1.0, -0.0042, -0.0005)
        worn = n.step(self.inset, 0.0052, 0.0006)
        return n.add(self.times(worn, deep), n.step(self.inset, 0.004, _ROUND, -0.0007, 0.0))

    def tilted(self, hidden: Any) -> Any:
        """No stone lies quite level."""
        n = self.n
        lean = self.times(n.subtract(1, hidden), 0.05)
        way = n.vector(
            self.times(n.subtract(self.lot[1], 0.5), lean),
            self.times(n.subtract(self.lot[2], 0.5), lean),
            0,
        )
        normal = n.node("ShaderNodeNewGeometry", output="Normal")
        total = n.node("ShaderNodeVectorMath", {0: normal, 1: way}, operation="ADD")
        return n.node("ShaderNodeVectorMath", {0: total}, operation="NORMALIZE")

    def earth(self) -> Any:
        """Where earth hides the stones. It comes out of the joints."""
        n = self.n
        amount = n.attribute("tint_earth")
        high = self.times(n.step(self.inset, 0.0, _ROUND), -0.35)
        lies = self.total(self.times(amount, 1.7), high, self.times(self.fray, 0.17))
        lies = n.add(lies, self.times(self.crumbs, 0.07))
        return self.times(n.step(lies, 0.25, 0.85), n.step(amount, 0.02, 0.12))

    def hole(self) -> Any:
        """The bed of a missing stone, darker towards its rim."""
        n = self.n
        rim = n.step(self.depth(Mark.FADED), -0.03, 0)
        tone = self.times(n.attribute(f"{Mark.FADED}_tone"), rim)
        colour = n.mix(n.step(tone, 0.0, 0.5), srgb(116, 95, 80), srgb(168, 138, 115))
        colour = n.mix(n.step(tone, 0.5, 1.0), colour, srgb(204, 180, 158))
        return self.shaken(colour, self.times(self.crumbs, 0.08), self.times(self.mottle, 0.07))

    def stain(self) -> tuple[Any, Any]:
        """How much of the stones it hides, and its colour."""
        n = self.n
        tone = n.attribute(f"{Mark.STAIN}_tone")
        share = self.inside(Mark.STAIN, (0.004, 0.04), (0.006, 0.095))
        lies = n.mix(n.step(tone, 0.02, 0.45), srgb(84, 75, 69), srgb(164, 134, 117))
        lies = n.mix(n.step(tone, 0.55, 0.98), lies, srgb(222, 214, 204))
        # It stays in the joints. Each stone lets go of more or less of it, first on its top.
        joint = self.times(self.joint, n.step(self.pale, -0.9, -0.4))
        holds = self.total(
            self.times(self.fray, 0.45),
            self.times(self.crumbs, 0.45),
            self.times(self.mottle, 0.4),
            self.times(n.subtract(self.lot[1], 0.5), 2.2),
            n.step(self.inset, 0.012, 0.002, 0.0, 0.9),
            n.step(tone, 0.5, 1.0, 0.3, -0.5),  # earth lies thicker than lime
        )
        holds = n.larger(n.step(holds, -1.5, 2.2, 0.12, 0.92), self.times(joint, 0.95))
        # Nothing holds in a joint that is washed out.
        holds = self.times(holds, n.subtract(1, n.subtract(self.joint, joint)))
        return self.times(share, holds), lies

    def mortar(self) -> Any:
        n = self.n
        tone = n.add(n.attribute(f"{Mark.REPAIR}_tone"), self.times(self.fray, 0.06))
        colour = n.mix(n.step(tone, 0.0, 0.4), srgb(110, 103, 98), srgb(158, 151, 145))
        colour = n.mix(n.step(tone, 0.4, 1.0), colour, srgb(218, 212, 204))
        return self.shaken(colour, self.times(self.crumbs, 0.03))


_ROUND = 0.013  # metres: how round the corners of a stone are, and how far its edge slopes


def crack() -> Any:
    """For the lines of `cracks.put` in the paving: a joint that has opened."""
    return cracks.material("Crack in paving", srgb(120, 106, 96))


def blades() -> Any:
    """For grass that stands up. Each blade has a `TINT` of its own, 0 dry to 1 green, and a
    `SHADE`, 0 dark to 1 light. It takes the light as the lawn below it does, because a blade that
    is smaller than a pixel would only flicker."""
    result = bpy.data.materials.get("Blades of grass")
    if result is not None:
        return result
    result = bpy.data.materials.new("Blades of grass")
    s = Patterns(result)
    n = s.n
    tint, shade = n.attribute(TINT), n.attribute(SHADE)
    colour = n.mix(n.step(tint, 0.0, 0.55), srgb(200, 187, 150), srgb(168, 167, 128))
    colour = n.mix(n.step(tint, 0.55, 1.0), colour, srgb(116, 135, 86))
    colour = s.scale(colour, s.between(shade, 0.72, 1.18))
    own = n.node("ShaderNodeNewGeometry", output="Normal")
    up = n.node("ShaderNodeVectorMath", {0: own, 1: (0, 0, 1.6)}, operation="ADD")
    normal = n.node("ShaderNodeVectorMath", {0: up}, operation="NORMALIZE")
    n.finish(colour, 0.8, normal, Specular_IOR_Level=0.15)
    return result


def _soil(s: Patterns) -> tuple[Any, Any, Any]:
    """Clouds of decimetres, crumbs, and the colour of earth, red or brown."""
    n = s.n
    patch = s.clouds(1.8, 522, 8, 0.62)
    crumbs = s.clouds(55, 523, 6, 0.7)
    drift = s.total(s.clouds(0.5, 521, 3, 0.5), s.times(patch, 0.8))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(212, 175, 149), srgb(192, 151, 125))
    brown = n.mix(n.step(drift, -2.0, 2.0), srgb(165, 145, 124), srgb(138, 119, 101))
    colour = n.mix(n.attribute(BROWN), colour, brown)
    dry = s.total(s.clouds(3.3, 524, 6, 0.58), s.times(crumbs, 0.2))
    colour = s.veil(colour, srgb(208, 186, 170), dry, -0.6, 3.0, 0.55)
    colour = s.shaken(colour, s.times(patch, 0.02), s.times(crumbs, 0.055))
    return patch, crumbs, colour


def _littered(s: Patterns, colour: Any, crumbs: Any) -> tuple[Any, Any]:
    """Dry leaves, the stains that they left, and small stones between. And where a leaf lies."""
    n = s.n
    much = n.attribute(LITTER)
    drifts = s.total(s.clouds(1.3, 531, 6, 0.62, warp=0.4), s.times(crumbs, 0.25))
    stains = n.add(s.times(drifts, 0.24), s.times(much, 1.1))
    colour = s.veil(colour, srgb(104, 92, 82), stains, 0.2, 1.15, 0.6)
    pebbles = s.times(n.step(s.clouds(46, 532, 2, 0.5), 1.5, 2.1), n.step(much, 0.0, 0.5))
    colour = n.mix(s.times(pebbles, 0.6), colour, srgb(178, 170, 160))
    # A leaf in every cell of a net that is not empty, as long as three fingers are wide.
    stray = n.vector(*(n.add(axis, s.times(s.clouds(19, seed, 2, 0.5), 0.009))
                       for axis, seed in ((s.x, 533), (s.y, 534), (s.z, 535))))  # fmt: skip
    cell = n.node(
        "ShaderNodeTexVoronoi", {"Vector": stray, "Scale": 13.0, "Randomness": 1.0}, "Distance"
    )
    lot, dark, _ = n.split(cell.node.outputs["Color"])
    size = n.step(dark, 0.0, 1.0, 0.24, 0.42)
    is_there = n.math(
        "LESS_THAN", lot, n.add(s.times(much, 0.62), s.times(s.times(drifts, much), 0.1))
    )
    leaf = s.times(n.step(cell, size, n.subtract(size, 0.05)), is_there)
    dry = n.mix(n.step(dark, 0.0, 0.45), srgb(88, 71, 58), srgb(146, 116, 84))
    dry = n.mix(n.step(dark, 0.55, 0.95), dry, srgb(188, 170, 142))
    return n.mix(s.times(leaf, 0.88), colour, dry), leaf
