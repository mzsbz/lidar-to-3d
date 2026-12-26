"""The three windows over the main door: frames, leaves, balconies, spouts and hooks.

Entries 19 to 24 of the parts list. In Blender only.

The three are of one kind, but each was made by hand, so each has its own measures here. The left
one leans to the right by 3 cm for each metre, the others hardly. All three follow the turned wall.

What nobody sees from below is a guess: the foot of the leaves behind the slab, and the back edge
and the upper side of the handrails. The irons are 1 cm thick, because the points of one bar lie
within 2 to 6 mm of its middle line. Of the hooks the scan has a faint dark spot and a few points up
to 3 cm in front of the frame. That they are hooks, and their shape, is a guess as well.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np

from rebuild.church import kit
from rebuild.church.kit import builders, paint
from rebuild.church.kit.builders import Bar, Disc, Frame
from rebuild.church.kit.objects import Spot, joined, made
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape, box

type Pair = tuple[float, float]


@dataclass(frozen=True)
class _Balcony:
    """Where it hangs, and its sizes. Places are those of the church."""

    x: float
    face: float  # where the face of the window's frame lies along y above the slab
    foot: float  # the height of the slab's underside
    wide: float
    out: float  # how far the bow of the slab stands out, along y from the zero of the church
    ledges: float  # the same of the slab beside the bow, in the middle between both sides
    turned: float  # how much further out the right side is, for each metre
    bow: float
    insets: tuple[float, ...]  # its profile, how far it steps back at each of `_HEIGHTS`
    rail_x: float
    rail_wide: float
    rail_out: float
    bars: int


@dataclass(frozen=True)
class _Window:
    """One window. Heights are those of the church."""

    name: str
    middle: float  # of the frame, 8 m up
    leans: float  # to the right, for each metre upwards
    wide: float
    side: float  # how wide the frame is
    foot: float
    top: float
    # Where the face of the frame lies along y, 8 m up, and how much further back that is for each
    # metre upwards: on the left and on the right jamb.
    left: Pair
    right: Pair
    leaves: float  # how far they lie behind the face of the frame
    glass: tuple[float, float, float]  # foot and top of the clear panes, foot of the violet ones
    transom: tuple[float, float, float]  # its moulding: foot, how high, how far it stands out
    lattice: tuple[float, ...]  # the heights of its corners: middle, side, middle and so on
    boss: float  # half of the round block at the foot of the fan
    fan: Pair  # how far the bars of the fan are turned to the left and to the right, in degrees
    seed: int
    balcony: _Balcony


_WINDOWS = (
    _Window(
        name="left", middle=-3.700, leans=0.030, wide=1.504, side=0.189, foot=6.765, top=9.717,
        left=(-0.0329, -0.0136), right=(-0.0373, 0.0027), leaves=0.218,
        glass=(7.615, 8.885, 9.043), transom=(8.925, 0.098, 0.034),
        lattice=(8.905, 8.700, 8.468, 8.250, 8.033, 7.815, 7.600), boss=0.050, fan=(30.1, 33.9),
        seed=201,
        balcony=_Balcony(
            x=-3.735, face=-0.022, foot=6.590, wide=1.590, out=0.222, ledges=0.071,
            turned=0.0145, bow=1.100,
            insets=(0.080, 0.061, 0.047, 0.042, 0.042, 0.050, 0.057, 0.054, 0.043, 0.024, 0.007,
                    0.000, 0.008),
            rail_x=-3.730, rail_wide=1.240, rail_out=0.222, bars=12,
        ),
    ),
    _Window(
        name="middle", middle=0.059, leans=0.0085, wide=1.669, side=0.191, foot=6.710, top=9.755,
        left=(-0.0408, 0.0035), right=(-0.0431, 0.0026), leaves=0.222,
        glass=(7.557, 8.855, 9.022), transom=(8.875, 0.098, 0.042),
        lattice=(8.872, 8.637, 8.377, 8.117, 7.867, 7.607, 7.357), boss=0.087, fan=(33.4, 34.4),
        seed=202,
        balcony=_Balcony(
            x=0.045, face=-0.045, foot=6.535, wide=1.625, out=0.325, ledges=0.180,
            turned=-0.0133, bow=1.075,
            insets=(0.053, 0.043, 0.034, 0.029, 0.031, 0.042, 0.049, 0.046, 0.034, 0.018, 0.004,
                    0.000, 0.006),
            rail_x=0.058, rail_wide=1.440, rail_out=0.260, bars=15,
        ),
    ),
    _Window(
        name="right", middle=3.794, leans=0.006, wide=1.498, side=0.188, foot=6.675, top=9.630,
        left=(-0.0400, 0.0029), right=(-0.0488, 0.0010), leaves=0.216,
        glass=(7.514, 8.797, 8.970), transom=(8.847, 0.090, 0.026),
        lattice=(8.820, 8.625, 8.370, 8.150, 7.940, 7.720, 7.500), boss=0.053, fan=(31.1, 31.8),
        seed=203,
        balcony=_Balcony(
            x=3.790, face=-0.042, foot=6.497, wide=1.780, out=0.252, ledges=0.096,
            turned=-0.0037, bow=1.240,
            insets=(0.075, 0.056, 0.046, 0.042, 0.043, 0.051, 0.053, 0.047, 0.036, 0.017, 0.003,
                    0.000, 0.007),
            rail_x=3.785, rail_wide=1.230, rail_out=0.228, bars=12,
        ),
    ),
)  # fmt: skip

_PROUD = 0.024  # how far the frames stand out of the wall
_DEPTH = 0.30  # how far they reach into it
_JAMBS = 0.66  # from the middle to where the faces of the jambs were measured
_BORDER = 0.050  # of the leaves
_STILE, _COVER = 0.135, 0.045  # where they meet, and the strip on it
_THIN = 0.024  # the bars of the lattice and of the fan
_GROOVE = 0.043  # from the panes down to the groove in the boards
# The moulding of the transom from its foot to its top: how far it stands out, and how high, both
# as a share of the whole.
_MOULDING = (
    (0.00, 0.00), (0.45, 0.02), (0.62, 0.07), (0.82, 0.19), (1.00, 0.30), (0.95, 0.42),
    (0.86, 0.55), (0.92, 0.68), (0.84, 0.79), (0.40, 0.92), (0.00, 1.00),
)  # fmt: skip

# The profile of the slabs, from the underside to the top.
_HEIGHTS = (
    0.000, 0.010, 0.022, 0.035, 0.050, 0.068, 0.090, 0.110, 0.125, 0.140, 0.155, 0.172, 0.185,
)  # fmt: skip
# The floor above the slab, which rises to the threshold: along y, and how high.
_FLOOR = (
    (-0.150, -0.004), (-0.080, 0.020), (0.000, 0.027), (0.080, 0.040), (0.120, 0.054),
    (0.170, 0.085), (0.250, 0.100), (0.250, -0.010), (-0.150, -0.010),
)  # fmt: skip
_IN_WALL = 0.040  # how far the slabs reach into it, so that none gapes where the wall is turned
# The railings are alike: how high, the way of a bar before its handrail, and the band of rings.
_HIGH, _RINGS = 1.215, 0.695
_HANDRAIL = (0.056, 0.028)  # how deep and how high, from sections of all three along their bows
_BULGE = (
    (-0.045, 1.193), (-0.055, 1.050), (-0.040, 0.873), (0.015, 0.670), (0.055, 0.535),
    (0.070, 0.455), (0.070, 0.375), (0.056, 0.320), (0.018, 0.250), (-0.020, 0.212),
)  # fmt: skip

# The hooks beside the openings: x, how high, and along y the face of the frame there.
_HOOKS = (
    (-4.323, 8.700, -0.042), (-0.642, 8.655, -0.039), (0.763, 8.650, -0.041),
    (3.169, 8.640, -0.038), (4.420, 8.622, -0.049),
)  # fmt: skip


def build(site: Site) -> None:
    for window in _WINDOWS:
        _window(site, window)
        slab = _balcony(site, window.balcony, window.name)
        floor = made(_floor(window), kit.Material.WHITE_PLASTER)
        site.add(floor, f"Floor of the {window.name} balcony", parent=slab)
    for i, (x, z, y) in enumerate(_HOOKS, start=1):
        hook = made(_hook(), kit.Material.RUSTY_METAL, Spot(Side.FRONT, (x, y, z)))
        site.add(hook, f"Hook {i} beside the front windows", entry=24, seen="partly seen")


def _window(site: Site, it: _Window) -> None:
    half = it.wide / 2 - it.side  # of the opening
    foot, top, fan = (z - it.foot for z in it.glass)
    edge, stile = half - _BORDER, _STILE / 2
    bars = [
        *_lattice(-edge, -stile, [z - it.foot for z in it.lattice], foot),
        *_lattice(stile, edge, [z - it.foot for z in it.lattice], foot),
        Bar((-half, foot - 0.025), (half, foot - 0.025), 0.05),
        Bar((0, 0), (0, top + 0.01), _STILE),
        Bar((0, 0), (0, top + 0.01), _COVER, out=0.015),
        *(
            Bar((side * edge, foot - _GROOVE), (side * stile, foot - _GROOVE), 0.005, out=-0.010)
            for side in (-1, 1)
        ),
        *_fan(it, half, fan + 0.015),
        Bar((-half, (top + fan) / 2), (half, (top + fan) / 2), fan - top),
        Bar((0, top), (0, it.transom[0] - it.foot + 0.01), _COVER, out=0.015),
    ]
    spot = Spot(Side.FRONT, (it.middle, 0.0, it.foot))
    thing = builders.window(
        spot,
        it.wide,
        it.top - it.foot,
        _DEPTH,
        Frame(side=it.side, proud=_PROUD, is_arched=True),
        leaves_at=it.leaves - _PROUD,
        border=_BORDER,
        bars=bars,
        boards_to=foot - 0.02,
        coloured_from=fan - 0.05,
        seed=it.seed,
    )

    def standing(at: np.ndarray) -> np.ndarray:
        """It leans, and its face is turned as the wall is."""
        x, y, z = at.T
        up = z + it.foot - 8
        left, right = (face + rise * up for face, rise in (it.left, it.right))
        share = (x + _JAMBS) / (2 * _JAMBS)
        face = left + share * (right - left)
        return np.stack([x + it.leans * up, y + face + _PROUD, z], axis=1)

    moulding = made(_moulding(it, half), kit.Material.PAINTED_WOOD, spot)
    paint.freshen(thing.leaves, moulding)
    for part in (thing.frame, thing.leaves, thing.panes, moulding):
        _move(part, standing)
    site.add(thing.frame, f"Frame of the {it.name} window", entry=19, seen="seen")
    leaves = site.add(thing.leaves, f"The {it.name} window", entry=20, seen="seen")
    site.add(thing.panes, f"Panes of the {it.name} window", parent=leaves)
    site.add(moulding, f"Transom of the {it.name} window", parent=leaves)


def _moulding(it: _Window, half: float) -> Shape:
    """From jamb to jamb across the leaves."""
    foot, high, out = it.transom
    face = it.leaves - _PROUD
    way = [(face - out * a, foot - it.foot + high * b) for a, b in _MOULDING]
    y, z = np.array([*way, (face + 0.01, way[-1][1]), (face + 0.01, way[0][1])]).T
    ends = [np.column_stack([np.full(len(y), x), y, z]) for x in (-half, half)]
    return lofted("Transom", ends)


def _lattice(left: float, right: float, heights: Sequence[float], foot: float) -> list[Bar]:
    """Two bars that cross from side to side and meet at these heights: in the middle, at the
    sides, and so on. They end at the foot of the panes."""
    result = []
    for side in (left, right):
        xs = [(left + right) / 2, side, (left + right) / 2, left + right - side]
        places = [(xs[i % 4], z) for i, z in enumerate(heights)]
        for (x0, z0), (x1, z1) in pairwise(places):
            share = min(1.0, (z0 - foot) / (z0 - z1))
            if share <= 0:
                break
            result.append(Bar((x0, z0), (x0 + share * (x1 - x0), z0 + share * (z1 - z0)), _THIN))
    return result


def _fan(it: _Window, half: float, foot: float) -> list[Bar | Disc]:
    """Two bars from a round block to the arch."""
    middle = it.top - it.foot - it.side - half
    bars = []
    for side, turned in zip((-1, 1), np.radians(it.fan), strict=True):
        way = np.array([side * np.sin(turned), np.cos(turned)])
        start = np.array([0.0, foot - middle])
        along = start @ way
        long = -along + np.sqrt(along**2 + half**2 - start @ start)
        x, z = long * way
        bars.append(Bar((0.0, foot), (float(x), foot + float(z)), _THIN))
    return [*bars, Disc((0.0, foot), it.boss, out=0.02)]


def _balcony(site: Site, it: _Balcony, name: str) -> Any:
    """The slab, with its spout and its railing."""
    out, ledges, rail_out = (at + it.face for at in (it.out, it.ledges, it.rail_out))
    thing = builders.balcony(
        Spot(Side.FRONT, (it.x, it.face, it.foot)),
        it.wide,
        out,
        _HIGH,
        slab=tuple(zip(it.insets, _HEIGHTS, strict=True)),
        shoulder=[max(ledges - inset, 0.003) for inset in it.insets],
        bow=it.bow,
        rail_width=it.rail_wide,
        rail_out=rail_out,
        bars=it.bars,
        bulge=_BULGE,
        rings_at=_RINGS,
        spout_material=kit.Material.PAINTED_METAL,
        handrail=_HANDRAIL,
    )

    def hanging(at: np.ndarray) -> np.ndarray:
        """The slab is turned as the wall is, and reaches into it."""
        x, y, z = at.T
        return np.stack([x, y - it.turned * x + np.where(y > 0, _IN_WALL, 0), z], axis=1)

    _move(thing.slab, hanging)
    _move(thing.railing, lambda at: at + np.array([it.rail_x - it.x, 0, 0]))
    paint.freshen(thing.railing, thing.spout)
    site.add(thing.slab, f"Balcony slab of the {name} window", entry=21, seen="seen")
    site.add(thing.spout, f"Spout of the {name} balcony", entry=22, seen="partly seen")
    site.add(thing.railing, f"Railing of the {name} balcony", entry=23, seen="seen")
    return thing.slab


def _floor(it: _Window) -> Shape:
    """Between the jambs, from the bow of the slab up to the leaves."""
    y, z = np.array(_FLOOR).T
    zero = it.balcony.foot + _HEIGHTS[-1]
    middle, half = it.middle + it.leans * (zero - 8), it.wide / 2 - it.side + 0.01
    ends = [np.column_stack([np.full(len(y), middle + x), y, z + zero]) for x in (-half, half)]
    return lofted("Floor", ends)


def _move(thing: Any, where: Callable[[np.ndarray], np.ndarray]) -> None:
    """Move the corners of a mesh, which count from the spot of its builder."""
    corners = thing.data.vertices
    places = np.empty(3 * len(corners))
    corners.foreach_get("co", places)
    corners.foreach_set("co", where(places.reshape(-1, 3)).ravel())
    thing.data.update()


def _hook() -> Shape:
    """A flat iron on the frame, and on it a round one that is bent up."""
    way = [(0, 0.002, -0.013), (0, -0.018, -0.014), (0, -0.025, -0.009), (0, -0.027, 0.030)]
    return joined(
        "Hook",
        [box("Iron", (-0.005, -0.003, -0.030, 0.005, 0.004, 0.022)), tube("Pin", way, 0.004)],
    )
