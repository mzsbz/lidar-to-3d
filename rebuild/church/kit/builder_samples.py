"""The samples of the builders, each at its place in the church and measured there.

A plain white wall stands behind some of them, because a frame is seen by the shadow at its edge.
All numbers are metres, from the scan's points. Runs in Blender only.
"""

from collections.abc import Sequence
from typing import Any

from rebuild.church import kit
from rebuild.church.kit import builders
from rebuild.church.kit.builders import Bar, Disc, Frame, Spot, chords, diamonds
from rebuild.church.kit.materials import WHITE
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, arc, disc, relief
from rebuild.views import Side

# From the foot of the slab to its lip: how far it steps back, and the height. Then how far the
# shoulders of the nave stand out at the same heights. Those of the front step back like the bow.
_FRONT_SLAB = (
    (0.053, 0.0), (0.040, 0.012), (0.026, 0.032), (0.021, 0.055), (0.030, 0.078), (0.044, 0.096),
    (0.044, 0.110), (0.033, 0.130), (0.014, 0.152), (0.003, 0.166), (0.0, 0.174), (0.006, 0.182),
)  # fmt: skip
_NAVE_SLAB = (
    (0.078, 0.0), (0.060, 0.012), (0.050, 0.035), (0.055, 0.060), (0.074, 0.085), (0.084, 0.102),
    (0.076, 0.120), (0.052, 0.138), (0.022, 0.150), (0.006, 0.162), (0.0, 0.175), (0.006, 0.187),
)  # fmt: skip

_NAVE_SHOULDERS = (
    0.017, 0.026, 0.033, 0.031, 0.027, 0.025, 0.030, 0.050, 0.062, 0.073, 0.075, 0.070,
)  # fmt: skip


def front_window(stage: Any) -> None:
    """The middle one, with its balcony."""
    spot = Spot(Side.FRONT, (0.055, -0.017, 6.725))
    _wall(stage, spot, (-1.05, -0.35, 1.05, 3.3), _arch(0.75, 3.0))
    bars = []
    for left, right in ((-0.60, -0.06), (0.06, 0.60)):
        bars += diamonds((left, 0.86), (right, 2.135), 0.487, 0.024)
    bars += [
        Bar((-0.60, 0.86), (0.60, 0.86), 0.05),
        Bar((0, 0), (0, 2.16), 0.135),
        Bar((0, 0), (0, 2.16), 0.045, out=0.015),
        # A line between the boards.
        Bar((-0.60, 0.749), (-0.07, 0.749), 0.005, out=-0.010),
        Bar((0.07, 0.749), (0.60, 0.749), 0.005, out=-0.010),
        Bar((0, 2.29), (-0.325, 2.83), 0.026),
        Bar((0, 2.29), (0.325, 2.83), 0.026),
        Disc((0, 2.29), 0.085, out=0.02),
        # The transom: a board, and a moulding below it.
        Bar((-0.66, 2.247), (0.66, 2.247), 0.09, out=0.03),
        Bar((-0.66, 2.162), (0.66, 2.162), 0.08, out=0.05),
        Bar((-0.66, 2.197), (0.66, 2.197), 0.012, out=0.02),
    ]
    made_ = builders.window(
        spot, 1.678, 3.05, 0.30, Frame(side=0.202, proud=0.024, is_arched=True),
        leaves_at=0.202, border=0.04, bars=bars, boards_to=0.845, coloured_from=2.23,
    )  # fmt: skip
    stage.add(made_.frame, "Front window")
    # The wall leans a little, so the balcony begins 2 cm further out than the window.
    railing = builders.balcony(
        Spot(Side.FRONT, (0.055, -0.04, 6.54)), width=1.64, out=0.28, height=1.20,
        slab=_FRONT_SLAB, shoulder=0.14, bow=1.07, rail_width=1.44, rail_out=0.217, bars=15,
        bulge=((-0.045, 1.18), (-0.052, 1.04), (-0.037, 0.86), (0.018, 0.66), (0.060, 0.525),
               (0.073, 0.445), (0.073, 0.365), (0.058, 0.31), (0.018, 0.24), (-0.020, 0.205)),
        rings_at=0.70,
    )  # fmt: skip
    stage.add(railing.slab, "Front balcony")


def nave_window(stage: Any) -> None:
    """The third one on the right side. Its balcony hangs 2 cm further to the back."""
    spot = Spot(Side.RIGHT, (10.885, 17.74, 6.845))
    _wall(stage, spot, (-1.0, -0.35, 1.0, 2.75), _square(0.7, 0.0, 2.4))
    bars = []
    for left, right in ((-0.51, -0.06), (0.06, 0.51)):
        bars += diamonds((left, 0.80), (right, 2.185), 0.464, 0.022)
    bars += [
        Bar((-0.52, 0.81), (0.52, 0.81), 0.05),
        Bar((0, 0), (0, 2.21), 0.125),
        Bar((0.035, 0), (0.035, 2.21), 0.032, out=0.018),
        Bar((-0.51, 0.755), (-0.065, 0.755), 0.005, out=-0.010),
        Bar((0.065, 0.755), (0.51, 0.755), 0.005, out=-0.010),
    ]
    joints = [
        Bar((side * 0.555, 2.210), (side * 0.80, 2.210), 0.004, out=-0.003) for side in (-1, 1)
    ]
    made_ = builders.window(
        spot, 1.513, 2.463, 0.30, Frame(side=0.20, top=0.256, proud=0.02, pieces=joints),
        leaves_at=0.19, border=0.045, bars=bars, boards_to=0.79,
    )  # fmt: skip
    stage.add(made_.frame, "Nave window")
    railing = builders.balcony(
        Spot(Side.RIGHT, (10.865, 17.765, 6.66)), width=1.63, out=0.23, height=1.205,
        slab=_NAVE_SLAB, shoulder=_NAVE_SHOULDERS, bow=1.10, rail_width=1.29, rail_out=0.252,
        bars=13,
        bulge=((-0.047, 1.20), (-0.062, 0.94), (-0.045, 0.84), (-0.017, 0.74), (0.033, 0.54),
               (0.058, 0.44), (0.060, 0.40), (0.048, 0.32), (0.015, 0.27), (-0.057, 0.205)),
        rings_at=0.715,
    )  # fmt: skip
    stage.add(railing.slab, "Nave balcony")


def rear_window(stage: Any) -> None:
    """The first lower one on the left side, without the iron bars in front of it.

    Its frame is of wood, because its flakes run along each board.
    """
    spot = Spot(Side.LEFT, (-9.39, 34.706, 2.51))
    _wall(stage, spot, (-1.0, -0.2, 1.0, 2.95), _square(0.75, 0.1, 2.7))
    levels = (0.635, 0.99, 1.345, 1.70, 2.07)
    bars = [Bar((-0.6, z), (0.6, z), 0.022) for z in levels] + [
        Bar((-0.6, 0.28), (0.6, 0.28), 0.05)
    ]
    bars += [Bar((x, 0.2), (x, 2.5), 0.035) for x in (-0.204, 0.206)]
    bars += [
        # The cross in front of both leaves.
        Bar((-0.009, 0.15), (-0.009, 2.55), 0.07, out=0.075),
        Bar((-0.65, 1.89), (0.65, 1.89), 0.05, out=0.07),
    ]
    joints = [
        Bar((-0.85, 0.195), (0.85, 0.195), 0.005, out=-0.004),
        Bar((-0.85, 2.512), (-0.59, 2.512), 0.004, out=-0.003),
        Bar((0.59, 2.512), (0.85, 2.512), 0.004, out=-0.003),
    ]
    made_ = builders.window(
        spot, 1.638, 2.75, 0.25,
        Frame(
            side=0.215, top=0.24, foot=0.195, proud=0.01, pieces=joints,
            material=kit.Material.PAINTED_WOOD,
        ),
        leaves_at=0.09, border=0.085, bars=bars,
    )  # fmt: skip
    stage.add(made_.frame, "Lower window of the rear wing")


def tower_window(stage: Any) -> None:
    """The front one of the left tower. It has no ring."""
    spot = Spot(Side.FRONT, (-9.484, -0.165, 9.233))
    _wall(stage, spot, (-0.75, -0.75, 0.75, 0.75), disc((0, 0), 0.4415))
    bars = [Bar((x, -0.5), (x, 0.5), 0.03) for x in (-0.136, 0.148)]
    bars += [Bar((-0.5, z), (0.5, z), 0.03) for z in (-0.138, 0.162)]
    made_ = builders.round_window(spot, 0.883, 0.30, leaf_at=0.208, border=0.03, bars=bars)
    stage.add(made_.leaf, "Round window of a tower")


def nave_round_window(stage: Any) -> None:
    """The one on the right side, with its irons."""
    spot = Spot(Side.RIGHT, (10.865, 17.77, 4.898))
    _wall(stage, spot, (-1.0, -1.0, 1.0, 1.0), disc((0, 0), 0.6))
    made_ = builders.round_window(
        spot, 1.43, 0.25, ring=0.201, proud=0.045, leaf_at=0.08,
        bars=chords(0.514, spacing=0.2586, angle=45, width=0.018),
        bar_material=kit.Material.BARE_METAL,
    )  # fmt: skip
    stage.add(made_.ring, "Round window of the nave")


def _wall(
    stage: Any, spot: Spot, box: tuple[float, float, float, float], hole: Sequence[Pair]
) -> None:
    left, foot, right, top = box
    outline = [(left, foot), (right, foot), (right, top), (left, top)]
    shape = relief("Wall", [Layer(outline, 0.0), Layer(hole, None)], 0.3)
    stage.add(made(shape, WHITE, spot), f"Wall behind the {stage.name}")


def _square(half: float, foot: float, top: float) -> list[Pair]:
    return [(-half, foot), (half, foot), (half, top), (-half, top)]


def _arch(half: float, top: float) -> list[Pair]:
    return [(-half, 0.0), (half, 0.0), *arc((0, top - half), half, 0, 180, 33)]
