"""The platform along the front and the steps to the door. Runs in Blender only.

Entries 4 and 6 of the parts list, with the cracks and the joints in them, 5 and 7, and every other
mark that outlines/front-platform*.toml and outlines/front-steps*.toml have for them.
"""

from typing import Any, NamedTuple

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.front.bodies import At, along, floor, inset, nearest, plain
from rebuild.church.front.faces import Face, curve
from rebuild.church.kit import stone
from rebuild.church.kit.objects import made
from rebuild.for_blender import attributes, marks
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

type Pair = tuple[float, float]

_BURIED = 0.03  # the platform ends here, below the ground, which lies between 0.09 and 0.26

# The front of the platform leans back at its foot and is uneven: every metre from -13 to 13, at
# the heights 0.9, 0.7 and so on down to 0.1. Behind the steps it goes on straight.
_FRONT = Face(-13.0, 0.1, (1.0, 0.2), (
    (-1363, -1362, -1360, -1358, -1359, -1354, -1356, -1358, -1354, -1355, -1358, -1361, -1364,
     -1367, -1370, -1373, -1376, -1380, -1387, -1383, -1377, -1375, -1376, -1378, -1376, -1368,
     -1367),
    (-1356, -1352, -1343, -1344, -1345, -1344, -1349, -1349, -1347, -1348, -1351, -1355, -1359,
     -1363, -1367, -1371, -1374, -1377, -1386, -1382, -1375, -1374, -1376, -1377, -1376, -1368,
     -1367),
    (-1347, -1335, -1327, -1327, -1331, -1331, -1336, -1335, -1336, -1343, -1347, -1351, -1355,
     -1359, -1363, -1367, -1370, -1373, -1384, -1378, -1369, -1367, -1369, -1369, -1370, -1362,
     -1360),
    (-1340, -1323, -1316, -1317, -1324, -1324, -1327, -1329, -1328, -1332, -1337, -1342, -1347,
     -1352, -1357, -1361, -1366, -1370, -1382, -1374, -1363, -1358, -1361, -1360, -1360, -1354,
     -1351),
    (-1330, -1312, -1304, -1305, -1312, -1313, -1317, -1319, -1319, -1324, -1330, -1336, -1342,
     -1348, -1354, -1360, -1365, -1370, -1381, -1373, -1361, -1357, -1360, -1357, -1355, -1350,
     -1347),
))  # fmt: skip


# How round the upper edge of the platform's front is in millimetres: every metre from -13 to 13.
# Between -8 and 4 the scan has too few points on it, and 15 is a guess.
_EDGE = (
    15, 12, 12, 17, 14, 17, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 17, 17, 18, 16, 17, 12,
    10, 18, 22,
)  # fmt: skip
# The slab at the left end: how far its front lies behind `PLATFORM_STEP`, and the height above the
# platform there; and how far its top lies below its highest place. It slopes to a round edge.
_SLAB_FOOT = ((-0.002, 0.0), (0.004, 0.0015), (0.009, 0.007), (0.011, 0.013))
_SLAB_TOP = ((0.0115, 0.028), (0.0125, 0.022), (0.016, 0.018), (0.021, 0.0165), (0.095, 0.0))


class Step(NamedTuple):
    """A riser with round corners and the tread behind it."""

    front: tuple[int, ...]  # y of the riser in millimetres at each of _ACROSS
    left: Pair  # x of the side at y -2, and how much it changes for each metre
    right: Pair
    corners: Pair  # the radius of the left and of the right one
    edge: tuple[int, ...]  # how round the upper edge is in millimetres, at each of _EDGES
    rises: float  # how much the tread rises to the back for each metre: rain runs off
    tread: tuple[Pair, ...]  # how high it is along x, 17 cm behind the riser
    dirt: tuple[float, ...]  # how much of it hangs under the upper edge, at each of _DIRTY


_ACROSS = np.linspace(-4.5, 4.5, 19)
_EDGES = np.linspace(-4, 4, 9)
# Under each upper edge hangs a line of dirt, 1 to 2 cm high. On the lowest riser it takes a quarter
# of the light, and on the upper ones a tenth; towards the right it is fainter. To the left of -2
# people hide it, and there it is a guess: a little less than beside them.
_DIRTY = (-4.5, -2.0, -1.0, 0.0, 1.0, 2.0, 2.75, 3.5)
_STEPS = (
    Step(
        (-3984, -3988, -3991, -3992, -3997, -3996, -3997, -4000, -4000, -4002, -4001, -4005,
         -4009, -4013, -4016, -4016, -4024, -4026, -4031),
        (-4.957, 0), (4.892, 0), (0.24, 0.30), (14, 12, 9, 8, 10, 8, 6, 5, 9), 0.024, (
            (-4.95, 0.220), (-4.3, 0.216), (-3.0, 0.192), (-2.2, 0.173), (-0.6, 0.154),
            (0.2, 0.144), (1.0, 0.133), (1.8, 0.115), (2.6, 0.104), (3.4, 0.094), (4.2, 0.086),
            (4.9, 0.080),
        ), (0.5, 0.75, 0.8, 0.85, 0.85, 0.6, 0.25, 0.2)),
    Step(
        (-3637, -3638, -3639, -3642, -3643, -3645, -3644, -3643, -3642, -3644, -3650, -3653,
         -3657, -3661, -3666, -3669, -3675, -3680, -3683),
        (-4.602, 0), (4.515, 0), (0.27, 0.30), (12, 10, 6, 5, 5, 8, 12, 11, 12), 0.010, (
            (-4.6, 0.372), (-4.2, 0.360), (-3.5, 0.344), (-2.7, 0.333), (-1.9, 0.317),
            (-1.1, 0.303), (-0.3, 0.288), (0.5, 0.276), (1.3, 0.267), (2.1, 0.254),
            (2.9, 0.246), (3.7, 0.236), (4.5, 0.234),
        ), (0.45, 0.65, 0.7, 0.8, 0.75, 0.55, 0.25, 0.25)),
    Step(
        (-3285, -3286, -3288, -3292, -3293, -3299, -3300, -3303, -3306, -3305, -3307, -3305,
         -3307, -3309, -3313, -3318, -3317, -3319, -3321),
        (-4.247, 0), (4.169, 0), (0.36, 0.32), (16, 14, 16, 17, 14, 13, 14, 17, 15), 0.0, (
            (-4.25, 0.515), (-3.9, 0.506), (-3.1, 0.489), (-2.3, 0.476), (-1.5, 0.463),
            (-0.7, 0.452), (0.1, 0.442), (0.9, 0.434), (1.7, 0.419), (2.5, 0.405), (3.3, 0.394),
            (4.17, 0.398),
        ), (0.35, 0.5, 0.6, 0.75, 0.7, 0.4, 0.2, 0.2)),
    Step(
        (-2936, -2938, -2940, -2944, -2942, -2945, -2950, -2951, -2946, -2948, -2949, -2954,
         -2955, -2952, -2960, -2964, -2974, -2976, -2978),
        (-3.898, 0), (3.814, 0), (0.30, 0.26), (12, 12, 13, 9, 8, 8, 8, 6, 8), 0.025, (
            (-3.9, 0.630), (-3.5, 0.620), (-2.8, 0.607), (-2.0, 0.600), (-1.2, 0.592),
            (-0.7, 0.584), (-0.2, 0.579), (0.4, 0.566), (1.2, 0.555), (2.0, 0.540),
            (2.8, 0.532), (3.81, 0.541),
        ), (0.25, 0.3, 0.35, 0.5, 0.5, 0.25, 0.2, 0.2)),
    Step(
        (-2578, -2580, -2582, -2584, -2585, -2589, -2589, -2591, -2594, -2595, -2597, -2598,
         -2601, -2603, -2608, -2611, -2613, -2615, -2617),
        (-3.543, 0), (3.460, 0), (0.28, 0.31), (15, 15, 16, 14, 11, 12, 16, 13, 14), 0.017, (
            (-3.54, 0.770), (-3.2, 0.756), (-2.4, 0.751), (-1.6, 0.749), (-0.8, 0.740),
            (0.0, 0.731), (0.8, 0.725), (1.6, 0.710), (2.4, 0.703), (3.46, 0.710),
        ), (0.2, 0.25, 0.3, 0.45, 0.4, 0.35, 0.3, 0.25)),
)  # fmt: skip
# The last riser is the front of the landing. Its top rises to the platform.
_LANDING = Step(
    (-2227, -2229, -2231, -2233, -2236, -2241, -2244, -2243, -2246, -2251, -2253, -2256, -2259,
     -2264, -2268, -2271, -2274, -2277, -2280),
    (-3.189, -0.0245), (3.103, 0.037), (0.24, 0.26), (16, 16, 18, 16, 14, 14, 12, 10, 10), 0.0, (
        (-3.0, 0.871), (-2.5, 0.870), (-1.5, 0.871), (-1.0, 0.870), (-0.5, 0.867), (0.0, 0.863),
        (0.5, 0.858), (1.0, 0.853), (1.5, 0.847), (2.0, 0.841), (2.5, 0.837), (3.0, 0.827),
    ), (0.25, 0.3, 0.35, 0.4, 0.4, 0.45, 0.45, 0.3))  # fmt: skip
# Each step ends below the lowest place of the tread in front of it, and is 22 cm high or more.
# If it went down to the ground, it would get the marks of the risers before it as well.
_UNDER = (-0.05, 0.01, 0.17, 0.31, 0.47)
_POINTS = 0.045  # how far apart the corners along the edges are
_UNEVEN = 0.18  # how much the roundness changes from one to the next, as a share
_CHIPS = 5  # in each edge: places of a few centimetres that are rounder. They are invented
_FILLET = 0.012  # the mortar at the foot of a riser, on the tread in front of it


def build(site: Site) -> None:
    cement = kit.Material.CEMENT
    platform = made(_platform(), cement)
    site.add(platform, "Platform", entry=4, seen="seen")
    landing = _cast(_landing(), len(_STEPS) + 1)
    site.add(landing, "Landing before the door", entry=4, seen="seen")
    # Each step was cast by itself.
    steps = [_cast(_step(i), i + 1) for i in range(len(_STEPS))]
    first, *others = steps
    site.add(first, "Steps to the door", entry=6, seen="seen")
    for i, step in enumerate(others, start=2):
        site.add(step, f"Step {i} to the door", parent=first)
    core = plain(_below_the_landing(), cement, (0, 0, -1))
    site.add(core, "Core of the steps", seen="invented", parent=first)
    # A file that has only lines comes first, because the areas of a thing are put on all at once.
    _mark(site, [platform], ["front-platform-right", "front-platform"], {4: platform})
    _mark(site, [*steps, landing], ["front-steps-top", "front-steps"], {4: landing, 6: first})


def _mark(site: Site, things: list[Any], files: list[str], tops: dict[int, Any]) -> None:
    """Put the outlines of some files on the things. A mark without an entry of its own has that
    of the thing it lies on, and hangs below it."""
    own: dict[int, Any] = {}
    for name in files:
        for piece in marks.put(things, site.outlines(name), 0.02, stone.crack()):
            parent = tops.get(piece.entry)
            # The joints in the treads are one thing with those in the risers.
            if parent is None and piece.entry == 7:
                parent = own.get(7)
            own.setdefault(piece.entry, piece.thing)
            site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen, parent=parent)


def _platform() -> Shape:
    """Sections from the front to the back, one after the other from left to right."""
    x0, _, x1, y1 = volumes.PLATFORM
    ends = 0.015  # how round both ends are
    round_ends = [ends * share for share in (0.0, 0.08, 0.29, 0.62, 1.0)]
    places = [
        *(x0 + d for d in round_ends),
        *np.arange(-12.9, -11.75, 0.15),
        -11.72,
        -11.60,
        *np.arange(-11.45, 11.5, 0.15),
        11.60,
        11.72,
        *np.arange(11.85, 12.95, 0.15),
        *(x1 - d for d in reversed(round_ends)),
    ]
    step = volumes.PLATFORM_STEP
    before = [-1.25, -1.1, -0.95, -0.8, -0.65, -0.5, -0.4, -0.3, -0.25]
    slab = [step + y for y, _ in (*_SLAB_FOOT, *_SLAB_TOP)]
    behind = [*before, *slab, *np.arange(0.0, 4.6, 0.25), y1]
    wobble = np.random.default_rng(41).uniform(1 - _UNEVEN, 1 + _UNEVEN, len(places))

    def outline(x: float, wobble: float) -> list[Pair]:
        radius = wobble * float(np.interp(x, np.arange(-13, 14), _EDGE)) / 1000

        def drop(away: float, radius: float) -> float:
            return radius - float(np.sqrt(radius**2 - max(radius - away, 0.0) ** 2))

        def top(y: float) -> float:
            return volumes.platform_top(x, y) - end

        end = drop(min(x - x0, x1 - x), ends)
        edge = top(-1.28)
        rise = np.linspace(_BURIED, edge - radius, 12)
        front = [(float(_FRONT.at(x, z)) + end, float(z)) for z in rise]
        y = front[-1][0]
        around = [(y + drop(radius - r, radius), edge - r) for r in (0.62 * radius, 0.29 * radius)]
        around += [(y + 0.62 * radius, edge - 0.08 * radius), (y + radius, edge)]
        high = [top(float(b)) for b in behind]
        if x < -11.7:
            low, highest = top(step - 0.01), top(slab[-1])
            of_slab = [low + up for _, up in _SLAB_FOOT] + [highest - down for _, down in _SLAB_TOP]
            high[len(before) : len(before) + len(slab)] = of_slab
        return [*front, *around, *zip(map(float, behind), high, strict=True), (y1, _BURIED)]

    ways = dict(zip(places, wobble, strict=True))
    shape = along("Platform", [float(x) for x in places], lambda x: outline(x, float(ways[x])))
    # Both end faces lean in at the foot, the left one by 3 cm and the right one by 2 cm.
    x, y, z = shape.vertices.T
    lean = np.where(x < 0, 0.0032 * (0.95 - z), 0.0022 * (0.78 - z))
    return Shape(shape.name, np.stack([x * (1 - lean), y, z], axis=1), shape.faces)


class _Body(NamedTuple):
    """One piece of the stairs before it is an object, with what says where its edges are."""

    shape: Shape
    step: Step
    outline: list[Pair]
    soft: list[float]
    top: At


def _cast(body: _Body, number: int) -> Any:
    """An object of it. It has clouds of its own, and dirt under its upper edge."""
    thing = plain(body.shape, kit.Material.CEMENT, (0, 0, -1))
    x, y, z = np.array([v.co[:] for v in thing.data.vertices]).T
    away, radius = nearest(body.outline, x, y, np.array(body.soft))
    below = np.where(away < radius * 1.01, body.top(x, y) - z - radius, -0.05)
    dirt = np.interp(x, _DIRTY, body.step.dirt)
    for name, values in (
        (stone.CAST, np.full(len(x), number, float)),
        (stone.BELOW, below),
        (stone.DIRT, dirt),
    ):
        attributes.write(thing.data, name, "FLOAT", "POINT", values)
    return thing


def _step(number: int) -> _Body:
    step = _STEPS[number]
    riser = _around((*_STEPS, _LANDING)[number + 1])

    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        # The lowest tread rises at the right side with the ground.
        behind = np.clip(y - _front(step, x), 0, 0.35)
        high = np.interp(x, *_columns(step.tread)) + step.rises * (behind - 0.17)
        if number == 0:
            side = np.clip((x - 4.45) / 0.1, 0, 1)
            high = high + side * np.interp(y, (-3.7, -3.4, -2.6, -1.8), (0, 0.009, 0.051, 0.082))
        away, _ = nearest(riser, x, y, np.zeros(len(riser)))
        return high + _FILLET - np.sqrt(_FILLET**2 - np.maximum(_FILLET - away, 0) ** 2)

    outline = _around(step)
    soft = _worn(step, outline, 60 + number)
    shape = floor(
        f"Step {number + 1}",
        outline,
        top,
        _UNDER[number],
        [riser],
        soft=soft,
        lines=[inset(riser, -_FILLET * share) for share in (0.08, 0.29, 0.62, 1.0, 2.5)],
    )
    return _Body(shape, step, outline, soft, top)


def _landing() -> _Body:
    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        front = np.interp(x, *_columns(_LANDING.tread))
        back = np.array([volumes.platform_top(a, -1.28) for a in x])
        return front + (back - front) * np.clip((y + 2.2) / 0.855, 0, 1) - 0.001 * (y > -1.344)

    outline = _around(_LANDING, back=-1.338)
    soft = _worn(_LANDING, outline, 65)
    return _Body(floor("Landing", outline, top, 0.60, soft=soft), _LANDING, outline, soft, top)


def _below_the_landing() -> Shape:
    """The steps go on below it, where nobody sees them."""
    outline = _around(_LANDING, inwards=0.02)
    return floor("Core", outline, lambda x, _: np.full(len(x), 0.815), -0.03, cell=1.0)


def _worn(step: Step, outline: list[Pair], seed: int) -> list[float]:
    """How round its upper edge is at each corner of its outline, in metres."""
    x = np.array(outline)[:, 0]
    chance = np.random.default_rng(seed)
    radii = np.interp(x, _EDGES, step.edge) * chance.uniform(1 - _UNEVEN, 1 + _UNEVEN, len(x))
    for at in chance.uniform(x.min() + 0.4, x.max() - 0.4, _CHIPS):
        wide, deep = chance.uniform(0.03, 0.07), chance.uniform(4, 9)
        radii += deep * np.clip(1 - ((x - at) / wide) ** 2, 0, 1)
    return [float(radius) for radius in np.maximum(radii, 4) / 1000]


def _around(step: Step, inwards: float = 0.0, back: float = -1.30) -> list[Pair]:
    """Its outline as seen from above, against the clock, from the platform and back to it."""
    (left, left_rise), (right, right_rise) = step.left, step.right
    middles, corners = [], []
    for x, turn, radius, start in (
        (left + inwards, 1, step.corners[0], 180),
        (right - inwards, -1, step.corners[1], 270),
    ):
        radius = max(radius - inwards, 0.05)
        middle = x + turn * radius
        y = float(_front(step, np.array([middle]))[0]) + inwards + radius
        angles = np.radians(np.linspace(start, start + 90, 13))
        middles.append(middle)
        corners.append(np.column_stack([np.cos(angles), np.sin(angles)]) * radius + (middle, y))
    across = _between(*middles)
    front = np.column_stack([across, _front(step, across) + inwards])
    sides = [
        np.column_stack([np.full(count, x), np.linspace(*ends, count)])
        for (x, y), is_left in ((corners[0][0], True), (corners[1][-1], False))
        for ends in [(back, y) if is_left else (y, back)]
        for count in [len(_between(*ends)) + 2]
    ]
    points = np.concatenate([sides[0][:-1], corners[0], front, corners[1], sides[1][1:]])
    x, y = points.T
    x = x + np.where(x < 0, left_rise, right_rise) * (y + 2)
    return [(float(a), float(b)) for a, b in zip(x, y, strict=True)]


def _front(step: Step, x: np.ndarray) -> np.ndarray:
    """Where the riser lies along y, on a smooth line through the measured places."""
    return curve(np.clip(x, _ACROSS[0], _ACROSS[-1]), _ACROSS, np.array(step.front) / 1000)


def _between(start: float, end: float) -> np.ndarray:
    """Places between both, about `_POINTS` apart, without the ends."""
    return np.linspace(start, end, round(abs(end - start) / _POINTS) + 1)[1:-1]


def _columns(pairs: tuple[Pair, ...]) -> tuple[list[float], list[float]]:
    return [a for a, _ in pairs], [b for _, b in pairs]
