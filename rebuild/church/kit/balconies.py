"""Balconies: a slab with a bow, and its iron railing. Runs in Blender only.

From the scan of the balconies of the front and the right side, which are alike: the slab's profile
and bow, the flat handrail, how the bars bulge, the pointed irons between them at the top and at the
foot, and the band of rings with a boss on each bar.

Invented: how thick the irons are, 1 cm for a bar and less for the rest, since the scan's points
only say that a bar is no thicker. The handrail's upper side and its back edge, which nobody sees
from below. How the railing is held: here the handrail ends in the wall.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.objects import Spot, below, joined, made
from rebuild.for_blender.site import RefusedError
from rebuild.shapes import lofted, swept, tube
from rebuild.volumes import Shape

type Pair = tuple[float, float]

_IN_WALL = 0.006
_BAR, _THIN = 0.005, 0.0035  # radius
_FLAT = (0.04, 0.012)  # a plain handrail: how deep and how high
# From one bar to the middle between two, and from the rail to the tip.
_POINTED = ((0.1, 0.0), (0.5, 0.33), (0.86, 0.68), (1.0, 1.0))
_HANGING, _STANDING = 0.16, 0.12  # how long the pointed irons are


@dataclass(frozen=True)
class _Fineness:
    """How many faces the irons get around them, and how many places along them."""

    bar: int
    thin: int
    along: int
    ring: int
    boss: tuple[int, int]


_NEAR = _Fineness(bar=8, thin=6, along=25, ring=24, boss=(10, 5))
# From a camera that shows a bar 1 to 2 pixels wide, one cannot tell it from the other.
_FAR = _Fineness(bar=6, thin=4, along=17, ring=16, boss=(6, 3))


@dataclass(frozen=True)
class Balcony:
    """The spout and the railing hang below the slab."""

    slab: Any
    spout: Any
    railing: Any


@dataclass(frozen=True)
class _Bow:
    """An arc in front of the wall, as seen from above. Angles count from its middle."""

    radius: float
    middle: float  # how far the middle of the circle lies in front of the wall

    @staticmethod
    def over(width: float, start: float, out: float) -> "_Bow":
        """From `start` in front of the wall out to `out`."""
        rise = out - start
        radius = (width**2 / 4 + rise**2) / (2 * rise)
        return _Bow(radius, out - radius)

    def reach(self, out: float, grown: float = 0.0) -> float:
        """The angle at which it is so far in front of the wall."""
        return float(np.arccos(np.clip((out - self.middle) / (self.radius + grown), -1, 1)))

    def at(self, angle: Any, grown: Any = 0.0) -> np.ndarray:
        """x to the right and y into the wall."""
        r = self.radius + np.asarray(grown)
        return np.stack([r * np.sin(angle), -self.middle - r * np.cos(angle)], axis=-1)


def balcony(
    spot: Spot,
    width: float,
    out: float,
    height: float,
    slab: Sequence[Pair],
    shoulder: float | Sequence[float],
    bow: float,
    rail_width: float,
    rail_out: float,
    bars: int,
    bulge: Sequence[Pair],
    rings_at: float | None = None,
    material: str = Material.WHITE_PLASTER,
    railing_material: str = Material.PAINTED_METAL,
    spout_material: str = Material.BARE_METAL,
    handrail: Pair | None = None,
    is_far: bool = False,
) -> Balcony:
    """A balcony on the wall. The spot is the middle of the slab's foot, and all heights count from
    there. `height` goes to the top of the handrail.

    The slab is so wide and stands out so far where it is widest. `slab` is its profile from the
    foot to the top: how far it steps back from there, and the height. Beside the bow, which is
    `bow` wide, it stands out only as far as `shoulder`: one number, if it steps back there as it
    does in the middle, or one for each point of the profile.

    `bulge` is the way of a bar from the top to the foot: how far in front of the handrail's outer
    edge it is, and the height. `rings_at` is the height of the band of rings.

    `handrail` is for a heavy one with round edges: how deep and how high it is. Without it the
    handrail is a flat iron. `is_far` is for one that no camera comes close to: its irons get
    fewer faces.
    """
    if bow >= width:
        raise RefusedError(f"the bow of a balcony is {bow:g} m wide, and its slab only {width:g} m")
    # Beside the bow, a neck deeper than the shoulders are wide would lie in the wall.
    shoulders = (
        [max(shoulder - inset, 0.01) for inset, _ in slab]
        if isinstance(shoulder, int | float)
        else list(shoulder)
    )
    if not 0 < min(shoulders) <= max(shoulders) < out:
        raise RefusedError(
            f"the shoulders of a balcony stand out {max(shoulders):g} m, and its bow {out:g} m"
        )
    if len(shoulders) != len(slab):
        raise RefusedError(
            f"the slab of a balcony has {len(slab)} points, and its shoulders {len(shoulders)}"
        )
    if bars < 2 or rail_out <= 0 or len(slab) < 2 or len(bulge) < 2:
        raise RefusedError("a balcony needs 2 bars, a handrail, and two points for each profile")
    top = made(_slab(width, out, slab, shoulders, bow), material, spot)
    neck = max(max(slab[1:-1] or slab)[1], 0.05)  # where the slab is slimmest, above its foot
    bead = out - min(inset for inset, z in slab if z < neck)
    spout = made(_spout(bead, neck), spout_material)
    irons = _railing(
        height,
        rail_width,
        rail_out,
        bars,
        np.array(bulge, float),
        rings_at,
        handrail,
        _FAR if is_far else _NEAR,
    )
    railing = made(joined("Railing", irons), railing_material)
    below(top, spout, railing)
    return Balcony(top, spout, railing)


def _slab(
    width: float, out: float, profile: Sequence[Pair], shoulders: Sequence[float], bow: float
) -> Shape:
    widest = max(shoulders)
    front = _Bow.over(bow, widest, out)
    rings = []
    for (inset, z), ledge in zip(profile, shoulders, strict=True):
        half = width / 2 - (widest - ledge)
        if inset >= out - 0.02:
            raise RefusedError(
                f"the slab of a balcony steps back {inset:g} m, and it stands out only {out:g} m"
            )
        reach = front.reach(ledge, -inset)
        curve = front.at(np.linspace(-reach, reach, 41), -inset)
        ends = [[(-half, _IN_WALL), (-half, -ledge)], [(half, -ledge), (half, _IN_WALL)]]
        plan = np.concatenate([ends[0], curve, ends[1]])
        rings.append(np.column_stack([plan, np.full(len(plan), z)]))
    return lofted("Slab", rings)


def _spout(out: float, neck: float) -> Shape:
    """A short lead pipe that comes out of the neck and bends down in front of the bead below it.

    `out` is how far that bead stands out.
    """
    y = -(out + 0.016)
    path = [(0, y + 0.15, neck + 0.012), (0, y + 0.02, neck + 0.008), (0, y + 0.006, neck - 0.002)]
    return tube("Spout", [*path, (0, y, neck - 0.02), (0, y, neck - 0.066)], 0.012)


def _railing(
    height: float,
    width: float,
    out: float,
    count: int,
    bulge: np.ndarray,
    rings_at: float | None,
    handrail: Pair | None,
    fine: _Fineness,
) -> list[Shape]:
    rail = _Bow.over(width, 0.0, out)
    deep, high = handrail or _FLAT
    top = _iron(deep, high) if handrail is None else _rounded(deep, high)
    # The last bars stand where they touch the wall.
    reach = rail.reach(0.004, float(bulge[:, 0].min()))
    angles = np.linspace(-reach, reach, count)
    foot = float(bulge[-1, 1])
    under = height - high

    def along(angle: Any, z: Any) -> np.ndarray:
        """On the surface that the bars make."""
        z = np.asarray(z, float)
        grown = np.interp(z, bulge[::-1, 1], bulge[::-1, 0])
        return np.column_stack([rail.at(np.broadcast_to(angle, z.shape), grown), z])

    # Smooth between the measured points.
    heights = np.linspace(under, foot, fine.along)
    shapes = [
        _flat("Handrail", rail, rail.reach(-_IN_WALL, -deep / 2), -deep / 2, under, top),
        _flat(
            "Foot rail", rail, reach + 0.01, float(bulge[-1, 0]), foot - 0.004, _iron(0.016, 0.008)
        ),
    ]
    shapes += [_line("Bar", along(angle, heights), _BAR, fine.bar) for angle in angles]
    share, down = np.array(_POINTED).T
    for a, b in pairwise(angles):
        half = (b - a) / 2
        for side in (-1, 1):
            way = (a + b) / 2 - side * half * (1 - share)
            shapes.append(_line("Iron", along(way, under - _HANGING * down), _THIN, fine.thin))
            shapes.append(_line("Iron", along(way, foot + _STANDING * down), _THIN, fine.thin))
    if rings_at is not None:
        shapes += _rings(rail, angles, along, rings_at, fine)
    return shapes


def _flat(
    name: str, rail: _Bow, reach: float, grown: float, foot: float, profile: Sequence[Pair]
) -> Shape:
    """An iron along the rail, as far to both sides as `reach`."""
    path = [(*place.tolist(), foot) for place in rail.at(np.linspace(-reach, reach, 49), grown)]
    return swept(name, profile, path)


def _iron(wide: float, thick: float) -> list[Pair]:
    """The profile of a flat iron."""
    a = wide / 2
    return [(-a, 0), (a, 0), (a, thick * 0.7), (a - 0.004, thick), (0.004 - a, thick)]


def _rounded(wide: float, thick: float) -> list[Pair]:
    """The profile of a handrail whose edges are round, below more than above."""
    a, low, high = wide / 2, thick * 0.55, thick * 0.35
    turn = np.radians(np.linspace(0, 90, 5))
    edge = [
        *zip(a - low + low * np.sin(turn), low - low * np.cos(turn), strict=True),
        *zip(a - high + high * np.cos(turn), thick - high + high * np.sin(turn), strict=True),
    ]
    edge = [(float(x), float(z)) for x, z in edge]
    return [*edge, *((-x, z) for x, z in reversed(edge))]


def _rings(rail: _Bow, angles: np.ndarray, along: Any, at: float, fine: _Fineness) -> list[Shape]:
    shapes = []
    turn = np.linspace(0, 2 * np.pi, fine.ring, endpoint=False)
    for a, b in pairwise(angles):
        half = (b - a) / 2
        places = along((a + b) / 2 + 0.86 * half * np.cos(turn), at + 0.044 * np.sin(turn))
        shapes.append(_ring(places, _THIN, fine.thin))
    for angle in angles:
        shapes.append(_boss(along(angle, np.array([at]))[0], 0.013, 0.03, *fine.boss))
    return shapes


def _line(name: str, places: np.ndarray, radius: float, sides: int) -> Shape:
    return tube(name, [tuple(place) for place in places.tolist()], radius, sides)


def _ring(places: np.ndarray, radius: float, sides: int) -> Shape:
    """A round bar that ends in itself."""
    way = np.roll(places, -1, axis=0) - np.roll(places, 1, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    middle = places.mean(axis=0)
    out = places - middle
    out -= (out * way).sum(axis=1)[:, None] * way
    out /= np.linalg.norm(out, axis=1)[:, None]
    up = np.cross(way, out)
    turn = 2 * np.pi * np.arange(sides) / sides
    corners = (
        places[:, None]
        + radius * np.cos(turn)[None, :, None] * out[:, None]
        + radius * np.sin(turn)[None, :, None] * up[:, None]
    )
    return lofted("Ring", corners, is_closed=True)


def _boss(middle: np.ndarray, radius: float, half: float, sides: int, levels: int) -> Shape:
    """A knob, higher than wide."""
    turn = 2 * np.pi * np.arange(sides) / sides
    rise = np.radians(np.linspace(-65, 65, levels))
    rings = np.stack(
        [
            np.column_stack([r * np.cos(turn), r * np.sin(turn), np.full(sides, half * np.sin(up))])
            for up in rise
            for r in [radius * np.cos(up)]
        ]
    )
    return lofted("Boss", rings + middle)
