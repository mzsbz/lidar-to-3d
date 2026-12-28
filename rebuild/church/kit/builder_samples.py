"""The samples of the builders, each at its place in the church and measured there.

A piece of their wall stands behind some of them, in its colour but without its own marks.
All numbers are metres, from the scan's points. Runs in Blender only.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church import kit
from rebuild.church.kit import builders, paint
from rebuild.church.kit.builders import (
    Bar,
    Disc,
    Frame,
    Leaf,
    Panel,
    Plate,
    Spot,
    Strip,
    arc,
    chords,
    diamonds,
)
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, disc, rectangle, relief
from rebuild.church.kit.sample_marks import Patch, put_marks
from rebuild.church.kit.windows import Look
from rebuild.for_blender import marks
from rebuild.outlines import Mark
from rebuild.parts import Seen
from rebuild.views import Axis, Side
from rebuild.volumes import extruded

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

# It reaches into the opening, and its corner there is round.
_FOOT_BLOCK = [(0.58, 0), (0.845, 0), (0.845, 0.705), *arc((0.655, 0.63), 0.075, 90, 180, 9)]
_CORNICE = (
    (0.0, 0.0), (0.014, 0.015), (0.024, 0.033), (0.031, 0.065), (0.053, 0.090), (0.070, 0.107),
    (0.117, 0.112), (0.138, 0.136), (0.153, 0.172), (0.156, 0.197), (0.184, 0.197), (0.186, 0.222),
    (0.200, 0.239), (0.274, 0.239), (0.303, 0.228), (0.303, 0.340), (0.317, 0.347), (0.320, 0.365),
    (0.353, 0.379), (0.374, 0.407), (0.388, 0.436), (0.410, 0.447), (0.448, 0.450), (0.456, 0.480),
    (0.0, 0.520),
)  # fmt: skip
_CORNICE_TOP = (
    (0.0, 0.515), (0.448, 0.476), (0.460, 0.481), (0.462, 0.492), (0.455, 0.500), (0.0, 0.540),
)  # fmt: skip
# Crumbled lime along its lip, a dark line below, and a few drops.
_CORNICE_MARKS = (
    Patch(
        Mark.STAIN,
        (
            (10.1, 11.402), (10.6, 11.395), (11.0, 11.390), (11.5, 11.384), (12.0, 11.382),
            (12.16, 11.385), (12.24, 11.41), (12.16, 11.44), (10.1, 11.46),
        ),
        tone=1.0, edge=0.6,
    ),
    Patch(
        Mark.STAIN,
        ((10.1, 11.285), (11.0, 11.28), (12.15, 11.27), (12.15, 11.295), (11.0, 11.305),
         (10.1, 11.312)),
        tone=0.18, edge=0.7,
    ),
    Patch(
        Mark.STAIN, ((10.29, 11.36), (10.325, 11.36), (10.33, 11.395), (10.30, 11.40)),
        tone=0.13, edge=0.5,
    ),
    Patch(
        Mark.STAIN, ((11.16, 11.345), (11.20, 11.34), (11.205, 11.385), (11.17, 11.385)),
        tone=0.13, edge=0.5,
    ),
    Patch(
        Mark.STAIN, ((11.34, 11.29), (11.375, 11.29), (11.37, 11.33), (11.345, 11.335)),
        tone=0.13, edge=0.5,
    ),
    Patch(
        Mark.STAIN, ((12.15, 11.315), (12.18, 11.315), (12.175, 11.35), (12.155, 11.35)),
        tone=0.1, edge=0.4,
    ),
)  # fmt: skip
_NAVE_SHOULDERS = (
    0.017, 0.026, 0.033, 0.031, 0.027, 0.025, 0.030, 0.050, 0.062, 0.073, 0.075, 0.070,
)  # fmt: skip


def front_window(stage: Any) -> None:
    """The middle one, with its balcony."""
    spot = Spot(Side.FRONT, (0.055, -0.017, 6.725))
    _wall(stage, spot, (-1.05, -0.35, 1.05, 3.3), _arch(0.75, 3.0), kit.Material.WHITE_PLASTER)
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
    """The third one on the right side. Its balcony hangs 2 cm further to the back.

    The rain has taken the paint of its railing, and it is dark behind its panes.
    """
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
        leaves_at=0.19, border=0.045, bars=bars, boards_to=0.79, glass=kit.Material.DARK_GLASS,
    )  # fmt: skip
    stage.add(made_.frame, "Nave window")
    railing = builders.balcony(
        Spot(Side.RIGHT, (10.865, 17.765, 6.66)), width=1.63, out=0.23, height=1.205,
        slab=_NAVE_SLAB, shoulder=_NAVE_SHOULDERS, bow=1.10, rail_width=1.29, rail_out=0.252,
        bars=13,
        bulge=((-0.047, 1.20), (-0.062, 0.94), (-0.045, 0.84), (-0.017, 0.74), (0.033, 0.54),
               (0.058, 0.44), (0.060, 0.40), (0.048, 0.32), (0.015, 0.27), (-0.057, 0.205)),
        rings_at=0.715, railing_material=kit.Material.RUSTY_METAL,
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
            material=kit.Material.FLAKED_WOOD,
        ),
        leaves_at=0.09, border=0.085, bars=bars,
    )  # fmt: skip
    stage.add(made_.frame, "Lower window of the rear wing")


def tower_window(stage: Any) -> None:
    """The front one of the left tower with all panes alike."""
    _tower_window(stage)


# The panes of the same window as the scan shows them, by the middle of each. The laser went through
# the left one. The lower left corner is a guess: the edge of the wall hides it from below.
_TOWER_PANES = (
    ((-0.26, 0.27), kit.Material.COLOURED_GLASS, -0.5),
    ((0.0, 0.29), kit.Material.CLEAR_GLASS, -0.4),
    ((0.27, 0.27), kit.Material.COLOURED_GLASS, 0.8),
    ((-0.27, 0.01), kit.Material.DARK_GLASS, 0.0),
    ((0.0, 0.01), kit.Material.LIGHT_GLASS, 0.0),
    ((0.28, 0.01), kit.Material.LIGHT_GLASS, 0.5),
    ((-0.26, -0.26), kit.Material.CLEAR_GLASS, 0.3),
    ((0.0, -0.27), kit.Material.LIGHT_GLASS, 0.6),
    ((0.27, -0.26), kit.Material.COLOURED_GLASS, 0.6),
)


def tower_window_panes(stage: Any) -> None:
    """The same window with its light, dark and violet panes."""

    def look(place: Pair) -> tuple[str, float]:
        x, z = place
        _, glass, tone = min(
            _TOWER_PANES, key=lambda pane: np.hypot(pane[0][0] - x, pane[0][1] - z)
        )
        return glass, tone

    _tower_window(stage, ", light panes", look)


def _tower_window(stage: Any, more: str = "", look: Look | None = None) -> None:
    """The front one of the left tower. It has no ring.

    It cuts the upper edge of the sunk white panel. The step there is white from below, and so is
    the hole all around, though the wall above is blue. `more` keeps the names of two apart.
    """
    spot = Spot(Side.FRONT, (-9.484, -0.165, 9.233))
    radius, half, step = 0.4415, 0.75, -0.011
    panel_at, wall_at, skin = 0.067, 0.005, 0.003
    hole = disc((0, 0), radius)
    upper = [(-half, step), (half, step), (half, half), (-half, half)]
    layers = [Layer(_square(half, -half, half), panel_at), Layer(upper, wall_at + skin)]
    white = relief("Wall", [*layers, Layer(hole, None)], 0.3)
    stage.add(made(white, kit.Material.WHITE_PLASTER, spot), f"Sunk panel behind the window{more}")
    blue = relief("Paint", [Layer(upper, wall_at), Layer(hole, None)], wall_at + skin)
    stage.add(made(blue, kit.Material.BLUE_PLASTER, spot), f"Blue wall above the panel{more}")
    bars = [Bar((x, -0.5), (x, 0.5), 0.03) for x in (-0.136, 0.148)]
    bars += [Bar((-0.5, z), (0.5, z), 0.03) for z in (-0.138, 0.162)]
    made_ = builders.round_window(
        spot, 0.883, 0.30, leaf_at=0.208, border=0.03, bars=bars, look=look
    )
    stage.add(made_.leaf, f"Round window of a tower{more}")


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


def side_door(stage: Any) -> None:
    """The rear one on the right side, with the marks that the scan shows on its leaves."""
    spot = Spot(Side.RIGHT, (10.83, 27.057, 1.375))
    _wall(stage, spot, (-1.1, 0.0, 1.1, 4.25), _arch(0.75, 3.8))
    leaf = Leaf(
        panels=[Panel((0.10, 0.145), (0.508, 2.887), sunk=0.011)],
        # A wide groove between its two boards, which ends below the top.
        pieces=[Bar((0.304, 0.145), (0.304, 2.755), 0.024, out=-0.018)],
    )
    fan = [
        Bar((0, 3.17), (-0.36, 3.615), 0.03),
        Bar((0, 3.17), (0.36, 3.615), 0.03),
        Disc((0, 3.16), 0.053),
        # The transom: a board, and a moulding below it.
        Bar((-0.65, 3.128), (0.65, 3.128), 0.085),
        Bar((-0.65, 3.03), (0.65, 3.03), 0.05, out=0.022),
        Bar((-0.65, 3.072), (0.65, 3.072), 0.036, out=0.042),
    ]
    frame = Frame(
        side=0.219, proud=0.012, is_arched=True, arch_from=2.988, arch_out=0.026,
        blocks=[Plate([(side * x, z) for x, z in _FOOT_BLOCK], out=0.045) for side in (-1, 1)],
    )  # fmt: skip
    door = builders.door(
        spot, 1.70, 3.905, 0.30, frame, leaves_at=0.185, leaf=leaf, leaves_to=3.01, fan=fan
    )
    stage.add(door.frame, "Side door")
    for piece in marks.put(door.leaves, stage.outlines("nave-right-doors"), 0.01, paint.crack()):
        stage.add(piece.thing, piece.name)


def main_door_leaf(stage: Any) -> None:
    """The left leaf, swung inwards as it stands in the scan. The church has it closed.

    Its white comes from the user, since it stands in the shade in the scan. All its lines were
    measured there.
    """
    tall = ((0.547, 3.41), (0.19, 2.48), (0.547, 1.67), (0.912, 2.48))
    small = ((0.547, 1.22), (0.19, 0.85), (0.547, 0.49), (0.912, 0.85))
    leaf = Leaf(
        panels=[
            Panel(
                (0.10, 1.56), (1.015, 3.53), 0.014, strips=[Strip(tall, 0.028, 0.006)], edge=0.07
            ),
            Panel(
                (0.10, 0.39), (1.015, 1.29), 0.014, strips=[Strip(small, 0.028, 0.006)], edge=0.07
            ),
        ],
        # The board at the foot, and the strip that covers the gap between both leaves.
        pieces=[
            Bar((0, 0.108), (1.2, 0.108), 0.216, out=0.02),
            Bar((1.168, 0), (1.168, 3.71), 0.064, out=0.03),
        ],
    )
    thing = builders.leaf(Spot(Side.FRONT, (0, 0, 0)), 1.2, 3.71, 0.05, leaf)
    way = np.array([-0.52, 0.854, 0]) / np.hypot(0.52, 0.854)
    hinge = np.array([-1.25, 0.31, 1.15]) + 0.075 * way
    axes = np.eye(4)
    axes[:3, 0], axes[:3, 1], axes[:3, 3] = way, (-way[1], way[0], 0), hinge + 1.2 * way
    thing.matrix_world = axes.T.tolist()
    stage.add(thing, "Leaf of the main door")


def cornice(stage: Any) -> None:
    """The large one of the right tower, around its outer front corner.

    Below it a white and a blue field meet. Its lime and its dirt are marks, seen in the scan. The
    plaster itself has none.
    """
    left, front, right, back, foot = 10.1, -0.183, 11.848, 0.9, 10.939
    border = 10.728
    for material, start, end in (
        (kit.Material.WHITE_PLASTER, left, border),
        (kit.Material.BLUE_PLASTER, border, right),
    ):
        body = extruded("Tower", rectangle(start, front, end, back), Axis.Z, 10.42, 11.45)
        stage.add(made(body, material), f"Field of {material}")
    path = [(left, front, foot), (right, front, foot), (right, back, foot)]
    thing = builders.moulding(_CORNICE, path, kit.Material.WHITE_PLASTER)
    put_marks(stage, [thing], Side.FRONT, _CORNICE_MARKS, Seen.SEEN)
    stage.add(thing, "Cornice")
    # On top it is weathered cement down to the lip.
    top = builders.moulding(_CORNICE_TOP, path, kit.Material.CEMENT)
    stage.add(top, "Top of the cornice")


def crumbled_cornice(stage: Any) -> None:
    """A piece of the same one from above, where some of its lime has come off.

    The scan shows the shallow place, where the white layer on top of the lip is gone. The deep one
    beside it is invented: no edge of this church is broken like that where the scan sees it.
    """
    start, end, front, foot = 8.9, 10.4, -0.187, 10.973
    # Each ends a little earlier than the one below it, so that no two ends lie in one plane.
    body = extruded("Tower", rectangle(start + 0.002, front, end - 0.002, 0.9), Axis.Z, 10.7, 11.45)
    stage.add(made(body, kit.Material.WHITE_PLASTER), "Wall of a tower")
    path = [(start, front, foot), (end, front, foot)]
    layer = (0.450, 0.484), (0.438, 0.487), (0.370, 0.490), (0.350, 0.475), (0.0, 0.475)
    places = [
        builders.Broken(at=9.65 - start, length=0.12, depth=0.05, high=0.012),
        builders.Broken(at=10.02 - start, length=0.30, depth=0.045),
    ]
    thing = builders.moulding(
        [*_CORNICE[:-1], *layer], path, kit.Material.WHITE_PLASTER, broken=places, seed=3
    )
    stage.add(thing, "Crumbled cornice")
    path = [(start + 0.004, front, foot), (end - 0.004, front, foot)]
    top = ((0.0, 0.46), (0.386, 0.46), (0.386, 0.489), (0.380, 0.492), (0.0, 0.517))
    stage.add(builders.moulding(top, path, kit.Material.CEMENT), "Mortar on the crumbled cornice")


def roof(stage: Any) -> None:
    """A piece of the nave roof with its ridge. The right slope is a little steeper there."""
    start, end = 12.98, 14.81
    middle, high = 0.07, 16.255
    right, low = 1.6875, 15.3555
    left, other = -1.5125, 15.426
    slopes = [
        ((right, start, low), (right, end, low), (middle, end, high), (middle, start, high)),
        ((left, end, other), (left, start, other), (middle, start, high), (middle, end, high)),
    ]
    made_ = builders.tiled_roof(slopes, ridge=((middle, start, high), (middle, end, high)))
    for side, slope in zip(("right", "left"), made_.slopes, strict=True):
        stage.add(slope, f"Tiles on the {side}")


# How high the tiles of the nave are at the right side near the back, from x 5.37 to 9.43 and from
# y 23.81 to 28.77. The roof sinks there by 9 cm within 3 m.
_SAGGING = Face(
    5.37, 23.81, (1.016, 0.9926),
    (
        (13471, 12904, 12326, 11764, 11219),
        (13464, 12915, 12342, 11781, 11233),
        (13472, 12924, 12358, 11799, 11250),
        (13464, 12922, 12358, 11804, 11265),
        (13455, 12917, 12360, 11808, 11270),
        (13445, 12902, 12348, 11803, 11270),
    ),
)  # fmt: skip


def sagging_roof(stage: Any) -> None:
    """A piece of the nave roof that has sunk, and two tiles that are lighter than the others."""
    start, end, eaves, top = 23.9, 28.7, 9.4, 5.4

    def plane(x: float, y: float) -> tuple[float, float, float]:
        return x, y, 16.1804 - 0.5408 * x + 0.00695 * y

    outline = [plane(eaves, start), plane(eaves, end), plane(top, end), plane(top, start)]
    singles = [builders.Single(8.0, 25.7, 1.0), builders.Single(7.1, 27.3, 1.0)]
    (slope,) = builders.tiled_roof([outline], heights=[_SAGGING], singles=singles).slopes
    stage.add(slope, "Tiles that have sunk")


# How far the moulding on top of the low walls stands out, and how far below the top.
_LOW_WALL_TOP = (
    (0.0, -0.185), (0.010, -0.175), (0.014, -0.145), (0.033, -0.115), (0.050, -0.085),
    (0.076, -0.055), (0.088, -0.025), (0.088, 0.0),
)  # fmt: skip


def low_wall(stage: Any) -> None:
    """The back end of the low wall on the right side of the nave, with a pier and its corner."""
    line = (
        (11.033, 24.9, 11.377), (11.036, 25.9, 11.388), (11.002, 26.5, 11.394),
        (10.992, 28.0, 11.405), (10.965, 31.0, 11.420), (10.965, 31.75, 11.425),
    )  # fmt: skip
    piers = [
        builders.Pier(1.34, 0.49, 0.097, material=kit.Material.BLUE_PLASTER),
        builders.Pier(6.85, 0.50, 0.112, behind=0.485, above=0.02),
    ]
    white = kit.Material.WHITE_PLASTER
    made_ = builders.low_wall(line, 0.22, 0.8, _LOW_WALL_TOP, white, piers=piers)
    for thing, name in zip(
        (made_.wall, *made_.piers), ("Low wall", "Pier", "Corner block"), strict=True
    ):
        stage.add(thing, name)


def _wall(
    stage: Any,
    spot: Spot,
    box: tuple[float, float, float, float],
    hole: Sequence[Pair],
    material: str = kit.Material.RED_PLASTER,
) -> None:
    shape = relief("Wall", [Layer(rectangle(*box), 0.0), Layer(hole, None)], 0.3)
    stage.add(made(shape, material, spot), f"Wall behind the {stage.name}")


def _square(half: float, foot: float, top: float) -> list[Pair]:
    return rectangle(-half, foot, half, top)


def _arch(half: float, top: float) -> list[Pair]:
    return [(-half, 0.0), (half, 0.0), *arc((0, top - half), half, 0, 180, 33)]
