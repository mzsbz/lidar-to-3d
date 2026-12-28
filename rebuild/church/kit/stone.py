"""Cement, sandstone and roof tile. Runs in Blender only.

Where each colour comes from:

- cement: the front of the platform to the right of the steps, x 6.6 to 9.0. It is in the shade
  there, and its blue cast was taken out by comparing it with the steps in the sun. Those are
  within 5 % of one lightness over 8 m, so the cement itself is calm.
- sandstone: the left side of the frame of the main door, 1.6 to 3.2 m high, beside a white wall
- roof tile: the right side of the nave roof, x 3.0 to 4.6 and y 13.0 to 14.2

What the scan does not show and is invented here: grain, pores, small lumps and every single spot.

A thing gets its marks from the scan as outlines, with `marks.put`. What the two numbers of an
outline mean here:

| Mark | `tone` 0 | 0.25 | 0.5 | 0.75 | 1 | `edge` 0 | 1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| stain on cement | dirt | brown earth | a thin film that ran | growth | lime | sharp | soft |
| stain on sandstone | brown | reddish | between both | yellow | lime | sharp | soft |
| faded: the skin came off | dark core | | ochre | | pale | broken, deep | worn |
| repair | dark mortar | | grey | | light | sharp | feathered |

A crack is a line and gets `crack()`. Writing is not shown.
"""

from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import cracks
from rebuild.church.kit.patterns import Marked, Patterns
from rebuild.for_blender.nodes import srgb
from rebuild.outlines import Mark

# What a roof stores on its tiles, so that each can have a tone of its own. Cement has a growth too:
# how much of it is black with lichen and dirt, from 0 to 1.
LOW, TONE, GROWTH = "low", "tone", "growth"
# What it stores on its mortar: how much dust of the tiles lies on the cement, from 0 to 1.
DUST = "dust"
# What stairs store on their cement: a number for each step, so that no cloud runs on to the next;
# how far a place lies below an upper edge, in metres; and how much dirt hangs there, from 0 to 1.
CAST, BELOW, DIRT = "cast", "below", "dirt"
# What a path stores on its cement: how far feet and rain have taken off its light skin, 0 to 1.
TRODDEN = "trodden"
# And how much of a thin grey-blue wash is left on that, from 0 to 1.
BLUISH = "bluish"
# Lime that splashed from a wall lies in specks and thins out into nothing: 1 for that, and 0 for
# lime that ran or was spilled. How thick it lies is the tone of its stain.
SPLASHED = "splashed"


def cement() -> Any:
    """Old light cement, even and calm. Every mark on it is an outline."""
    result = bpy.data.materials.new("Cement")
    s = _Cement(result)
    n = s.n
    broken, repair = s.broken(), s.inside(Mark.REPAIR, (0.004, 0.010), (0.003, 0.04))
    colour = n.mix(broken, s.plain(), s.core())
    colour = s.grown(s.dirty(s.stained(colour)))
    colour = n.mix(repair, colour, s.mortar())
    colour = s.shaken(
        colour,
        s.times(s.mottle, 0.016),
        s.times(s.grain, 0.02),
        s.times(s.trowelled, 0.012),
        s.times(s.washed, 0.03),
    )
    pits = s.clouds(95, 108, 1, 0.4)
    colour = s.scale(colour, n.step(pits, 2.4, 3.2, 1.0, 0.78))
    height = s.total(
        s.times(s.patch, 0.0006),
        s.times(s.mottle, 0.00012),
        s.times(s.trowelled, 0.0002),
        s.times(s.grain, 0.00003),
        n.step(pits, 2.3, 3.1, 0.0, -0.0008),
        s.hollow(broken),
        s.times(repair, 0.0015),
    )
    n.finish(colour, 0.93, n.bump(height, 1.0), Specular_IOR_Level=0.2)
    return result


class _Cement(Marked):
    """The cement, step by step from its surface to what lies on it."""

    def __init__(self, material: Any) -> None:
        super().__init__(material)
        n = self.n
        # What was cast by itself has clouds of its own.
        cast = n.attribute(CAST)
        self.x = n.add(self.x, self.times(cast, 17.3))
        self.y = n.add(self.y, self.times(cast, 5.9))
        self.patch = self.clouds(2.6, 102, 8, 0.6)
        self.mottle = self.clouds(21, 103, 6, 0.66)
        self.grain = self.clouds(180, 104, 3, 0.6)
        self.flecks = self.clouds(55, 110, 4, 0.62)
        self.fray = n.add(self.clouds(9, 109, 4, 0.55, warp=0.3), self.times(self.flecks, 0.4))
        self.lie = self.clouds(6, 116, 3, 0.5)
        self.flow = self.streaks(
            self.clouds(1, 105, 5, 0.6, (13, 13, 1.4)), self.clouds(1, 105, 5, 0.6, (1.4, 1.4, 13))
        )
        # The trowel went from side to side.
        upright = n.step(n.math("ABSOLUTE", self.upward), 0.7, 0.3)
        self.trowelled = self.times(self.clouds(1, 106, 6, 0.65, (2.2, 2.2, 26)), upright)
        # And the rain ran down, everywhere a little.
        self.washed = self.times(self.clouds(1, 117, 6, 0.62, (4.5, 4.5, 0.7)), upright)

    def plain(self) -> Any:
        n = self.n
        drift = self.total(self.clouds(0.6, 101, 3, 0.5), self.times(self.patch, 0.7))
        colour = n.mix(n.step(drift, -2.0, 2.0), srgb(222, 219, 212), srgb(209, 205, 197))
        earth = self.total(self.clouds(1.4, 107, 9, 0.68, warp=0.4), self.times(self.mottle, 0.35))
        colour = self.veil(colour, srgb(193, 176, 157), earth, 1.0, 3.2, 0.25)
        # What looks up is walked on, or washed clean by the rain.
        up = self.times(n.step(self.upward, 0.4, 0.9), 0.35)
        colour = n.mix(up, colour, srgb(216, 212, 203))
        colour = n.mix(n.attribute(TRODDEN), colour, self.trodden())
        thick = n.step(self.total(self.patch, self.times(self.mottle, 0.6)), -2.2, 2.2, 0.6, 1)
        dust = self.times(n.attribute(DUST), thick)
        return n.mix(dust, colour, srgb(173, 127, 108))

    def trodden(self) -> Any:
        """Grey, with small stones showing: rests of the light skin, and dirt in broad drifts."""
        n = self.n
        broad = self.total(self.clouds(0.8, 120, 7, 0.62, warp=0.4), self.times(self.mottle, 0.3))
        colour = n.mix(n.step(broad, -2.2, 2.2), srgb(140, 135, 129), srgb(160, 154, 147))
        skin = self.total(self.clouds(1.9, 121, 8, 0.66, warp=0.3), self.times(self.flecks, 0.35))
        colour = self.veil(colour, srgb(190, 184, 175), skin, 0.7, 2.6, 0.6)
        grime = self.total(self.clouds(1.2, 129, 8, 0.66), self.times(self.mottle, 0.45))
        colour = self.veil(colour, srgb(112, 105, 98), grime, 0.5, 3.0, 0.6)
        stones = self.clouds(75, 130, 2, 0.5)
        # Worn off in patches, in which it is as light as the skin.
        wash = self.times(n.attribute(BLUISH), n.step(skin, 1.7, 0.2))
        colour = n.mix(
            wash, colour, n.mix(n.step(broad, -2.2, 2.2), srgb(118, 130, 141), srgb(142, 152, 160))
        )
        return self.shaken(
            colour, self.times(n.step(stones, 1.2, 2.2), 0.16), self.times(self.flecks, 0.035)
        )

    def dirty(self, colour: Any) -> Any:
        """Dabs of dirt that hang from an edge. Some of them run down a little."""
        n = self.n
        below = n.add(n.attribute(BELOW), self.times(self.flecks, 0.0007))
        runs = self.clouds(1, 113, 4, 0.62, (27, 27, 2.5))
        far = n.step(self.total(runs, self.times(self.patch, 0.5)), -1.0, 2.4, 0.003, 0.034)
        line = self.times(n.step(below, -0.012, -0.004), n.step(below, far, self.times(far, 0.1)))
        dabs = self.total(self.clouds(4, 111, 4, 0.6), self.clouds(24, 114, 4, 0.62))
        left = n.step(dabs, -1.7, 2.2, 0.0, 1.35)
        share = self.times(self.times(line, left), n.attribute(DIRT))
        return n.mix(share, colour, srgb(142, 133, 122))

    def grown(self, colour: Any) -> Any:
        """Black growth, as on all mortar on the roof: first an even grey film, then ragged clouds
        of black in it, and a few pale spots of lichen where it is thick."""
        n = self.n
        much = n.attribute(GROWTH)
        torn = self.total(
            self.clouds(3.4, 118, 9, 0.66, warp=0.35),
            self.times(self.mottle, 0.45),
            self.times(self.flecks, 0.3),
        )
        film = n.step(self.total(torn, self.between(much, -1.6, 6.5)), -2.6, 3.0, 0.0, 0.9)
        black = n.step(self.total(torn, self.between(much, -6.5, 4.4)), -1.6, 2.0, 0.0, 0.94)
        some = n.step(much, 0.0, 0.08)
        colour = n.mix(self.times(film, some), colour, srgb(124, 119, 113))
        dark = n.mix(n.step(self.mottle, -1.8, 1.8), srgb(37, 36, 35), srgb(60, 57, 53))
        spots = n.step(self.clouds(33, 119, 5, 0.6), 1.7, 2.3, 0.0, 0.75)
        dark = n.mix(spots, dark, srgb(152, 149, 142))
        return n.mix(self.times(black, some), colour, dark)

    def stained(self, colour: Any) -> Any:
        n = self.n
        tone = n.attribute(f"{Mark.STAIN}_tone")
        edge = n.attribute(f"{Mark.STAIN}_edge")
        share = self.inside(Mark.STAIN, (0.003, 0.014), (0.004, 0.045))
        share = self.times(share, n.subtract(1, n.attribute(SPLASHED)))
        lies = n.mix(n.step(tone, 0.02, 0.25), srgb(90, 79, 67), srgb(170, 147, 117))
        lies = n.mix(n.step(tone, 0.27, 0.48), lies, srgb(184, 177, 164))
        lies = n.mix(n.step(tone, 0.52, 0.73), lies, srgb(141, 131, 78))
        lies = n.mix(n.step(tone, 0.80, 0.98), lies, srgb(240, 238, 232))
        # Dirt, growth and lime hold here and there, most where their edge is sharp. A film ran
        # down in streaks.
        holds = self.total(self.mottle, self.times(self.flecks, 0.7), self.times(self.patch, 0.6))
        least = n.step(tone, 0.2, 0.05, 0.35, 0.8)
        soft = n.step(tone, 0.55, 0.70, 0.45, 0.80)
        holds = self.times(n.step(holds, -2.6, 2.2, least, 1.0), self.blend(edge, 1.15, soft))
        film = n.step(self.total(self.flow, self.times(self.mottle, 0.5)), -2.4, 2.4, 0.18, 0.72)
        is_film = self.times(n.step(tone, 0.27, 0.45), n.step(tone, 0.73, 0.55))
        colour = n.mix(self.times(share, self.blend(is_film, holds, film)), colour, lies)
        return n.mix(self.splashes(tone), colour, srgb(236, 233, 225))

    def splashes(self, tone: Any) -> Any:
        """Where a wall's lime lies in specks: most of it in the middle of its strip."""
        n = self.n
        specks = self.total(self.flecks, self.times(self.mottle, 0.7), self.times(self.patch, 0.9))
        thick = self.times(
            n.step(tone, 0.7, 1.0, 0.45, 1.0), n.step(self.depth(Mark.STAIN), -0.02, 0.13)
        )
        found = n.step(n.add(specks, self.times(thick, 3.4)), 2.1, 3.1, 0.0, 0.85)
        return self.times(self.times(found, n.step(thick, 0.0, 0.15)), n.attribute(SPLASHED))

    def broken(self) -> Any:
        """Where the skin came off. Along one rim it broke here and wore down there."""
        n = self.n
        edge = n.add(n.attribute(f"{Mark.FADED}_edge"), n.step(self.lie, 0.0, 1.8, 0.0, 0.8))
        away = n.add(self.depth(Mark.FADED), self.times(self.fray, self.between(edge, 0.006, 0.02)))
        width = self.between(edge, 0.0015, 0.022)
        found = n.step(away, self.times(width, -1), width)
        return self.times(found, n.step(self.depth(Mark.FADED), -0.098, -0.07))

    def core(self) -> Any:
        """What lies below the skin: sand and small stones."""
        n = self.n
        lumps = self.clouds(13, 115, 5, 0.6, warp=0.3)
        tone = n.attribute(f"{Mark.FADED}_tone")
        tone = self.total(tone, self.times(lumps, 0.16), self.times(self.flecks, 0.08))
        colour = n.mix(n.step(tone, 0.0, 0.5), srgb(126, 106, 88), srgb(188, 163, 130))
        colour = n.mix(n.step(tone, 0.5, 1.0), colour, srgb(224, 217, 202))
        stones = n.step(self.clouds(70, 112, 2, 0.5), 0.2, 1.6, 0.9, 1.06)
        # Dirt stays below the rim and in the holes.
        rim = n.step(self.depth(Mark.FADED), 0.0, 0.014, 0.74, 1.0)
        holes = n.step(lumps, -2.4, -1.3, 0.6, 1.0)
        return self.scale(colour, self.times(self.times(stones, rim), holes))

    def hollow(self, broken: Any) -> Any:
        """How deep it is there, in metres: most at a sharp edge."""
        n = self.n
        deep = self.between(n.attribute(f"{Mark.FADED}_edge"), -0.009, -0.002)
        rough = self.total(self.times(self.flecks, 0.0006), self.times(self.fray, 0.0022))
        return self.times(broken, n.add(deep, rough))

    def mortar(self) -> Any:
        n = self.n
        tone = n.add(n.attribute(f"{Mark.REPAIR}_tone"), self.times(self.patch, 0.08))
        return n.mix(tone, srgb(158, 154, 148), srgb(219, 217, 212))


def crack() -> Any:
    """For the lines of `cracks.put` in cement."""
    return cracks.material("Crack in cement", srgb(188, 183, 176))


def sandstone() -> Any:
    """Smooth dressed stone in soft tones of sand, washed paler from above."""
    result = bpy.data.materials.new("Sandstone")
    s = Marked(result)
    n = s.n
    patch = s.clouds(3.4, 122, 7, 0.58)
    mottle = s.clouds(26, 123, 5, 0.62)
    grain = s.clouds(240, 124, 3, 0.6)
    s.fray = n.add(s.clouds(8, 128, 4, 0.55), s.times(mottle, 0.3))
    drift = s.total(s.clouds(0.9, 121, 3, 0.5), s.times(patch, 0.7))
    colour = n.mix(n.step(drift, -2.0, 2.0), srgb(216, 198, 179), srgb(199, 179, 160))
    pale = s.total(s.clouds(1, 125, 6, 0.6, (5, 5, 1.1)), s.times(patch, 0.4))
    colour = s.veil(colour, srgb(222, 210, 196), pale, 0.0, 2.6, 0.6)
    rust = s.total(s.clouds(1.7, 126, 7, 0.62, warp=0.5), s.times(patch, 0.4))
    colour = s.veil(colour, srgb(208, 172, 137), rust, 0.6, 3.0, 0.4)
    grime = s.total(s.clouds(4.3, 127, 8, 0.66), s.times(mottle, 0.4))
    colour = s.veil(colour, srgb(162, 146, 134), grime, 0.9, 3.4, 0.4)
    tone = n.attribute(f"{Mark.STAIN}_tone")
    lies = n.mix(n.step(tone, 0.02, 0.33), srgb(138, 108, 88), srgb(219, 188, 171))
    lies = n.mix(n.step(tone, 0.36, 0.64), lies, srgb(222, 201, 160))
    lies = n.mix(n.step(tone, 0.70, 0.98), lies, srgb(232, 229, 222))
    holds = n.step(s.total(patch, s.times(mottle, 0.5)), -2.0, 1.4, 0.35, 0.85)
    share = s.inside(Mark.STAIN, (0.003, 0.014), (0.004, 0.05))
    colour = n.mix(s.times(share, holds), colour, lies)
    colour = s.shaken(colour, s.times(mottle, 0.02), s.times(grain, 0.04))
    height = s.total(s.times(patch, 0.0005), s.times(mottle, 0.0001), s.times(grain, 0.00003))
    n.finish(colour, 0.9, n.bump(height, 1.0), Specular_IOR_Level=0.25)
    return result


def tile() -> Any:
    """Red clay, bleached to a pale and even orange, with dirt in the hollows between the rolls.

    A roof stores three numbers on its tiles: `low`, 0 on top of a roll to 1 in the hollow, `tone`,
    -1 to 1, one for each tile, and `growth`, how much black growth sits on it. A tone of 1.5 is a
    tile that is much paler than the others, and one of 2 a pane of glass that reflects the sky.
    Where the numbers are missing, the tile is plain.
    """
    result = bpy.data.materials.new("Roof tile")
    s = Patterns(result)
    n = s.n
    low, tone, growth = n.attribute(LOW), n.attribute(TONE), n.attribute(GROWTH)
    patch = s.clouds(1.1, 142, 7, 0.62)
    mottle = s.clouds(17, 143, 6, 0.66)
    grain = s.clouds(160, 144, 3, 0.6)
    fired = s.total(tone, s.times(patch, 0.35), s.times(mottle, 0.2))
    colour = n.mix(n.step(fired, -2.2, 2.2), srgb(200, 146, 119), srgb(220, 174, 150))
    colour = n.mix(n.step(tone, 1.05, 1.6), colour, srgb(238, 210, 194))
    colour = n.mix(n.step(tone, -1.05, -2.1), colour, srgb(130, 99, 90))
    colour = n.mix(n.step(tone, 1.75, 1.95), colour, srgb(205, 215, 218))
    # In the scan's shade, where nothing but the depth of the hollows darkens them too, they have
    # about 0.6 of the light of the rolls.
    dirt = n.multiply(low, s.total(1.0, s.times(mottle, 0.1), s.times(patch, 0.08)))
    colour = s.veil(colour, srgb(118, 62, 45), dirt, 0.15, 1.1, 0.75)
    # It is soft, and a dark violet brown.
    black = n.multiply(growth, s.total(1.0, s.times(mottle, 0.17), s.times(patch, 0.12)))
    colour = s.veil(colour, srgb(68, 51, 52), black, 0.05, 1.0, 0.85)
    colour = s.shaken(colour, s.times(mottle, 0.02), s.times(grain, 0.025))
    height = s.total(s.times(mottle, 0.0002), s.times(grain, 0.00004))
    n.finish(colour, 0.9, n.bump(height, 1.0), Specular_IOR_Level=0.2)
    return result
