"""Grass that stands up on the lawns and in the joints of the paving, and the weeds at the walls.

Runs in Blender only. The scan shows where grass grows, but no blade of it: its points lie on blades
and between them. So each blade is invented, one triangle for each, and all of a lawn are one part
whose mean surface is the soil. The checks measure that, and a lawn that is too low stays too low.
The weeds (164) are seen and are measured as they are.
"""

from collections.abc import Callable, Sequence
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils.bvhtree import BVHTree  # pyright: ignore[reportMissingImports]

from rebuild.church.kit import borders, ground
from rebuild.church.surroundings import plan
from rebuild.church.surroundings.lying import Level, corners
from rebuild.for_blender import attributes, mean
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

type Cover = Callable[[np.ndarray], np.ndarray]  # what cover.at says of places
type Clump = tuple[float, float, float, float, float, int, float]
type Triangles = tuple[np.ndarray, np.ndarray]  # n x 3 x 3, and the colour of each

_TUFTS = 560  # on a square metre of thick grass
_HIGH = (0.016, 0.040)  # metres: the blades of poor and of thick grass
_WIDE = (0.0030, 0.0058)
# The film cameras that look at a lawn, x and y. From this near to this far from the nearest one the
# blades become fewer and wider: at 25 m a blade is not a pixel wide, and each one costs room.
_SEEN_FROM = ((26.0, 34.0), (-26.0, 34.0), (27.0, 66.0), (-27.0, 64.0))
_FROM, _TO, _FEWER, _WIDER = 9.0, 25.0, 0.62, 1.0
_ABOVE = 10.0  # metres: higher than any soil
_SUNK = 0.012  # how deep a blade stands in the soil, whose faces are flat between its corners
_CLEAR = 0.05  # metres to the border of a lawn, and to the edge of the ground
_AROUND = 0.12  # metres: how far the mean surface goes around a tuft that stands alone
# Half a millimetre. Places on such steps take a third of the room in the church's file.
_STEP = 2.0**-11
_TINTS = 32  # and so many tones do for the blades

# Grass in the joints: x, y, how far it reaches along x and along y, and how many tufts. Seen from
# above as green between the stones, and in the points as 3 to 5 cm above them.
JOINTS_LEFT = (
    (-13.75, 38.6, 0.30, 0.9, 45), (-13.95, 40.3, 0.22, 0.35, 70), (-13.7, 41.6, 0.35, 0.8, 55),
    (-13.45, 43.2, 0.35, 0.7, 60), (-13.35, 44.7, 0.25, 0.7, 60), (-13.75, 46.2, 0.4, 0.35, 50),
    (-13.3, 41.4, 0.1, 0.1, 8), (-12.9, 42.1, 0.1, 0.12, 8), (-12.95, 43.0, 0.12, 0.1, 9),
    (-12.35, 42.85, 0.1, 0.08, 7), (-15.2, 47.8, 0.35, 0.35, 45), (-14.3, 47.2, 0.5, 0.25, 30),
)  # fmt: skip
JOINTS_RIGHT = (
    (13.15, 10.5, 0.16, 0.45, 26), (12.45, 11.14, 0.16, 0.04, 12), (13.15, 11.6, 0.12, 0.3, 8),
    (13.6, 45.6, 0.25, 0.9, 25),
)  # fmt: skip
JOINTS_BEFORE = (
    (16.4, -4.95, 0.12, 0.1, 9), (16.2, -5.55, 0.1, 0.12, 8), (16.3, -6.95, 0.14, 0.1, 10),
)  # fmt: skip

# The weeds. Each clump: the x, y and z of its foot, how far it spreads, how high it is, how many
# leaves it has, and their colour, 0 dry to 1 green.
WEEDS: tuple[tuple[str, tuple[Clump, ...]], ...] = (
    ("Weeds along the platform on the left", (
        (-11.38, -1.39, 0.235, 0.09, 0.08, 16, 0.45), (-11.24, -1.38, 0.235, 0.05, 0.05, 9, 0.35),
        (-10.98, -1.38, 0.235, 0.04, 0.045, 7, 0.6), (-9.86, -1.38, 0.23, 0.05, 0.03, 7, 0.6),
        (-9.35, -1.39, 0.225, 0.06, 0.05, 10, 0.75), (-9.14, -1.39, 0.225, 0.05, 0.05, 9, 0.6),
        (-8.88, -1.39, 0.225, 0.10, 0.05, 15, 0.5), (-8.62, -1.39, 0.225, 0.07, 0.05, 10, 0.55),
        (-8.42, -1.39, 0.22, 0.10, 0.09, 20, 0.6), (-8.28, -1.39, 0.22, 0.05, 0.06, 9, 0.8),
        (-7.86, -1.39, 0.215, 0.09, 0.08, 16, 0.35), (-7.72, -1.39, 0.215, 0.05, 0.05, 8, 0.4),
        (-7.48, -1.38, 0.215, 0.10, 0.04, 12, 0.65), (-7.23, -1.39, 0.21, 0.05, 0.095, 12, 0.6),
        (-7.02, -1.42, 0.21, 0.14, 0.035, 16, 0.6), (-6.90, -1.62, 0.20, 0.14, 0.03, 18, 0.45),
        (-6.70, -1.39, 0.205, 0.05, 0.07, 11, 0.2), (-6.60, -1.38, 0.205, 0.05, 0.05, 8, 0.45),
        (-6.02, -1.38, 0.20, 0.06, 0.035, 8, 0.5),
    )),
    ("Weeds at the end of the ramp", (
        (11.945, 11.27, 0.708, 0.10, 0.11, 24, 0.35), (11.945, 11.39, 0.710, 0.09, 0.15, 24, 0.5),
        (11.945, 11.45, 0.711, 0.08, 0.16, 20, 0.6), (11.945, 11.56, 0.712, 0.07, 0.10, 16, 0.4),
        (12.50, 11.14, 0.660, 0.07, 0.03, 12, 0.6), (12.58, 11.12, 0.655, 0.05, 0.03, 8, 0.65),
    )),
)  # fmt: skip
# At the foot of the right wall stand a tuft and, beside the front door, a tall plant, a small one
# and a bush. Of the tall and the small one each leaf was measured: how high it leaves the stem, the
# y and z where it bends and where it ends, and how far its end stands out from the wall. Of the
# others the scan shows where they are, how wide and how high.
TUFT: Clump = (10.822, 18.45, 1.232, 0.06, 0.08, 26, 0.75)
LEAVES = (
    ((10.916, 9.572, 1.215), (10.918, 9.582, 1.800), 0.60, (
        (1.750, 9.628, 1.774, 9.661, 1.759, 0.03),
        (1.719, 9.636, 1.739, 9.672, 1.678, 0.075),
        (1.683, 9.619, 1.700, 9.633, 1.667, 0.05),
        (1.639, 9.611, 1.650, 9.628, 1.637, 0.035),
        (1.592, 9.631, 1.622, 9.661, 1.578, 0.065),
        (1.550, 9.613, 1.570, 9.624, 1.528, 0.045),
        (1.489, 9.622, 1.519, 9.650, 1.472, 0.05),
        (1.783, 9.561, 1.794, 9.553, 1.763, 0.02),
        (1.711, 9.531, 1.744, 9.483, 1.706, 0.03),
        (1.689, 9.520, 1.706, 9.472, 1.667, 0.04),
        (1.650, 9.539, 1.659, 9.522, 1.622, 0.03),
        (1.589, 9.542, 1.603, 9.533, 1.559, 0.045),
        (1.572, 9.531, 1.572, 9.506, 1.533, 0.03),
        (1.494, 9.533, 1.514, 9.500, 1.478, 0.035),
        (1.530, 9.550, 1.550, 9.522, 1.528, 0.03),
        (1.665, 9.600, 1.690, 9.602, 1.660, 0.065),
        (1.789, 9.591, 1.817, 9.606, 1.800, 0.02),
        (1.794, 9.576, 1.822, 9.567, 1.808, 0.012),
    )),
    ((10.908, 9.325, 1.240), (10.909, 9.348, 1.372), 0.72, (
        (1.344, 9.372, 1.378, 9.398, 1.368, 0.01),
        (1.328, 9.311, 1.348, 9.278, 1.326, 0.01),
        (1.317, 9.356, 1.328, 9.378, 1.314, 0.01),
        (1.348, 9.331, 1.374, 9.350, 1.379, 0.01),
        (1.338, 9.332, 1.352, 9.318, 1.322, 0.0),
        (1.330, 9.348, 1.343, 9.357, 1.320, 0.0),
    )),
    ((10.960, 9.815, 1.205), (10.972, 9.806, 1.515), 0.50, (
        (1.505, 9.840, 1.528, 9.867, 1.503, 0.025), (1.500, 9.820, 1.525, 9.845, 1.512, 0.015),
        (1.461, 9.778, 1.490, 9.748, 1.472, -0.025), (1.462, 9.785, 1.478, 9.760, 1.460, -0.01),
        (1.420, 9.790, 1.436, 9.765, 1.425, -0.02), (1.425, 9.830, 1.452, 9.853, 1.440, -0.015),
        (1.370, 9.790, 1.400, 9.785, 1.380, 0.08), (1.375, 9.775, 1.395, 9.755, 1.388, 0.03),
    )),
)  # fmt: skip
# Of the bush below each stem: its foot and its top, from which share of its length on it has
# leaves, how many, how long they are, and its colour.
BUSH = (
    ((10.950, 9.800, 1.205), (10.955, 9.752, 1.305), 0.3, 18, 0.035, 0.45),
    ((10.950, 9.790, 1.205), (10.935, 9.775, 1.290), 0.3, 12, 0.032, 0.5),
    ((10.990, 9.840, 1.205), (11.045, 9.855, 1.295), 0.2, 20, 0.036, 0.5),
    ((10.990, 9.840, 1.205), (11.030, 9.825, 1.280), 0.2, 16, 0.034, 0.4),
    ((10.990, 9.845, 1.205), (11.070, 9.865, 1.265), 0.4, 14, 0.032, 0.45),
    ((10.990, 9.850, 1.205), (11.055, 9.885, 1.375), 0.6, 13, 0.036, 0.55),
    ((10.980, 9.850, 1.205), (11.030, 9.930, 1.320), 0.5, 9, 0.034, 0.5),
)


def on(
    lawn: Any, line: Sequence[plan.Pair], cover: Cover, seed: int,
    without: Sequence[tuple[float, float, float, float]] = (),
) -> Any:  # fmt: skip
    """The blades of a lawn. `line` is its whole outline, and `without` what stands on it."""
    random = np.random.default_rng(seed)
    around = np.array(line, float)
    low, high = around.min(axis=0), around.max(axis=0)
    places = random.uniform(low, high, (int(_TUFTS * np.prod(high - low)), 2))
    is_used = random.random(len(places)) > _FEWER * _far(places)
    is_used &= borders.is_within(around, np.roll(around, -1, axis=0), places)
    places = places[is_used]
    found = cover(places)
    # The better it grows, the more tufts there are, and the higher they are.
    grows = np.clip((found[:, 0] + 0.72) / 1.35, 0, 1)
    some = random.random(len(places)) < grows**1.2
    places, found, grows = places[some], found[some], grows[some]
    inside = plan.away(places, [*line, line[0]]) > _CLEAR
    for x0, y0, x1, y1 in without:
        x, y = places.T
        inside &= (x < x0) | (x > x1) | (y < y0) | (y > y1)
    stands = _stands_on(lawn, places)
    inside &= np.isfinite(stands[:, 0])
    places, found, grows, stands = places[inside], found[inside], grows[inside], stands[inside]
    tint = 0.36 + 0.55 * found[:, 1] + random.normal(0, 0.12, len(places))
    thing = _tufts(places, stands, grows, tint, random)
    mean.state(thing, _sheet(lawn))
    return thing


def in_joints(spots: Sequence[tuple[float, ...]], level: Level, seed: int) -> Any:
    random = np.random.default_rng(seed)
    places = np.concatenate(
        [
            (x, y) + np.clip(random.normal(0, 0.55, (int(count), 2)), -1.3, 1.3) * (wide, deep)
            for x, y, wide, deep, count in spots
        ]
    )
    grows = random.uniform(0.15, 0.75, len(places))
    flat = np.column_stack([level(places), np.zeros((len(places), 2))])
    thing = _tufts(places, flat, grows, random.uniform(0.35, 0.85, len(places)), random)
    square = _AROUND * np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    squares = (places[:, None] + square).reshape(-1, 2)
    faces = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(places))]
    mean.state(thing, Shape("Mean", np.column_stack([squares, level(squares)]), faces))
    return thing


def weeds(site: Site) -> None:
    for number, (name, clumps) in enumerate(WEEDS):
        random = np.random.default_rng(60 + number)
        site.add(_leaves(*_clumps(clumps, random), random), name, entry=164, seen="seen")
    random = np.random.default_rng(70)
    parts = [_clumps([TUFT], random), _plants(random), _bush(random)]
    triangles, tint = (np.concatenate(each) for each in zip(*parts, strict=True))
    name = "Weeds at the foot of the right wall"
    site.add(_leaves(triangles, tint, random), name, entry=164, seen="seen")


def _clumps(clumps: Sequence[Clump], random: Any) -> Triangles:
    feet, tips, wide, tint = [], [], [], []
    for x, y, z, spread, high, count, green in clumps:
        turn, away = random.uniform(0, 2 * np.pi, count), np.sqrt(random.random(count))
        way = np.column_stack([np.cos(turn), np.sin(turn)])
        # They stand against a wall, so nothing of them reaches behind their foot.
        towards = -1.0 if abs(y) < 2 else 1.0
        across = 1 if abs(y) < 2 else 0
        way[:, across] = towards * np.abs(way[:, across]) * 0.6
        foot = np.array([x, y]) + 0.35 * spread * away[:, None] * way
        tip = foot + (0.35 + 0.65 * random.random(count))[:, None] * spread * way
        up = high * random.uniform(0.45, 1.0, count)
        feet.append(np.column_stack([foot, np.full(count, z - _SUNK)]))
        tips.append(np.column_stack([tip, z + up]))
        wide.append(0.004 + 0.09 * up)
        tint.append(green + random.normal(0, 0.12, count))
    upright = _upright(np.concatenate(feet), np.concatenate(tips), np.concatenate(wide), random)
    return upright, np.concatenate(tint)


def _plants(random: Any) -> Triangles:
    """The plants whose leaves were measured. They hang from their stem in a curve."""
    faces, tint = [], []
    for foot, top, green, leaves in LEAVES:
        low, high = np.array(foot), np.array(top)
        faces += _stem(low, high)
        tint += [0.3] * (len(faces) - len(tint))
        for z, bend_y, bend_z, tip_y, tip_z, out in leaves:
            at = low + (z - low[2]) / (high[2] - low[2]) * (high - low)
            bend = np.array([at[0] + 0.8 * out, bend_y, bend_z])
            tip = np.array([at[0] + out, tip_y, tip_z])
            faces += _leaf(at, bend, tip, 0.0075)
            tint += [green + random.normal(0, 0.1)] * (len(faces) - len(tint))
    return np.array(faces), np.array(tint)


def _bush(random: Any) -> Triangles:
    """Its leaves stand around its stems on all sides, but not in the wall."""
    faces, tint = [], []
    for foot, top, start, count, long, green in BUSH:
        low, high = np.array(foot), np.array(top)
        faces += _stem(low, high)
        tint += [0.3] * (len(faces) - len(tint))
        for number in range(count):
            share = start + (1 - start) * (number + random.random()) / count
            at = low + share * (high - low)
            turn = random.uniform(0, 2 * np.pi)
            much = long * random.uniform(0.6, 1.1)
            out = np.array([np.cos(turn), np.sin(turn), 0.0]) * much
            out[0] = max(out[0], 10.918 - at[0])
            up = np.array([0, 0, much * random.uniform(0.2, 0.7)])
            faces += _leaf(at, at + 0.55 * out + up, at + out + 0.4 * up, 0.17 * much)
            tint += [green + random.normal(0, 0.12)] * (len(faces) - len(tint))
    return np.array(faces), np.array(tint)


def _stem(foot: np.ndarray, top: np.ndarray) -> list[np.ndarray]:
    """Two strips across each other, thinner towards their top."""
    faces = []
    for side in np.array([(0.0, 0.003, 0.0), (0.003, 0.0, 0.0)]):
        thin = 0.4 * side
        faces += [np.stack([foot - side, foot + side, top + thin])]
        faces += [np.stack([foot - side, top + thin, top - thin])]
    return faces


def _leaf(at: np.ndarray, bend: np.ndarray, tip: np.ndarray, half: float) -> list[np.ndarray]:
    """It leaves the stem, bends towards one point and ends at another. Its middle is widest."""
    share = np.array([0.0, 0.3, 0.65])[:, None]
    line = (1 - share) ** 2 * at + 2 * share * (1 - share) * bend + share**2 * tip
    across = np.cross(tip - at, (0.0, 0.0, 1.0))
    across = across / np.linalg.norm(across) * 0.6 + np.array([0.0, 0.0, 0.8])
    one, other = (line + way * half * across * np.array([[0.2], [1.0], [0.8]]) for way in (-1, 1))
    pairs = ((0, 1), (1, 2))
    faces = [np.stack([one[a], other[a], other[b]]) for a, b in pairs]
    faces += [np.stack([one[a], other[b], one[b]]) for a, b in pairs]
    return [*faces, np.stack([one[2], other[2], tip])]


def _stands_on(lawn: Any, places: np.ndarray) -> np.ndarray:
    """How high the soil as it is built lies below each place, and how it slopes along x and y."""
    result = np.full((len(places), 3), np.nan)
    tree = BVHTree.FromPolygons(
        corners(lawn).tolist(), [tuple(face.vertices) for face in lawn.data.polygons]
    )
    for number, (x, y) in enumerate(places.tolist()):
        at, normal, _, _ = tree.ray_cast((x, y, _ABOVE), (0, 0, -1))
        if at is not None:
            result[number] = at.z, -normal.x / normal.z, -normal.y / normal.z
    return result


def _tufts(
    places: np.ndarray, stands: np.ndarray, grows: np.ndarray, tint: np.ndarray, random: Any
) -> Any:
    """Tufts of 4 to 11 blades, which stand in the ground as it slopes there."""
    count = (4 + 7 * grows * random.uniform(0.6, 1, len(places))).astype(int)
    tuft = np.repeat(np.arange(len(places)), count)
    total = len(tuft)
    turn = random.uniform(0, 2 * np.pi, total)
    way = np.column_stack([np.cos(turn), np.sin(turn)])
    spread = random.uniform(0.012, 0.034, len(places))[tuft]
    foot = spread[:, None] * np.sqrt(random.random(total))[:, None] * way
    low, high = _HIGH
    up = (low + (high - low) * grows[tuft]) * random.uniform(0.5, 1.0, total)
    bent = way + 0.7 * random.normal(0, 0.5, (total, 2))
    tip = foot + (up * random.uniform(0.15, 0.75, total))[:, None] * bent
    ground_at = stands[tuft, 0] + (foot * stands[tuft, 1:]).sum(axis=1)
    feet = np.column_stack([places[tuft] + foot, ground_at - _SUNK])
    tips = np.column_stack([places[tuft] + tip, ground_at + up])
    # What would lean out over the edge stands upright.
    leans_out = plan.to_edge(tips[:, :2])[2] < 0.01
    leans_out |= plan.is_outside(tips[:, :2])
    tips[leans_out, :2] = feet[leans_out, :2]
    colour = np.clip(tint[tuft] + random.normal(0, 0.14, total), 0, 1)
    wide = random.uniform(*_WIDE, total) * (1 + _WIDER * _far(places))[tuft]
    return _blades(feet, tips, wide, colour, random)


def _far(places: np.ndarray) -> np.ndarray:
    """0 near a film camera and 1 far from all of them."""
    away = np.min([np.hypot(*(places - camera).T) for camera in _SEEN_FROM], axis=0)
    return np.clip((away - _FROM) / (_TO - _FROM), 0, 1)


def _blades(
    feet: np.ndarray, tips: np.ndarray, wide: np.ndarray, tint: np.ndarray, random: Any
) -> Any:
    """One triangle for each blade."""
    return _leaves(_upright(feet, tips, wide, random), tint, random)


def _upright(feet: np.ndarray, tips: np.ndarray, wide: np.ndarray, random: Any) -> np.ndarray:
    count = len(feet)
    turn = random.uniform(0, np.pi, count)
    half = np.column_stack([np.cos(turn), np.sin(turn), np.zeros(count)]) * wide[:, None] / 2
    return np.stack([feet - half, feet + half, tips], axis=1)


def _leaves(triangles: np.ndarray, tint: np.ndarray, random: Any) -> Any:
    """Triangles that share no corner, each with its colour."""
    count = len(triangles)
    places = np.round(triangles.reshape(-1, 3) / _STEP) * _STEP
    mesh = bpy.data.meshes.new("Blades")
    mesh.vertices.add(len(places))
    mesh.vertices.foreach_set("co", places.astype(np.float32).ravel())
    mesh.loops.add(len(places))
    mesh.loops.foreach_set("vertex_index", np.arange(len(places), dtype=np.int32))
    mesh.polygons.add(count)
    mesh.polygons.foreach_set("loop_start", np.arange(0, len(places), 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    for name, share in ((ground.TINT, np.clip(tint, 0, 1)), (ground.SHADE, random.random(count))):
        attributes.write(mesh, name, "FLOAT", "FACE", np.round(share * _TINTS) / _TINTS)
    mesh.materials.append(ground.blades())
    thing = bpy.data.objects.new("Blades", mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def _sheet(thing: Any) -> Shape:
    """The faces of a sheet as they are built."""
    mesh = thing.data
    mesh.calc_loop_triangles()
    triangles = np.empty(3 * len(mesh.loop_triangles), np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles)
    faces = [tuple(face) for face in triangles.reshape(-1, 3).tolist()]
    return Shape("Mean", corners(thing), faces)
