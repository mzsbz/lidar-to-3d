"""Windows with their frames, square, arched and round. Runs in Blender only.

All measures are in metres, from the foot and the middle of the thing: x to the right, z up.
"""

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from math import cos, radians, sin, sqrt
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.glass import TONE
from rebuild.church.kit.objects import Spot, below, finish, made
from rebuild.church.kit.relief import (
    Layer,
    Pair,
    arc,
    bar,
    disc,
    is_open,
    rectangle,
    relief,
)
from rebuild.for_blender import attributes
from rebuild.for_blender.site import RefusedError, mesh_object

WOOD = 0.035  # how thick a leaf is
GLASS = 0.012  # how far the glass lies behind the face of the leaf
HELD = 0.005  # how far a leaf reaches into its frame


@dataclass(frozen=True)
class Bar:
    """A straight piece. `out` is how far it stands out from what it lies on.

    With a negative `out` it is a groove.
    """

    start: Pair
    end: Pair
    width: float
    out: float = 0.0

    def layer(self, face: float) -> Layer:
        return Layer(bar(self.start, self.end, self.width), face - self.out)


@dataclass(frozen=True)
class Disc:
    """A round piece. Whatever is painted after it covers it, so half of one is easily made."""

    middle: Pair
    radius: float
    out: float = 0.0

    def layer(self, face: float) -> Layer:
        return Layer(disc(self.middle, self.radius), face - self.out)


@dataclass(frozen=True)
class Plate:
    """A flat piece of any outline."""

    outline: Sequence[Pair]
    out: float = 0.0

    def layer(self, face: float) -> Layer:
        return Layer(self.outline, face - self.out)


type Piece = Bar | Disc | Plate
# For the middle of a pane which glass it is, and its tone from -1 to 1.
type Look = Callable[[Pair], tuple[str, float]]


@dataclass(frozen=True)
class Frame:
    """What stands around an opening. It covers the sides of the hole in the wall as well.

    `side`, `top` and `foot` are how wide it is there, and `proud` is how far it stands out of the
    wall. An arched one ends in a half circle, equally wide all around, which may be a piece of its
    own from the height `arch_from` on, further out by `arch_out`. `pieces` lie on it, such as a
    joint with a negative `out`, and end at the opening. `blocks` may reach into the opening.
    """

    side: float
    top: float | None = None
    foot: float = 0.0
    proud: float = 0.02
    is_arched: bool = False
    arch_from: float | None = None
    arch_out: float = 0.0
    pieces: Sequence[Piece] = ()
    blocks: Sequence[Piece] = ()
    material: str = Material.WHITE_PLASTER


@dataclass(frozen=True)
class Opening:
    """What a frame leaves free."""

    width: float
    foot: float
    top: float
    is_arched: bool

    def outline(self, grown: float = 0.0, foot: float | None = None) -> list[Pair]:
        """Larger by so much all around, or smaller. `foot` cuts it off at another height."""
        half = self.width / 2 + grown
        low = self.foot - grown if foot is None else foot
        if not self.is_arched:
            return rectangle(-half, low, half, self.top + grown)
        middle = self.top - self.width / 2
        return [(-half, low), (half, low), *arc((0, middle), half, 0, 180, 49)]


@dataclass(frozen=True)
class Window:
    """Its leaves and panes hang below the frame."""

    frame: Any
    leaves: Any
    panes: Any


@dataclass(frozen=True)
class RoundWindow:
    """Its panes hang below the leaf, and that below the ring, if it has one."""

    ring: Any | None
    leaf: Any
    panes: Any


def window(
    spot: Spot,
    width: float,
    height: float,
    depth: float,
    frame: Frame,
    leaves_at: float,
    border: float,
    bars: Sequence[Piece] = (),
    boards_to: float = 0.0,
    coloured_from: float | None = None,
    glass: str = Material.CLEAR_GLASS,
    seed: int | None = None,
) -> Window:
    """A window whose frame is so wide and high, and reaches so deep from its face into the wall.

    `leaves_at` is how far behind the wall's face the leaves lie. They have a `border` all around
    and `bars` on top of it, which cover each other in their order. Up to the height `boards_to`
    they are boards, above it `glass`, and from `coloured_from` on coloured glass. With a `seed`
    each pane has a tone of its own.
    """
    opening = opening_of("window", width, height, depth, frame, leaves_at)
    if 2 * border >= min(opening.width, opening.top - opening.foot):
        raise RefusedError(
            f"a window's leaves have a border of {border:g} m, which leaves nothing of an opening "
            f"{opening.width:g} m wide and {opening.top - opening.foot:g} m high"
        )
    layers = [Layer(opening.outline(HELD), leaves_at), Layer(opening.outline(-border), None)]
    if boards_to > opening.foot + border:
        inner = opening.width / 2 - border
        boards = rectangle(-inner, opening.foot + border, inner, boards_to)
        layers.append(Layer(boards, leaves_at + 0.008))
    layers += [piece.layer(leaves_at) for piece in bars]
    top = frame_around(spot, width, height, depth, frame, opening)
    leaves = made(relief("Leaves", layers, leaves_at + WOOD), Material.PAINTED_WOOD)
    sheet = Layer(opening.outline(0.004), leaves_at + GLASS)
    if seed is None:
        dark = panes([sheet], coloured_from, glass)
    else:
        tones = np.random.default_rng(seed)

        def look(place: Pair) -> tuple[str, float]:
            if coloured_from is not None and place[1] > coloured_from:
                return Material.COLOURED_GLASS, tones.uniform(-0.4, 0.4)  # of one sheet, or nearly
            return glass, tones.uniform(-1, 1)

        dark = single_panes(sheet, layers, look)
    below(top, leaves, dark)
    return Window(top, leaves, dark)


def round_window(
    spot: Spot,
    across: float,
    depth: float,
    leaf_at: float,
    ring: float = 0.0,
    proud: float = 0.0,
    border: float = 0.0,
    bars: Sequence[Piece] = (),
    bar_material: str = Material.PAINTED_WOOD,
    material: str = Material.WHITE_PLASTER,
    look: Look | None = None,
) -> RoundWindow:
    """A round window around the spot, with a raised ring or without one.

    `across` is measured over everything. Without a ring it fills a round hole in the wall.
    `bars` count from its middle. So does the place that `look` gets for each pane, to say which
    glass it is and its tone. Without it all panes are one sheet of clear glass.
    """
    radius = across / 2
    inner = radius - ring
    if inner <= 0:
        raise RefusedError(
            f"a round window {across:g} m across has no room inside its ring, {ring:g} m wide"
        )
    if depth <= leaf_at + proud:
        raise RefusedError(
            f"a round window {depth:g} m deep has no room for a leaf {leaf_at + proud:g} m "
            "behind its face"
        )
    if border >= inner:
        raise RefusedError(f"a round window's border of {border:g} m leaves no room for glass")
    middle = (0.0, 0.0)
    inside = disc(middle, inner - border) if border else disc(middle, inner + 2 * HELD)
    layers = [Layer(disc(middle, inner + HELD), leaf_at), Layer(inside, None)]
    layers += [piece.layer(leaf_at) for piece in bars]
    if border == 0 and not bars:
        raise RefusedError("a round window without a border needs bars")
    leaf = made(relief("Leaf", layers, leaf_at + (WOOD if border else 0.01)), bar_material)
    sheet = Layer(disc(middle, inner + 0.004), leaf_at + GLASS)
    glass = panes([sheet]) if look is None else single_panes(sheet, layers, look)
    below(leaf, glass)
    if not ring:
        leaf.matrix_world = spot.matrix
        return RoundWindow(None, leaf, glass)
    around = [Layer(disc(middle, radius), -proud), Layer(disc(middle, inner), None)]
    top = made(relief("Ring", around, depth - proud), material, spot, soft=0.004)
    below(top, leaf)
    return RoundWindow(top, leaf, glass)


def chords(radius: float, spacing: float, angle: float, width: float) -> list[Bar]:
    """Bars across a round window, square to each other, as a lattice around its middle.

    `angle` is that of one half of them, in degrees, and `spacing` how far they lie apart.
    """
    result = []
    for turned in (angle, angle + 90):
        way = np.array([cos(radians(turned)), sin(radians(turned))])
        across = np.array([-way[1], way[0]])
        most = int((radius - width / 2) / spacing)
        for i in range(-most, most + 1):
            half = sqrt(radius**2 - (i * spacing) ** 2) + 2 * HELD
            a, b = (i * spacing * across + side * half * way for side in (-1, 1))
            result.append(Bar((float(a[0]), float(a[1])), (float(b[0]), float(b[1])), width))
    return result


def diamonds(start: Pair, end: Pair, high: float, width: float) -> list[Bar]:
    """Bars that make one column of diamonds, each so `high`, in a field from its left foot to its
    right top. They hang from the middle of the top and are cut off at the foot."""
    (left, foot), (right, top) = start, end
    result = []
    for side in (-1, 1):
        x, z, across, down = (left + right) / 2, top, (right - left) / 2, high / 2
        while z > foot + 1e-6:
            share = min(1.0, (z - foot) / down)
            following = x + side * across * share, z - down * share
            result.append(Bar((x, z), following, width))
            (x, z), side = following, -side
            across, down = right - left, high
    return result


def opening_of(
    what: str, width: float, height: float, depth: float, frame: Frame, leaves_at: float
) -> Opening:
    """What the frame leaves free, after a look at whether it leaves anything."""
    top = frame.side if frame.is_arched or frame.top is None else frame.top
    if width <= 2 * frame.side:
        raise RefusedError(
            f"a {what} {width:g} m wide has no room between the sides of its frame, together "
            f"{2 * frame.side:g} m"
        )
    if height <= top + frame.foot:
        raise RefusedError(
            f"a {what} {height:g} m high has no room inside its frame, which takes "
            f"{top + frame.foot:g} m of it"
        )
    if depth <= leaves_at + frame.proud:
        raise RefusedError(
            f"a {what} {depth:g} m deep has no room for leaves {leaves_at + frame.proud:g} m "
            "behind the face of its frame"
        )
    opening = Opening(width - 2 * frame.side, frame.foot, height - top, frame.is_arched)
    if frame.is_arched and height - width / 2 < frame.foot:
        raise RefusedError(f"an arched {what} {width:g} m wide has to be higher than {height:g} m")
    return opening


def frame_around(
    spot: Spot, width: float, height: float, depth: float, frame: Frame, opening: Opening
) -> Any:
    face = -frame.proud
    # The arch has as many corners as that of the opening, so that both look equally round.
    whole = Opening(width, 0.0, height, frame.is_arched)
    layers = [Layer(whole.outline(), face)]
    if frame.arch_from is not None:
        layers.append(Layer(whole.outline(foot=frame.arch_from), face - frame.arch_out))
    layers += [piece.layer(face) for piece in frame.pieces]
    # The opening goes down through the foot, unless the frame has one.
    free = opening.outline(foot=None if frame.foot else -1.0)
    layers.append(Layer(free, None))
    layers += [block.layer(face) for block in frame.blocks]
    return made(relief("Frame", layers, depth - frame.proud), frame.material, spot, soft=0.004)


def panes(
    layers: Sequence[Layer], coloured_from: float | None = None, glass: str = Material.CLEAR_GLASS
) -> Any:
    """Glass, of one colour or of two above each other. A bar has to cover where they meet."""
    fronts = [layer.front for layer in layers if layer.front is not None]
    layers = list(layers)
    if coloured_from is not None:
        reach = 1 + max(abs(x) for x, _ in layers[0].outline)
        seam = bar((-reach, coloured_from), (reach, coloured_from), 0.002)
        layers.append(Layer(seam, None))
    thing = mesh_object(relief("Panes", layers, max(fronts) + 0.006))
    if coloured_from is None:
        finish(thing, glass)
        return thing
    finish(thing, glass, Material.COLOURED_GLASS)
    for face in thing.data.polygons:
        face.material_index = int(face.center.z > coloured_from)
    return thing


def single_panes(sheet: Layer, leaf: Sequence[Layer], look: Look) -> Any:
    """Glass behind a leaf that is painted with these layers, each pane on its own.

    `look` says for the middle of a pane which glass it is, and its tone from -1 to 1. The panes
    come from the top to the foot, and from the left to the right.
    """
    front = sheet.front
    if front is None:
        raise RefusedError("glass needs a place behind its leaf")
    lines = [Layer(layer.outline, front) for layer in leaf]
    shape = relief("Panes", [sheet, *lines], front + 0.006)
    corners = [shape.vertices[list(face)] for face in shape.faces]
    middles = np.array([places.mean(axis=0)[[0, 2]] for places in corners])
    is_front = np.array([np.ptp(p[:, 1]) == 0 and p[0, 1] == front for p in corners])
    glazed = np.flatnonzero(is_front & is_open(leaf, middles))
    pieces = _connected([shape.faces[i] for i in glazed])
    thing = mesh_object(shape)
    kinds: list[str] = []
    tones = np.zeros(len(corners))
    found = [(glazed[piece], middles[glazed[piece]].mean(axis=0)) for piece in pieces]
    for faces, (x, z) in sorted(found, key=lambda one: (-round(one[1][1], 2), one[1][0])):
        kind, tone = look((float(x), float(z)))
        if kind not in kinds:
            kinds.append(kind)
        tones[faces] = tone
        for face in faces.tolist():
            thing.data.polygons[face].material_index = kinds.index(kind)
    finish(thing, *kinds)
    attributes.write(thing.data, TONE, "FLOAT", "FACE", tones)
    return thing


def _connected(faces: Sequence[Sequence[int]]) -> list[np.ndarray]:
    """Which faces hang together by their edges."""
    beside = defaultdict(list)
    for i, face in enumerate(faces):
        for a, b in zip(face, (*face[1:], face[0]), strict=True):
            beside[min(a, b), max(a, b)].append(i)
    piece = np.arange(len(faces))
    while True:
        before = piece.copy()
        for pair in beside.values():
            piece[pair] = piece[pair].min()
        if (piece == before).all():
            return [np.flatnonzero(piece == i) for i in np.unique(piece)]
