"""Balconies: a slab with a bow, and its iron railing. Runs in Blender only.

From the scan of the balconies of the front and the right side, which are alike: the slab's profile
and bow, the flat handrail, how the bars bulge, the pointed irons between them at the top and at the
foot, and the band of rings with a boss on each bar.

Invented: how thick the irons are, 1 cm for a bar and less for the rest, since the scan's points
only say that they are thin. How the railing is held: here the handrail ends in the wall.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.materials import WHITE
from rebuild.church.kit.objects import Spot, below, joined, made
from rebuild.for_blender.site import RefusedError
from rebuild.shapes import swept, tube
from rebuild.volumes import Shape

type Pair = tuple[float, float]

_IN_WALL = 0.006
_BAR, _THIN = 0.005, 0.0035  # radius
# From one bar to the middle between two, and from the rail to the tip.
_POINTED = ((0.1, 0.0), (0.5, 0.33), (0.86, 0.68), (1.0, 1.0))
_HANGING, _STANDING = 0.16, 0.12  # how long the pointed irons are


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
    material: str = WHITE,
    railing_material: str = Material.PAINTED_METAL,
) -> Balcony:
    """A balcony on the wall. The spot is the middle of the slab's foot, and all heights count from
    there. `height` goes to the top of the handrail.

    The slab is so wide and stands out so far where it is widest. `slab` is its profile from the
    foot to the top: how far it steps back from there, and the height. Beside the bow, which is
    `bow` wide, it stands out only as far as `shoulder`: one number, if it steps back there as it
    does in the middle, or one for each point of the profile.

    `bulge` is the way of a bar from the top to the foot: how far in front of the handrail's outer
    edge it is, and the height. `rings_at` is the height of the band of rings.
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
    spout = made(_spout(bead, neck), Material.BARE_METAL)
    irons = _railing(height, rail_width, rail_out, bars, np.array(bulge, float), rings_at)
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
    around = len(rings[0])
    faces = [
        (i * around + j, i * around + k, (i + 1) * around + k, (i + 1) * around + j)
        for i in range(len(rings) - 1)
        for j in range(around)
        for k in [(j + 1) % around]
    ]
    last = (len(rings) - 1) * around
    faces += [tuple(reversed(range(around))), tuple(range(last, last + around))]
    return Shape("Slab", np.concatenate(rings), faces)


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
) -> list[Shape]:
    rail = _Bow.over(width, 0.0, out)
    # The last bars stand where they touch the wall.
    reach = rail.reach(0.004, float(bulge[:, 0].min()))
    angles = np.linspace(-reach, reach, count)
    foot = float(bulge[-1, 1])
    under = height - 0.012

    def along(angle: Any, z: Any) -> np.ndarray:
        """On the surface that the bars make."""
        z = np.asarray(z, float)
        grown = np.interp(z, bulge[::-1, 1], bulge[::-1, 0])
        return np.column_stack([rail.at(np.broadcast_to(angle, z.shape), grown), z])

    # Smooth between the measured points.
    heights = np.linspace(under, foot, 25)
    shapes = [
        _flat("Handrail", rail, rail.reach(-_IN_WALL, -0.02), -0.02, height - 0.012, 0.04, 0.012),
        _flat("Foot rail", rail, reach + 0.01, float(bulge[-1, 0]), foot - 0.004, 0.016, 0.008),
    ]
    shapes += [_line("Bar", along(angle, heights), _BAR, 8) for angle in angles]
    share, down = np.array(_POINTED).T
    for a, b in pairwise(angles):
        half = (b - a) / 2
        for side in (-1, 1):
            way = (a + b) / 2 - side * half * (1 - share)
            shapes.append(_line("Iron", along(way, under - _HANGING * down), _THIN, 6))
            shapes.append(_line("Iron", along(way, foot + _STANDING * down), _THIN, 6))
    if rings_at is not None:
        shapes += _rings(rail, angles, along, rings_at)
    return shapes


def _flat(
    name: str, rail: _Bow, reach: float, grown: float, foot: float, wide: float, thick: float
) -> Shape:
    """A flat iron along the rail, as far to both sides as `reach`."""
    path = [(*place.tolist(), foot) for place in rail.at(np.linspace(-reach, reach, 49), grown)]
    a = wide / 2
    profile = [(-a, 0), (a, 0), (a, thick * 0.7), (a - 0.004, thick), (0.004 - a, thick)]
    return swept(name, profile, path)


def _rings(rail: _Bow, angles: np.ndarray, along: Any, at: float) -> list[Shape]:
    shapes = []
    turn = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for a, b in pairwise(angles):
        half = (b - a) / 2
        places = along((a + b) / 2 + 0.86 * half * np.cos(turn), at + 0.044 * np.sin(turn))
        shapes.append(_ring(places, _THIN))
    for angle in angles:
        shapes.append(_boss(along(angle, np.array([at]))[0], 0.013, 0.03))
    return shapes


def _line(name: str, places: np.ndarray, radius: float, sides: int) -> Shape:
    return tube(name, [tuple(place) for place in places.tolist()], radius, sides)


def _ring(places: np.ndarray, radius: float, sides: int = 6) -> Shape:
    """A round bar that ends in itself."""
    count = len(places)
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
    faces = [
        (i * sides + j, i * sides + k, following * sides + k, following * sides + j)
        for i in range(count)
        for following in [(i + 1) % count]
        for j in range(sides)
        for k in [(j + 1) % sides]
    ]
    return _outwards(Shape("Ring", corners.reshape(-1, 3), faces))


def _boss(middle: np.ndarray, radius: float, half: float, sides: int = 10) -> Shape:
    """A knob, higher than wide."""
    turn = 2 * np.pi * np.arange(sides) / sides
    rise = np.radians([-65, -35, 0, 35, 65])
    rings = np.stack(
        [
            np.column_stack([r * np.cos(turn), r * np.sin(turn), np.full(sides, half * np.sin(up))])
            for up in rise
            for r in [radius * np.cos(up)]
        ]
    )
    faces = [
        (i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j)
        for i in range(len(rise) - 1)
        for j in range(sides)
        for k in [(j + 1) % sides]
    ]
    last = (len(rise) - 1) * sides
    faces += [tuple(reversed(range(sides))), tuple(range(last, last + sides))]
    return _outwards(Shape("Boss", rings.reshape(-1, 3) + middle, faces))


def _outwards(shape: Shape) -> Shape:
    if shape.volume > 0:
        return shape
    return Shape(shape.name, shape.vertices, [tuple(reversed(face)) for face in shape.faces])
