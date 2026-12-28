"""The curved gable over the front. Runs in Blender only.

Entries 30 and 33 of the parts list. The two faces of the wall, inside and outside of the arch, lie
15 cm apart. The step between them is behind the blue moulding, and the scrolled edge is inside the
blue cover.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.front import clock, faces, lines, moulding
from rebuild.church.kit import stone, traced
from rebuild.church.kit.bodies import along, fade, layer, plain, slab, stretches, wander
from rebuild.church.kit.faces import curve
from rebuild.church.kit.objects import joined, made
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.volumes import Axis, Shape, extruded

type Pair = tuple[float, float]

_REACH = volumes.GABLE_REACH
_FOOT = 11.45  # in the cornice, behind the band at its foot
_CORE = 0.75  # behind this place the wall is bare masonry
# An upright strip that stands out from its back and grows thicker downwards, as y and z.
_RIB = (
    (0.80, 15.30), (1.06, 15.30), (1.03, 15.80), (0.98, 16.20), (0.95, 16.45), (0.905, 16.75),
    (0.80, 16.75),
)  # fmt: skip
_COVER_STEP = 0.05  # between two sections of the cover

# The front of the blue cover, from left to right: x and z of its upper and of its lower edge. The
# scrolls were followed on a map of the scan's points in squares of 1 cm. The hollows below the two
# rolls are hidden by the moulding, so there the lower edge is a guess: as thick as elsewhere.
_COVER = (
    (-7.55, 13.650, -7.55, 13.565), (-7.10, 13.650, -7.10, 13.575), (-6.60, 13.655, -6.60, 13.580),
    (-6.30, 13.685, -6.30, 13.587), (-6.02, 13.705, -6.05, 13.600), (-5.90, 13.745, -5.92, 13.625),
    (-5.80, 13.805, -5.80, 13.680), (-5.73, 13.890, -5.69, 13.760), (-5.67, 14.010, -5.58, 13.910),
    (-5.40, 14.010, -5.40, 13.908), (-5.20, 14.012, -5.18, 13.912), (-5.09, 14.033, -5.03, 13.945),
    (-4.99, 14.080, -4.93, 14.000), (-4.92, 14.175, -4.83, 14.100),
    (-4.87, 14.290, -4.755, 14.250), (-4.845, 14.400, -4.73, 14.400),
    (-4.855, 14.520, -4.74, 14.530), (-4.89, 14.620, -4.755, 14.610),
    (-4.95, 14.730, -4.77, 14.660), (-4.78, 14.795, -4.65, 14.715), (-4.55, 14.895, -4.45, 14.820),
    (-4.38, 15.005, -4.28, 14.935), (-4.20, 15.155, -4.10, 15.095), (-4.02, 15.345, -3.93, 15.280),
    (-3.87, 15.520, -3.77, 15.465), (-3.75, 15.690, -3.64, 15.645), (-3.65, 15.860, -3.53, 15.830),
    (-3.595, 16.020, -3.465, 15.985), (-3.575, 16.150, -3.445, 16.060),
    (-3.56, 16.300, -3.44, 16.120), (-3.40, 16.225, -3.32, 16.100), (-3.20, 16.175, -3.17, 16.080),
    (-3.00, 16.155, -2.98, 16.065), (-2.80, 16.185, -2.76, 16.088), (-2.60, 16.260, -2.55, 16.155),
    (-2.40, 16.370, -2.32, 16.290), (-2.20, 16.520, -2.12, 16.425), (-2.02, 16.670, -1.93, 16.580),
    (-1.915, 16.800, -1.79, 16.790), (-1.950, 16.840, -1.80, 16.860),
    (-1.985, 16.900, -1.87, 16.920), (-1.970, 16.970, -1.845, 16.975),
    (-1.920, 17.060, -1.800, 17.040), (-1.850, 17.140, -1.750, 17.095),
    (-1.750, 17.205, -1.680, 17.128), (-1.600, 17.235, -1.600, 17.138),
    (-1.450, 17.205, -1.490, 17.105), (-1.300, 17.120, -1.370, 17.035),
    (-1.150, 17.015, -1.230, 16.950), (-1.000, 16.935, -1.080, 16.855),
    (-0.880, 16.890, -0.910, 16.795), (-0.750, 16.885, -0.750, 16.785),
    (-0.650, 16.900, -0.610, 16.808), (-0.580, 16.950, -0.500, 16.885),
    (-0.520, 17.040, -0.425, 17.000), (-0.480, 17.150, -0.385, 17.110),
    (-0.460, 17.280, -0.363, 17.230), (-0.470, 17.380, -0.354, 17.300),
    (-0.490, 17.430, -0.350, 17.345), (-0.320, 17.422, -0.280, 17.350),
    (-0.200, 17.455, -0.180, 17.372), (-0.100, 17.530, -0.080, 17.430),
    (0.000, 17.630, 0.010, 17.510), (0.060, 17.740, 0.070, 17.585), (0.125, 17.845, 0.125, 17.645),
    (0.190, 17.750, 0.180, 17.570), (0.250, 17.645, 0.250, 17.472), (0.340, 17.555, 0.340, 17.395),
    (0.450, 17.475, 0.440, 17.345), (0.560, 17.420, 0.520, 17.325), (0.660, 17.405, 0.555, 17.318),
    (0.760, 17.425, 0.590, 17.312), (0.730, 17.340, 0.590, 17.240), (0.718, 17.200, 0.598, 17.130),
    (0.745, 17.110, 0.625, 17.040), (0.790, 17.010, 0.680, 16.955), (0.860, 16.930, 0.760, 16.895),
    (0.950, 16.885, 0.890, 16.805), (1.100, 16.862, 1.090, 16.762), (1.200, 16.878, 1.230, 16.782),
    (1.300, 16.925, 1.360, 16.825), (1.420, 16.995, 1.460, 16.890), (1.560, 17.070, 1.580, 16.968),
    (1.700, 17.130, 1.700, 17.040), (1.800, 17.160, 1.800, 17.078), (1.900, 17.170, 1.880, 17.082),
    (2.000, 17.150, 1.970, 17.062), (2.100, 17.095, 2.040, 17.005), (2.180, 17.000, 2.090, 16.930),
    (2.230, 16.880, 2.120, 16.850), (2.252, 16.770, 2.130, 16.780), (2.240, 16.690, 2.080, 16.740),
    (2.200, 16.650, 2.050, 16.680), (2.200, 16.610, 2.080, 16.600), (2.290, 16.520, 2.170, 16.470),
    (2.400, 16.410, 2.330, 16.305), (2.580, 16.265, 2.510, 16.175), (2.790, 16.130, 2.740, 16.045),
    (3.000, 16.045, 2.970, 15.955), (3.200, 16.015, 3.180, 15.920), (3.400, 16.040, 3.380, 15.935),
    (3.560, 16.115, 3.520, 15.975), (3.740, 16.215, 3.650, 16.045), (3.765, 16.080, 3.675, 15.920),
    (3.800, 15.940, 3.725, 15.775), (3.860, 15.770, 3.800, 15.615), (3.940, 15.620, 3.890, 15.455),
    (4.040, 15.465, 3.990, 15.310), (4.160, 15.310, 4.110, 15.165), (4.290, 15.160, 4.230, 15.045),
    (4.440, 15.020, 4.380, 14.930), (4.620, 14.905, 4.560, 14.830), (4.820, 14.795, 4.740, 14.715),
    (5.000, 14.710, 4.900, 14.640), (5.180, 14.670, 5.050, 14.620), (5.110, 14.560, 5.000, 14.520),
    (5.040, 14.430, 4.920, 14.410), (4.990, 14.300, 4.865, 14.310), (4.968, 14.180, 4.843, 14.200),
    (4.980, 14.080, 4.850, 14.090), (5.010, 14.000, 4.885, 14.000), (5.060, 13.940, 4.960, 13.915),
    (5.140, 13.895, 5.060, 13.858), (5.260, 13.870, 5.200, 13.812), (5.500, 13.865, 5.480, 13.797),
    (5.820, 13.880, 5.760, 13.788), (5.870, 13.795, 5.800, 13.705), (5.920, 13.725, 5.850, 13.630),
    (5.980, 13.665, 5.920, 13.565), (6.060, 13.625, 6.010, 13.520), (6.200, 13.592, 6.150, 13.495),
    (6.600, 13.590, 6.580, 13.494), (7.200, 13.587, 7.200, 13.492), (7.700, 13.585, 7.700, 13.490),
)  # fmt: skip

# How far the front of the cover stands out from the wall, at places along x.
_COVER_OUT = (
    (-7.5, 0.094), (-6.3, 0.078), (-5.9, 0.072), (-5.4, 0.055), (-4.9, 0.067), (-4.0, 0.064),
    (-3.2, 0.069), (-1.6, 0.068), (-0.2, 0.060), (0.6, 0.066), (1.1, 0.074), (1.8, 0.056),
    (2.4, 0.070), (3.0, 0.074), (3.7, 0.066), (4.3, 0.066), (5.3, 0.056), (5.9, 0.066),
    (7.4, 0.071),
)  # fmt: skip
# Its section. At first how high, as a share of the way from its lower to its upper edge, and how
# far out, as a share of that measure: the hollow at the wall, the front, the round edge.
_COVER_FRONT = (
    (-0.13, 0.0), (-0.08, 0.10), (-0.02, 0.27), (0.07, 0.5), (0.19, 0.7), (0.30, 0.82),
    (0.45, 0.92), (0.60, 1.0), (0.74, 0.98), (0.87, 0.90), (0.95, 0.76), (0.995, 0.52),
    (1.01, 0.2),
)  # fmt: skip
# What the blue body has below its top, again how high, and where that lies along y.
_COVER_BODY = (
    (0.98, 0.56), (0.97, 0.84), (0.83, 0.91), (0.50, 0.94), (0.05, 0.94), (-0.20, 0.78),
    (-0.20, 0.65),
)  # fmt: skip
# What looks up is bleached, and what is steep has kept its blue. So its flat stretches have a thin
# layer on top, whose paint fades towards its borders. It begins behind the round edge, about this
# far out from the wall, and ends below the back. Mortar fills the hollows behind the front. The
# scan has few points there.
_COVER_BLEACHED = (0.024, 0.010)  # and how far that border strays
_COVER_TOP = (
    (1.015, 0.56), (1.005, 0.66), (1.0, 0.76), (0.99, 0.85), (0.95, 0.89), (0.86, 0.92),
    (0.70, 0.938), (0.50, 0.945), (0.05, 0.945), (0.02, 0.91), (0.50, 0.89), (0.86, 0.85),
    (0.94, 0.70), (0.95, 0.56),
)  # fmt: skip
_COVER_END = 0.945
_COVER_USUAL = 0.012  # how much higher than the front it is
_COVER_MORTAR = (  # its middle x and z, how far it reaches, and how much higher it is there
    (-7.2, 13.65, 0.70, 0.035), (-0.70, 16.89, 0.15, 0.010), (5.12, 13.91, 0.15, 0.080),
    (5.40, 13.87, 0.25, 0.015),
)  # fmt: skip

# Behind its two level ends a ledge of cement falls from the back of the cover, so that the rain
# drips clear of it. Growth and dust make it a dark brown grey; in the scan it is darker still in
# places. From where to where it reaches, and between which places its height goes from the first to
# the last list: at five places along y. How thick it is is a guess. A light line on it is left out:
# the sun, or a joint, the scan does not tell.
_LEDGE_AT = (0.92, 0.96, 1.04, 1.10, 1.16)
_LEDGES = (
    ("left", (-7.30, -5.56), (-7.0, -6.5), (13.615, 13.630, 13.622, 13.605, 13.590),
     (13.625, 13.638, 13.603, 13.575, 13.555)),
    ("right", (5.66, 7.46), (5.7, 6.15), (13.590, 13.588, 13.553, 13.510, 13.470),
     (13.525, 13.530, 13.522, 13.482, 13.436)),
)  # fmt: skip
_LEDGE_THICK = 0.04
_LEDGE_GROWTH, _LEDGE_DUST = 0.66, 0.8


def build(site: Site) -> None:
    shape = joined("Curved gable", [_inside(), _outside()])
    wall = plain(shape, kit.Material.WHITE_PLASTER)
    site.add(wall, "Curved gable", entry=30, seen="seen")
    # Its back was never painted: in the scan it is a dark grey.
    back = plain(_back(), kit.Material.CEMENT)
    site.add(back, "Back of the curved gable", seen="partly seen", parent=wall)
    rib = extruded("Rib", _RIB, Axis.X, 0.80, 1.10)
    rib = made(rib, kit.Material.CEMENT, soft=0.015)
    site.add(rib, "Rib behind the curved gable", seen="partly seen", parent=wall)
    lines.on_the_gable(site, wall)
    traced.put(site, [wall], ["front-gable"], {30: [wall]})
    sections = _sections()
    # Two runs meet in the section at the tip, which they have in common.
    whole = np.concatenate([sections[0], *(run[1:] for run in sections[1:])])
    cover = made(lofted("Cover", _cover(whole)), kit.Material.BLUE_PLASTER)
    site.add(cover, "Cover of the curved gable", entry=33, seen="seen")
    for i, (rings, bleached) in enumerate(_cover_top(sections), start=1):
        top = made(layer("Top", rings), kit.Material.BLUE_PLASTER)
        fade(top, rings, bleached)
        name = f"Top {i} of the cover of the curved gable"
        site.add(top, name, seen="partly seen", parent=cover)
    for side, ends, places, first, last in _LEDGES:
        ledge = made(_ledge(ends, places, first, last), kit.Material.CEMENT)
        for of, much in ((stone.GROWTH, _LEDGE_GROWTH), (stone.DUST, _LEDGE_DUST)):
            everywhere = np.full(len(ledge.data.vertices), much)
            attributes.write(ledge.data, of, "FLOAT", "POINT", everywhere)
        name = f"Ledge behind the cover of the curved gable, {side}"
        site.add(ledge, name, seen="partly seen", parent=cover)


def _outside() -> Shape:
    return slab("Outside", _outline(), faces.GABLE_OUTSIDE.at, _CORE)


def _back() -> Shape:
    """Built as if seen from behind, and then turned round."""
    turned = [(-x, z) for x, z in reversed(_outline())]
    shape = slab(
        "Back", turned, lambda x, z: -faces.GABLE_BEHIND.at(-x, z), 0.02 - _CORE, cell=0.25
    )
    return Shape(shape.name, shape.vertices * (-1, -1, 1), shape.faces)


def _outline() -> list[Pair]:
    """The wall itself, up to its scrolled edge in the middle of the cover."""
    edge = [((x0 + x1) / 2, (z0 + z1) / 2) for x0, z0, x1, z1 in _COVER]
    return [
        (_REACH.left, _FOOT),
        (_REACH.right, _FOOT),
        (_REACH.right, edge[-1][1]),
        *reversed(edge[1:-1]),
        (_REACH.left, edge[0][1]),
    ]


def _inside() -> Shape:
    """What stands forward below the moulding, up to a line behind it."""
    top = moulding.edge(0.15)
    outline = [
        (_REACH.left, _FOOT),
        (_REACH.right, _FOOT),
        (_REACH.right, top[-1][1]),
        *reversed(top),
        (_REACH.left, top[0][1]),
    ]
    return slab("Inside", outline, faces.GABLE_INSIDE.at, 0.49, holes=[clock.HOLE])


def _sections() -> list[np.ndarray]:
    """The rows of the cover, and more between them on curves: a list from each tip to the next."""
    rows = np.array(
        [(_REACH.left - 0.1, *_COVER[0][1:2], _REACH.left - 0.1, _COVER[0][3]), *_COVER]
    )
    rows[-1, [0, 2]] = _REACH.right + 0.1
    turns = [_turn(rows[:, :2]), _turn(rows[:, 2:])]
    tips = np.flatnonzero(np.minimum(*turns) > 50) + 1
    result = []
    for first, last in zip([0, *tips], [*tips, len(rows) - 1], strict=True):
        run = rows[first : last + 1]
        lengths = np.linalg.norm(np.diff((run[:, :2] + run[:, 2:]) / 2, axis=0), axis=1)
        along = np.insert(np.cumsum(lengths), 0, 0)
        at = np.linspace(0, along[-1], int(np.ceil(along[-1] / _COVER_STEP)) + 1)
        result.append(curve(at, along, run))
    return result


def _cover(sections: np.ndarray) -> list[np.ndarray]:
    """What hangs over the wall. At a tip the section lies on the mitre of both runs."""
    high, share = np.array(_COVER_FRONT).T
    below, behind = np.array(_COVER_BODY).T
    rings = []
    for row in sections:
        wall = float(faces.GABLE_OUTSIDE.at(row[2], row[3]))
        out = np.interp(row[2], *np.array(_COVER_OUT).T)
        y = [wall + 0.03, *(wall - share * out), *behind]
        rings.append(_across(row, [-0.25, *high, *below], y))
    return rings


def _cover_top(runs: Sequence[np.ndarray]) -> list[tuple[list[np.ndarray], list[np.ndarray]]]:
    """The sections of each stretch, and how much each of them is bleached, from its front on."""
    share, y = np.array(_COVER_TOP).T
    domed = np.interp(y, (0.45, 0.60, 0.75, 0.93), (0, 1, 1, 0)) * (share > 0.96)
    usual, strays = _COVER_BLEACHED
    result = []
    for number, rows in enumerate(runs):
        up = rows[:, :2] - rows[:, 2:]
        thick = np.hypot(*up.T)
        # How much it looks up: 1 where its edge runs level, and 0 where that is upright.
        along = np.gradient(rows[:, :2], axis=0)
        level = np.abs(along[:, 0]) / np.hypot(*along.T)
        x, z, reach, high = np.array(_COVER_MORTAR)[:, :, None].transpose(1, 0, 2)
        far = np.hypot(rows[:, 0] - x, rows[:, 1] - z) / reach
        mortar = (high * np.exp(-(far**2))).sum(axis=0)
        wide = moulding.bleached(np.maximum(level, mortar / 0.06), pace=0.15)
        mortar *= np.minimum(1, 3 * wide)
        sunk = 0.03 * (1 - wide) * (1 - np.minimum(1, mortar / 0.05))
        # Towards a steep stretch its border goes back, and it sinks into the body.
        border = faces.GABLE_OUTSIDE.at(rows[:, 2], rows[:, 3]) - usual
        border += wander(len(rows), 7, strays, seed=330 + number)
        border += (1 - wide) * (_COVER_END - border)
        rise = (_COVER_USUAL * level**2 + mortar) / thick
        rings = []
        for i, front in enumerate(border):
            behind = _COVER_END - (_COVER_END - y) * (_COVER_END - front - 0.02) / (
                _COVER_END - 0.5
            )
            shares = [0.98, 1.0 + 0.004 / thick[i], *(share + rise[i] * domed)]
            shares = np.array(shares) - sunk[i] / thick[i]
            rings.append(_across(rows[i], shares, [front, front + 0.012, *behind]))
        shares = [np.array([0, 0, 0.7, *[1] * 6]) * max(0, w - 0.1) / 0.9 for w in wide]
        result += [(rings[part], shares[part]) for part in stretches(wide > 0.1)]
    return result


def _ledge(ends: Pair, places: Pair, first: Sequence[float], last: Sequence[float]) -> Shape:
    def section(x: float) -> list[Pair]:
        share = float(np.interp(x, places, (0, 1)))
        rows = [(y, a + share * (b - a)) for y, a, b in zip(_LEDGE_AT, first, last, strict=True)]
        return [*rows, *((y, z - _LEDGE_THICK) for y, z in reversed(rows))]

    return along("Ledge", np.linspace(*ends, 8).tolist(), section)


def _across(row: np.ndarray, high: Sequence[float], y: Sequence[float]) -> np.ndarray:
    """Places on a section, by their share of the way from its lower to its upper edge."""
    x, z = row[2:, None] + np.array(high) * (row[:2] - row[2:])[:, None]
    return np.stack([x, y, z], axis=1)


def _turn(line: np.ndarray) -> np.ndarray:
    """By how many degrees it turns at each of its inner points."""
    runs = np.diff(line, axis=0)
    angle = np.degrees(np.arctan2(runs[:, 1], runs[:, 0]))
    return np.abs((np.diff(angle) + 180) % 360 - 180)
