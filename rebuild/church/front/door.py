"""The main door: sandstone frame and sill, fan of glass, board, year and leaves. In Blender only.

Entries 10 to 13 and 15 to 17 of the parts list.

The scan shows the leaves swung inwards. Each is 1.33 m wide with the thick strip on its free edge,
and two of them are as wide as the opening, with nothing left for posts between them and the stone.
What entry 14 calls inner posts are the hinged ends of the open leaves: 6 cm wide, as thick as a
leaf, and square to it. Closed, they stand in the rebate of the stone, and nobody sees them.

The door leans with its wall: 1 cm outwards for each metre of its height, and as much to the right.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np
from mathutils import Matrix  # pyright: ignore[reportMissingImports]

from rebuild.church import kit
from rebuild.church.front import traced
from rebuild.church.kit import builders, paint
from rebuild.church.kit.builders import Bar, Leaf, Panel, Strip
from rebuild.church.kit.objects import Spot, joined, made
from rebuild.church.kit.relief import Layer, arc, bar, rectangle, relief
from rebuild.church.kit.windows import single_panes
from rebuild.for_blender import attributes
from rebuild.for_blender.marks import EDGE
from rebuild.for_blender.site import Site
from rebuild.outlines import Mark
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape, box

type Pair = tuple[float, float]


# --- the frame


@dataclass(frozen=True)
class _Cut:
    """Where the frame is cut: the edge at the opening, and the way from there to the wall."""

    x: float
    z: float
    face: float  # where its outer band lies along y
    way: Pair
    wide: float = 0.217
    slope: float = 0.105  # how wide the slanting face is


# From the edge at the opening to the ogee, and that. How far away, and how far behind the band.
_OGEE = (
    (0.0, 0.0), (0.008, -0.006), (0.017, -0.016), (0.026, -0.0265), (0.035, -0.033),
    (0.045, -0.037),
)  # fmt: skip
_STEEP = 0.38  # how fast the slanting face goes back towards the opening
_ROUND = ((-0.012, 0.0), (-0.0065, 0.0015), (-0.0025, 0.0045), (0.0, 0.010))
_REVEAL, _BACK = 0.225, 0.345  # along y: where the rebate for the leaves begins, and the end
_REBATE = 0.02
_JOINT = (0.015, 0.016)  # below the blocks of the arch: how high and how deep it is open

# The arch is half an ellipse: its middle, and half of how wide and how high the opening is.
_ARCH = (0.015, 5.05, 1.325, 0.79)
# Where its band lies, in millimetres every 15 degrees against the clock from the right.
_ARCH_AT = (-20, -24, -30, -34, -41, -46, -51, -58, -60, -60, -57, -52, -49)

# The jambs at some heights: the edge at the opening in millimetres, and where the band lies.
_LEFT = (
    (2.15, -1342, 6), (2.4, -1339, 0), (2.8, -1336, -9), (3.2, -1330, -17), (3.6, -1325, -24),
    (4.0, -1319, -30), (4.4, -1313, -37), (4.90, -1306, -46),
)  # fmt: skip
_RIGHT = (
    (2.15, 1310, 12), (2.4, 1312, 10), (2.8, 1318, 7), (3.2, 1323, 2), (3.6, 1328, -4),
    (4.0, 1334, -8), (4.4, 1339, -13), (4.90, 1344, -19),
)  # fmt: skip
# The blocks: from which height to which, the edge at both, the band at both, and how wide.
_BLOCKS = (
    (-1, 1.13, 2.156, -1.321, -1.318, 0.007, -0.017, 0.266, 0.117),
    (1, 1.13, 2.156, 1.268, 1.285, 0.006, -0.012, 0.270, 0.123),
    (-1, 4.868, 5.063, -1.293, -1.291, -0.064, -0.068, 0.262, 0.115),
    (1, 4.856, 5.047, 1.321, 1.324, -0.039, -0.042, 0.262, 0.115),
)

# The keystone at its left and at its right edge: x at its foot and at its top.
_KEY = ((-0.095, -0.115), (0.125, 0.160))
_KEY_FOOT, _KEY_FACE, _KEY_HIGH = 5.822, -0.077, 0.258

# The sill from its foot to its tread: the height, and where its face lies along y.
_SILL = (
    (0.900, 0.006), (1.043, 0.003), (1.055, 0.000), (1.065, -0.006), (1.075, -0.012),
    (1.088, -0.014), (1.0955, -0.020), (1.100, -0.034), (1.107, -0.043), (1.120, -0.047),
    (1.135, -0.046), (1.146, -0.041), (1.153, -0.032), (1.156, -0.018),
)  # fmt: skip
_SILL_ENDS = (-1.600, 1.546)  # of its upright face
_SILL_FALLS = -0.0055  # to the right, for each metre
_TREAD_RISES = 0.11  # to the back

# --- the fan and the board below it, seen from the front

_LEANS = 0.0165  # how far they come out for each metre of height
_BOARD = (4.868, 4.905, 5.066, 5.090)  # its rail, the grey boards, and the bar above them
_UPRIGHTS = (-1.142, -0.920, -0.312, 0.342, 0.960, 1.179)
_PLATE = (-0.205, 0.250)  # of the year, from the left to the right
_SUNK = 0.040  # the grey boards behind their bars
_BAR = 0.026
# Two arcs of bars: half of how wide and how high they are. Their middle is a little right of 0.
_ARCS, _ARC_MIDDLE = ((1.165, 0.632), (0.940, 0.420)), (0.020, 5.060)
_RAYS = (  # what runs through all rings, and what ends at the inner arc
    ((-0.330, 5.083), (-1.180, 5.462)), ((-0.198, 5.195), (-0.860, 5.750)),
    ((-0.104, 5.215), (-0.480, 5.810)), ((0.355, 5.080), (1.200, 5.462)),
    ((0.255, 5.155), (0.980, 5.732)), ((0.142, 5.215), (0.530, 5.800)),
    ((-0.310, 5.133), (-0.610, 5.372)), ((-0.200, 5.205), (-0.385, 5.439)),
    ((0.350, 5.130), (0.668, 5.364)), ((0.250, 5.205), (0.461, 5.431)),
    ((-0.217, 5.460), (-0.217, 5.675)), ((0.267, 5.460), (0.267, 5.675)),
    ((-0.085, 5.200), (-0.075, 5.850)), ((0.128, 5.200), (0.140, 5.850)),
)  # fmt: skip
_AROUND_PANE = (  # the bars around the long pane above the year, and the small ones beside it
    ((-0.207, 5.202), (0.268, 5.202)), ((-0.194, 5.080), (-0.194, 5.210)),
    ((0.255, 5.080), (0.255, 5.210)), ((-0.312, 5.080), (-0.312, 5.145)),
    ((0.342, 5.080), (0.342, 5.145)), ((-0.325, 5.138), (-0.190, 5.138)),
    ((0.250, 5.138), (0.355, 5.138)),
)  # fmt: skip
# The violet panes by their middle, and their tone: -1 is a dull purple and 1 a light blue. All
# others are clear.
_VIOLET = (
    (-1.21, 5.20, -0.8), (-0.99, 5.52, -0.6), (-0.66, 5.68, -0.8), (-0.25, 5.77, -0.5),
    (0.03, 5.77, -0.9), (0.30, 5.77, -0.4), (0.68, 5.68, -0.9), (1.02, 5.54, -0.6),
    (0.03, 5.59, -0.7), (-0.15, 5.57, 0.9), (0.20, 5.57, 0.9), (0.03, 5.14, 0.8),
    (-0.25, 5.11, -0.3), (0.30, 5.11, -0.3),
)  # fmt: skip

# The numerals of the year. The holes of the 8 and the 6: their middles, half wide and half high.
_INK, _INKED = kit.Material.BARE_METAL, 0.014  # their paint is a guess, and how thick a stroke is
_HOLES = (
    (-0.018, 4.9955, 0.0125, 0.0135), (-0.018, 4.9455, 0.0170, 0.0170),
    (0.1285, 4.9455, 0.0160, 0.0170),
)  # fmt: skip

# --- the leaves

_LEAF_WIDE = 1.334  # 6 mm of it are hidden by the stone
_LEAF = (1.205, 4.872)  # its foot and its top
_MEETING = -0.006  # where both leaves meet, 3 m up
_LEAVES_AT = 0.226  # along y, 3 m up
_LEAF_THICK = 0.06
_LEAN = (0.0125, -0.0115)  # to the right and to the back, for each metre upwards


def build(site: Site) -> None:
    frame = made(joined("Frame", _frame()), kit.Material.SANDSTONE)
    site.add(frame, "Frame of the main door", entry=10, seen="seen")
    dark = made(box("Dark", (-1.40, 0.315, 1.10, 1.40, 0.345, 5.0)), kit.Material.BARE_METAL)
    site.add(dark, "Dark body behind the leaves", seen="invented", parent=frame)
    key = made(_keystone(), kit.Material.SANDSTONE)
    site.add(key, "Keystone of the main door", entry=11, seen="seen")
    sill = made(_sill(), kit.Material.SANDSTONE)
    site.add(sill, "Sill of the main door", entry=12, seen="seen")
    traced.put(site, [frame, sill], ["front-door"], {10: [frame], 12: [sill]})
    _leaves(site)
    _fan(site)
    _board(site)
    _year(site)


def _frame() -> list[Shape]:
    result = []
    for side, table in ((-1, _LEFT), (1, _RIGHT)):
        cuts = [_Cut(x / 1000, z, y / 1000, (side, 0)) for z, x, y in table]
        top = next(low for way, low, *_ in _BLOCKS if way == side and low > 4) - _JOINT[0]
        last = _between(cuts[-2], cuts[-1], top)
        cuts = [*cuts[:-1], last, _smaller(last, _JOINT[1]), _smaller(cuts[-1], _JOINT[1])]
        result.append(_body("Jamb", cuts, _REBATE))
    for side, low, high, x0, x1, y0, y1, wide, slope in _BLOCKS:
        ends = (
            _Cut(x0, low, y0, (side, 0), wide, slope),
            _Cut(x1, high, y1, (side, 0), wide, slope),
        )
        result.append(_body("Block", _rounded(*ends), _REBATE))
    x, z, half, high = _ARCH
    cuts = []
    for angle in np.radians(np.linspace(-1, 181, 73)):
        way = np.array([np.cos(angle) / half, np.sin(angle) / high])
        way /= np.linalg.norm(way)
        face = np.interp(np.degrees(angle), np.linspace(0, 180, len(_ARCH_AT)), _ARCH_AT) / 1000
        place = x + half * np.cos(angle), z + high * np.sin(angle)
        cuts.append(_Cut(*place, face, (way[0], way[1])))
    return [*result, _body("Arch", cuts, 0.0)]


def _keystone() -> Shape:
    (a, b), (c, d) = _KEY
    cuts = []
    for share in np.linspace(0, 1, 5):
        foot, top = a + share * (c - a), b + share * (d - b)
        way = np.array([top - foot, _KEY_HIGH]) / np.hypot(top - foot, _KEY_HIGH)
        z = _KEY_FOOT - 0.3 * (foot - 0.015) ** 2
        cuts.append(_Cut(foot, z, _KEY_FACE, (way[0], way[1]), _KEY_HIGH, 0.125))
    # Its two sides are square to the arch.
    first = replace(cuts[0], x=cuts[0].x - 0.004)
    last = replace(cuts[-1], x=cuts[-1].x + 0.004)
    return _body("Keystone", [_smaller(first), *cuts, _smaller(last)], 0.0)


def _rounded(first: _Cut, last: _Cut, by: float = 0.004) -> list[_Cut]:
    """An upright block whose level edges are round as well."""
    foot, top = (_between(first, last, z) for z in (first.z + by, last.z - by))
    return [_smaller(first, by), foot, top, _smaller(last, by)]


def _between(first: _Cut, last: _Cut, z: float) -> _Cut:
    share = (z - first.z) / (last.z - first.z)
    x, face = (a + share * (b - a) for a, b in ((first.x, last.x), (first.face, last.face)))
    return replace(first, x=x, z=z, face=face)


def _smaller(cut: _Cut, by: float = 0.004) -> _Cut:
    x, z = cut.x + by * cut.way[0], cut.z + by * cut.way[1]
    return replace(cut, x=x, z=z, face=cut.face + by, wide=cut.wide - 2 * by)


def _body(name: str, cuts: Sequence[_Cut], rebate: float) -> Shape:
    return lofted(name, [_ring(cut, rebate) for cut in cuts])


def _ring(cut: _Cut, rebate: float) -> np.ndarray:
    deep = _STEEP * cut.slope + 0.037
    outline = [
        (0.0, cut.face + deep + 0.004),
        (0.0013, cut.face + deep - 0.0002),
        (0.0045, cut.face + deep - 0.0030),
        *((cut.slope + 0.045 - at, cut.face - back) for at, back in reversed(_OGEE)),
        *((cut.wide + at, cut.face + back) for at, back in _ROUND),
        (cut.wide, _BACK),
        (rebate, _BACK),
        (rebate, _REVEAL + 0.001),
        (0.0, _REVEAL),
    ]
    out, y = np.array(outline).T
    return np.stack([cut.x + out * cut.way[0], y, cut.z + out * cut.way[1]], axis=1)


def _sill() -> Shape:
    """Level sections from its foot to its tread, which rises a little to the back."""
    left, right = _SILL_ENDS
    rings = []
    for i, (z, y) in enumerate(_SILL):
        out = _SILL[0][1] - y
        plan = _round_corners(left - out, y, right + out, _BACK, 0.008)
        rise = _TREAD_RISES * (plan[:, 1] - y) if i == len(_SILL) - 1 else 0
        heights = z + _SILL_FALLS * (plan[:, 0] + 0.55) + rise
        rings.append(np.column_stack([plan, heights]))
    return lofted("Sill", rings)


def _round_corners(left: float, front: float, right: float, back: float, by: float) -> np.ndarray:
    """A level outline whose two corners in front are round."""
    turn = np.radians(np.linspace(0, 90, 4))
    x, y = by * (1 - np.cos(turn)), by * (1 - np.sin(turn))
    first = np.stack([left + x, front + y], axis=1)
    second = np.stack([right - x[::-1], front + y[::-1]], axis=1)
    return np.concatenate([[(left, back)], first, second, [(right, back)]])


def _leaves(site: Site) -> None:
    wide, high = _LEAF_WIDE, _LEAF[1] - _LEAF[0]
    left, right = 0.191, 1.142  # both panels, from the hinge
    tall = ((0.667, 3.355), (0.312, 2.445), (0.667, 1.615), (1.022, 2.445))
    small = ((0.667, 1.165), (0.312, 0.795), (0.667, 0.435), (1.022, 0.795))
    leaf = Leaf(
        panels=[
            Panel((left, 1.475), (right, 3.495), strips=[Strip(tall, 0.028, 0.006)], edge=0.07),
            Panel((left, 0.325), (right, 1.260), strips=[Strip(small, 0.028, 0.006)], edge=0.07),
        ],
        # The board at the foot, and the thick strip on the free edge.
        pieces=[
            Bar((0, 0.077), (wide, 0.077), 0.156, out=0.031),
            Bar((wide - 0.034, 0), (wide - 0.034, high), 0.064, out=0.033),
        ],
    )
    for name, is_right in (("left", False), ("right", True)):
        thing = builders.leaf(Spot(Side.FRONT, (0, 0, 0)), wide, high, _LEAF_THICK, leaf, is_right)
        side = 1 if is_right else -1
        lean = Matrix(((1, 0, _LEAN[0]), (0, 1, _LEAN[1]), (0, 0, 1))).to_4x4()
        thing.data.transform(lean)
        low = _LEAF[0] - 3
        x = _MEETING + side * 0.002 + _LEAN[0] * low
        thing.location = (x, _LEAVES_AT + _LEAN[1] * low, _LEAF[0])
        paint.freshen(thing)
        site.add(thing, f"Leaf of the main door, {name}", entry=13, seen="partly seen")


def _face(x: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Where the bars of the fan and of the board lie along y."""
    return 0.1585 + 0.0045 * x - _LEANS * (z - _BOARD[0])


def _leaning() -> Matrix:
    """The same as a matrix."""
    zero = float(_face(np.array(0.0), np.array(0.0)))
    return Matrix(((1, 0, 0, 0), (0.0045, 1, -_LEANS, zero), (0, 0, 1, 0), (0, 0, 0, 1)))


def _standing(shape: Shape) -> Shape:
    """What was drawn flat, put to its place in the leaning fan."""
    x, y, z = shape.vertices.T
    return Shape(shape.name, np.stack([x, y + _face(x, z), z], axis=1), shape.faces)


def _oval(half: float, high: float, middle: Pair, foot: float, count: int = 65) -> list[Pair]:
    """The upper half of an ellipse, and below it straight down to `foot`."""
    x, z = middle
    return [
        (x - half, foot), (x + half, foot),
        *((x + half * u, z + high * v) for u, v in arc((0, 0), 1, 0, 180, count)),
    ]  # fmt: skip


def _curved(half: float, high: float, middle: Pair, foot: float) -> list[Pair]:
    """An arc of bars that goes on straight down to `foot`."""
    outer = _oval(half + _BAR / 2, high + _BAR / 2, middle, foot)
    inner = _oval(half - _BAR / 2, high - _BAR / 2, middle, foot)
    return [outer[0], *reversed(outer[1:]), *inner[1:], inner[0]]


def _fan(site: Site) -> None:
    x, z, half, high = _ARCH
    foot = _BOARD[3]
    whole = _oval(half + 0.02, high + 0.02, (x, z), foot)
    layers = [Layer(whole, 0.0), Layer(_oval(half - 0.028, high - 0.028, (x, z), foot - 1), None)]
    layers += [Layer(_curved(*size, _ARC_MIDDLE, foot - 1), 0.0) for size in _ARCS]
    layers += [Layer(bar(a, b, _BAR), 0.0) for a, b in (*_RAYS, *_AROUND_PANE)]
    fan = made(_standing(relief("Fan", layers, 0.04)), kit.Material.PAINTED_WOOD)
    paint.freshen(fan)
    site.add(fan, "Fan over the main door", entry=15, seen="seen")
    places = np.array(_VIOLET)
    tones = np.random.default_rng(15)

    def look(place: Pair) -> tuple[str, float]:
        away = np.hypot(places[:, 0] - place[0], places[:, 1] - place[1])
        if away.min() < 0.10:
            return kit.Material.COLOURED_GLASS, float(places[away.argmin(), 2])
        return kit.Material.CLEAR_GLASS, tones.uniform(-1, 1)

    sheet = Layer(_oval(half + 0.01, high + 0.01, (x, z), foot - 0.01), 0.014)
    glass = single_panes(sheet, layers, look)
    glass.data.transform(_leaning())
    site.add(glass, "Panes of the fan", parent=fan)


def _board(site: Site) -> None:
    low, start, end, top = _BOARD
    left, right = -1.36, 1.40
    layers = [Layer(rectangle(left, low, right, top), 0.0)]
    layers += [Layer(rectangle(left - 1, start, right + 1, end), None)]
    layers += [Layer(rectangle(x - _BAR / 2, start, x + _BAR / 2, end), 0.0) for x in _UPRIGHTS]
    board = made(_standing(relief("Board", layers, 0.10)), kit.Material.PAINTED_WOOD)
    paint.freshen(board)
    site.add(board, "Board over the main door", entry=16, seen="seen")
    boards = [Layer(rectangle(left, start - 0.02, right, end + 0.02), _SUNK)]
    grey = made(_standing(relief("Boards", boards, 0.06)), kit.Material.PAINTED_WOOD)
    # Grey all over: 150, 146, 150 beside the white plate of 235, in the same sun.
    for key, value in (
        (Mark.STAIN, EDGE + 1),
        (f"{Mark.STAIN}_tone", 0),
        (f"{Mark.STAIN}_edge", 0),
    ):
        values = np.full(len(grey.data.vertices), value, float)
        attributes.write(grey.data, key, "FLOAT", "POINT", values)
    site.add(grey, "Grey boards over the main door", parent=board)


def _year(site: Site) -> None:
    """Grey numerals on a white plate, which is flush with the bars around it."""
    left, right = _PLATE
    outline = rectangle(left, _BOARD[1] - 0.02, right, _BOARD[3] - 0.004)
    plate = made(
        _standing(relief("Plate", [Layer(outline, -0.002)], 0.03)), kit.Material.PAINTED_WOOD
    )
    paint.freshen(plate)
    site.add(plate, "Plate with the year", entry=17, seen="seen")
    around = rectangle(left, _BOARD[1], right, _BOARD[2])
    layers = [Layer(around, None), *(Layer(line, 0.0) for line in _numerals())]
    layers += [Layer(_ellipse(*hole), None) for hole in _HOLES]
    flat = relief("Year", layers, 1.0)
    x, y, z = flat.vertices.T
    y = np.where(y < 0.5, -0.0026, 0.0)
    numerals = made(_standing(Shape("Year", np.stack([x, y, z], axis=1), flat.faces)), _INK)
    site.add(numerals, "Year 1856", parent=plate)


def _numerals() -> list[list[Pair]]:
    one = [
        bar((-0.074, 4.915), (-0.074, 5.022), _INKED),
        bar((-0.076, 5.017), (-0.098, 4.994), 0.011),
    ]
    eight = [_ellipse(-0.018, 4.9955, 0.026, 0.0270), _ellipse(-0.018, 4.9455, 0.031, 0.0310)]
    five = [
        bar((0.031, 5.016), (0.081, 5.016), _INKED),
        bar((0.038, 5.016), (0.036, 4.965), _INKED),
        _stroke((0.054, 4.9455), 0.0235, 0.0240, -150, 138),
    ]
    six = [
        _stroke((0.143, 4.9600), 0.0365, 0.0570, 92, 188),
        _ellipse(0.1285, 4.9455, 0.030, 0.0310),
    ]
    return [*one, *eight, *five, *six]


def _ellipse(x: float, z: float, wide: float, high: float) -> list[Pair]:
    return [(x + wide * u, z + high * v) for u, v in arc((0, 0), 1, 0, 350, 36)]


def _stroke(middle: Pair, wide: float, high: float, start: float, end: float) -> list[Pair]:
    """A part of an ellipse, as thick as a stroke of the numerals."""
    half = _INKED / 2
    ways = arc((0, 0), 1, start, end, 25)
    return [
        *((middle[0] + (wide + half) * u, middle[1] + (high + half) * v) for u, v in ways),
        *((middle[0] + (wide - half) * u, middle[1] + (high - half) * v) for u, v in ways[::-1]),
    ]
