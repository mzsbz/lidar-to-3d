"""The plaster of the nave, which nobody has painted for a long time. Runs in Blender only.

It is made like the other ones in plaster.py, with what their walls do not have:

- `flaked`, the red of the long walls. Near the ground a strong orange covers it, and higher up that
  lies in patches between the paler reds. In a few places the wall was scraped down to an old ochre.
  `orange` and `ochre` say where.
- The repairs in it have soft rims, and thin paint ran or was brushed over many of them. `wash` says
  how much, and how light the mortar is there.
- `worn_white`, the frames of its windows and doors. Its repairs are flakes with a clear border, and
  its thin cement is rust. `chip` says where small flakes came off as well.
- `bare`, mortar without paint.
- `rained`, the red of the back wall. Black growth ran down over it from the cover: that is what a
  stain below tone 0.7 is on it. From there on it is lime, as on the other walls. A stain of tone 0
  is a band of tar, which hides the paint. It was brushed on along a line, and is thinner and dusty
  at its border.
- `splashed`, the red of the rear wing's low walls: the dirt of the back wall lies along its foot,
  and the stripes and the lime of the long walls on it. `rolled` is the same, with straight pieces
  that were painted over in cream and white. `shaded` is for the back wall between them, whose dark
  foot fades upwards.
- `kerb` and `render`, the concrete of the strip around it, smooth and thrown on rough. `dark_kerb`
  is the strip behind it, which is brown with dirt.
- `sooty`, a white from which the dirt was never washed, at the top of the walls. `RED_LEFT` says
  where there was a red coat on it, and `CLIMBED` where the dirt climbs up from below.

Which place has how much of each was read from the scan. How a patch is torn, and where in it the
small flakes are, is invented.
"""

from collections.abc import Sequence
from dataclasses import astuple, dataclass, replace
from functools import cached_property
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit import plaster, stone
from rebuild.church.kit.plaster import RED, WHITE, Paint, Plaster
from rebuild.for_blender.nodes import srgb
from rebuild.outlines import Mark
from rebuild.views import Side

# Beside a white frame in the same photo the orange has 5 to 7 times as much red as blue light in
# it, and the usual red 2.5 to 3. Seen at y 13.55, z 2.58 and y 14.7, z 1.75 of the right wall.
_ORANGE = srgb(202, 120, 73), srgb(187, 103, 61)
_WASHED = srgb(170, 78, 56)  # where the orange is gone from the red below it, near the ground
_OCHRE = srgb(198, 158, 112)
# The stripes of the left wall, where cracks were filled. In the shade they have 1.4 to 1.7 times
# as much red against blue light in them as the wall beside them. Seen at y 24.7 and 30.4.
_STRIPE = srgb(186, 134, 102)
# The damp foot of the left wall, as the share of light that is left of the paint beside it. Seen at
# y 10.95 to 11.4, 12.4 and 13.1, z 1.3 to 1.5.
_DAMP = srgb(164, 184, 220)
# Its tones come from the scan, as tints, so its own clouds are weaker than those of the sample.
_FLAKED = replace(RED, name="flaked red", stir=0.6)
_CLIMB = 35  # degrees, of its ledges
# The runs of the back wall. Beside them the paint reflects 4 times as much red light, 2.8 times as
# much green and 1.7 times as much blue as the darkest tenth of them, at x -8.5, -7.6, 2 and 5.9.
_GROWTH = srgb(66, 60, 68), srgb(82, 74, 80)
_SPLASHED = srgb(66, 55, 52)  # browner, at x 10.2 and -10.6, z 1.6
# The foot of the wing's back wall is a dark violet brown: it has 0.23, 0.23 and 0.27 times the red,
# green and blue light of the red above it. Seen at x 4.6 to 9.4, z 2.45 to 2.6.
_DARK_FOOT = srgb(74, 49, 45)
# And the orange above it is deeper than on the other walls: against the red over it, it has 2 to 3
# times as much red light against blue. Seen at x 0 to 9.4, z 2.8 to 3.4.
_DEEP_ORANGE = srgb(190, 108, 61), srgb(176, 93, 50)
# The red of that wall itself has a little more violet in it than that of the others.
_SHADED = replace(
    _FLAKED,
    name="shaded red",
    main=srgb(180, 121, 106),
    second=srgb(163, 117, 124),
    older=srgb(185, 138, 121),
)
# The black band at the feet of the wing's upper walls. It has 0.05 of the light of the white frames
# in it on the right, in the haze of the photo from the air, and 0.015 on the left.
_TAR = srgb(36, 34, 38), srgb(54, 50, 53)
_TAR_EDGE = 0.003  # metres, how far its border wanders. On the right it is a line, true to 1 cm
_TAR_RIM = 0.12  # metres, from its border to where the coat is thick
# How rough it is and how much it mirrors, compared to paint. Invented: the photos show no gloss.
_GLOSS, _TAR_GLOSS = (0.92, 0.2), (0.7, 0.28)
# The word on the back wall. In its strokes 0.54, 0.53 and 0.69 of the light beside them are left.
_SPRAYED = srgb(50, 25, 31)
# Rust ran from three bars of the first balcony on the right of the nave. The darkest quarter of its
# points has 0.49, 0.40 and 0.36 times the red, green and blue light of the white beside it, and the
# photo is blurred there, so the colour is a little deeper.
_WORN_WHITE = replace(WHITE, name="worn white", slurry=srgb(150, 118, 94))
# Mortar that never had any paint, dirty from the ground, on the step of the left front door. Its
# base has 0.74, 0.71 and 0.67 times the red, green and blue light of a grey repair beside it, and
# its slab 0.59, 0.51 and 0.56 times. Seen at y 8.1 to 9.4, z 1.28 to 1.40.
_BARE = replace(
    RED,
    name="bare mortar",
    main=srgb(135, 128, 120),
    second=srgb(121, 110, 109),
    older=srgb(146, 134, 120),
    kept=srgb(92, 82, 76),
    dust=srgb(163, 156, 148),
    traces=srgb(140, 122, 112),
    worn=0.4,
    stir=0.7,
    below=0.2,
    above=0.3,
)
# The slats at the top of the back wall: a bluish grey, 0.3 times as bright as the red beside them.
_SLAB = replace(
    _BARE,
    name="dark slab",
    main=srgb(75, 73, 77),
    second=srgb(65, 63, 68),
    older=srgb(86, 83, 84),
    kept=srgb(52, 50, 54),
    dust=srgb(105, 103, 105),
    traces=srgb(84, 80, 80),
)
# Where the wall was painted over, cream and white. Beside a white frame in the same photo the cream
# reflects 0.99 times as much red light, 0.90 as much green and 0.65 as much blue, and the white
# 1.06, 1.02 and 0.99 times. Seen at y 35.7 and 40.7, z 2.9, right of the rear wing.
_ROLLED = srgb(228, 216, 181), srgb(236, 230, 220)
_SMUDGE = srgb(122, 98, 82)  # on the cream, at y 42.7, z 3.05
# The strip around the rear wing. In the shade its face has 0.19, 0.12 and 0.13 times the red, green
# and blue light of a window frame beside it on the left, and 0.45, 0.37 and 0.33 times where it is
# cleanest. On the right, in the sun, it has 0.42, 0.25 and 0.19 times that of a frame.
_KERB = replace(
    _BARE,
    name="dirty concrete",
    main=srgb(122, 106, 102),
    second=srgb(104, 90, 92),
    older=srgb(136, 120, 106),
    kept=srgb(70, 53, 51),
    dust=srgb(162, 149, 139),
    traces=srgb(130, 116, 108),
    dirt=srgb(58, 48, 46),
    stir=0.8,
)
# Behind the wing the whole strip is dark and brown: it has 0.21, 0.19 and 0.23 times the red, green
# and blue light of the wall above it. Seen at x 4.6 to 10, z 2.2 to 2.45.
_DARK_KERB = replace(
    _KERB,
    name="dark concrete",
    main=srgb(104, 78, 73),
    second=srgb(92, 68, 67),
    older=srgb(112, 86, 75),
    kept=srgb(70, 48, 45),
    dust=srgb(140, 116, 106),
    traces=srgb(110, 86, 79),
    above=1.0,  # its top is lighter with dust
)
_RENDER = replace(
    _KERB,
    name="rough concrete",
    main=srgb(154, 121, 101),
    second=srgb(138, 113, 103),
    older=srgb(166, 129, 100),
    kept=srgb(96, 70, 56),
    dust=srgb(176, 156, 140),
    above=0.7,
)
# The pale bands of the back wall of the rear wing reflect 1.15 times as much red light as the paint
# beside them, 1.65 times as much green and 1.5 times as much blue. Seen at x -6.3 and -3.7.
_SAND = srgb(204, 184, 148)
_UNDER = srgb(134, 124, 115), srgb(146, 119, 98)  # below its small flakes: old mortar, and a brown
# Dirt that ran down from the tops of the low walls. The first colour is what a thin film of it
# leaves of the paint's light, the other two a thick crust, where it is oldest and where the rain
# still washes it. In the sun of the photos from the air the lower half of the nave's panels has 0.2
# of the light of the paint above it. Seen at y 22 to 31, left.
_SOOT = srgb(168, 157, 146), srgb(70, 62, 56), srgb(100, 89, 79)
# What is left of the red on the panels of the low walls, thin and brown.
_FADED_RED = srgb(205, 176, 158), srgb(170, 124, 104)
RED_LEFT = "red_left"
# Where dirt climbs up a wall from what lies below: how far down a place is, from 0, where it
# begins, to 1, where it covers all, and how much growth and how much of the red there is then.
CLIMBED, GROWTH_BELOW, RED_BELOW = "climbed", "growth_below", "red_left_below"


@dataclass(frozen=True)
class Spot:
    """How much of something there is around a place, 0 to 1. As in `plaster.Tint`: across, up, and
    how far it reaches both ways. A share of a half lies in patches that cover half of the wall."""

    across: float
    up: float
    wide: float
    high: float
    share: float


@dataclass(frozen=True)
class Wash:
    """What lies on the repairs around a place."""

    across: float
    up: float
    wide: float
    high: float
    paint: float  # how much of the paint beside it shows on the mortar, 0 to 1
    light: float = 0.0  # added to the tone of the repairs


# All of these come before `marks.put`, which passes the numbers on to its parts.


def orange(walls: Sequence[Any], side: Side, spots: Sequence[Spot]) -> None:
    """Where the strong orange is left on the red."""
    _spread(walls, side, spots, ("coat_orange",))


def ochre(walls: Sequence[Any], side: Side, spots: Sequence[Spot]) -> None:
    """Where the red was scraped off."""
    _spread(walls, side, spots, ("coat_ochre",))


def chip(walls: Sequence[Any], side: Side, spots: Sequence[Spot]) -> None:
    """Where the white came off in small flakes."""
    _spread(walls, side, spots, ("chipped",))


def wash(walls: Sequence[Any], side: Side, washes: Sequence[Wash]) -> None:
    _spread(walls, side, washes, ("wash_paint", "wash_light"))


def _spread(walls: Sequence[Any], side: Side, spots: Sequence[Any], names: Sequence[str]) -> None:
    values = np.array([astuple(spot) for spot in spots])
    plaster.spread(walls, side, values[:, :4], values[:, 4:], names)


class _Flaked(Plaster):
    """Coats that scale off in long ledges, which climb to the right by about 35 degrees.

    The ledges are 10 to 25 cm long, with quiet ground between them. Seen at y 19.6 to 21.3, z 3.0
    to 4.6 of the right wall.
    """

    cement = 0.45
    curled = 0.25  # the scan shows hardly any on this wall
    proud = 0.35
    even = 0.35  # how much of the orange lies evenly, and not in patches
    ran = 0.3  # how far the rain drew the orange out into streaks
    seams = 0.26  # how dark the dirt is that gathered where the mortar ends
    deep = 0.75  # how much of a deep red looks through the orange
    shreds = 1.0  # how much of the lime is left where it is thinnest, by its tone
    oranges = _ORANGE

    # --- colours

    def paint(self, rough: Any) -> Any:
        n = self.n
        colour = super().paint(rough)
        # A patch is 20 to 60 cm large, and water washed its border a little downwards.
        torn = self.clouds(2.3, 61, 7, 0.62, warp=0.35)
        torn = self.total(torn, self.times(self.brush, self.ran), self.times(self.flecks, 0.12))
        # Between the patches a part of it is left everywhere.
        left = n.mix(self.even, self._left("coat_orange", torn, 1.0), n.attribute("coat_orange"))
        tone = self.total(self.clouds(3.3, 62, 4, 0.55), self.times(self.brush, 0.5))
        orange = n.mix(n.step(tone, -1.6, 1.9), *self.oranges)
        orange = self.scale(orange, n.add(1, self.times(n.attribute("tint_light"), 0.16)))
        orange = self.scale(orange, n.add(1, self.times(self.clouds(9, 13, 4, 0.55), 0.03)))
        # In some places a deep red looks through.
        gone = self.total(self.clouds(3.1, 69, 7, 0.6, warp=0.3), self.times(self.flecks, 0.2))
        orange = n.mix(n.step(gone, 0.75, 1.9, 0.0, self.deep), orange, _WASHED)
        # It is a thin coat, so what is below shows in the hollows of the grain.
        thin = n.step(self.total(self.flecks, self.grain), -2.6, 0.4, 0.62, 0.93)
        colour = n.mix(self.times(left, thin), colour, orange)
        # The scraper went up and down and to the side, and left the ochre in streaks.
        side = self.clouds(3.2, 65, 7, 0.68, (1, 1, 2.6), warp=0.2)
        down = self.clouds(9, 66, 6, 0.66, (2.6, 2.6, 0.55))
        bare = self._left(
            "coat_ochre", self.total(self.times(side, 0.75), self.times(down, 0.6)), 0.55
        )
        ochre = self.scale(_OCHRE, n.step(self.mottle, -2.0, 1.6, 0.86, 1.04))
        return n.mix(self.times(bare, 0.85), colour, ochre)

    def _left(self, name: str, clouds: Any, soft: float) -> Any:
        """Where there is some of it: a share of the wall that is as large as the number stored."""
        n = self.n
        share = n.attribute(name)
        found = n.step(self.total(clouds, self.between(share, -2.5, 2.5)), -soft, soft)
        return self.times(found, n.step(share, 0.01, 0.08))

    @cached_property
    def trowel(self) -> Any:
        """Where a rim is soft, and how far it wanders: longer waves than those of torn paint."""
        return self.clouds(3.1, 63, 2, 0.5)

    def repair(self) -> Any:
        """The mortar was wiped off at most rims, more here and less there. A sunk one is broken."""
        n = self.n
        edge = n.attribute(f"{Mark.REPAIR}_edge")
        depth = self.depth(Mark.REPAIR)
        # Its outline is uneven in all sizes, from the grain to the hand that led the float.
        torn = self.times(self.clouds(13, 70, 6, 0.66), n.step(edge, 0.12, 0.3, 0.004, 0.0065))
        away = self.total(depth, torn, self.times(self.trowel, self.between(edge, 0.001, 0.009)))
        wiped = n.step(self.clouds(1.9, 64, 3, 0.55), -1.3, 1.3, 0.25, 1.6)
        width = self.times(self.between(edge, 0.002, 0.045), wiped)
        found = n.step(away, self.times(width, -1), width)
        return self.times(found, n.step(depth, -0.098, -0.07))

    def repaired(self, colour: Any, share: Any) -> Any:
        n = self.n
        # Paint ran over the mortar in streaks, and was rubbed off where it stands out.
        ran = self.total(
            self.times(self.brush, 0.55), self.times(self.clouds(5.5, 67, 5, 0.6), 0.6)
        )
        wash = n.attribute("wash_paint")
        wash = n.add(wash, self.times(ran, self.between(wash, 0.03, 0.2)))
        wash = n.smaller(n.larger(wash, 0), 0.9)
        mortar = self.mortar()
        # Dirt gathered in the seam where the mortar ends with an edge.
        # A shadow of it is left where the rim was wiped.
        rim = self.times(n.math("ABSOLUTE", n.subtract(share, 0.45)), 2.2)
        near = n.step(n.math("ABSOLUTE", self.depth(Mark.REPAIR)), 0.035, 0.012)
        seam = self.times(n.step(rim, 0.95, 0.1), near)
        seam = self.times(seam, n.step(self.clouds(2.7, 68, 4, 0.6), -0.6, 1.2, 0.02, self.seams))
        found = n.mix(self.times(share, n.subtract(1, wash)), colour, mortar)
        return self.scale(found, n.subtract(1, seam))

    def batch(self) -> Any:
        return self.n.add(super().batch(), self.n.attribute("wash_light"))

    def mortar(self) -> Any:
        """Beside the towers it is darker than any other: there its tone falls below 0."""
        return self.scale(super().mortar(), self.n.step(self.batch(), -0.5, 0.0, 0.55, 1.0))

    def stained(self, colour: Any) -> Any:
        """A stain of tone 0 is damp that rises from the ground. It darkens the paint and has no
        grain of its own."""
        found = self.n.step(self.n.attribute(f"{Mark.STAIN}_tone"), 0.005, 0.015)
        return self.n.mix(found, self.damp(colour), super().stained(colour))

    def damp(self, colour: Any) -> Any:
        n = self.n
        torn = self.total(
            self.depth(Mark.STAIN),
            self.times(self.clouds(6, 80, 6, 0.62, warp=0.2), 0.018),
            self.times(self.clouds(21, 81, 5, 0.62, (1, 1, 0.45)), 0.009),
        )
        wet = self.total(self.clouds(4, 82, 5, 0.6), self.times(self.mottle, 0.4))
        share = self.times(n.step(torn, -0.012, 0.03), n.step(wet, -2.2, 1.2, 0.6, 1.0))
        return n.mix(share, colour, _DAMP, "MULTIPLY")

    def written(self, colour: Any) -> Any:
        """What was brushed onto the red, by its tone. 0 is the dark blue of letters and a quarter
        the ochre of the stripes. From 0.4 on it is lime that got on the wall when a frame was
        painted, and that the weather left in shreds."""
        n = self.n
        kind = n.attribute(f"{Mark.WRITING}_tone")
        letters = super().written(colour)
        lime = self.limed_over(colour)
        striped = n.mix(self.times(self.stripe, self.stripe_left), colour, self.stripe_paint)
        found = n.mix(n.step(kind, 0.12, 0.14), letters, striped)
        return n.mix(n.step(kind, 0.36, 0.38), found, lime)

    @cached_property
    def stripe(self) -> Any:
        """Where a stripe is. The brush ran along a line, but its edge is torn by now."""
        n = self.n
        torn = self.total(
            self.depth(Mark.WRITING),
            self.times(self.clouds(13, 78, 6, 0.66), 0.006),
            self.times(self.trowel, 0.004),
        )
        soft = self.between(n.attribute(f"{Mark.WRITING}_edge"), 0.001, 0.03)
        kind = n.attribute(f"{Mark.WRITING}_tone")
        found = n.step(torn, self.times(soft, -1), soft)
        return self.times(found, self.times(n.step(kind, 0.12, 0.14), n.step(kind, 0.38, 0.36)))

    @cached_property
    def stripe_left(self) -> Any:
        """The rain washed it thin in long streaks."""
        run = self.total(self.brush, self.times(self.clouds(3.1, 79, 5, 0.6, (1, 1, 0.5)), 0.7))
        thin = self.total(run, self.times(self.flecks, 0.35))
        return self.n.step(thin, -2.6, -0.4, 0.3, 0.93)

    @property
    def stripe_paint(self) -> Any:
        n = self.n
        light = self.total(
            self.times(self.clouds(2.3, 8, 3, 0.5), 0.035), self.times(self.mottle, 0.02)
        )
        light = n.add(light, self.times(n.attribute("tint_light"), 0.1))
        return self.scale(_STRIPE, n.add(1, light))

    def limed_over(self, colour: Any) -> Any:
        n = self.n
        torn = self.total(
            self.depth(Mark.WRITING),
            self.times(self.clouds(30, 75, 6, 0.68), 0.005),
            self.times(self.clouds(7, 76, 3, 0.5), 0.005),
        )
        left = self.total(self.clouds(16, 77, 6, 0.66), self.times(self.flecks, 0.5))
        left = n.step(left, -2.2, -0.3, 0.15, 0.95)
        share = self.times(n.step(torn, 0.0, 0.004), left)
        kind = n.attribute(f"{Mark.WRITING}_tone")
        share = self.times(share, n.step(kind, 0.4, 0.6, self.shreds, 1.0))
        return n.mix(share, colour, self.scale(WHITE.lime, n.step(kind, 0.4, 1.0, 0.7, 1.0)))

    # --- shape

    def shape(self, repair: Any, lime: Any, rough: Any) -> Any:
        """The mortar below a stripe stands out by 2 to 4 mm."""
        return self.n.add(super().shape(repair, lime, rough), self.times(self.stripe, 0.003))

    @cached_property
    def climbing(self) -> Any:
        """The place on an upright wall. Patterns are long along the ledges, short across them."""
        n, level = self.n, self.n.add(self.x, self.y)
        rise, run = np.sin(np.radians(_CLIMB)), np.cos(np.radians(_CLIMB))
        along = n.add(self.times(level, run), self.times(self.z, rise))
        across = n.subtract(self.times(self.z, run), self.times(level, rise))
        return n.vector(self.times(along, 0.45), self.times(across, 1.25), 0.0)

    def long_ledges(self, scale: float, seed: float, high: float, part: float) -> Any:
        coat = self.clouds(scale, seed, 2, 0.4, warp=0.6, place=self.climbing)
        return self.broken(coat, self.clouds(scale * 1.2, seed + 50, 2, 0.5), high, part)

    def scaled(self) -> Any:
        few = self.n.step(self.bays, -0.6, 0.8)
        return self.total(
            self.times(self.clouds(9, 25, 4, 0.55), 0.0006),
            self.times(self.crumbs, 0.0004),
            self.long_ledges(3.4, 24, 0.0070, -0.1),
            self.long_ledges(6.2, 37, 0.0050, 0.3),
            self.times(self.long_ledges(11, 44, 0.0040, 0.6), few),
        )


class _Rained(_Flaked):
    """The red with the black runs that begin at the cover of the back wall."""

    torn_dirt = 0.022  # metres, how far the border of splashed dirt wanders
    soft_dirt = 0.085  # metres, how far a stain fades on both sides of its border at most
    least = 0.68  # how much of the growth lies where it is thinnest
    dirt = _SPLASHED

    @cached_property
    def tar(self) -> Any:
        """Which of the stains are tar."""
        return self.n.step(self.n.attribute(f"{Mark.STAIN}_tone"), 0.015, 0.005)

    def gloss(self) -> tuple[Any, Any]:
        share = self.times(self.inside(Mark.STAIN, (0.002, 0.01), (0.002, 0.01)), self.tar)
        rough, mirrors = zip(_GLOSS, _TAR_GLOSS, strict=True)
        return self.between(share, *rough), self.between(share, *mirrors)

    def repaired(self, colour: Any, share: Any) -> Any:
        """The growth lies on the mortar as well."""
        kind = self.n.attribute(f"{Mark.STAIN}_tone")
        colour = super().repaired(colour, share)
        return self.n.mix(self.n.step(kind, 0.71, 0.69), colour, self.overgrown(colour))

    def stained(self, colour: Any) -> Any:
        found = self.n.step(self.n.attribute(f"{Mark.STAIN}_tone"), 0.69, 0.71)
        return self.n.mix(found, colour, super().stained(colour))

    def written(self, colour: Any) -> Any:
        """Black from a spray can. It is thin, so the red shines through, and has no sharp edge."""
        share = self.inside(Mark.WRITING, (0.002, 0.003), (0.004, 0.018))
        thin = self.n.step(self.total(self.mottle, self.bays), -2.0, 1.2, 0.5, 0.72)
        return self.n.mix(self.times(share, thin), colour, _SPRAYED)

    def overgrown(self, colour: Any) -> Any:
        """Growth has no border of its own. It follows the water down, in finer and finer runs.

        A stain that runs across is the dirt that rain splashed up from the roof of the rear wing.
        It lies in clouds.
        """
        n, splashed, tar = self.n, self.smeared, self.tar
        cloudy = n.step(n.add(splashed, tar), 0, 1)
        long = self.blend(
            cloudy, self.clouds(1, 95, 5, 0.6, (9, 9, 0.9)), self.clouds(5, 97, 5, 0.6, warp=0.3)
        )
        streaks = self.clouds(1, 96, 5, 0.62, (33, 33, 2.6))
        fine = self.blend(cloudy, streaks, self.mottle)
        soft = self.between(n.attribute(f"{Mark.STAIN}_edge"), 0.006, self.soft_dirt)
        wanders = self.blend(tar, self.between(splashed, 0.010, self.torn_dirt), _TAR_EDGE)
        torn = self.total(
            self.depth(Mark.STAIN), self.times(long, wanders), self.times(fine, 0.003)
        )
        share = n.step(torn, self.times(soft, -0.85), soft)
        run = self.total(
            self.times(long, 0.55), self.times(fine, 0.4), self.times(self.flecks, 0.25)
        )
        much = n.step(n.attribute(f"{Mark.STAIN}_tone"), 0.0, 0.7, 0.98, 0.16)
        much = self.times(much, n.step(run, -2.0, 1.2, self.least, 1.05))
        dark = n.mix(n.step(self.mottle, -1.8, 1.8), *_GROWTH)
        dark = n.mix(splashed, dark, self.dirt)
        # A coat of tar covers all, a little less along its border. Dust lies there, and below it
        # the rain left faint streaks.
        rim = n.step(self.depth(Mark.STAIN), _TAR_RIM, 0.0)
        much = self.blend(tar, much, self.between(rim, 0.97, 0.88))
        dust = self.total(
            self.times(streaks, 0.7), self.times(self.mottle, 0.5), self.times(rim, 1.4)
        )
        dark = n.mix(tar, dark, n.mix(n.step(dust, -0.6, 2.6), *_TAR))
        return n.mix(self.times(share, much), colour, dark)


class _Splashed(_Rained):
    """The low walls of the rear wing. Dirt from the ground lies along their foot, over the paint
    and the repairs, and what was brushed onto the red is the same as on the long walls."""

    even = 0.8
    ran = 0.0
    seams = 0.1
    deep = 0.3
    shreds = 0.45
    torn_dirt = 0.012
    least = 0.9

    def __init__(self, *arguments: Any) -> None:
        """The scan shows hardly any streaks on these walls, but soft clouds."""
        super().__init__(*arguments)
        cloudy = self.clouds(4.4, 100, 5, 0.6)
        self.brush = self.total(self.times(self.brush, 0.3), self.times(cloudy, 0.7))

    def paint(self, rough: Any) -> Any:
        """Where a faded area has a tone below 0.09, a deep red lies on the orange as well."""
        n = self.n
        deep = self.inside(Mark.FADED, (0.004, 0.02), (0.004, 0.03))
        deep = self.times(deep, n.step(n.attribute(f"{Mark.FADED}_tone"), 0.095, 0.085))
        return n.mix(self.times(deep, 0.65), super().paint(rough), self.of.kept)

    def mortar(self) -> Any:
        """The lighter it is, the more yellow sand is in it."""
        sand = self.n.step(self.batch(), 0.0, 0.8, 0.15, 0.45)
        return self.n.mix(sand, super().mortar(), _SAND)

    def written(self, colour: Any) -> Any:
        return _Flaked.written(self, colour)


class _Shaded(_Splashed):
    """The lower back wall. Its dark foot has no tufts, but fades upwards over 25 cm."""

    torn_dirt = 0.006
    soft_dirt = 0.15
    least = 1.0
    dirt = _DARK_FOOT
    oranges = _DEEP_ORANGE


class _Rolled(_Splashed):
    """The red with straight pieces that were painted over with a roller."""

    def written(self, colour: Any) -> Any:
        """Such a piece is writing with a sharp edge. Tone 0.4 is the cream and 1 the white. There a
        faded area is a yellower coat, and a stain lies on top."""
        n = self.n
        torn = self.total(
            self.depth(Mark.WRITING),
            self.times(self.clouds(24, 86, 5, 0.62), 0.0025),
            self.times(self.trowel, 0.002),
        )
        tone = n.attribute(f"{Mark.WRITING}_tone")
        rolled = self.times(
            n.step(tone, 0.36, 0.38), n.step(n.attribute(f"{Mark.WRITING}_edge"), 0.22, 0.18)
        )
        share = self.times(n.step(torn, -0.0015, 0.0025), rolled)
        yellow = self.times(
            self.inside(Mark.FADED, (0.006, 0.03), (0.006, 0.05)),
            n.attribute(f"{Mark.FADED}_tone"),
        )
        # The roller left it a little thinner here and there, and dust lies in its grain.
        cloudy = self.total(self.clouds(1.7, 87, 4, 0.55), self.times(self.brush, 0.4))
        white = self.total(n.step(tone, 0.4, 1.0), self.times(cloudy, 0.07))
        paint = n.mix(n.subtract(white, self.times(yellow, 0.75)), *_ROLLED)
        paint = self.scale(paint, n.step(self.total(cloudy, self.flecks), -3.4, 0.6, 0.93, 1.0))
        cover = n.step(self.total(self.flecks, self.times(self.grain, 0.7)), -3.6, -1.6, 0.85, 0.99)
        colour = n.mix(rolled, super().written(colour), colour)
        colour = n.mix(self.times(share, cover), colour, paint)
        dirty = self.times(self.inside(Mark.STAIN, (0.004, 0.02), (0.004, 0.05)), share)
        much = n.step(n.attribute(f"{Mark.STAIN}_tone"), 0.1, 0.6, 0.5, 0.1)
        return n.mix(self.times(dirty, much), colour, _SMUDGE)


class _Render(Plaster):
    """Concrete that was thrown on. Its grains are 5 to 25 mm large where `plaster.Tint.rough` is 1,
    and it is smooth where that is 0. Seen at y 41.5 to 45.5 right of the rear wing."""

    def paint(self, rough: Any) -> Any:
        """Its grains are dark and light, and dust lies between them."""
        n = self.n
        speckle = self.total(
            self.clouds(105, 98, 4, 0.7), self.times(self.clouds(29, 99, 3, 0.5), 0.35)
        )
        change = n.step(speckle, -2.0, 2.0, -0.36, 0.42)
        return self.scale(super().paint(rough), n.add(1, self.times(rough, change)))

    def scaled(self) -> Any:
        return self.total(
            self.times(self.clouds(80, 88, 5, 0.7), 0.0010),
            self.times(self.clouds(24, 89, 3, 0.5), 0.0006),
        )


class _WornWhite(Plaster):
    """Paint that came off jambs and boards in upright slivers, 3 to 20 mm wide."""

    cement = 0.0

    @cached_property
    def slivers(self) -> Any:
        return self.clouds(34, 71, 6, 0.68, (1, 1, 0.3), warp=0.15)

    @cached_property
    def splinters(self) -> Any:
        return self.clouds(105, 72, 4, 0.6, (1, 1, 0.24))

    @cached_property
    def small(self) -> Any:
        """Where small flakes came off. They are as ragged as the slivers of the scan, and crowd
        together."""
        n = self.n
        lost = n.attribute("chipped")
        crowd = self.clouds(6.5, 73, 3, 0.55, (1, 1, 0.45))
        found = self.total(
            self.times(self.slivers, 0.8), self.times(self.splinters, 0.4), self.times(crowd, 0.75)
        )
        found = self.total(found, self.between(lost, -3.4, 0.9))
        # Around them the paint is worn thin.
        found = n.larger(n.step(found, -0.1, 0.1), n.step(found, -1.0, -0.4, 0.0, 0.3))
        return self.times(found, n.step(lost, 0.01, 0.05))

    def repair(self) -> Any:
        # A flake is so narrow that no corner of a face lies inside, so it begins 2 mm further out.
        # Its border is torn like the small ones, by about 5 mm.
        torn = self.total(
            self.depth(Mark.REPAIR),
            self.times(self.slivers, 0.0045),
            self.times(self.splinters, 0.0022),
        )
        return self.n.larger(self.n.step(torn, -0.003, -0.001), self.small)

    def mortar(self) -> Any:
        """Old mortar below the paint, browner in some places."""
        n = self.n
        brown = n.step(
            self.total(self.clouds(8, 74, 4, 0.55), self.times(self.mottle, 0.4)), -0.6, 1.6
        )
        under = n.mix(brown, *_UNDER)
        under = self.scale(under, n.step(self.total(self.mottle, self.grain), -2.4, 2.0, 0.78, 1.1))
        return n.mix(
            n.step(self.depth(Mark.REPAIR), -0.004, 0.004, 0, 0.6), under, super().mortar()
        )


class _Sooty(Plaster):
    """What the rain runs over at the top of a wall: dirt lies in the grooves of its mouldings and
    ran down in streaks. How much of it there is comes as `stone.GROWTH`, from 0 to 1. `RED_LEFT`
    says how much is left of a red coat on the white, which stands in upright flecks. On a panel
    the dirt climbs up from the ledge below it as well, where it has `GROWTH_BELOW`."""

    @cached_property
    def ran(self) -> Any:
        return self.total(
            self.times(self.clouds(1, 90, 5, 0.6, (6, 6, 1.1)), 0.6),
            self.times(self.clouds(1, 91, 5, 0.62, (27, 27, 3.0)), 0.4),
            self.times(self.clouds(2.6, 92, 5, 0.6), 0.55),
            self.times(self.flecks, 0.2),
        )

    @cached_property
    def climbed(self) -> Any:
        """Where the dirt from below is. Its edge goes up and down, in tufts and in longer waves."""
        n = self.n
        uneven = self.total(
            self.times(self.ran, 0.16), self.times(self.clouds(1.3, 103, 4, 0.6), 0.2)
        )
        found = n.step(n.add(n.attribute(CLIMBED), uneven), 0.15, 0.85)
        return self.times(found, n.step(n.attribute(GROWTH_BELOW), 0.0, 0.01))

    def paint(self, rough: Any) -> Any:
        n = self.n
        colour = super().paint(rough)
        left = self.blend(self.climbed, n.attribute(RED_LEFT), n.attribute(RED_BELOW))
        fleck = self.total(
            self.times(self.clouds(1, 93, 6, 0.66, (17, 17, 4.5), warp=0.2), 0.8),
            self.times(self.clouds(1.7, 94, 4, 0.55), 0.6),
            self.times(self.flecks, 0.3),
        )
        # Where most of it is left it lies as an even coat, and deeper.
        worn = self.total(self.times(self.mottle, 0.55), self.times(self.ran, 0.45))
        red = n.mix(n.step(self.total(worn, self.between(left, -0.6, 1.1)), -1.8, 1.8), *_FADED_RED)
        found = n.step(self.total(fleck, self.between(left, -3.0, 2.6)), -1.4, 1.8, 0.0, 0.9)
        colour = n.mix(self.times(found, n.step(left, 0.0, 0.08)), colour, red)

        much = self.blend(self.climbed, n.attribute(stone.GROWTH), n.attribute(GROWTH_BELOW))
        ran = self.ran
        some = n.step(much, 0.0, 0.08)
        # First it is a thin film, and only where there is much of it does it turn black.
        calm = self.times(ran, 0.7)
        film = n.step(self.total(calm, self.between(much, -1.8, 6.0)), -2.2, 2.6, 0.0, 0.95)
        dark = n.step(self.total(calm, self.between(much, -6.0, 4.2)), -2.0, 2.4, 0.0, 0.92)
        colour = n.mix(self.times(film, some), colour, _SOOT[0], "MULTIPLY")
        crust = self.total(self.times(ran, 0.8), self.times(self.flecks, 0.5))
        crust = n.mix(n.step(crust, 2.0, -2.0), *_SOOT[1:])
        return n.mix(self.times(dark, some), colour, crust)


def sooty(paint: Paint) -> Any:
    """One of the usual paints, for a place below which dirt gathers."""
    return _once(replace(paint, name=f"sooty {paint.name}"), _Sooty)


def flaked() -> Any:
    """The red of the long walls."""
    return _once(_FLAKED, _Flaked)


def rained() -> Any:
    """The red of the back wall."""
    return _once(replace(_FLAKED, name="rained red"), _Rained)


def splashed() -> Any:
    """The red of the low walls of the rear wing."""
    return _once(replace(_FLAKED, name="splashed red"), _Splashed)


def rolled() -> Any:
    """The same on the right, where pieces are painted over."""
    return _once(replace(_FLAKED, name="painted over red"), _Rolled)


def shaded() -> Any:
    """The red of the back wall of the rear wing."""
    return _once(_SHADED, _Shaded)


def kerb() -> Any:
    """The strip around the rear wing on the left."""
    return _once(_KERB, _Render)


def dark_kerb() -> Any:
    """The same strip at the back."""
    return _once(_DARK_KERB, _Render)


def render() -> Any:
    """The same strip on the right, where the sun reaches it."""
    return _once(_RENDER, _Render)


def worn_white() -> Any:
    """The white of their windows and doors."""
    return _once(_WORN_WHITE, _WornWhite)


def bare() -> Any:
    """The mortar of a doorstep."""
    return _once(_BARE, Plaster)


def slab() -> Any:
    """The dark slats in the opening of the back wall."""
    return _once(_SLAB, Plaster)


def _once(paint: Paint, kind: type[Plaster]) -> Any:
    name = f"{paint.name} plaster"
    found = bpy.data.materials.get(name)
    if found is None:
        found = plaster.make(paint, kind)
        found.name = name
    return found
