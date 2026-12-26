"""The clock in the curved gable: ring, plate, dial and hands. Runs in Blender only.

Entries 34 to 36 of the parts list. The dial lies in a hole of the wall, 8 cm behind the white plate
around it. The laser saw the hands at eleven minutes past ten, and the photos were taken some two
minutes later, so the pictures of the scan show the minute hand further on than its points. It is
built where the points are.
"""

from collections.abc import Callable, Sequence

import numpy as np

from rebuild.church import kit
from rebuild.church.front.bodies import slab
from rebuild.church.kit import plaster
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.relief import Layer, disc, rectangle, relief
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape

type Pair = tuple[float, float]

# The middle of each part as x and z. They were fitted one by one, and lie up to 1.7 cm apart.
_RING = (0.055, 13.506)
_PLATE = (0.058, 13.514)
_DIAL = (0.058, 13.520)
_PIN = (0.058, 13.515)
HOLE = disc(_RING, 0.72, 72)  # in the wall, hidden by the ring

# The crest of the blue ring: its radius, and in millimetres how far to the back it lies every 20
# degrees, against the clock from the right.
_CREST = 0.7915
_CREST_AT = (
    221,
    227,
    234,
    238,
    234,
    234,
    232,
    229,
    222,
    221,
    218,
    217,
    217,
    221,
    220,
    219,
    220,
    219,
)
# Its section: how far out from the crest and how far behind it, in millimetres. The last two
# points are inside the wall.
_RING_SECTION = (
    (-97, 92), (-91, 78), (-82, 66), (-71, 51), (-60, 33), (-50, 20), (-38, 10), (-24, 4), (-8, 0),
    (8, 1), (22, 5), (34, 13), (43, 26), (52, 44), (62, 60), (72, 73), (82, 81), (91, 86),
    (91, 150), (-97, 150),
)  # fmt: skip

# The white plate at its inner edge, in millimetres every 30 degrees. It rises towards the ring.
_PLATE_EDGE = 0.538
_PLATE_AT = (300, 307, 309, 308, 307, 303, 297, 297, 297, 298, 296, 298)
_PLATE_SLOPE = 0.075

# The dark rim between plate and dial: how far from the middle, and where along y.
_RIM = (
    (0.560, 0.360), (0.560, 0.3445), (0.500, 0.3450), (0.491, 0.3462), (0.486, 0.350),
    (0.4795, 0.366), (0.4775, 0.376), (0.4775, 0.420), (0.560, 0.420),
)  # fmt: skip
_DIAL_EDGE = 0.483
_DIAL_BACK = 0.44

# The Roman numerals stand with their feet to the middle. Where each one is, in degrees against the
# clock from the right: the painter was up to 8 degrees off.
_NUMERALS = (
    ("XII", 88.3), ("I", 57.7), ("II", 27.0), ("III", -3.7), ("IIII", -38.0), ("V", -65.0),
    ("VI", -93.3), ("VII", -121.4), ("VIII", -152.0), ("IX", 176.7), ("X", 147.4), ("XI", 119.0),
)  # fmt: skip
_MIRRORED = "V"  # the 5 alone has its thick stroke on the right
_FEET, _HIGH = 0.289, 0.165
_THICK, _THIN, _GAP = 0.020, 0.008, 0.012
_SERIF = 0.007

# The hands: how far along from the pin, and half the width there. Each ends in a small disc behind
# the pin, and has two leaves.
_MINUTE = (
    (-0.085, 0.012), (-0.060, 0.013), (-0.035, 0.020), (0.0, 0.026), (0.035, 0.022),
    (0.070, 0.013), (0.095, 0.013), (0.130, 0.017), (0.160, 0.019), (0.185, 0.015),
    (0.208, 0.007), (0.230, 0.004), (0.285, 0.004), (0.300, 0.009), (0.318, 0.018),
    (0.335, 0.019), (0.352, 0.012), (0.370, 0.006), (0.400, 0.004), (0.430, 0.002),
)  # fmt: skip
_HOUR = (
    (-0.080, 0.013), (-0.055, 0.015), (-0.030, 0.021), (0.0, 0.027), (0.040, 0.023),
    (0.070, 0.024), (0.100, 0.029), (0.122, 0.027), (0.145, 0.015), (0.162, 0.007),
    (0.178, 0.007), (0.192, 0.015), (0.208, 0.022), (0.225, 0.020), (0.245, 0.012),
    (0.270, 0.006), (0.298, 0.002),
)  # fmt: skip
_HAND_THICK = 0.004  # a guess


def build(site: Site) -> None:
    ring = made(_ring(), kit.Material.BLUE_PLASTER)
    site.add(ring, "Ring of the clock", entry=34, seen="seen")
    plaster.tint([ring], Side.FRONT, _tones())
    plate = made(_plate(), kit.Material.WHITE_PLASTER)
    site.add(plate, "Plate of the clock", seen="seen", parent=ring)

    shape = slab("Dial", disc(_DIAL, _DIAL_EDGE, 96), _dial, _DIAL_BACK, cell=0.06)
    dial = made(shape, kit.Material.WHITE_PLASTER)
    site.add(dial, "Dial of the clock", entry=35, seen="seen")
    rim = made(_around("Rim", _PLATE, 96, lambda _: _RIM), kit.Material.BARE_METAL)
    site.add(rim, "Rim of the dial", seen="seen", parent=dial)
    for text, angle in _NUMERALS:
        numeral = made(_numeral(text, angle), kit.Material.BARE_METAL)
        # The minute hand hides most of the 2 from the laser.
        seen = "partly seen" if text == "II" else "seen"
        site.add(numeral, f"Numeral {text} of the clock", seen=seen, parent=dial)

    hands = joined("Hands", [
        _hand("Minute hand", _MINUTE, 25.7, 0.104, (0.3265, 0.028)),
        _hand("Hour hand", _HOUR, 143.0, 0.098, (0.3500, 0.010)),
        tube("Pin", [(_PIN[0], 0.322, _PIN[1]), (_PIN[0], 0.41, _PIN[1])], 0.011),
    ])  # fmt: skip
    site.add(made(hands, kit.Material.BARE_METAL), "Hands of the clock", entry=36, seen="seen")


def _dial(x: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Where the dial lies along y. It is a shallow dish: 11,084 points are 1 mm from it."""
    u, v = x - _DIAL[0], z - _DIAL[1]
    return 0.4006 + 0.0100 * u - 0.0104 * v - 0.0261 * u**2 - 0.0940 * v**2 + 0.0251 * u * v


def _ring() -> Shape:
    out, back = np.array(_RING_SECTION).T / 1000

    def section(angle: float) -> np.ndarray:
        crest = np.interp(angle, np.arange(0, 361, 20), (*_CREST_AT, _CREST_AT[0])) / 1000
        return np.stack([_CREST + out, crest + back], axis=1)

    return _around("Ring", _RING, 108, section)


def _tones() -> list[plaster.Tint]:
    """Small spots along the ring. Its blue is washed out, and most of all where it looks up.

    Beside the white plate its crest has 0.50, 0.53 and 0.69 times the red, green and blue light.
    """

    def along(angles: tuple[int, int], out: float, reach: float, by: float) -> list[plaster.Tint]:
        turns = np.radians(np.arange(*angles, 10))
        x, z = _RING[0] + out * np.cos(turns), _RING[1] + out * np.sin(turns)
        places = zip(x.tolist(), z.tolist(), strict=True)
        return [plaster.Tint(u, v, reach, reach, light=by, dust=1) for u, v in places]

    above, below = along((20, 170), 0.875, 0.07, 1.0), along((205, 345), 0.705, 0.05, 1.0)
    return [*above, *below, *along((0, 360), 0.78, 0.06, 0.0)]


def _plate() -> Shape:
    edge = _PLATE_EDGE

    def section(angle: float) -> np.ndarray:
        face = np.interp(angle, np.arange(0, 361, 30), (*_PLATE_AT, _PLATE_AT[0])) / 1000
        end = 0.72
        return np.array([
            (edge, 0.36), (edge, face + 0.004), (edge + 0.0012, face + 0.0012),
            (edge + 0.004, face), ((edge + end) / 2, face + _PLATE_SLOPE * (end - edge) / 2),
            (end, face + _PLATE_SLOPE * (end - edge)), (end, 0.36),
        ])  # fmt: skip

    return _around("Plate", _PLATE, 96, section)


def _around(
    name: str, middle: Pair, count: int, section: Callable[[float], np.ndarray | Sequence[Pair]]
) -> Shape:
    """A body around a middle. A section gives for an angle how far out, and where along y."""
    rings = []
    for angle in np.linspace(0, 360, count, endpoint=False):
        out, y = np.array(section(angle)).T
        way = np.radians(angle)
        x, z = middle[0] + out * np.cos(way), middle[1] + out * np.sin(way)
        rings.append(np.stack([x, y, z], axis=1))
    return lofted(name, rings, is_closed=True)


def _numeral(text: str, angle: float) -> Shape:
    """Flat strokes on the dial, half a millimetre in front of it."""
    strokes, wide = _strokes(text)
    up = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    right = np.array([up[1], -up[0]])
    foot = np.array(_DIAL) + up * _FEET - right * wide / 2

    def placed(outline: Sequence[Pair]) -> list[Pair]:
        places = foot + np.array(outline) @ np.array([right, up])
        return [(float(x), float(z)) for x, z in places]

    around = rectangle(-0.02, -0.02, wide + 0.02, _HIGH + 0.02)
    layers = [Layer(placed(around), None), *(Layer(placed(s), 0.0) for s in strokes)]
    flat = relief("Numeral", layers, 1.0)
    x, y, z = flat.vertices.T
    y = _dial(x, z) + np.where(y < 0.5, -0.0005, 0.003)
    return Shape("Numeral", np.stack([x, y, z], axis=1), flat.faces)


def _strokes(text: str) -> tuple[list[list[Pair]], float]:
    """The outlines of its strokes from its lower left corner, and how wide it is."""
    result: list[list[Pair]] = []
    at = 0.0
    for letter in text:
        wide = _THICK if letter == "I" else 0.054
        ends = at, at + wide
        if letter == "I":
            result.append(_stroke(ends[0], ends[0], _THICK))
        else:
            (a, b), (c, d) = _slanting(letter, wide, text == _MIRRORED)
            result += [_stroke(at + a, at + b, _THICK), _stroke(at + c, at + d, _THIN)]
        # Their thin feet and heads touch each other.
        for v in (0.0, _HIGH - _SERIF):
            left, right = ends[0] - _GAP / 2, ends[1] + _GAP / 2
            if letter != "V" or v:
                result.append([(left, v), (right, v), (right, v + _SERIF), (left, v + _SERIF)])
        at += wide + _GAP
    return result, at - _GAP


def _slanting(letter: str, wide: float, is_mirrored: bool) -> tuple[Pair, Pair]:
    """Where the thick and the thin stroke of a letter begin, at its foot and at its head."""
    if letter == "X":
        return (wide - _THICK, 0.0), (0.0, wide - _THIN)
    middle = (wide - _THICK) / 2
    if is_mirrored:
        return (middle, wide - _THICK), (middle, 0.0)
    return (middle, 0.0), (middle + _THICK - _THIN, wide - _THIN)


def _stroke(foot: float, head: float, wide: float) -> list[Pair]:
    return [(foot, 0.0), (foot + wide, 0.0), (head + wide, _HIGH), (head, _HIGH)]


def _hand(name: str, halves: Sequence[Pair], angle: float, tail: float, face: Pair) -> Shape:
    """A flat hand. `face` is where its front lies at the pin, and how much it leans back."""
    along = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
    side = np.array([-along[1], along[0]])
    outline = [(s, -half) for s, half in halves] + [(s, half) for s, half in reversed(halves)]
    around = rectangle(-0.15, -0.1, 0.5, 0.1)

    def placed(points: Sequence[Pair]) -> list[Pair]:
        places = np.array(_PIN) + np.array(points) @ np.array([along, side])
        return [(float(x), float(z)) for x, z in places]

    layers = [
        Layer(placed(around), None),
        Layer(placed(outline), 0.0),
        Layer(placed(disc((-tail, 0.0), 0.025, 20)), 0.0),
    ]
    flat = relief(name, layers, 1.0)
    x, y, z = flat.vertices.T
    s = (np.stack([x, z], axis=1) - _PIN) @ along
    y = face[0] + face[1] * s + np.where(y < 0.5, 0, _HAND_THICK)
    return Shape(name, np.stack([x, y, z], axis=1), flat.faces)
