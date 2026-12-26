"""Doors: a frame, a fan of glass above, and leaves with panels. Runs in Blender only.

All measures are in metres. Those of a leaf count from its hinge and its foot.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from rebuild.church.kit import Material, paint
from rebuild.church.kit.objects import Spot, below, finish, made
from rebuild.church.kit.relief import Layer, Pair, relief
from rebuild.church.kit.windows import (
    GLASS,
    HELD,
    WOOD,
    Frame,
    Piece,
    frame_around,
    opening_of,
    panes,
)
from rebuild.for_blender import attributes
from rebuild.for_blender.site import RefusedError, mesh_object
from rebuild.volumes import Shape

_THICK = 0.045  # a leaf of a door
_GAP = 0.005  # between the leaves and above them
_BORDER = 0.035  # around the glass of a fan
# How much of a strip's width stands out by how much of its height.
_ROUNDED = ((1.0, 0.5), (0.6, 1.0))
# Across the edge of a panel: where each step begins, and how deep it lies by the panel's depth.
_EDGE = ((0.0, 0.5), (0.25, 1.1), (0.45, 1.6), (0.8, 1.3))


@dataclass(frozen=True)
class Strip:
    """A narrow moulding along a path, with mitred corners. It stands out from what it lies on."""

    path: Sequence[Pair]
    width: float
    out: float
    is_closed: bool = True

    def layers(self, face: float) -> list[Layer]:
        return [
            Layer(piece, face - self.out * height)
            for share, height in _ROUNDED
            for piece in _mitred(np.array(self.path, float), self.width * share, self.is_closed)
        ]


@dataclass(frozen=True)
class Panel:
    """A field of a leaf, from its left foot to its right top, sunk behind the leaf's face.

    It has so many upright joints, and strips that lie on it. An `edge` is a moulding around it, so
    wide: a step, and then a groove that is deeper than the panel.
    """

    start: Pair
    end: Pair
    sunk: float = 0.015
    joints: int = 0
    strips: Sequence[Strip] = ()
    edge: float = 0.0

    def layers(self) -> list[Layer]:
        (left, foot), (right, top) = self.start, self.end
        result = []
        if self.edge:
            for share, deep in _EDGE:
                inside = self.edge * share
                field = _field(left + inside, foot + inside, right - inside, top - inside)
                result.append(Layer(field, self.sunk * deep))
            left, foot = left + self.edge, foot + self.edge
            right, top = right - self.edge, top - self.edge
        result.append(Layer(_field(left, foot, right, top), self.sunk))
        for i in range(1, self.joints + 1):
            x = left + (right - left) * i / (self.joints + 1)
            result.append(Layer(_field(x - 0.002, foot, x + 0.002, top), self.sunk + 0.004))
        for strip in self.strips:
            result += strip.layers(self.sunk)
        return result


@dataclass(frozen=True)
class Leaf:
    """What a leaf looks like: panels, then strips and pieces on its face, in this order.

    Rain and dust from the ground have worn the paint of a worn one near its foot.
    """

    panels: Sequence[Panel] = ()
    strips: Sequence[Strip] = ()
    pieces: Sequence[Piece] = ()
    is_worn: bool = False


@dataclass(frozen=True)
class Door:
    """The fan, its glass and both leaves hang below the frame."""

    frame: Any
    fan: Any
    panes: Any
    leaves: tuple[Any, Any]


def door(
    spot: Spot,
    width: float,
    height: float,
    depth: float,
    frame: Frame,
    leaves_at: float,
    leaf: Leaf,
    leaves_to: float,
    fan: Sequence[Piece] = (),
) -> Door:
    """A door whose frame is so wide and high, and reaches so deep from its face into the wall.

    Two leaves alike, each the mirror of the other, lie `leaves_at` behind the wall's face and end
    at the height `leaves_to`. Above them is glass with the bars `fan`, which count like those of a
    window.
    """
    opening = opening_of("door", width, height, depth, frame, leaves_at)
    if not opening.foot < leaves_to < opening.top - 2 * _BORDER:
        raise RefusedError(
            f"the leaves of a door end {leaves_to:g} m up, and its opening goes from "
            f"{opening.foot:g} to {opening.top:g} m"
        )
    half, tall = (opening.width - _GAP) / 2 - 0.001, leaves_to - opening.foot - _GAP
    shapes = [_leaf(half, tall, _THICK, leaf, is_right, leaves_at) for is_right in (False, True)]
    above = replace(opening, foot=leaves_to)
    layers = [Layer(above.outline(HELD), leaves_at), Layer(above.outline(-_BORDER), None)]
    layers += [piece.layer(leaves_at) for piece in fan]
    # Behind the leaves it is dark as well, so that nothing shines through between them.
    glass = [
        Layer(opening.outline(0.004, opening.foot), leaves_at + _THICK + 0.002),
        Layer(above.outline(0.004), leaves_at + GLASS),
    ]
    top = frame_around(spot, width, height, depth, frame, opening)
    window = made(relief("Fan", layers, leaves_at + WOOD), Material.PAINTED_WOOD)
    leaves = [_painted(shape, leaf.is_worn) for shape in shapes]
    dark = panes(glass)
    below(top, window, dark, *leaves)
    for side, thing in zip((-1, 1), leaves, strict=True):
        thing.location = (side * _GAP / 2, 0, opening.foot)
    return Door(top, window, dark, (leaves[0], leaves[1]))


def leaf(
    spot: Spot, width: float, height: float, thick: float, leaf: Leaf, is_right: bool = False
) -> Any:
    """One leaf that hangs at its outer edge and ends at the spot. A right one is its mirror."""
    thing = _painted(_leaf(width, height, thick, leaf, is_right), leaf.is_worn)
    thing.matrix_world = spot.matrix
    return thing


def _painted(shape: Shape, is_worn: bool) -> Any:
    thing = mesh_object(shape)
    if is_worn:
        attributes.write(thing.data, paint.FOOT, "FLOAT", "POINT", 1 - shape.vertices[:, 2])
    finish(thing, Material.PAINTED_WOOD)
    return thing


def _leaf(
    width: float, height: float, thick: float, leaf: Leaf, is_right: bool, at: float = 0.0
) -> Shape:
    for panel in leaf.panels:
        (left, foot), (right, top) = panel.start, panel.end
        if not 0 <= left < right <= width:
            raise RefusedError(
                f"a leaf {width:g} m wide has a panel that goes from {left:g} to {right:g} m"
            )
        if not 0 <= foot < top <= height:
            raise RefusedError(
                f"a leaf {height:g} m high has a panel that goes from {foot:g} to {top:g} m"
            )
        if not 0 < panel.sunk < thick - 0.005:
            raise RefusedError(f"a leaf {thick:g} m thick has a panel sunk by {panel.sunk:g} m")
    layers = [Layer(_field(0, 0, width, height), 0.0)]
    for panel in leaf.panels:
        layers += panel.layers()
    for strip in leaf.strips:
        layers += strip.layers(0.0)
    layers += [piece.layer(0.0) for piece in leaf.pieces]
    sign = -1 if is_right else 1
    placed = [
        Layer(
            [(sign * (x - width), z) for x, z in layer.outline],
            None if layer.front is None else layer.front + at,
        )
        for layer in layers
    ]
    return relief("Leaf", placed, at + thick)


def _field(left: float, foot: float, right: float, top: float) -> list[Pair]:
    return [(left, foot), (right, foot), (right, top), (left, top)]


def _mitred(path: np.ndarray, width: float, is_closed: bool) -> list[list[Pair]]:
    """The outline of each straight piece of a strip."""
    ways = np.roll(path, -1, axis=0) - path
    if not is_closed:
        ways = ways[:-1]
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    sides = np.column_stack([-ways[:, 1], ways[:, 0]])
    count = len(path)
    corners = []
    for i in range(count):
        before = sides[i - 1] if i or is_closed else sides[0]
        after = sides[i] if i < len(sides) else sides[-1]
        half = (before + after) / (1 + before @ after)
        corners.append((path[i] - half * width / 2, path[i] + half * width / 2))
    pieces = []
    for i in range(len(ways)):
        (a, b), (c, d) = corners[i], corners[(i + 1) % count]
        pieces.append([(float(x), float(z)) for x, z in (a, c, d, b)])
    return pieces
