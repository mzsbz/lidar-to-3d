"""Painted plaster: its many tones, its wear, its grey repairs, and lines scored into it.

Runs in Blender only. A wall gets its marks from the scan as outlines, with `marks.put`. What the
two numbers of an outline mean here:

| Mark | `tone` 0 | about a third | 1 | `edge` 0 | 0.25 | 1 |
| --- | --- | --- | --- | --- | --- | --- |
| repair | dark mortar | grey | light grey | sunk, broken edge | lies on the paint | feathered |
| faded | paint that was kept | mauve | a dusty film | scaled off, rough | sharp | worn |
| stain | dirt in a hollow | thin cement that ran | white lime | sharp | sharp | soft |
| stain that runs across | dirt | a film | nothing | sharp | sharp | soft |
| writing | dark blue | grey blue | white | brushed | brushed | sprayed |

Writing has to be an area to be painted like this. As a line it gets the material of the cracks.

Paint mostly fades from one tone into the next without any border. That is no outline: `tint` lays
such tones over a wall, as spots that run into each other.

Dirt that gathers in corners has no border either. `wear.soil` lays it on, and here it becomes a
film in soft patches.

Everything smaller is invented here: grain, brush marks, small lumps and the way an edge frays. All
patterns come from the place in the world, so they run on from one part to the next.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cached_property
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils.bvhtree import BVHTree  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import cracks
from rebuild.church.kit.patterns import Marked, Patterns
from rebuild.for_blender import attributes
from rebuild.for_blender.marks import FACING, seen_at
from rebuild.for_blender.nodes import Colour, srgb
from rebuild.for_blender.site import RefusedError, world_places
from rebuild.outlines import Mark
from rebuild.views import Side


@dataclass(frozen=True)
class Paint:
    """The colours of one painted wall, and its wear. Most of it lies between the first two."""

    name: str
    main: Colour
    second: Colour
    older: Colour  # an older coat that shows through
    kept: Colour  # deep, where neither sun nor rain reached it
    dust: Colour  # washed out, under a dusty film
    traces: Colour  # what the mortar of a repair took from the paint
    dirt: Colour  # what water carried down
    film: Colour  # the same where it is thin
    slurry: Colour  # thin cement that ran down over it
    lime: Colour  # crumbs of white lime that stick to it
    line: Colour  # how much light a scored line leaves
    lip: Colour  # the dust on the lower lip of such a line
    crack: Colour  # how much light a crack leaves
    worn: float  # 1 as the red wall, with ledges, torn films and holes; 0 without any
    stir: float  # how much its tones vary, 1 as those of the red wall
    uneven: float  # what the float left of waves, 1 as on the red wall
    # How much darker is what looks down, and how much lighter what looks up and carries dust.
    below: float
    above: float


# Decided from places in the sun without glare. The scan's light is blue: white paint in the sun has
# 0.74 times as much red as blue in it, and grey mortar 1.1 times low on the wall and 0.7 times
# where the wall is in the shade. The mortar was taken for a neutral, slightly warm grey, and the
# paint beside it was read against it.
RED = Paint(
    name="red",
    main=srgb(182, 127, 100),
    second=srgb(165, 124, 117),
    older=srgb(187, 145, 116),
    kept=srgb(140, 78, 60),
    dust=srgb(177, 157, 149),
    traces=srgb(166, 143, 133),
    dirt=srgb(74, 58, 50),
    film=srgb(127, 113, 106),
    slurry=srgb(160, 145, 137),
    lime=srgb(222, 215, 203),
    line=srgb(166, 136, 128),
    lip=srgb(220, 188, 168),
    crack=srgb(152, 116, 108),
    worn=1.0,
    stir=1.0,
    uneven=1.0,
    below=0.34,
    above=0.5,
)
# The front and the towers were painted not long ago. In the sun the scan's white is burnt out, so
# its lightness is that of a new lime paint and was not measured. Its hue was read under the slab of
# a front balcony and under the large cornice, against the blue in the same shade. Its waves were
# measured on the wall between the towers: from one place to the next one 4, 8 and 16 cm away it
# goes in or out by 0.3, 0.5 and 0.7 mm, which only a low sun shows.
WHITE = Paint(
    name="white",
    main=srgb(234, 233, 229),
    second=srgb(230, 230, 227),
    older=srgb(232, 229, 220),
    kept=srgb(206, 203, 196),
    dust=srgb(214, 211, 202),
    traces=srgb(198, 194, 186),
    dirt=srgb(92, 82, 68),
    film=srgb(160, 155, 144),
    slurry=srgb(205, 203, 193),
    lime=srgb(241, 239, 234),
    line=srgb(211, 209, 204),
    lip=srgb(238, 236, 230),
    crack=srgb(176, 171, 164),
    worn=0.2,
    stir=0.22,
    uneven=1.1,
    below=0.14,
    above=0.03,
)
# In the shade of the large cornice the blue field has 0.28, 0.27 and 0.50 times the red, green and
# blue light of the white one beside it. In the sun the towers allow no more than 0.42, 0.48, 0.74,
# and there the hue is the same on both of them. The dark run at x 2.44 leaves 0.73, 0.73 and
# 0.82 times the light beside it, so dirt on this paint looks violet. On the sunny walls of the scan
# its patches of 3 to 45 cm differ by 0.65 in a hundred.
BLUE = Paint(
    name="blue",
    main=srgb(146, 154, 189),
    second=srgb(152, 161, 196),
    older=srgb(149, 154, 183),
    kept=srgb(120, 126, 165),
    dust=srgb(168, 175, 199),
    traces=srgb(152, 153, 170),
    dirt=srgb(78, 67, 100),
    film=srgb(118, 112, 139),
    slurry=srgb(144, 141, 168),
    lime=srgb(229, 227, 221),
    line=srgb(172, 172, 184),
    lip=srgb(188, 192, 214),
    crack=srgb(164, 162, 170),
    worn=0.25,
    stir=0.6,
    uneven=1.0,
    below=0.2,
    above=0.12,
)
# The upright face of the feet of the bell chambers and of the curved gable. Only photos from the
# air show it. In them it lies about half of the way from the blue of the corner stones to the white
# of the walls, in its red and in its green alike, and it has 0.8 times the brightness of the white.
# What looks greenish there is the photos: they turn the known blue by as much.
LIGHT_BLUE = replace(
    BLUE,
    name="light blue",
    main=srgb(178, 183, 205),
    second=srgb(181, 186, 209),
    older=srgb(182, 184, 201),
    kept=srgb(152, 157, 184),
    dust=srgb(190, 194, 210),
    traces=srgb(172, 172, 182),
    film=srgb(133, 129, 150),
    slurry=srgb(168, 166, 184),
    line=srgb(190, 191, 202),
    lip=srgb(204, 207, 222),
    crack=srgb(170, 168, 175),
)
# The two spires. In the same sun they are darker than the white below them, and against that white
# their red is 1.05 times their blue and 1.02 to 1.03 times their green. It may be a white that has
# yellowed.
CREAM = Paint(
    name="cream",
    main=srgb(219, 213, 204),
    second=srgb(214, 209, 202),
    older=srgb(221, 212, 197),
    kept=srgb(184, 175, 160),
    dust=srgb(209, 204, 191),
    traces=srgb(190, 184, 171),
    dirt=srgb(112, 82, 54),
    film=srgb(166, 134, 92),  # the brown line at the foot of a spire has 1.2 times as much red
    slurry=srgb(158, 138, 115),
    lime=srgb(233, 227, 216),
    line=srgb(198, 191, 179),
    lip=srgb(230, 224, 211),
    crack=srgb(174, 165, 154),
    worn=0.5,
    stir=0.68,
    uneven=1.0,
    below=0.3,
    above=0.05,
)
# The letters beside the left tower and the word on the back wall are a dark blue.
_WRITING = srgb(46, 43, 74), srgb(232, 230, 224)
_MORTAR = srgb(126, 120, 117), srgb(156, 150, 144), srgb(180, 178, 174)  # dark, usual, light


DIRT = "tint_dirt"  # the name of the dirt on a mesh, from 0 to 1


# --- tones without a border


@dataclass(frozen=True)
class Tint:
    """A spot of the paint, as seen from the side of the wall. It fades out around its middle.

    0 is the paint as it usually is there.
    """

    across: float  # its middle, in metres of the building
    up: float
    wide: float  # from the middle to where it is half gone, or nearly
    high: float
    hue: float = 0.0  # -1 the older coat, 1 the second colour
    light: float = 0.0  # -1 dark, 1 light
    dust: float = 0.0  # 0 none, 1 a film that hides the paint
    rough: float = 0.0  # 0 smooth, 1 scaled off in many places


_COARSE = 0.2  # metres: the longest face that can still carry a soft change
_USUAL = 0.06  # how strongly the usual paint holds out against the spots


def tint(walls: Sequence[Any], side: Side, tints: Sequence[Tint]) -> None:
    """Lay the tones over the walls. Before `marks.put`, which passes them on to its parts.

    Between two spots the paint goes slowly from one to the other, and far from all of them it is
    as usual.
    """
    given = np.array([(t.hue, t.light, t.dust, t.rough) for t in tints])
    where = np.array([(t.across, t.up, t.wide, t.high) for t in tints])
    names = ("tint_hue", "tint_light", "tint_dust", "tint_rough")
    spread(walls, side, where, given, names)


def spread(
    walls: Sequence[Any], side: Side, where: np.ndarray, given: np.ndarray, names: Sequence[str]
) -> None:
    """Store numbers that fade out around their spots, as attributes with these names.

    `where` has the middle of each spot, across and up, and how far it reaches both ways. `given`
    has its numbers, one for each name.
    """
    bpy.context.view_layer.update()
    middle, reach = where[:, :2], where[:, 2:]
    for wall in walls:
        places = world_places(wall)
        lengths = _lengths(wall, places, side)
        if not len(lengths):
            raise RefusedError(f"'{wall.name}' has no face that is seen from the side '{side}'")
        longest = lengths.max()
        if longest > _COARSE:
            raise RefusedError(
                f"'{wall.name}' has faces up to {longest:.2f} m long, and a tint needs corners at "
                f"least every {_COARSE} m. Build it from smaller faces"
            )
        away = (side.flat(places)[:, None] - middle) / reach
        weight = np.exp(-(away**2).sum(axis=2))
        found = weight @ given / (weight.sum(axis=1, keepdims=True) + _USUAL)
        for i, name in enumerate(names):
            attributes.write(wall.data, name, "FLOAT", "POINT", found[:, i])


def _lengths(wall: Any, places: np.ndarray, side: Side) -> np.ndarray:
    """How long the faces are that are seen from a side: the diagonals of the boxes around them."""
    mesh = wall.data
    normals = np.empty(3 * len(mesh.polygons), np.float32)
    mesh.polygons.foreach_get("normal", normals)
    starts, corners = np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.loops), np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.loops.foreach_get("vertex_index", corners)
    there = places[corners]
    size = np.maximum.reduceat(there, starts) - np.minimum.reduceat(there, starts)
    outwards = np.array(wall.matrix_world.to_3x3()).T @ side.outwards
    return np.linalg.norm(size[normals.reshape(-1, 3) @ outwards > FACING], axis=1)


class Plaster(Marked):
    """One plaster, step by step from the paint to what lies on it."""

    cement = 1.0  # how much was smeared around its repairs and washed off again
    curled = 1.0  # how much the few ledges of a sound wall stand out
    proud = 1.0  # how much the rim of a repair does

    def __init__(self, material: Any, paint: Paint) -> None:
        super().__init__(material)
        self.of = paint
        self.stir = paint.stir
        self.skin = 0.15 + 0.85 * paint.worn  # new paint has filled the finest grain
        n = self.n
        # Blender's noise lies in rows along the axes. Turned, they are not seen.
        self.turned = n.vector(
            self.x,
            n.add(self.times(self.y, 0.8), self.times(self.z, 0.6)),
            n.subtract(self.times(self.z, 0.8), self.times(self.y, 0.6)),
        )
        self.bays = self.clouds(7, 6, 4, 0.5, warp=0.3)  # how an edge wanders
        self.mottle = self.clouds(26, 3, 5, 0.6)  # centimetres
        self.grain = self.clouds(190, 4, 3, 0.6)  # millimetres
        self.brush = self.clouds(1, 5, 5, 0.55, (11, 11, 1.0))  # washed downwards
        self.flow = self.streaks(self.brush, self.clouds(1, 5, 5, 0.55, (0.7, 0.7, 13)))
        self.fine_brush = self.clouds(1, 15, 4, 0.6, (60, 60, 2.6))
        self.flecks = self.clouds(27, 47, 6, 0.66)
        self.crumbs = n.step(self.clouds(42, 16, 3, 0.55), -1.2, 1.0, 0.25, 1.0)
        self.fray = n.add(self.bays, self.times(self.mottle, 0.3))

    def clouds(self, scale: float, seed: float, detail: float, roughness: float, *args, **more):
        if not args and "place" not in more:
            more["place"] = self.turned
        return super().clouds(scale, seed, detail, roughness, *args, **more)

    # --- colours

    def paint(self, rough: Any) -> Any:
        """Hue, light and dust go their own ways, and none of them has borders of its own."""
        n, paint = self.n, self.of
        hue, light, dust = (n.attribute(f"tint_{key}") for key in ("hue", "light", "dust"))
        # Paint that was kept, and films, where the scan shows a border.
        tone = n.attribute(f"{Mark.FADED}_tone")
        share = self.times(self.inside(Mark.FADED, (0.012, 0.03), (0.012, 0.06)), 0.8)
        hue = self.blend(share, hue, n.step(tone, 0.05, 0.3, -0.2, 0.75))
        light = self.blend(share, light, n.step(tone, 0.0, 0.8, -0.55, 0.3))
        dust = self.blend(share, dust, n.step(tone, 0.3, 0.9, 0.1, 0.9))
        # Beside a repair cement was smeared and washed off again.
        near = self.depth(Mark.REPAIR)
        near = self.times(n.step(near, -0.095, -0.01), n.step(self.bays, -1.8, 1.2, 0.15, 0.7))
        if self.cement != 1:
            near = self.times(near, self.cement)
        dust = n.larger(dust, near)
        hue = self.total(
            hue,
            self.times(self.clouds(0.7, 1, 3, 0.5), 0.16 * self.stir),
            self.times(self.clouds(3.1, 2, 4, 0.5, warp=0.3), 0.20 * self.stir),
            self.times(self.clouds(11, 7, 4, 0.5), 0.08 * self.stir),
            self.times(self.flecks, 0.26 * self.stir),
        )
        light = self.total(
            light,
            self.times(self.clouds(2.3, 8, 3, 0.5), 0.11 * self.stir),
            self.times(self.clouds(9, 13, 4, 0.55), self.between(rough, 0.04 * self.stir, 0.12)),
        )
        # The film was washed down in streaks, most where there is much of it.
        run = self.total(self.brush, self.times(self.clouds(2.6, 10, 4, 0.5), 0.6))
        washed = self.times(run, self.between(dust, 0.06 * self.stir, 0.19))
        # None of it lies where the paint is dark.
        dust = self.total(
            dust, washed, self.times(self.fine_brush, 0.03 * self.stir), self.times(light, 0.15)
        )
        dust = self.total(dust, self.times(self.clouds(31, 48, 6, 0.66), 0.05 * self.stir), 0.10)
        # In a few places it is torn, with a clear border.
        torn = n.step(self.clouds(5, 18, 8, 0.6, (1, 1, 0.7), warp=0.3), 0.25, 0.55)
        torn = self.times(torn, n.step(self.clouds(1.3, 9, 2, 0.5), 0.5, 1.4))
        dust = n.add(dust, self.times(torn, 0.22 * paint.worn))

        colour = n.mix(n.step(hue, -0.9, 0.0), paint.older, paint.main)
        colour = n.mix(self.straight(hue, 0.0, 1.0), colour, paint.second)
        # What is dark is deep in colour as well.
        colour = n.mix(self.straight(light, 0.0, -1.7), colour, paint.kept)
        colour = n.mix(self.times(share, n.step(tone, 0.12, 0.0)), colour, paint.kept)
        colour = n.mix(self.times(rough, 0.35), colour, paint.second)
        colour = n.mix(self.straight(dust, 0.0, 1.15), colour, paint.dust)
        return self.scale(colour, n.add(1, self.times(n.larger(light, -0.6), 0.2)))

    def straight(self, value: Any, start: float, end: float) -> Any:
        """From 0 at the start to 1 at the end, evenly. A mix cuts off what lies beyond."""
        return self.between(value, -start / (end - start), (1 - start) / (end - start))

    @cached_property
    def smeared(self) -> Any:
        """1 on a stain that was dragged sideways. That is only ever a film, thinner by its tone."""
        return self.n.attribute(f"{Mark.STAIN}_across")

    def stained(self, colour: Any) -> Any:
        """Dirt, and thin cement that ran down."""
        n = self.n
        tone = n.attribute(f"{Mark.STAIN}_tone")
        share = self.inside(Mark.STAIN, (0.003, 0.012), (0.004, 0.035))
        # On the grain of an old wall it holds here and there, and on new paint it is a film.
        least = 0.8 - 0.35 * self.of.worn
        dirt = n.step(self.total(self.flecks, self.grain), -2.4, 0.6, least, 0.95)
        dirt = self.times(dirt, n.step(tone, 0.05, 0.15, 1.0, 0.4))
        slurry = self.total(self.flow, self.bays, self.times(self.flecks, 0.7))
        # What ran down did so in drops, and what was dragged sideways is one soft film.
        thin = self.between(self.smeared, 0.2, 0.6)
        film = self.blend(self.smeared, n.step(tone, 0.8, 0.7), n.step(tone, 1.0, 0.35))
        slurry = self.times(n.step(slurry, -2.6, 2.2, thin, 0.95), film)
        cover = self.blend(n.step(tone, 0.2, 0.3), dirt, slurry)
        dried = n.mix(n.step(tone, 0.0, 0.5), self.of.dirt, self.of.slurry)
        return n.mix(self.times(share, cover), colour, dried)

    def soiled(self, colour: Any) -> Any:
        """What gathered below a lip or on top of it: a film in soft patches and short runs."""
        n = self.n
        patches = self.total(
            self.times(self.clouds(3.0, 51, 3, 0.5, warp=0.3), 0.8),
            self.times(self.brush, 0.3),
            self.times(self.mottle, 0.15),
        )
        # It only gets thinner and thicker, so a clean place stays clean and no speck stands alone.
        share = self.times(n.attribute(DIRT), n.step(patches, -1.8, 1.8, 0.6, 1.1))
        return n.mix(share, colour, n.mix(n.step(share, 0.25, 1.1), self.of.film, self.of.dirt))

    def limed(self, colour: Any) -> tuple[Any, Any]:
        """White lime lies on top of everything. Also where it is."""
        n = self.n
        away = self.total(self.depth(Mark.STAIN), self.times(self.mottle, 0.0012))
        share = self.times(n.step(away, -0.001, 0.006), n.step(n.attribute("stain_tone"), 0.7, 0.8))
        share = self.times(share, n.subtract(1, self.smeared))
        thin = n.step(self.total(self.times(self.grain, 0.5), self.flow), -1.8, 0.6, 0.35, 0.95)
        # In the hollows between the crumbs lies what the wall has lost.
        dark = 1 - 0.5 * self.of.worn
        lime = self.scale(self.of.lime, n.step(self.clouds(34, 36, 3, 0.55), -1.6, 1, dark, 1.0))
        thin = self.times(thin, n.step(n.attribute("stain_tone"), 0.75, 1.0, 0.45, 1.0))
        return n.mix(self.times(share, thin), colour, lime), share

    def written(self, colour: Any) -> Any:
        """Paint of another colour on top. It is thin where the brush ran dry."""
        n = self.n
        tone = n.attribute(f"{Mark.WRITING}_tone")
        share = self.inside(Mark.WRITING, (0.0005, 0.002), (0.0015, 0.012))
        thin = n.step(self.total(self.flecks, self.grain), -2.6, -0.6, 0.65, 0.97)
        return n.mix(self.times(share, thin), colour, n.mix(tone, *_WRITING))

    def gloss(self) -> tuple[Any, Any]:
        """How rough the skin is, and how much it mirrors."""
        return 0.92, 0.2

    def batch(self) -> Any:
        """How light the mortar is, 0 to 1. Each batch dried in soft clouds."""
        return self.total(
            self.n.attribute(f"{Mark.REPAIR}_tone"),
            self.times(self.n.attribute("tint_light"), 0.35),
            self.times(self.clouds(1.9, 11, 4, 0.5, warp=0.4), 0.09),
            self.times(self.clouds(6, 12, 5, 0.55), 0.07),
            self.times(self.mottle, 0.025),
        )

    def mortar(self) -> Any:
        n = self.n
        tone = self.batch()
        dark, usual, light = _MORTAR
        colour = n.mix(n.step(tone, 0, 0.5), dark, usual)
        colour = n.mix(n.step(tone, 0.5, 1), colour, light)
        # Yellowish here, bluish there, and traces of the paint around it.
        hue = self.clouds(2.4, 14, 4, 0.5)
        colour = n.mix(n.step(hue, 0.0, 2.2, 0, 0.4), colour, srgb(162, 153, 134))
        colour = n.mix(n.step(hue, 0.0, -2.2, 0, 0.35), colour, srgb(153, 152, 157))
        traces = self.total(self.clouds(4.0, 19, 5, 0.55), self.times(self.brush, 0.4))
        return n.mix(n.step(traces, 0.4, 2.6, 0, 0.4), colour, self.of.traces)

    def repair(self) -> Any:
        """Where the wall was repaired, 0 to 1."""
        return self.inside(Mark.REPAIR, (0.004, 0.012), (0.003, 0.055))

    def repaired(self, colour: Any, share: Any) -> Any:
        n = self.n
        edge = n.attribute(f"{Mark.REPAIR}_edge")
        thin = n.step(self.total(edge, self.times(self.fray, -0.1)), 0.5, 1.1, 1.0, 0.45)
        return n.mix(self.times(share, thin), colour, self.mortar())

    # --- shape, in metres

    def ledges(self, scale: float, seed: float, high: float, part: float) -> Any:
        """A thin coat that ends in a broken ledge here and there, and thins out elsewhere.

        `part` says how much of its edge can be seen, about -1 for much and 1 for little.
        """
        n = self.n
        # Most ledges climb to the right, as the float was moved.
        slanting = n.vector(
            self.x,
            self.times(n.add(self.y, self.z), 0.55),
            self.times(n.subtract(self.z, self.times(self.y, 0.8)), 1.1),
        )
        coat = self.clouds(scale, seed, 2, 0.4, warp=0.6, place=slanting)
        return self.broken(coat, self.clouds(scale * 1.7, seed + 50, 2, 0.5), high, part)

    def broken(self, coat: Any, pieces: Any, high: float, part: float) -> Any:
        """The ledges of a coat whose edge is where its clouds are 0."""
        n = self.n
        broken = n.step(pieces, part, part + 0.8)
        # Its rim bends up a little before it breaks off, and crumbles.
        rim = self.times(n.step(n.math("ABSOLUTE", coat), 0.45, 0.0), self.crumbs)
        shape = n.add(self.times(n.step(coat, -0.3, 0.3), 0.5), self.times(rim, 0.7))
        return self.times(shape, self.times(broken, high))

    def wall(self) -> Any:
        """What the float left: hardly anything in most places, and a little in some."""
        n, curls = self.n, self.of.worn * self.curled
        height = self.times(self.clouds(1.9, 20, 2, 0.45), 0.0008 * self.of.uneven)
        where = n.step(self.clouds(1.6, 26, 3, 0.5), 0.0, 1.6)
        height = n.add(height, self.times(self.clouds(9, 27, 5, 0.55), 0.00025 * self.of.uneven))
        height = n.add(height, self.times(self.ledges(4.5, 21, 0.0020 * curls, 0.7), where))
        lumps = n.step(self.clouds(38, 23, 2, 0.5), 1.7, 2.8)
        return n.add(height, self.times(lumps, self.between(where, 0.0002, 0.0018 * curls)))

    def scaled(self) -> Any:
        """Where the skin has come off: broken ledges of several coats, and quiet ground between."""
        n = self.n
        return self.total(
            self.times(self.clouds(9, 25, 4, 0.55), 0.0007),
            self.times(self.crumbs, 0.0008),
            # They crowd together in some places, and are few in others.
            self.times(
                n.step(self.clouds(3.4, 49, 2, 0.5), -0.8, 0.7, 0.35, 1.2),
                self.total(
                    self.ledges(4.6, 24, 0.0085, 0.0),
                    self.ledges(7.5, 37, 0.0066, 0.25),
                    self.ledges(12, 44, 0.0044, 0.4),
                ),
            ),
        )

    def trowelled(self) -> Any:
        """The surface of a repair: smooth, with a few shallow marks, and rough at a sunk edge."""
        n = self.n
        smooth = self.times(self.clouds(3.2, 28, 3, 0.45), 0.0012)
        marks = self.ledges(6, 29, 0.0014 * self.curled, 0.8)
        pits = self.times(n.step(self.clouds(30, 35, 2, 0.5), 2.1, 2.9), -0.0016)
        sharp = n.step(n.attribute(f"{Mark.REPAIR}_edge"), 0.22, 0.05)
        edge = self.times(sharp, n.step(self.depth(Mark.REPAIR), 0.05, 0.008))
        rough = self.total(self.ledges(9, 38, 0.0060, -0.1), self.times(self.crumbs, 0.0012))
        rough = self.times(rough, edge)
        return self.total(smooth, marks, pits, rough)

    def shape(self, repair: Any, lime: Any, rough: Any) -> Any:
        """The height of everything together."""
        n = self.n
        wall = n.add(self.wall(), self.times(self.scaled(), rough))
        height = self.blend(repair, wall, self.trowelled())
        # The rim of new mortar lies on the paint, or in a hole of it, or was wiped off.
        edge = n.attribute(f"{Mark.REPAIR}_edge")
        high = n.add(n.step(edge, 0.12, 0.2, -0.0045, 0.0032), n.step(edge, 0.3, 0.6, 0, -0.0032))
        least, most = 0.1 * self.proud, 1.25 * self.proud
        high = self.times(high, n.step(self.clouds(9, 39, 4, 0.55), -1.3, 0.9, least, most))
        step = self.inside(Mark.REPAIR, (0.005, 0.010), (0.004, 0.010))
        step = self.times(step, n.step(self.depth(Mark.REPAIR), 0.045, 0.005))
        depth = n.larger(self.depth(Mark.STAIN), 0)
        lump = self.times(self.times(n.smaller(depth, 0.02), 0.35), lime)
        hollow = self.times(n.step(depth, 0.0, 0.007), n.step(n.attribute("stain_tone"), 0.2, 0.15))
        hollow = self.times(hollow, n.step(n.attribute("stain_edge"), 0.2, 0.1))
        return self.total(
            height,
            self.times(step, high),
            lump,
            self.times(hollow, -0.006),
            self.times(self.mottle, 0.00014 * self.skin),
            self.times(self.grain, 0.00006 * self.skin),
        )


def make(paint: Paint, kind: type[Plaster] = Plaster) -> Any:
    """A material for walls that were painted in these colours."""
    material = bpy.data.materials.new("Plaster")
    s = kind(material, paint)
    n = s.n
    repair = s.repair()
    colour, lime = s.limed((0, 0, 0))
    rough = s.inside(Mark.FADED, (0.02, 0.02), (0.03, 0.03), inwards=0.02)
    rough = s.times(rough, n.step(n.attribute(f"{Mark.FADED}_edge"), 0.25, 0.0))
    rough = n.larger(rough, n.attribute("tint_rough"))
    normal = n.bump(s.shape(repair, lime, rough), 1.0)
    colour = s.stained(s.soiled(s.paint(rough)))
    colour = s.repaired(colour, repair)
    # Dust lies on what looks up, and dirt stays below what looks down.
    slope = n.split(normal)[2]
    slope = n.smaller(n.larger(s.times(slope, 1.0), -paint.below), paint.above)
    colour = s.scale(colour, n.add(1, slope))
    fine = s.times(s.mottle, s.between(rough, 0.009 * s.skin, 0.025))
    fine = s.total(fine, s.times(s.grain, 0.02 * s.skin))
    colour = s.scale(colour, n.add(1, fine))
    # Small dark holes, and grains of sand.
    specks = s.clouds(75, 17, 1, 0.4)
    colour = s.scale(colour, n.step(specks, 2.6, 3.2, 1.0, 1 - 0.35 * paint.worn))
    colour, _ = s.limed(colour)
    colour = s.written(colour)
    roughness, mirrors = s.gloss()
    n.finish(colour, roughness=roughness, normal=normal, Specular_IOR_Level=mirrors)
    return material


# --- lines scored into the fresh plaster, to look like blocks of stone


@dataclass(frozen=True)
class Scored:
    """One line, as seen from the side of the wall."""

    # Across and up, in metres of the building, and how clear the line still is there, 0 to 1.
    points: tuple[tuple[float, float, float], ...]


_HALF = 0.014  # half the width of the strip that carries a line, which is about 7 mm wide itself
_PIECE = 0.05  # the longest piece of a strip
_IN_FRONT = 0.0008  # of the wall


def score(
    walls: Sequence[Any],
    side: Side,
    lines: Sequence[Scored],
    name: str,
    paint: Paint = RED,
    wide: float = 1.0,
) -> Any:
    """The lines as one thing, just in front of the walls, which keep their shape.

    It darkens whatever is behind it, paint or mortar, and is clear beside the line. Where there is
    no wall, there is no line. `wide` is how many times as wide as usual the lines are.
    """
    bpy.context.view_layer.update()
    trees = [_tree(wall) for wall in walls]
    places: list[np.ndarray] = []
    faces: list[np.ndarray] = []
    values: dict[str, list[np.ndarray]] = {"across": [], "clear": [], "upright": []}
    count = 0
    for line in lines:
        given = np.array(line.points, dtype=float)
        length = np.concatenate([[0], np.linalg.norm(np.diff(given[:, :2], axis=0), axis=1)])
        length = np.cumsum(length)
        along = np.linspace(0, length[-1], max(2, int(np.ceil(length[-1] / _PIECE)) + 1))
        middle = np.stack([np.interp(along, length, given[:, i]) for i in range(3)], axis=1)
        is_upright = bool(abs(np.ptp(given[:, 1])) > abs(np.ptp(given[:, 0])))
        # From below to above a level line, and from the left to the right of an upright one.
        across = np.array([1.0, 0.0] if is_upright else [0.0, 1.0]) * _HALF * wide
        front = _IN_FRONT + 0.0003 * is_upright
        rows = []
        for sign in (-1, 1):
            rim = middle[:, :2] + sign * across
            rows.append([_on_the_wall(trees, side, point, front) for point in rim])
            values["across"].append(np.full(len(middle), float(sign)))
            values["clear"].append(middle[:, 2])
            values["upright"].append(np.full(len(middle), float(is_upright)))
        strip = np.array(rows).reshape(-1, 3)
        here = np.arange(len(middle) - 1)
        corners = np.stack([here, here + 1, here + 1 + len(middle), here + len(middle)], axis=1)
        a, b, _, d = np.moveaxis(strip[corners], 1, 0)
        if np.nansum(np.cross(b - a, d - a) @ side.outwards) < 0:
            corners = corners[:, ::-1]
        # Nothing where the wall ends, and nothing in the air where one part stands before another.
        depth = np.ptp(strip[corners] @ side.outwards, axis=1)
        faces.append(corners[depth < 2 * _HALF] + count)
        places.append(np.nan_to_num(strip))
        count += len(strip)
    mesh = bpy.data.meshes.new(name)
    used, corners = np.unique(np.concatenate(faces), return_inverse=True)
    mesh.from_pydata(np.concatenate(places)[used].tolist(), [], corners.reshape(-1, 4).tolist())
    for key, found in values.items():
        attributes.write(mesh, key, "FLOAT", "POINT", np.concatenate(found)[used])
    mesh.materials.append(_scored(paint))
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def _tree(wall: Any) -> Any:
    corners = world_places(wall).tolist()
    return BVHTree.FromPolygons(corners, [p.vertices[:] for p in wall.data.polygons])


def _on_the_wall(trees: Sequence[Any], side: Side, point: np.ndarray, front: float) -> np.ndarray:
    """The place in front of the wall that is seen there. Not a number: there is no wall."""
    place = side.deep(point)
    depth = seen_at(trees, side, place)
    if depth is None:
        return np.full(3, np.nan)
    return place + (depth + front) * side.outwards


def _scored(paint: Paint) -> Any:
    """Dirt in a line, dust on its lower lip, and nothing beside it."""
    name = f"Scored line in {paint.name} plaster"
    result = bpy.data.materials.get(name)
    if result is not None:
        return result
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    clear = n.attribute("clear")
    fray = s.clouds(110, 31, 3, 0.6)
    across = s.total(
        n.attribute("across"), s.times(s.clouds(14, 30, 3, 0.5), 0.045), s.times(fray, 0.04)
    )
    left = s.total(s.times(s.clouds(5, 32, 6, 0.62), 0.2), s.times(fray, 0.06), clear)
    left = n.step(left, 0.0, 0.95)
    width = n.step(s.clouds(20, 33, 4, 0.6), -1.5, 1.5, 0.12, 0.28)
    # A faint line is also a blurred one.
    blurred = n.add(width, n.step(clear, 0.9, 0.3, 0.0, 0.14))
    if paint.worn < 1:  # and new paint has half filled it
        blurred = n.add(blurred, 0.55 * (1 - paint.worn))
    dark = s.times(n.step(n.math("ABSOLUTE", across), blurred, 0.02), left)
    # A line that is hardly there is also hardly dark.
    dark = s.times(dark, n.math("POWER", clear, 2.3))
    tint = n.mix(dark, (1, 1, 1), paint.line)
    lip = n.step(n.math("ABSOLUTE", n.add(across, 0.42)), 0.32, 0.05)
    lip = s.times(s.times(lip, left), n.step(s.clouds(26, 34, 4, 0.7), -1.4, 1.2))
    lip = s.times(lip, n.step(clear, 0.75, 1.0, 0.0, 1.0))
    lip = s.times(lip, n.step(n.attribute("upright"), 0, 1, 1.0, 0.45))
    through = n.node("ShaderNodeBsdfTransparent", {"Color": tint})
    dust = n.node("ShaderNodeBsdfDiffuse", {"Color": paint.lip})
    n.node_output(n.node("ShaderNodeMixShader", {0: lip, 1: through, 2: dust}))
    return result


def crack(paint: Paint = RED) -> Any:
    """For the lines of `cracks.put` in plaster of these colours."""
    return cracks.material(f"Crack in {paint.name} plaster", paint.crack)
