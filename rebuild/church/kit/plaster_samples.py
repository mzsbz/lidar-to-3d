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
from rebuild.church.kit.relief import Layer, Pair, arc, relief
from rebuild.church.kit.sample_marks import Patch, put_marks
from rebuild.for_blender.site import mesh_object
from rebuild.outlines import Mark
from rebuild.parts import Seen
from rebuild.views import Axis, Side
from rebuild.volumes import Shape, extruded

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
    ((2.5, 3.59, 0.6), (3.0, 3.585, 0.6), (3.1, 3.584, 0.3), (4.8, 3.57, 0.4), (5.3, 3.565, 0.65)),
    ((2.5, 3.965, 0.7), (3.3, 3.95, 0.55), (3.6, 3.945, 0.7), (4.3, 3.93, 0.65), (5.3, 3.92, 0.7)),
    ((2.5, 4.32, 0.6), (3.4, 4.305, 0.55), (3.7, 4.30, 0.65), (4.9, 4.285, 0.7), (5.3, 4.28, 0.8)),
    ((2.5, 4.68, 0.6), (3.2, 4.665, 0.7), (3.8, 4.66, 0.8), (4.1, 4.655, 0.8), (4.6, 4.645, 0.5),
     (5.3, 4.635, 0.8)),
    ((2.5, 5.04, 0.7), (2.8, 5.035, 0.6), (4.2, 5.02, 0.4), (4.4, 5.01, 0.7), (5.3, 5.0, 0.7)),
)  # fmt: skip
# Something was dragged along the wall there: x and z of the smears.
_SMEARS = (
    Patch(
        Mark.STAIN,
        (
            (2.90, 4.80), (2.98, 4.825), (3.06, 4.785), (3.15, 4.745), (3.24, 4.69), (3.22, 4.65),
            (3.12, 4.66), (3.03, 4.685), (2.95, 4.72),
        ),
        tone=0.6, edge=1.0,
    ),
    Patch(
        Mark.STAIN,
        (
            (2.97, 4.15), (3.07, 4.21), (3.2, 4.185), (3.35, 4.155), (3.5, 4.16), (3.62, 4.13),
            (3.66, 4.06), (3.74, 4.01), (3.6, 3.965), (3.45, 3.98), (3.3, 4.01), (3.12, 4.06),
        ),
        tone=0.6, edge=1.0,
    ),
    Patch(
        Mark.STAIN, ((3.86, 4.015), (4.02, 4.06), (4.15, 4.09), (4.15, 4.045), (4.0, 4.0)),
        tone=0.6, edge=1.0,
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
    outline = [(left, 2.0), (right, 2.0), (right, top), (left, top)]
    shaft = relief("Shaft", [Layer(outline, _SHAFT_AT), Layer(_PANEL, None)], 0.3)
    stage.add(made(shaft, Material.BLUE_PLASTER), "Shaft of a tower")
    panel = extruded("Panel", _rectangle(8.3, 2.6, 10.6, top), Axis.Y, _PANEL_AT, 0.2)
    stage.add(made(panel, Material.WHITE_PLASTER), "Sunk panel")
    edge = extruded("Edge", _EDGE, Axis.X, left, right)
    stage.add(made(edge, Material.WHITE_PLASTER), "Edge of the plinth")
    plinth = extruded("Plinth", _rectangle(left, foot, right, 1.797), Axis.Y, -0.237, 0.2)
    stage.add(made(plinth, Material.BLUE_PLASTER), "Plinth")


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
        wall = extruded("Wall", _rectangle(start, 0, start + _HALF, _HIGH), Axis.X, -0.2, 0.0)
        thing = made(wall, material_)
        patches = [
            replace(mark, points=[(start + across, up) for across, up in mark.points])
            for mark in _EVERY_MARK
        ]
        put_marks(stage, [thing], Side.RIGHT, patches, Seen.INVENTED, paint)
        stage.add(thing, f"Wall in {paint.name}")


def _rectangle(left: float, foot: float, right: float, top: float) -> list[Pair]:
    return [(left, foot), (right, foot), (right, top), (left, top)]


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
    last = len(profile) - 1
    faces = [
        (i * 8 + k, i * 8 + j, (i + 1) * 8 + j, (i + 1) * 8 + k)[::-1]
        for i in range(last)
        for k in range(8)
        for j in [(k + 1) % 8]
    ]
    ends = [tuple(range(8)), tuple(last * 8 + k for k in reversed(range(8)))]
    return Shape(name, np.concatenate(rings), [*faces, *ends])
