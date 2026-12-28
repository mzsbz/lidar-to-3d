"""The samples of the materials that are no plaster, each at the place that its colour comes from.

A sample has only as much shape as its colour needs. Every number was measured in the scan's points,
in metres of the building. Runs in Blender only.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, cracks, stone
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.paving import inlay, lay
from rebuild.church.kit.relief import Pair, disc, rectangle
from rebuild.shapes import lofted, tube
from rebuild.views import Axis
from rebuild.volumes import Shape, box, extruded

# The edge of the platform to the right of the steps, as y and z.
_PLATFORM = (
    (-1.0, 0.0), (-1.40, 0.0), (-1.39, 0.16), (-1.36, 0.19), (-1.357, 0.25), (-1.37, 0.70),
    (-1.368, 0.745), (-1.36, 0.775), (-1.345, 0.793), (-1.32, 0.80), (-1.0, 0.82),
)  # fmt: skip
# The same at its left end, 1 m from the corner.
_WORN = (
    (-1.0, 0.03), (-1.309, 0.03), (-1.312, 0.10), (-1.323, 0.30), (-1.335, 0.50), (-1.352, 0.70),
    (-1.360, 0.88), (-1.358, 0.905), (-1.352, 0.918), (-1.342, 0.925), (-1.32, 0.928),
    (-1.0, 0.935),
)  # fmt: skip
# The left side of the frame of the main door, as x and y.
_JAMB = (
    (-1.58, 0.05), (-1.565, 0.004), (-1.545, -0.012), (-1.515, -0.016), (-1.49, -0.011),
    (-1.472, 0.003), (-1.455, 0.018), (-1.436, 0.026), (-1.40, 0.042), (-1.36, 0.058),
    (-1.341, 0.075), (-1.332, 0.10), (-1.33, 0.30), (-1.58, 0.30),
)  # fmt: skip
# The front bell of the left tower: how wide it is at each height.
_BELL_MIDDLE = (-9.49, 1.075)
_BELL = (
    (0.302, 15.04), (0.298, 15.05), (0.262, 15.082), (0.225, 15.125), (0.19, 15.18),
    (0.163, 15.24), (0.147, 15.30), (0.138, 15.37), (0.133, 15.44), (0.122, 15.48),
    (0.095, 15.505), (0.05, 15.515),
)  # fmt: skip
# The two rails of the ramp beside the right tower, as y and z.
_RAILS = (
    (
        (3.762, 1.692), (3.93, 1.757), (4.06, 1.803), (4.17, 1.828), (4.30, 1.838),
        (6.20, 1.842), (6.33, 1.832), (6.48, 1.797), (6.64, 1.745), (6.805, 1.687),
    ),
    (
        (3.757, 1.295), (3.93, 1.352), (4.06, 1.392), (4.17, 1.405), (4.30, 1.407),
        (6.20, 1.408), (6.32, 1.392), (6.46, 1.342), (6.62, 1.268), (6.78, 1.188),
    ),
)  # fmt: skip
# The cross on the gable, seen from the front as x and z: where its bars cross, how far each arm
# reaches from there, and how far its bud is from there. The foot has none.
_CROSS = (0.135, 18.688)
_ARMS = (((-1, 0), 0.36, 0.285), ((1, 0), 0.365, 0.29), ((0, 1), 0.362, 0.292))
# A piece of the forecourt around its third flower, as x and y.
_FORECOURT = (8.4, -6.1, 12.4, -3.0)


def cement(stage: Any) -> None:
    shape = extruded("Platform", _PLATFORM, Axis.X, 6.6, 9.0)
    stage.add(made(shape, Material.CEMENT), "Piece of the platform")


def worn_cement(stage: Any) -> None:
    """The marks are those of the church, from outlines/front-platform.toml."""
    platform = made(extruded("Platform", _WORN, Axis.X, -13.06, -9.4), Material.CEMENT)
    for piece in cracks.put([platform], stage.outlines("front-platform"), 0.01, stone.crack()):
        stage.add(piece.thing, piece.name)
    stage.add(platform, "Left end of the platform")


def sandstone(stage: Any) -> None:
    upper = extruded("Jamb", _JAMB, Axis.Z, 2.2, 3.25)
    foot = [(x - 0.03 if x < -1.5 else x, y - 0.012 if y < 0.05 else y) for x, y in _JAMB]
    lower = extruded("Foot", foot, Axis.Z, 1.55, 2.2)
    stage.add(made(upper, Material.SANDSTONE, soft=0.002), "Side of the door frame")
    stage.add(made(lower, Material.SANDSTONE, soft=0.002), "Foot of the door frame")


def painted_wood(stage: Any) -> None:
    # From y to y, and how far each piece of the two leaves stands out.
    pieces = ((7.95, 8.092, 0), (8.092, 8.275, -0.01), (8.275, 8.402, 0), (8.406, 8.535, 0),
              (8.535, 8.729, -0.01), (8.73, 8.92, -0.009), (8.92, 8.95, 0))  # fmt: skip
    back = box("Back", (10.58, 7.95, 2.5, 10.61, 8.95, 4.15))
    boards = [back] + [
        box("Board", (10.60, start, 2.5, 10.66 + out, end, 4.15)) for start, end, out in pieces
    ]
    stage.add(made(joined("Boards", boards), Material.PAINTED_WOOD, soft=0.002), "Boards")


def painted_metal(stage: Any) -> None:
    pipes = [_pipe(line, 0.0165) for line in _RAILS]
    pipes += [_pipe(((y, 0.9), (y, 1.84)), 0.0135) for y in (4.35, 6.222)]
    stage.add(made(joined("Railing", pipes), Material.PAINTED_METAL), "Railing of the ramp")


def blue_metal(stage: Any) -> None:
    """The cross on the gable. How thick it is, 3 cm, is invented."""
    middle, front = np.array(_CROSS), 0.668
    x, z = _CROSS
    shapes = [box("Post", (x - 0.02, front, 17.84, x + 0.02, front + 0.03, z + 0.02))]
    for (right, up), reach, bud in _ARMS:
        along, across = np.array([right, up]), np.array([-up, right])
        corners = [(0, -0.02), (reach - 0.01, -0.02), (reach, -0.012), (reach, 0.012),
                   (reach - 0.01, 0.02), (0, 0.02)]  # fmt: skip
        arm = [tuple((middle + a * along + b * across).tolist()) for a, b in corners]
        # Not quite in one plane with the post and the buds, which would flicker.
        shapes.append(extruded("Arm", arm, Axis.Y, front + 0.001, front + 0.029))
        for side in (-1, 1):
            at = middle + bud * along + side * 0.032 * across
            lobe = disc((float(at[0]), float(at[1])), 0.029, 24)
            shapes.append(extruded("Bud", lobe, Axis.Y, front + 0.003, front + 0.027))
    stage.add(made(joined("Cross", shapes), Material.BLUE_METAL), "Cross on the gable")


def bronze(stage: Any) -> None:
    stage.add(made(_turned("Bell", _BELL, _BELL_MIDDLE), Material.BRONZE), "Bell")


def clear_glass(stage: Any) -> None:
    pane = box("Pane", (-0.45, 0.19, 7.55, 0.58, 0.196, 8.85))
    stage.add(made(pane, Material.CLEAR_GLASS), "Lower pane of a front window")


def coloured_glass(stage: Any) -> None:
    reach, foot = 0.60, 9.0
    angle = np.linspace(0, np.pi, 33)
    outline = [(0.0625 + reach * float(np.cos(a)), foot + 0.55 * float(np.sin(a))) for a in angle]
    pane = extruded("Pane", outline, Axis.Y, 0.19, 0.196)
    stage.add(made(pane, Material.COLOURED_GLASS), "Fan of a front window")


def asphalt(stage: Any) -> None:
    _ground(stage, Material.ASPHALT, (5, -8.5, 8, -6.5), (-0.0096, 0.0509, -0.1712))


def earth(stage: Any) -> None:
    _ground(stage, Material.EARTH, (14.8, 41.6, 16.8, 43.2), (0.0248, 0.0146, 1.7287))


def grass(stage: Any) -> None:
    _ground(stage, Material.GRASS, (15.0, 36.5, 17.5, 39.0), (0.0268, 0.0584, 1.5724))


def paving(stage: Any) -> None:
    """The third flower of the forecourt, where the scan is sharp, and plain stones beside it."""
    x0, y0, x1, y1 = _FORECOURT

    def height(places: np.ndarray) -> np.ndarray:
        middle = ((x0 + x1) / 2, (y0 + y1) / 2)
        return (places - middle) @ np.array([-0.0169, 0.0557]) - 0.0554

    flower = [o for o in stage.outlines("ground").outlines if (o.entry, o.place) == (167, 3)]
    laid = lay("Forecourt", rectangle(x0, y0, x1, y1), height, [inlay(o) for o in flower])
    stage.add(laid.ground, "Piece of the forecourt")
    for petal in laid.inlays:
        stage.add(petal, petal.name)


def _ground(
    stage: Any,
    material: Material,
    place: tuple[float, float, float, float],
    plane: tuple[float, float, float],
) -> None:
    """A slab. The plane is how much it rises along x and along y, and its height in the middle."""
    x0, y0, x1, y1 = place
    along_x, along_y, middle = plane
    shape = extruded("Ground", rectangle(x0, y0, x1, y1), Axis.Z, 0, 1)
    vertices = shape.vertices.copy()
    x, y, is_top = vertices.T
    height = middle + along_x * (x - (x0 + x1) / 2) + along_y * (y - (y0 + y1) / 2)
    vertices[:, 2] = height - 0.05 * (1 - is_top)
    stage.add(made(Shape("Ground", vertices, shape.faces), material), f"Piece of {material}")


def _pipe(line: Sequence[Pair], radius: float) -> Shape:
    return tube("Pipe", [(12.9, y, z) for y, z in line], radius, 16)


def _turned(name: str, profile: Sequence[Pair], middle: Pair, sides: int = 64) -> Shape:
    """A body that is round when seen from above."""
    angle = 2 * np.pi * np.arange(sides) / sides
    rings = [
        np.stack([middle[0] + r * np.cos(angle), middle[1] + r * np.sin(angle), 0 * angle + z], 1)
        for r, z in profile
    ]
    return lofted(name, rings)
