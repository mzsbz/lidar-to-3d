"""The raised paths along the nave, the ramp, the low step, and the round mouths in their edges.

Entries 172 to 176 and 178 of the parts list. Runs in Blender only.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, cuts, stone
from rebuild.church.kit.objects import made
from rebuild.church.surroundings.levels import (
    GROOVE,
    GROOVE_FLAT,
    GROOVE_WIDE,
    Ground,
    Raised,
)
from rebuild.church.surroundings.lying import apart, body, corners, open_below, put, show
from rebuild.church.surroundings.plan import Pair
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.volumes import Shape

_SOFT = 0.018  # the radius of the edges of the cement
_DEEP = 0.12  # how far they go down below the paving
_THIN = 0.006  # what is left of the cement where it runs out over the paving
# How far the cement is trodden down to its grey, along y. In the scan a raised path has 0.8 to 1.0
# times the light of the paving beside it, and at its front end, on the ramp and on the step 1.3.
_PATHS_WORN = ((4.6, 0.50), (9.0, 0.72), (13.0, 0.94), (33.0, 1.0))
_RAMP_WORN = ((4.7, 0.26), (8.0, 0.54), (11.1, 0.88))
_LONG = 1.5  # metres
_RIM = 0.2  # how far around a stain its rim can reach

# From under the wall of the nave, and at the doors from under their leaves, to the outer edge. At
# the rear doors a later layer of cement reaches out over the paving. Behind the nave both go around
# its corner, up to the rear wing. The edge of the left one bends by 8 cm.
_LEFT: list[Pair] = [
    (-12.075, 4.62), (-10.82, 4.62), (-10.82, 26.20), (-10.50, 26.20), (-10.50, 27.86),
    (-10.82, 27.86), (-10.80, 32.05), (-9.90, 32.05), (-9.90, 32.70),
    (-10.95, 32.68), (-12.02, 32.66),
    *((-12.02, GROOVE + by) for by in (GROOVE_WIDE, GROOVE_FLAT, -GROOVE_FLAT, -GROOVE_WIDE)),
    (-12.02, 28.87), (-12.24, 28.62), (-12.35, 28.42), (-12.34, 28.10),
    (-12.32, 27.00), (-12.31, 25.40), (-12.27, 25.16), (-12.17, 25.07), (-12.0, 25.02),
    (-11.996, 24.50), (-11.990, 20.00), (-11.998, 16.00), (-12.001, 13.50), (-12.015, 11.00),
    (-12.027, 9.00), (-12.041, 8.00), (-12.058, 6.00),
]  # fmt: skip
_RIGHT: list[Pair] = [
    (10.80, 4.56), (11.945, 4.56), (11.936, 13.00), (11.930, 17.70), (11.936, 22.00),
    (11.945, 24.87), (12.14, 24.90),
    (12.22, 24.98), (12.245, 25.15), (12.245, 28.70), (12.18, 28.85), (11.97, 29.08),
    (11.95, 29.25), (11.95, 32.64), (10.90, 32.69), (9.90, 32.73), (9.90, 31.97), (10.74, 31.97),
    (10.74, 27.86), (10.50, 27.86), (10.50, 26.24), (10.74, 26.24), (10.74, 9.24), (10.50, 9.24),
    (10.50, 7.59), (10.80, 7.59),
]  # fmt: skip
# How high the cement is at the leaves of the doors: from y to y, and there at each x.
_DOORS_LEFT = ((26.28, 27.78, ((10.50, 1.569), (10.75, 1.568), (10.90, 1.553), (11.10, 1.532))),)
_DOORS_RIGHT = (
    (7.67, 9.16, ((10.50, 1.230), (10.70, 1.229), (10.90, 1.225), (11.10, 1.220))),
    (26.31, 27.79, ((10.50, 1.383), (10.85, 1.383), (11.00, 1.356), (11.15, 1.335))),
)
# Behind the leaves of these doors, which end 1 to 2 cm above the cement: from x to x, and how high.
_SILL = (10.44, 10.53)
_SILL_UP = 0.035
# How high they are behind the nave, at each x.
_BEHIND_LEFT = (
    (9.90, 1.690), (10.03, 1.680), (10.10, 1.668), (10.30, 1.655), (10.50, 1.642), (10.80, 1.617),
    (11.00, 1.604),
)  # fmt: skip
_BEHIND_RIGHT = ((9.90, 1.412), (10.50, 1.408), (10.65, 1.402), (11.00, 1.392))

_STEP: list[Pair] = [
    (-13.07, 4.66), (-12.00, 4.66), (-12.00, 5.14), (-12.08, 5.14), (-13.04, 5.20),
]  # fmt: skip
_RAMP: list[Pair] = [
    (11.88, 4.66), (12.98, 4.66), (12.959, 6.50), (12.942, 9.00), (12.932, 11.13), (11.88, 11.13),
]  # fmt: skip

# The mouths: where the middle of each is, how far it stands out of the edge, and its radius.
_MOUTHS_LEFT = (((-12.057, 6.124, 1.060), 0.004, 0.046), ((-12.010, 11.847, 1.102), 0.004, 0.0575))
_MOUTH_RIGHT = ((12.961, 6.33, 0.690), 0.084, 0.062)
_WALL = 0.006  # how thick the wall of a pipe is
_LONG = 0.16  # how far back one looks into it
_TURN = np.linspace(0, 2 * np.pi, 33)[:-1]

type Mouth = tuple[tuple[float, float, float], float, float]


def build(site: Site, ground: Ground) -> None:
    left = Raised(site.heights("left-path"), -1, _DOORS_LEFT, _BEHIND_LEFT, GROOVE)
    lines = [
        [(-12.019, GROOVE - by), (-10.85, GROOVE - by), (-10.85, GROOVE + by),
         (-12.019, GROOVE + by)]
        for by in (GROOVE_WIDE, GROOVE_FLAT)
    ]  # fmt: skip
    path = _path(ground, left, _LEFT, lines)
    cuts.cut_out(path, [_hole(mouth, -1) for mouth in _MOUTHS_LEFT])
    groove = apart(path, "Groove", _in_the_groove)
    open_below(path, ground.yard)
    site.add(path, "Raised path on the left", entry=172, seen="seen")
    put(site, path, 172, stone.crack())
    _sills(site, path, _DOORS_LEFT, -1)
    site.add(groove, "Groove across the left raised path", entry=173, seen="seen")

    right = Raised(site.heights("right-path"), 1, _DOORS_RIGHT, _BEHIND_RIGHT)
    path = _path(ground, right, _RIGHT)
    open_below(path, ground.yard)
    site.add(path, "Raised path on the right", entry=175, seen="seen")
    # Its long stains are lime from the wall. They end in specks, also where their rim lies on the
    # path itself.
    pieces = put(site, path, 175, stone.crack())
    places = corners(path)
    is_beside = np.zeros(len(places), bool)
    for piece in pieces:
        own = corners(piece)
        if np.ptp(own[:, 1]) > _LONG:
            show(piece, **{stone.SPLASHED: 1.0})
            low, high = own.min(axis=0) - _RIM, own.max(axis=0) + _RIM
            is_beside |= ((places > low) & (places < high)).all(axis=1)
    show(path, **{stone.SPLASHED: is_beside})
    _sills(site, path, _DOORS_RIGHT, 1)

    slope = site.heights("ramp").filled()
    ramp = _cement("Ramp", body("Ramp", _RAMP, slope.at, _below(ground), soft=_SOFT))
    _wear(ramp, ground, _RAMP_WORN)
    cuts.cut_out(ramp, [_hole(_MOUTH_RIGHT, 1)])
    open_below(ramp, ground.yard)
    site.add(ramp, "Ramp beside the right tower", entry=176, seen="seen")
    put(site, ramp, 176, stone.crack())

    def level(places: np.ndarray) -> np.ndarray:
        return np.interp(places[:, 0], (-13.06, -12.4, -12.1), (0.835, 0.845, 0.848))

    step = _cement("Step", body("Step", _STEP, level, _below(ground), soft=_SOFT))
    _wear(step, ground, _RAMP_WORN)
    site.add(step, "Low step behind the platform", entry=174, seen="seen")

    for number, mouth in enumerate(_MOUTHS_LEFT, 1):
        _mouth(site, mouth, -1, f"Round mouth {number} in the edge of the left path")
    _mouth(site, _MOUTH_RIGHT, 1, "Round mouth in the edge of the ramp")


def _path(
    ground: Ground, own: Raised, outline: Sequence[Pair], lines: Sequence[Sequence[Pair]] = ()
) -> Any:
    def level(places: np.ndarray) -> np.ndarray:
        # Where it reaches out over the paving, it runs out on it.
        x = np.abs(places[:, 0])
        high = own.at(places)
        return np.where(x > 11.85, np.maximum(high, ground.yard(places) + _THIN), high)

    path = _cement("Path", body("Path", outline, level, _below(ground), soft=_SOFT, lines=lines))
    _wear(path, ground, _PATHS_WORN)
    return path


def _sills(site: Site, path: Any, doors: Sequence[Any], sign: int) -> None:
    """What one sees in the gap below a door. The scan does not show it, so it is a guess: without
    it one looks through the empty nave."""
    for number, (start, end, heights) in enumerate(doors, 1):
        high = heights[0][1]
        near, far = (sign * x for x in _SILL)
        across = [(near, start), (far, start), (far, end), (near, end)][::sign]
        shape = body(
            "Sill", across, lambda at, z=high: np.full(len(at), z + _SILL_UP),
            lambda at, z=high: np.full(len(at), z - _SILL_UP),
        )  # fmt: skip
        name = f"Sill {number} on the {'right' if sign > 0 else 'left'}"
        sill = _cement(name, shape)
        show(sill, **{stone.TRODDEN: 1.0})
        site.add(sill, name, seen="invented", parent=path)


def _cement(name: str, shape: Shape) -> Any:
    thing = made(shape, Material.CEMENT)
    thing.name = name
    return thing


def _wear(thing: Any, ground: Ground, worn: Sequence[Pair]) -> None:
    """Trodden from above, with dirt that comes up its sides from the ground."""
    places = corners(thing)
    is_below = places[:, 2] < ground.yard(places[:, :2])
    y, share = np.array(worn).T
    show(thing, **{stone.TRODDEN: np.interp(places[:, 1], y, share), stone.GROWTH: 0.2 * is_below})


def _below(ground: Ground) -> Any:
    return lambda places: ground.yard(places) - _DEEP


def _in_the_groove(middles: np.ndarray) -> np.ndarray:
    x, y, z = middles.T
    return (np.abs(y - GROOVE) < GROOVE_WIDE) & (x > -12.015) & (x < -10.9) & (z > 1.40)


def _hole(mouth: Mouth, sign: int) -> Shape:
    """What is cut away for a pipe: up to the middle of its wall."""
    _, out, radius = mouth
    return lofted(
        "Hole", [_ring(mouth, sign, radius - _WALL / 2, at) for at in (-_LONG - 0.02, out + 0.1)]
    )


def _mouth(site: Site, mouth: Mouth, sign: int, name: str) -> None:
    _, out, radius = mouth
    ways = (
        (radius, -_LONG), (radius, out - 0.001), (radius - 0.001, out),
        (radius - _WALL + 0.001, out), (radius - _WALL, out - 0.001), (radius - _WALL, -_LONG),
    )  # fmt: skip
    rings = [_ring(mouth, sign, wide, at) for wide, at in ways]
    pipe = made(lofted("Mouth", rings, is_closed=True), Material.CEMENT)
    site.add(pipe, name, entry=178, seen="seen")
    # What closes it behind lies in the dark. It is a guess.
    ends = [_ring(mouth, sign, radius - _WALL / 2, at) for at in (-_LONG + 0.004, -_LONG + 0.03)]
    dirt = made(lofted("Dirt", ends), Material.EARTH)
    site.add(dirt, f"{name}, dirt in it", seen="invented", parent=pipe)


def _ring(mouth: Mouth, sign: int, radius: float, out: float) -> np.ndarray:
    (x, y, z), _, _ = mouth
    return np.column_stack(
        [np.full(len(_TURN), x + sign * out), y + radius * np.cos(_TURN),
         z + radius * np.sin(_TURN)]
    )  # fmt: skip
