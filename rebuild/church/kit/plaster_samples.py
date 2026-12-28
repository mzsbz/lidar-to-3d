"""The samples of the white, the blue and the cream plaster, each at the place that it copies.

The red wall has a file of its own. All numbers are metres of the building, from the scan's points.
Runs in Blender only.
"""

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from rebuild.church.kit import Material, material, plaster
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, arc, rectangle, relief
from rebuild.church.kit.sample_marks import Patch, put_marks
from rebuild.for_blender.site import mesh_object
from rebuild.outlines import Mark, Runs
from rebuild.parts import Seen
from rebuild.shapes import lofted
from rebuild.views import Axis, Side
from rebuild.volumes import Shape, extruded

# The left end of the foot of the left bell chamber: x, z, x, z, and y of the wall above it.
_CHAMBER, _CHAMBER_AT = (-11.36, 11.62, -9.7, 12.9), 0.135
_CORNER_STONES = ((12.20, 12.52, 0.34), (12.53, 12.85, 0.20))  # z, z, and how far it reaches
_CHAMBER_EDGE = (  # y and z
    (0.40, 12.03), (0.085, 12.03), (0.072, 12.054), (0.077, 12.077), (0.072, 12.091),
    (0.063, 12.104), (0.059, 12.121), (0.062, 12.131), (0.073, 12.144), (0.087, 12.158),
    (0.100, 12.171), (0.110, 12.187), (0.120, 12.199), (0.129, 12.216), (0.134, 12.230),
    (0.40, 12.230),
)  # fmt: skip
# The front wall between two of its windows: where its face lies along y at each height, and how
# much further in along x. It bulges by a few centimetres.
_FRONT = (2.5, 3.3, 5.3, 5.4)  # x, z, x, z
_FACE = (
    (3.25, 0.027), (3.45, 0.028), (3.65, 0.025), (3.95, 0.023), (4.15, 0.018), (4.35, 0.015),
    (4.55, 0.010), (4.75, 0.006), (4.95, 0.007), (5.15, 0.004), (5.45, 0.001),
)  # fmt: skip
_ALONG = (
    (2.42, -0.008), (2.92, -0.004), (3.42, 0.0), (3.92, 0.001), (4.42, -0.002), (4.92, -0.003),
    (5.42, -0.001),
)  # fmt: skip
# The lines scored into it, every 36 cm: x, z, and how clear each is. There are no upright ones.
_LINES = (
    ((2.5, 3.603, 0.37), (3.0, 3.60, 0.32), (3.5, 3.585, 0.29), (4.6, 3.572, 0.33),
     (5.3, 3.566, 0.37)),
    ((2.5, 3.96, 0.37), (3.3, 3.95, 0.40), (3.6, 3.947, 0.32), (4.3, 3.933, 0.37),
     (5.3, 3.918, 0.41)),
    ((2.5, 4.32, 0.37), (3.4, 4.31, 0.37), (3.8, 4.306, 0.32), (4.6, 4.287, 0.41),
     (5.3, 4.277, 0.42)),
    ((2.5, 4.677, 0.42), (3.2, 4.672, 0.45), (3.7, 4.664, 0.53), (4.1, 4.658, 0.45),
     (4.6, 4.648, 0.42), (5.3, 4.639, 0.50)),
    ((2.5, 5.042, 0.45), (2.9, 5.035, 0.37), (4.0, 5.02, 0.30), (4.5, 5.012, 0.40),
     (5.3, 5.002, 0.41)),
)  # fmt: skip
# Something was dragged along the wall there: x and z of the smears.
_SMEARS = (
    Patch(
        Mark.STAIN,
        (
            (2.905, 4.800), (2.965, 4.812), (3.050, 4.775), (3.130, 4.738), (3.205, 4.700),
            (3.225, 4.665), (3.120, 4.668), (3.030, 4.705), (2.950, 4.752),
        ),
        tone=0.62, edge=0.6, runs=Runs.ACROSS,
    ),
    Patch(
        Mark.STAIN,
        (
            (2.995, 4.150), (3.050, 4.178), (3.160, 4.150), (3.300, 4.105), (3.420, 4.100),
            (3.505, 4.128), (3.600, 4.130), (3.620, 4.072), (3.685, 4.030), (3.620, 4.004),
            (3.450, 4.018), (3.300, 4.050), (3.120, 4.090), (3.015, 4.112),
        ),
        tone=0.60, edge=0.6, runs=Runs.ACROSS,
    ),
    Patch(
        Mark.STAIN,
        (
            (3.850, 4.018), (3.900, 4.045), (4.010, 4.058), (4.120, 4.072), (4.145, 4.050),
            (4.030, 4.030), (3.930, 4.016),
        ),
        tone=0.66, edge=0.5, runs=Runs.ACROSS,
    ),
)  # fmt: skip

# The front of the right tower at the foot of its shaft.
_SHAFT = (7.8, 1.5, 11.1, 3.7)
_SHAFT_AT, _PANEL_AT = -0.104, -0.050
_PANEL = (
    (8.40, 3.7), (8.40, 3.18), *arc((9.47, 3.165), 0.45, 180, 360, 33), (10.54, 3.15), (10.54, 3.7),
)  # fmt: skip
# The white edge of the plinth, as y and z, from below.
_EDGE = (
    (0.0, 1.795), (-0.237, 1.795), (-0.234, 1.812), (-0.222, 1.825), (-0.224, 1.838),
    (-0.237, 1.852), (-0.241, 1.872), (-0.238, 1.895), (-0.229, 1.918), (-0.213, 1.938),
    (-0.170, 1.952), (-0.125, 1.962), (-0.122, 1.982), (-0.106, 1.995), (-0.092, 2.012),
    (-0.087, 2.03), (0.0, 2.03),
)  # fmt: skip

# The spire of the left tower has eight sides: how far each stands from its middle at each height.
_SPIRE_MIDDLE = (-9.515, 1.921)
_SPIRE = ((23.40, 0.581), (21.742, 1.000), (21.728, 1.003), (21.715, 0.998), (21.612, 0.868))
_SPIRE_FOOT = (
    (21.64, 0.80), (21.612, 0.868), (21.60, 0.93), (21.585, 0.975), (21.565, 0.992),
    (21.545, 0.985), (21.525, 0.960), (21.50, 0.935), (21.465, 0.915), (21.44, 0.890),
    (21.405, 0.868), (21.375, 0.852), (21.30, 0.843), (21.20, 0.850),
)  # fmt: skip
_SPIRE_MARKS = (
    # The brown edge that drips.
    Patch(
        Mark.STAIN,
        (
            (-10.6, 21.78), (-9.9, 21.775), (-9.6, 21.765), (-9.2, 21.77), (-8.4, 21.765),
            (-8.4, 21.59), (-10.6, 21.59),
        ),
        tone=0.12, edge=1.0,
    ),
    # A coat that came off along one of its corners, and a small hole that was closed.
    Patch(
        Mark.FADED,
        (
            (-9.42, 23.4), (-9.34, 23.4), (-9.32, 23.15), (-9.29, 22.9), (-9.24, 22.72),
            (-9.26, 22.5), (-9.33, 22.62), (-9.38, 22.7), (-9.36, 22.95), (-9.42, 23.2),
        ),
        tone=0.85, edge=0.1,
    ),
    Patch(
        Mark.FADED,
        ((-9.81, 22.56), (-9.72, 22.59), (-9.67, 22.57), (-9.72, 22.5), (-9.79, 22.47)),
        tone=0.8, edge=0.1,
    ),
)  # fmt: skip

# One mark of each kind, invented for a piece of wall that the church does not have.
_HALF, _HIGH = 1.9, 1.7
_EVERY_MARK = (
    Patch(
        Mark.REPAIR,
        (
            (0.16, 1.02), (0.30, 0.95), (0.47, 0.99), (0.62, 0.96), (0.78, 1.05), (0.75, 1.22),
            (0.82, 1.36), (0.70, 1.50), (0.52, 1.47), (0.38, 1.53), (0.20, 1.46), (0.23, 1.28),
        ),
        tone=0.45, edge=0.2,
    ),
    Patch(
        Mark.FADED,
        (
            (1.02, 1.08), (1.20, 1.02), (1.42, 1.06), (1.66, 1.01), (1.76, 1.16), (1.70, 1.34),
            (1.74, 1.50), (1.50, 1.55), (1.30, 1.50), (1.08, 1.53), (1.00, 1.34),
        ),
        tone=0.85, edge=0.6,
    ),
    Patch(
        Mark.STAIN,
        (
            (0.22, 0.84), (0.36, 0.86), (0.52, 0.83), (0.50, 0.62), (0.47, 0.40), (0.44, 0.20),
            (0.40, 0.18), (0.38, 0.42), (0.34, 0.30), (0.29, 0.10), (0.25, 0.12), (0.27, 0.40),
            (0.24, 0.60),
        ),
        tone=0.16, edge=0.9,
    ),
    Patch(
        Mark.WRITING,
        (
            (0.74, 0.30), (0.80, 0.30), (0.80, 0.56), (0.97, 0.30), (1.04, 0.30), (1.04, 0.70),
            (0.98, 0.70), (0.98, 0.44), (0.81, 0.70), (0.74, 0.70),
        ),
        tone=0.0, edge=0.3,
    ),
    Patch(
        Mark.CRACK,
        (
            (1.27, 0.90), (1.285, 0.865), (1.28, 0.83), (1.30, 0.79), (1.325, 0.765), (1.32, 0.73),
            (1.335, 0.70), (1.36, 0.665), (1.365, 0.62), (1.395, 0.59), (1.40, 0.55), (1.43, 0.515),
            (1.47, 0.49), (1.48, 0.45), (1.51, 0.42), (1.515, 0.37), (1.55, 0.33), (1.56, 0.29),
            (1.59, 0.26), (1.62, 0.21), (1.625, 0.17), (1.66, 0.13),
        ),
        width=0.004,
    ),
)  # fmt: skip


def white_plaster(stage: Any) -> None:
    """The front wall, with its faint lines and the few smears that the scan shows."""
    left, foot, right, top = _FRONT
    x, z = np.arange(left, right + 1e-6, 0.05), np.arange(foot, top + 1e-6, 0.05)
    out = np.interp(z, *np.array(_FACE).T)[:, None] - np.interp(x, *np.array(_ALONG).T)
    wall = mesh_object(_slab("Front wall", x, z, out, 0.3))
    wall.data.materials.append(material(Material.WHITE_PLASTER))
    lines = [plaster.Scored(points) for points in _LINES]
    scored = plaster.score([wall], Side.FRONT, lines, "Lines of the front wall", plaster.WHITE)
    stage.add(scored, "Lines of the front wall")
    put_marks(stage, [wall], Side.FRONT, _SMEARS, Seen.SEEN)
    stage.add(wall, "Front wall")


def blue_plaster(stage: Any) -> None:
    """The shaft of a tower with its white sunk panel, above its white edge and its plinth."""
    left, foot, right, top = _SHAFT
    outline = rectangle(left, 2.0, right, top)
    shaft = relief("Shaft", [Layer(outline, _SHAFT_AT), Layer(_PANEL, None)], 0.3)
    stage.add(made(shaft, Material.BLUE_PLASTER), "Shaft of a tower")
    panel = extruded("Panel", rectangle(8.3, 2.6, 10.6, top), Axis.Y, _PANEL_AT, 0.2)
    stage.add(made(panel, Material.WHITE_PLASTER), "Sunk panel")
    edge = extruded("Edge", _EDGE, Axis.X, left, right)
    stage.add(made(edge, Material.WHITE_PLASTER), "Edge of the plinth")
    plinth = extruded("Plinth", rectangle(left, foot, right, 1.797), Axis.Y, -0.237, 0.2)
    stage.add(made(plinth, Material.BLUE_PLASTER), "Plinth")


def light_blue_plaster(stage: Any) -> None:
    """The foot of the left bell chamber, with the two paints that it is judged by above it."""
    left, foot, right, top = _CHAMBER
    wall = extruded("Wall", rectangle(left, foot, right, top), Axis.Y, _CHAMBER_AT, 0.4)
    stage.add(made(wall, Material.WHITE_PLASTER), "Wall of a bell chamber")
    for number, (low, high, reach) in enumerate(_CORNER_STONES, start=1):
        outline = rectangle(left - 0.0015, low, left + reach, high)
        stone = extruded("Stone", outline, Axis.Y, _CHAMBER_AT - 0.0015, 0.3)
        stage.add(made(stone, Material.BLUE_PLASTER, soft=0.004), f"Corner stone {number}")
    edge = extruded("Edge", _CHAMBER_EDGE, Axis.X, left - 0.078, right)
    stage.add(made(edge, Material.WHITE_PLASTER), "White edge of the foot")
    face = extruded("Face", rectangle(left - 0.069, foot, right, 12.054), Axis.Y, 0.066, 0.4)
    stage.add(made(face, Material.LIGHT_BLUE_PLASTER, soft=0.003), "Face of the foot")


def cream_plaster(stage: Any) -> None:
    """The lower part of the left spire, on the white foot that carries it."""
    spire = _eight_sided("Spire", _SPIRE)
    foot = _eight_sided("Foot of the spire", _SPIRE_FOOT)
    top = made(spire, Material.CREAM_PLASTER, soft=0.004)
    put_marks(stage, [top], Side.FRONT, _SPIRE_MARKS, Seen.SEEN, plaster.CREAM)
    stage.add(top, "Spire")
    stage.add(made(foot, Material.WHITE_PLASTER), "Foot of the spire")


def every_mark(stage: Any) -> None:
    """One mark of each kind on red and on white. All of them are invented, and so is the wall."""
    for paint, material_, start in (
        (plaster.RED, Material.RED_PLASTER, 0.0),
        (plaster.WHITE, Material.WHITE_PLASTER, _HALF),
    ):
        wall = extruded("Wall", rectangle(start, 0, start + _HALF, _HIGH), Axis.X, -0.2, 0.0)
        thing = made(wall, material_)
        patches = [
            replace(mark, points=[(start + across, up) for across, up in mark.points])
            for mark in _EVERY_MARK
        ]
        put_marks(stage, [thing], Side.RIGHT, patches, Seen.INVENTED, paint)
        stage.add(thing, f"Wall in {paint.name}")


def _slab(name: str, x: np.ndarray, z: np.ndarray, front: np.ndarray, back: float) -> Shape:
    """A wall that is seen from the front. `front` is where its face lies, by height and width."""
    rows, columns = front.shape
    across, up = np.meshgrid(x, z)
    faces = [
        (i * columns + k, i * columns + k + 1, (i + 1) * columns + k + 1, (i + 1) * columns + k)
        for i in range(rows - 1)
        for k in range(columns - 1)
    ]
    count = rows * columns
    rim = [
        *range(columns),
        *(i * columns + columns - 1 for i in range(1, rows)),
        *(count - 2 - k for k in range(columns - 1)),
        *(i * columns for i in range(rows - 2, 0, -1)),
    ]
    places = np.stack([across, front, up], axis=2).reshape(-1, 3)
    behind = places[rim].copy()
    behind[:, 1] = back
    n = len(rim)
    faces += [(rim[i], count + i, count + (i + 1) % n, rim[(i + 1) % n]) for i in range(n)]
    faces.append(tuple(count + i for i in reversed(range(n))))
    return Shape(name, np.concatenate([places, behind]), faces)


def _eight_sided(name: str, profile: Sequence[Pair]) -> Shape:
    """A body with eight sides, from the top to the foot, by the height and the middle of a side."""
    x, y = _SPIRE_MIDDLE
    angle = np.radians(22.5 + 45 * np.arange(8))
    rings = [
        np.stack([x + out * np.cos(angle), y + out * np.sin(angle), 0 * angle + z], axis=1)
        for z, side in profile
        for out in [side / np.cos(np.radians(22.5))]
    ]
    return lofted(name, rings)
