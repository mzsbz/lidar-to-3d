"""The blue moulding of the curved gable: level, over the clock as an arch, level again.

Entries 31 and 32 of the parts list. Runs in Blender only.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from rebuild.church import kit
from rebuild.church.front import faces
from rebuild.church.kit import stone
from rebuild.church.kit.bodies import fade, layer, stretches, wander, worn
from rebuild.church.kit.faces import curve
from rebuild.church.kit.objects import made
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.volumes import Shape

type Pair = tuple[float, float]

# The lower edge of its upright middle face, from the left to the right: where it is, and where that
# face lies along y. First the level part at the left, as x and z.
_LEFT = (
    (-7.4, 12.724, 0.096), (-7.2, 12.728, 0.095), (-6.8, 12.727, 0.093), (-6.4, 12.724, 0.089),
    (-6.0, 12.722, 0.088), (-5.6, 12.716, 0.085), (-5.2, 12.713, 0.082), (-4.8, 12.706, 0.077),
    (-4.6, 12.701, 0.074),
)  # fmt: skip
# Then the arch, seen from its middle: degrees against the clock from the right, and how far away.
_MIDDLE = (0.05, 12.6)
_ARCH = (
    (178.7, 4.487, 0.075), (172, 4.389, 0.090), (164, 4.270, 0.102), (156, 4.163, 0.110),
    (148, 4.069, 0.115), (140, 3.985, 0.119), (132, 3.911, 0.123), (124, 3.851, 0.124),
    (116, 3.805, 0.125), (108, 3.771, 0.123), (100, 3.749, 0.121), (92, 3.740, 0.118),
    (84, 3.745, 0.117), (76, 3.765, 0.116), (68, 3.797, 0.116), (60, 3.842, 0.116),
    (52, 3.897, 0.116), (44, 3.965, 0.115), (36, 4.045, 0.113), (28, 4.136, 0.110),
    (20, 4.236, 0.106), (12, 4.341, 0.098), (4, 4.444, 0.085), (0.38, 4.474, 0.076),
)  # fmt: skip
_RIGHT = (
    (4.8, 12.630, 0.070), (5.0, 12.633, 0.069), (5.4, 12.630, 0.065), (5.8, 12.630, 0.061),
    (6.0, 12.629, 0.060), (6.2, 12.625, 0.062), (6.6, 12.624, 0.064), (7.0, 12.621, 0.065),
    (7.4, 12.615, 0.065),
)  # fmt: skip

# Its profile in millimetres: how far behind that face, and how high above that edge. It is the same
# all along, within 3 mm. From the wall over the hollow and the soffit up to the nose.
_PROFILE = (
    (240, -200), (215, -200), (209, -190), (206, -180), (197, -170), (190, -160), (178, -152),
    (165, -147), (160, -140), (158, -120), (156, -100), (150, -90), (141, -80), (137, -70),
    (135, -58), (132, -50), (118, -40), (107, -33), (104, -26), (103, -4), (99, 0), (50, 1),
    (8, -2), (1, 1), (0, 6), (0, 45), (-5, 60), (-15, 80), (-25, 90), (-38, 110), (-50, 130),
    (-62, 140), (-75, 150), (-82, 160), (-83, 172), (-80, 181), (-70, 187), (-45, 190),
)  # fmt: skip
_DEEP = 0.42  # from that face to its back, inside the wall

# On its deep top rain and dust have left little of the blue. That begins behind the round edge of
# the nose, in metres in front of the face, and strays by so much. The steep parts of the arch have
# kept their blue. At the left grey dust lies on it.
_BLEACHED_FROM = (0.052, 0.010)

# At the towers it turns back to the wall: where the turn begins on that face, and how much further
# along it is for each metre behind it.
_LEFT_END = (-7.46, 1.05)
_RIGHT_END = (7.60, -1.25)
_LEDGE_ENDS = (-7.556, 7.705)  # where its nose meets the towers

# From here to the right a gap runs along it, as x and the heights of its upper and lower edge. What
# hangs below is loose. The scan has no point in the gap and only shows that it is dark, so what is
# behind it is a guess: the rough brown core of the moulding, a hand's width behind its front.
_BREAK = 5.95
_GAP = (
    (5.956, 12.573, 12.495), (5.985, 12.575, 12.530), (6.010, 12.577, 12.555),
    (6.070, 12.578, 12.563), (6.130, 12.577, 12.565), (6.180, 12.574, 12.551),
    (6.205, 12.573, 12.557), (6.270, 12.572, 12.562), (6.330, 12.575, 12.562),
    (6.400, 12.567, 12.557), (6.490, 12.562, 12.542), (6.550, 12.568, 12.543),
    (6.575, 12.570, 12.557), (6.640, 12.570, 12.556), (6.670, 12.569, 12.543),
    (6.710, 12.568, 12.556), (6.800, 12.570, 12.560), (6.860, 12.571, 12.543),
    (6.910, 12.574, 12.529), (6.960, 12.577, 12.521), (7.000, 12.576, 12.543),
    (7.100, 12.572, 12.532), (7.140, 12.571, 12.543), (7.210, 12.570, 12.544),
    (7.250, 12.569, 12.541),
)  # fmt: skip

_LOOSE_DEEP = 0.24  # from the face to the wall, on which it still hangs
# The crack at its left end, from the gap down: at which height it strays how far to the right. That
# it is ragged is seen, and how is a guess.
_CRACK = (
    (12.445, 0.004), (12.455, 0.009), (12.468, -0.001), (12.480, 0.005), (12.492, -0.007),
    (12.505, -0.002), (12.520, -0.011), (12.535, -0.004), (12.550, -0.013), (12.565, -0.006),
    (12.578, 0.0),
)  # fmt: skip
_CORE = (0.055, 0.014)  # how far behind the front it lies, and how far that strays
_RIGHT_FOOT = -0.178  # on the right level part the foot ends 2 cm higher than elsewhere
_STEP = 0.12  # between two sections
_PIECES = 4  # from the last of them to a tower


@dataclass(frozen=True)
class _Line:
    """That lower edge at its sections, from left to right."""

    x: np.ndarray
    z: np.ndarray
    y: np.ndarray  # of the upright face
    up: np.ndarray  # as x and z: where a metre above the edge is, seen from it
    level: np.ndarray  # 1 where it runs level, 0 on the arch
    foot: np.ndarray  # how far its foot reaches below the edge

    def __len__(self) -> int:
        return len(self.x)

    def section(self, at: int, points: Sequence[Pair]) -> np.ndarray:
        """Places of the building for points given behind the face and above its edge, in metres."""
        behind, up = np.array(points, float).T
        x, z = self.x[at] + up * self.up[at, 0], self.z[at] + up * self.up[at, 1]
        return np.stack([x, self.y[at] + behind, z], axis=1)

    def profile(self, at: int) -> np.ndarray:
        """The front there, as `section` takes it."""
        points = np.array(_PROFILE) / 1000
        lowest, bend = points[0, 1], -0.147  # above the bend it is the same everywhere
        share = (self.foot[at] - bend) / (lowest - bend)
        low = points[:, 1] < bend
        points[low, 1] = bend + share * (points[low, 1] - bend)
        return points


def build(site: Site) -> None:
    line = _line()
    main = made(_moulding(line), kit.Material.BLUE_PLASTER)
    site.add(main, "Moulding of the gable", entry=31, seen="seen")
    for place, (rings, shares) in zip(("left", "arch", "right"), _ledge(line), strict=True):
        ledge = made(layer("Ledge", rings), kit.Material.BLUE_PLASTER)
        fade(ledge, rings, shares)
        site.add(ledge, f"Ledge on the moulding of the gable, {place}", parent=main)
        if place == "left":
            dust = made(worn("Dust", rings, shares, seed=32), kit.Material.CEMENT)
            site.add(dust, "Dust on the ledge at the left", parent=main)
    loose = made(_loose(line), kit.Material.BLUE_PLASTER)
    site.add(loose, "Loose edge of the gable moulding", entry=32, seen="partly seen")
    core = made(_core(line), kit.Material.CEMENT)
    earth = np.ones(len(core.data.vertices))
    attributes.write(core.data, stone.DUST, "FLOAT", "POINT", earth)
    site.add(core, "Core of the moulding behind the gap", parent=loose, seen="invented")


def bleached(level: np.ndarray, pace: float) -> np.ndarray:
    """How much of a top is, from 0 to 1, at sections that follow each other.

    `level` is 1 where it looks straight up, and 0 where it looks sideways. `pace` is the most by
    which two neighbours differ.
    """
    share = np.interp(level, (0.36, 0.46), (0, 1))
    for way in (share, share[::-1]):
        for i in range(1, len(way)):
            way[i] = min(way[i], way[i - 1] + pace)
    return share * share * (3 - 2 * share)


def edge(above: float) -> list[Pair]:
    """A line that runs above the lower edge of its face, as x and z, from left to right."""
    line = _line()
    x, z = line.x + above * line.up[:, 0], line.z + above * line.up[:, 1]
    return list(zip(x.tolist(), z.tolist(), strict=True))


def _line() -> _Line:
    x0, z0 = _MIDDLE
    angle, away, deep = np.array(_ARCH[::-1]).T
    # The sections beside the two corners keep so far away that the mitres have room.
    turns = np.array([angle[-1], *np.linspace(174.9, 3.7, 108), angle[0]])
    away, deep = curve(turns, angle, np.stack([away, deep], axis=1)).T
    arch = np.stack(
        [x0 + away * np.cos(np.radians(turns)), z0 + away * np.sin(np.radians(turns)), deep]
    )
    left = np.arange(-7.18, -4.60, _STEP)
    sound = np.linspace(4.75, _BREAK - 0.003, 12)
    right = np.concatenate([sound, [_BREAK + 0.003], [x for x, *_ in _GAP]])
    parts = [arch]
    for places, table in ((left, _LEFT), (right, _RIGHT)):
        along, up, back = np.array(table).T
        parts.append(
            np.stack([places, np.interp(places, along, up), np.interp(places, along, back)])
        )
    x, z, y = np.concatenate([parts[1], parts[0], parts[2]], axis=1)
    level = np.concatenate(
        [
            np.ones(len(left)),
            np.clip(1 - np.sin(np.radians(turns)) / 0.35, 0, 1),
            np.ones(len(right)),
        ]
    )
    # Square to each run, and at a corner on the line that halves the angle.
    runs = np.diff(np.stack([x, z], axis=1), axis=0)
    square = np.stack([-runs[:, 1], runs[:, 0]], axis=1) / np.hypot(*runs.T)[:, None]
    before, after = np.vstack([square[:1], square]), np.vstack([square, square[-1:]])
    up = (before + after) / (1 + (before * after).sum(axis=1))[:, None]
    foot = np.where(x > _RIGHT[0][0] - 0.1, _RIGHT_FOOT, _PROFILE[0][1] / 1000)
    return _Line(x, z, y, up, level, foot)


def _moulding(line: _Line) -> Shape:
    """All of it but its top. Right of the break it ends at the gap."""
    x, top, _ = np.array(_GAP).T
    rings = []
    for i in range(len(line)):
        points, foot = line.profile(i), line.foot[i]
        if line.x[i] > _BREAK:
            foot = np.interp(line.x[i], x, top) - line.z[i]
            gone = points[:, 1] < foot
            front = np.interp(foot, points[:16, 1], points[:16, 0])
            points[gone, 0] = np.linspace(points[0, 0], front, gone.sum())
            points[gone, 1] = foot
        ring = line.section(i, [*points, (_DEEP, 0.1905), (_DEEP, foot)])
        rings.append(_ragged(ring) if abs(line.x[i] - _BREAK) < 0.005 else ring)
    return lofted("Moulding", _turned_back(line, rings))


def _ragged(ring: np.ndarray) -> np.ndarray:
    """A section beside the crack, which follows it."""
    ring = ring.copy()
    ring[:, 0] += np.interp(ring[:, 2], *np.array(_CRACK).T, right=0)
    return ring


def _ledge(line: _Line) -> list[tuple[list[np.ndarray], list[np.ndarray]]]:
    """What lies on its deep top, up to the wall: on the level part at the left, over the arch, and
    at the right. The sections of each, and how much they are bleached, from their front on.
    """
    usual, strays = _BLEACHED_FROM
    border = wander(len(line), 4, strays, seed=31) - usual
    wide = np.ones(len(line))
    arch = slice(int(np.argmax(line.level < 1)) + 1, -int(np.argmax(line.level[::-1] < 1)) - 1)
    wide[arch] = bleached(line.up[arch, 1], pace=0.35)
    rings = _tops(line, border, wide)
    first, *others, last = stretches(wide > 0.1)
    result = [_to_towers(rings, first), *(rings[part] for part in others), _to_towers(rings, last)]
    by_front = np.array([0, 0, 0.75, *[1] * 7])
    shares = [[by_front] * len(result[0])]
    for part in others:
        count = np.arange(part.stop - part.start)
        slow = np.minimum(1, np.minimum(count, count[::-1]) / 4)  # over four sections at each end
        shares.append([by_front * w for w in slow * wide[part]])
    shares += [[by_front] * len(result[-1])]
    return list(zip(result, shares, strict=True))


def _tops(line: _Line, border: np.ndarray, wide: np.ndarray) -> list[np.ndarray]:
    """Sections of a layer on the top. On the level parts mortar fills the corner at the wall."""
    wall = faces.GABLE_OUTSIDE.at(line.x, line.z)
    rings = []
    for i in range(len(line)):
        back, level = wall[i] - line.y[i], line.level[i]
        start = border[i] + (1 - wide[i]) * (back - border[i] - 0.09)
        # Towards its ends on the arch it sinks into the moulding.
        rise = 0.196 + 0.02 * level - 0.05 * (1 - wide[i])
        flat = [(at, rise + 0.02 * at) for at in np.linspace(start + 0.012, back - 0.05, 7)[1:]]
        fill = [
            (back - 0.012, rise + 0.022 + 0.025 * level),
            (back + 0.03, rise + 0.04 + level / 20),
        ]
        # Its front edge and all of its underside lie in what is below it.
        front = [(start, min(rise - 0.012, 0.186)), (start + 0.012, min(rise - 0.001, 0.200))]
        low = min(rise - 0.021, 0.175)
        hidden = [(at, low) for at in np.linspace(back + 0.03, start + 0.05, 5)]
        rings.append(line.section(i, [*front, *flat, *fill, *hidden]))
    return rings


def _to_towers(rings: list[np.ndarray], part: slice) -> list[np.ndarray]:
    """A level part with its ends: at the tower, behind its front inside it, and in the arch."""
    if part.start:
        end = rings[-1].copy()
        end[:, 0] = _LEDGE_ENDS[1] + np.clip(end[:, 1] - 0.13, 0, 0.05)
        inner, *others = rings[part]
        return [_into_arch(inner, -1), *others, *_between(rings[-1], end)]
    end = rings[0].copy()
    end[:, 0] = _LEDGE_ENDS[0] - np.clip(end[:, 1] - 0.13, 0, 0.05)
    *others, inner = rings[part]
    return [*reversed(_between(rings[0], end)), *others, _into_arch(inner, 1)]


def _into_arch(corner: np.ndarray, way: int) -> np.ndarray:
    """The end of a level part: the section at the corner, cut square inside the arch's side.

    That side leans, so what is higher goes further. `way` is 1 to the right and -1 to the left.
    """
    end = corner.copy()
    end[:, 0] = way * (np.max(way * corner[:, 0]) + 0.3 * (corner[:, 2] - corner[:, 2].min()))
    return end


def _loose(line: _Line) -> Shape:
    """What hangs below the gap."""
    x, _, top = np.array(_GAP).T
    rings = []
    for i in np.flatnonzero(line.x > _BREAK + 0.005):
        high = np.interp(line.x[i], x, top) - line.z[i]
        front = line.profile(int(i))[1:16]
        up = np.linspace(line.foot[i], high, 14)
        back = np.interp(up, front[:, 1], front[:, 0])
        points = [
            (_LOOSE_DEEP, line.foot[i]),
            *zip(back, up, strict=True),
            (back[-1] + 0.03, high + 0.003),
        ]
        points.append((_LOOSE_DEEP, high - 0.004))
        rings.append(line.section(int(i), points))
    rings[0] = _ragged(rings[0])
    return lofted(
        "Loose edge", [*rings, *_return(rings[-1], line.y[-1], 7.55, _RIGHT_END[1], wall=0.3)]
    )


def _core(line: _Line) -> Shape:
    """What is seen in the gap: rough mortar, which ends inside the two parts above and below."""
    rng = np.random.default_rng(33)
    behind, strays = _CORE
    knots = np.linspace(line.x[line.x > _BREAK][0], 7.36, 70)
    rings = []
    for x in knots:
        i = int(np.argmin(np.abs(line.x - x)))
        front = line.profile(i)[1:16]
        up = np.linspace(line.foot[i] + 0.03, -0.025, 9)
        deep = np.interp(up, front[:, 1], front[:, 0]) + behind + rng.uniform(-strays, strays, 9)
        ring = line.section(i, [(0.3, up[0]), *zip(deep, up, strict=True), (0.3, up[-1])])
        ring[:, 0] = x
        rings.append(ring)
    return lofted("Core", rings)


def _turned_back(line: _Line, rings: list[np.ndarray]) -> list[np.ndarray]:
    left = _return(rings[0], line.y[0], *_LEFT_END)
    return [*reversed(left), *rings, *_return(rings[-1], line.y[-1], *_RIGHT_END)]


def _return(
    ring: np.ndarray, face: float, start: float, slant: float, wall: float = 0.5
) -> list[np.ndarray]:
    """The mitre at a tower, and the end of the short piece that runs back into the wall."""
    turn, end = ring.copy(), ring.copy()
    turn[:, 0] = end[:, 0] = start + slant * np.clip(ring[:, 1] - face, None, 0.25)
    end[:, 1] = np.maximum(ring[:, 1], wall) + 0.02
    return [*_between(ring, turn), end]


def _between(first: np.ndarray, last: np.ndarray) -> list[np.ndarray]:
    """Sections from one to the other, without the first, because a tint needs small faces."""
    return [first + (last - first) * i / _PIECES for i in range(1, _PIECES + 1)]
