"""The platform along the front and the steps to the door. Runs in Blender only.

Entries 4 and 6 of the parts list.
"""

from typing import NamedTuple

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.front.bodies import along, floor, plain
from rebuild.church.front.faces import Face
from rebuild.church.kit.objects import joined, made
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

type Pair = tuple[float, float]

_BURIED = 0.03  # the platform ends here, below the ground, which lies between 0.09 and 0.26
_SOFT = 0.008  # the radius of the edges of the steps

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


class Step(NamedTuple):
    """A riser with round corners and the tread behind it."""

    front: tuple[float, float]  # y of the riser at x 0, and how much it changes for each metre
    left: tuple[float, float]  # x of the side at y -2, and how much it changes for each metre
    right: tuple[float, float]
    corners: tuple[float, float]  # the radius of the left and of the right one
    tread: tuple[tuple[float, float], ...]  # how high it is along x, 17 cm behind the riser


_STEPS = (
    Step((-4.003, -0.0038), (-4.957, 0), (4.892, 0), (0.24, 0.30), (
        (-4.95, 0.220), (-4.3, 0.219), (-3.0, 0.190), (-2.2, 0.172), (-0.6, 0.154), (0.2, 0.144),
        (1.0, 0.133), (1.8, 0.115), (2.6, 0.102), (3.4, 0.093), (4.2, 0.087), (4.9, 0.088),
    )),
    Step((-3.651, -0.0052), (-4.602, 0), (4.515, 0), (0.27, 0.30), (
        (-4.6, 0.375), (-4.2, 0.361), (-3.5, 0.344), (-2.7, 0.335), (-1.9, 0.317), (-1.1, 0.303),
        (-0.3, 0.288), (0.5, 0.276), (1.3, 0.267), (2.1, 0.254), (2.9, 0.245), (3.7, 0.237),
        (4.5, 0.240),
    )),
    Step((-3.305, -0.0029), (-4.247, 0), (4.169, 0), (0.36, 0.32), (
        (-4.25, 0.515), (-3.9, 0.500), (-3.1, 0.490), (-2.3, 0.476), (-1.5, 0.465), (-0.7, 0.453),
        (0.1, 0.442), (0.9, 0.433), (1.7, 0.419), (2.5, 0.405), (3.3, 0.393), (4.17, 0.400),
    )),
    Step((-2.951, -0.0028), (-3.898, 0), (3.814, 0), (0.30, 0.26), (
        (-3.9, 0.630), (-3.5, 0.620), (-2.8, 0.607), (-2.0, 0.600), (-1.2, 0.593), (-0.7, 0.584),
        (-0.2, 0.578), (0.4, 0.566), (1.2, 0.555), (2.0, 0.540), (2.8, 0.530), (3.81, 0.543),
    )),
    Step((-2.596, -0.0040), (-3.543, 0), (3.460, 0), (0.28, 0.31), (
        (-3.54, 0.770), (-3.2, 0.756), (-2.4, 0.750), (-1.6, 0.748), (-0.8, 0.740), (0.0, 0.730),
        (0.8, 0.725), (1.6, 0.710), (2.4, 0.703), (3.46, 0.715),
    )),
)  # fmt: skip
# The last riser is the front of the landing. Its top rises to the platform.
_LANDING = Step((-2.251, -0.0056), (-3.189, -0.0245), (3.103, 0.037), (0.24, 0.26), (
    (-3.0, 0.871), (-2.5, 0.869), (-1.5, 0.868), (-1.0, 0.868), (-0.5, 0.865), (0.0, 0.861),
    (0.5, 0.856), (1.0, 0.851), (1.5, 0.846), (2.0, 0.840), (2.5, 0.836), (3.0, 0.827),
))  # fmt: skip


def build(site: Site) -> None:
    cement = kit.Material.CEMENT
    platform = made(_platform(), cement)
    site.add(platform, "Platform", entry=4, seen="seen")
    down = (0, 0, -1)
    site.add(plain(_landing(), cement, down), "Landing before the door", entry=4, seen="seen")
    steps = [_step(i) for i in range(len(_STEPS))]
    steps = joined("Steps", [*steps, _below_the_landing()])
    site.add(plain(steps, cement, down), "Steps to the door", entry=6, seen="seen")


def _platform() -> Shape:
    """Sections from the front to the back, one after the other from left to right."""
    x0, _, x1, y1 = volumes.PLATFORM
    radius = 0.015
    round_ends = [radius * share for share in (0.0, 0.08, 0.29, 0.62, 1.0)]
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
    behind = [-1.25, -1.1, -0.95, -0.8, -0.65, -0.5, -0.4, -0.3, -0.25, step - 0.003]
    behind += [step, step + 0.003, step + 0.011, -0.15, *np.arange(0.0, 4.6, 0.25), y1]

    def outline(x: float) -> list[Pair]:
        def drop(away: float) -> float:
            return radius - float(np.sqrt(radius**2 - max(radius - away, 0.0) ** 2))

        def top(y: float) -> float:
            high = volumes.platform_top(x, y)
            if x < -11.7 and step <= y < step + 0.01:  # the edge of the higher strip
                low = volumes.platform_top(x, step - 0.01)
                high = low + (high - low) * (0.0 if y == step else 0.93)
            return high - end

        end = drop(min(x - x0, x1 - x))
        edge = top(-1.28)
        rise = np.linspace(_BURIED, edge - radius, 12)
        front = [(float(_FRONT.at(x, z)) + end, float(z)) for z in rise]
        y = front[-1][0]
        around = [(y + drop(radius - r), edge - r) for r in (0.62 * radius, 0.29 * radius)]
        around += [(y + 0.62 * radius, edge - 0.08 * radius), (y + radius, edge)]
        return [*front, *around, *((float(b), top(b)) for b in behind), (y1, _BURIED)]

    shape = along("Platform", [float(x) for x in places], outline)
    # Both end faces lean in at the foot, the left one by 3 cm and the right one by 2 cm.
    x, y, z = shape.vertices.T
    lean = np.where(x < 0, 0.0032 * (0.95 - z), 0.0022 * (0.78 - z))
    return Shape(shape.name, np.stack([x * (1 - lean), y, z], axis=1), shape.faces)


def _step(number: int) -> Shape:
    step = _STEPS[number]
    following = (*_STEPS, _LANDING)[number + 1]

    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        # Rain runs off to the front. The lowest tread rises at the right side with the ground.
        behind = np.clip(y - step.front[0] - step.front[1] * x, 0, 0.35)
        high = np.interp(x, *_columns(step.tread)) + 0.015 * (behind - 0.17)
        if number == 0:
            side = np.clip((x - 4.45) / 0.1, 0, 1)
            high = high + side * np.interp(y, (-3.7, -3.4, -2.6, -1.8), (0, 0.009, 0.051, 0.082))
        return high

    return floor(
        f"Step {number + 1}",
        _around(step),
        top,
        -0.050 + 0.003 * number,
        [_around(following, inwards=0.04, back=-1.0)],
        soft=_SOFT,
    )


def _landing() -> Shape:
    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        front = np.interp(x, *_columns(_LANDING.tread))
        back = np.array([volumes.platform_top(a, -1.28) for a in x])
        return front + (back - front) * np.clip((y + 2.2) / 0.855, 0, 1) - 0.001 * (y > -1.344)

    return floor("Landing", _around(_LANDING, back=-1.338), top, 0.60, soft=_SOFT)


def _below_the_landing() -> Shape:
    """The steps go on below it, where nobody sees them."""
    outline = _around(_LANDING, inwards=0.02)
    return floor("Core", outline, lambda x, _: np.full(len(x), 0.815), -0.03, cell=1.0)


def _around(step: Step, inwards: float = 0.0, back: float = -1.30) -> list[Pair]:
    """Its outline as seen from above, against the clock, from the platform and back to it."""
    (y0, rise), (left, left_rise), (right, right_rise) = step.front, step.left, step.right
    points = []
    for x, turn, radius, start in (
        (left + inwards, 1, step.corners[0], 180),
        (right - inwards, -1, step.corners[1], 270),
    ):
        radius = max(radius - inwards, 0.05)
        middle = x + turn * radius
        y = y0 + rise * middle + inwards + radius
        for angle in np.radians(np.linspace(start, start + 90, 13)):
            points.append((middle + radius * np.cos(angle), y + radius * np.sin(angle)))
    points = [(points[0][0], back), *points, (points[-1][0], back)]
    lean = [left_rise * (y + 2) if x < 0 else right_rise * (y + 2) for x, y in points]
    return [(float(x + by), float(y)) for (x, y), by in zip(points, lean, strict=True)]


def _columns(pairs: tuple[Pair, ...]) -> tuple[list[float], list[float]]:
    return [a for a, _ in pairs], [b for _, b in pairs]
