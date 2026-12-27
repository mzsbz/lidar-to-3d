"""Zones, shared dimensions and rough shapes of the church, in metres of the frame.

x to the right when one faces the front, y to the back, z up. Every number was measured in the scan,
in a view or in a section. Later scripts take the shared dimensions from here, so that a wall and
its window agree on where they meet.
"""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from rebuild.views import Axis
from rebuild.volumes import Shape, box, extruded

Outline = Sequence[tuple[float, float]]


class Ends(NamedTuple):
    """One measure of the front at its left and at its right end, beside the towers."""

    left: float
    right: float


class Leaning(NamedTuple):
    """Where a face that leans lies along y: at two heights, at its left and at its right end."""

    heights: tuple[float, float]
    left: tuple[float, float]
    right: tuple[float, float]


# --- shared dimensions

# The wall between the towers. It is uneven, and only its ends are shared: front/wall.py has the
# rest. The inner side of the left shaft is between -7.20 and -7.23. The right shaft leans away from
# the wall: its side is at 7.20 at 3 m and at 7.36 below the cornice.
FRONT = Leaning((2.3, 11.0), left=(0.061, -0.003), right=(0.021, -0.012))
FRONT_EDGE = 7.2  # half its width
FRONT_REACH = 7.45  # what belongs to the front ends here, inside the towers
BAND_TOP = Ends(2.235, 2.078)  # the upper edge of the blue band, 20 cm before the plinths
PLINTH_SIDE = Ends(-7.025, 7.01)  # the inner sides of the towers' plinths, where it ends

# The narrow moulding and the large cornice run on over the towers with the same profile: how far
# it stands out from the wall, and how high it is above its lower edge. Then the height of that
# edge over the front, as x and z. The left tower has the cornice's at 11.140 all along. On the
# right one it falls on, from 11.001 at x 7.5 to 10.939 at 11.7. The narrow moulding is at 10.401
# there, and falls from 10.259 to 10.200.
STRING_PROFILE = (
    (0.0, 0.0), (0.010, 0.008), (0.020, 0.012), (0.024, 0.022), (0.025, 0.034), (0.045, 0.042),
    (0.060, 0.052), (0.072, 0.068), (0.078, 0.088), (0.078, 0.105),
)  # fmt: skip
STRING_RUN = (
    (-7.2, 10.428), (-5.4, 10.413), (-3.6, 10.380), (-1.2, 10.358), (0.6, 10.336), (3.0, 10.323),
    (5.4, 10.309), (7.2, 10.284),
)  # fmt: skip
CORNICE_PROFILE = (
    (0.0, 0.0), (0.008, 0.007), (0.012, 0.017), (0.018, 0.027), (0.024, 0.037), (0.027, 0.055),
    (0.033, 0.072), (0.045, 0.085), (0.062, 0.095), (0.070, 0.103), (0.100, 0.105),
    (0.125, 0.117), (0.140, 0.131), (0.150, 0.150), (0.155, 0.170), (0.156, 0.193),
    (0.182, 0.195), (0.186, 0.205), (0.190, 0.222), (0.205, 0.234), (0.250, 0.232),
    (0.275, 0.228), (0.297, 0.221), (0.305, 0.225), (0.307, 0.235), (0.306, 0.335),
    (0.318, 0.342), (0.325, 0.357), (0.345, 0.367), (0.365, 0.380), (0.382, 0.403),
    (0.395, 0.423), (0.410, 0.429), (0.455, 0.434), (0.460, 0.440), (0.462, 0.475),
)  # fmt: skip
CORNICE_RUN = (
    (-7.2, 11.135), (-4.8, 11.117), (0.0, 11.077), (3.0, 11.056), (5.4, 11.030), (7.2, 11.020),
)  # fmt: skip

# The curved gable, beside the bell chambers. It has two faces: inside and outside of the arch.
GABLE_INSIDE = Ends(0.305, 0.287)  # below the moulding
GABLE_OUTSIDE = Ends(0.455, 0.434)  # above it, from 13.2 m on
GABLE_FOOT = Ends(0.225, 0.208)  # the low band at its foot
GABLE_FOOT_TOP = Ends(12.13, 12.03)
GABLE_MOULDING = Ends(12.89, 12.80)  # the upper edge of the moulding's nose
GABLE_BACK = 0.87  # the roof of the nave begins behind it. Half of its few points: 0.85 to 0.90
GABLE_TOP = 17.84  # under the cross
GABLE_REACH = Ends(-7.65, 7.80)  # it ends here, inside the bell chambers

PLATFORM = (-13.09, -1.36, 13.00, 4.70)  # x0, y0, x1, y1. All its sides lean in by some 3 cm
# The height of its top in millimetres, in front of the wall and the towers: at each x for each y.
_PLATFORM_X = (
    -12.9, -12, -11, -10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11,
    12, 12.9,
)  # fmt: skip
_PLATFORM_FRONT = {
    -1.28: (919, 921, 923, 923, 918, 910, 910, 904, 895, 891, 888, 883, 885, 876, 868, 858, 847,
            846, 834, 822, 813, 798, 779, 769, 758, 749, 745),
    -0.80: (934, 931, 930, 929, 921, 918, 911, 912, 904, 899, 898, 900, 901, 891, 881, 865, 855,
            854, 841, 834, 830, 812, 789, 773, 764, 755, 750),
    -0.30: (946, 941, 939, 940, 930, 928, 933, 931, 917, 910, 909, 914, 915, 907, 891, 874, 870,
            866, 853, 851, 851, 833, 803, 785, 779, 767, 761),
    -0.03: (956, 951, 949, 950, 940, 940, 948, 943, 924, 917, 922, 926, 927, 919, 904, 884, 873,
            871, 863, 861, 869, 848, 813, 795, 789, 777, 771),
}  # fmt: skip
# Beside the towers, along y: at x -12.9 and -12.05, and at 12.05 and 12.85. On the left the strip
# lies a step of 9 cm higher than in front of the tower.
PLATFORM_STEP = -0.22  # where that step is
_PLATFORM_LEFT = (
    (-0.22, 1029, 1038), (0.45, 1041, 1051), (0.95, 1047, 1064), (1.45, 1053, 1072),
    (1.95, 1056, 1072), (2.45, 1064, 1077), (2.95, 1072, 1080), (3.45, 1077, 1087),
    (3.95, 1086, 1098), (4.45, 1097, 1107), (4.70, 1099, 1113),
)  # fmt: skip
_PLATFORM_RIGHT = (
    (-0.30, 767, 761), (0.20, 757, 747), (0.70, 739, 730), (1.20, 724, 716), (1.70, 735, 715),
    (2.20, 741, 720), (2.45, 755, 749), (2.70, 780, 775), (3.20, 824, 819), (3.70, 869, 865),
    (4.20, 916, 911), (4.45, 941, 939), (4.70, 950, 946),
)  # fmt: skip


def platform_top(x: float, y: float) -> float:
    """How high the platform is there. Below the church it is the height in front of it."""
    if x < -11.7 and y > PLATFORM_STEP:
        return _beside(_PLATFORM_LEFT, (-12.9, -12.05), x, y)
    if x > 11.7 and y > -0.30:
        return _beside(_PLATFORM_RIGHT, (12.05, 12.85), x, y)
    rows = [np.interp(x, _PLATFORM_X, row) for row in _PLATFORM_FRONT.values()]
    return float(np.interp(y, list(_PLATFORM_FRONT), rows)) / 1000


def _beside(
    rows: Sequence[tuple[float, float, float]], at: tuple[float, float], x: float, y: float
) -> float:
    along, first, second = np.array(rows).T
    ends = [np.interp(y, along, first), np.interp(y, along, second)]
    return float(np.interp(x, at, ends)) / 1000


NAVE_LEFT = -10.86  # both long walls bow: 4 cm further out at the ends, 3 cm further in at y 18
NAVE_RIGHT = 10.83  # at the foot
NAVE_RIGHT_TOP = 10.98  # at the cornice: the wall leans outwards by 15 cm
NAVE_BACK = 32.05
NAVE_RIDGE = 16.35  # at the back. The ridge falls to 16.05 at the front
RIDGE = 0.12  # the ridge of the nave lies this far to the right of the middle

WING_LEFT = -9.40
WING_RIGHT = 9.37
WING_UPPER = 4.45  # half the width of the tall middle part
WING_BACK = 47.57
WING_RIDGE = 13.98


class Plane(NamedTuple):
    """One face of a tower: where it lies, along x or y, and how it turns and leans."""

    at: float  # at the middle of its walls
    along: float  # how much more that is for each metre to the right or to the back
    up: float  # and for each metre up


class Walls(NamedTuple):
    """The four faces of a shaft or a bell chamber. Each was measured on its own.

    They are flat within 1 cm. What they are uneven by is in towers/left.py and towers/right.py.
    """

    middle: tuple[float, float, float]
    front: Plane
    right: Plane
    back: Plane
    left: Plane

    def corners(self, z: float) -> list[tuple[float, float]]:
        """Their four corners at a height, from the front left one on, against the clock."""
        pairs = [(self.front, self.left), (self.front, self.right)]
        pairs += [(self.back, self.right), (self.back, self.left)]
        x0, y0, z0 = self.middle
        result = []
        for level, upright in pairs:
            y, x = (plane.at + plane.up * (z - z0) for plane in (level, upright))
            far = (y - y0 + level.along * (x - x0)) / (1 - level.along * upright.along)
            result.append((x + upright.along * far, y0 + far))
        return result


class Tower(NamedTuple):
    """The towers are twins, but the right one is 25 cm lower. So each has its own numbers."""

    shaft: Walls
    belfry: Walls  # the bell chamber
    axis: tuple[float, float]  # x and y of the middle of drum and spire, at the height AXIS_AT
    axis_lean: tuple[float, float]  # and how much more they are for each metre up
    plinth: float  # its top, with the rounded moulding
    cornice: float  # the top of the large cornice
    string: float  # the narrow moulding over the bell chamber
    eaves: float  # the top of the gabled cornice at the corners
    gable: float  # the tops of the four gables
    drum: float  # the top of the drum's cornice
    spire: float  # where the straight part of the spire begins
    tip: float  # the top of the ball. The rod stands on it
    rod: float  # the top of the rod


AXIS_AT = 23.0  # half the height of the spires

# Of the sides towards the nave only a strip 5 cm wide is seen at the shafts, beside the front.
LEFT_TOWER = Tower(
    shaft=Walls(
        (-9.52, 1.91, 6.5),
        front=Plane(-0.1141, -0.0010, -0.0151),
        right=Plane(-7.2130, 0.0, 0.0016),
        back=Plane(4.4553, -0.0055, -0.0135),
        left=Plane(-11.7520, 0.0007, -0.0013),
    ),
    belfry=Walls(
        (-9.52, 1.91, 14.5),
        front=Plane(0.0922, -0.0049, -0.0214),
        right=Plane(-7.5612, -0.0027, 0.0020),
        back=Plane(3.9950, -0.0096, -0.0126),
        left=Plane(-11.4380, -0.0041, -0.0084),
    ),
    axis=(-9.52, 1.91),
    axis_lean=(-0.003, -0.011),
    plinth=2.20,
    cornice=11.68,
    string=17.05,
    eaves=17.65,
    gable=19.16,
    drum=20.36,
    spire=21.75,
    tip=25.62,
    rod=27.43,
)
RIGHT_TOWER = Tower(
    shaft=Walls(
        (9.80, 1.94, 6.5),
        front=Plane(-0.1479, -0.0028, -0.0130),
        right=Plane(11.7945, -0.0057, 0.0177),
        back=Plane(4.3859, 0.0134, -0.0126),
        left=Plane(7.2670, 0.0, 0.0200),
    ),
    belfry=Walls(
        (9.80, 1.94, 14.5),
        front=Plane(0.0878, -0.0025, -0.0200),
        right=Plane(11.5984, 0.0031, 0.0254),
        back=Plane(3.9760, 0.0039, -0.0052),
        left=Plane(7.7056, 0.0075, 0.0118),
    ),
    axis=(9.80, 1.94),
    axis_lean=(0.022, -0.012),
    plinth=2.03,
    cornice=11.50,
    string=16.80,
    eaves=17.50,
    gable=18.99,
    drum=20.05,
    spire=21.50,
    tip=25.37,
    rod=27.25,
)

# --- zones. A point counts for the region whose box holds it. Where two regions meet it does not
# matter much which one gets it, because its distance is taken from the whole church.

_TOWERS_BACK = 4.6
_TOWERS_END = 4.95  # behind the last mouldings on their backs
_WALL = 10.96  # outside of it, below the cornices, there is only the ground
_WING = 32.15  # where the rear wing begins

ZONES = {
    "front": [
        (-13.13, -1.40, -0.2, 13.03, 4.72, 1.0),  # the platform
        (-4.98, -4.05, 0.03, 4.93, -1.40, 1.0),  # the steps
        (-4.98, -1.60, 1.0, 4.93, -1.40, 2.2),  # the ends of the railings
        (-7.2, -1.40, 1.0, 7.2, 1.05, 20.0),
    ],
    "towers": [
        (-12.4, -0.8, 1.0, -7.2, _TOWERS_BACK, 28.5),
        (7.2, -0.8, 1.0, 12.4, _TOWERS_BACK, 28.5),
        (-12.4, _TOWERS_BACK, 1.0, -_WALL, _TOWERS_END, 28.5),  # what stands out behind them
        (_WALL, _TOWERS_BACK, 1.0, 12.4, _TOWERS_END, 28.5),
    ],
    "nave": [
        (-7.2, 1.05, 1.0, 7.2, _TOWERS_BACK, 18.0),
        (-_WALL, 4.72, 1.0, _WALL, _WING, 18.0),
        (-_WALL, _TOWERS_BACK, 1.0, _WALL, 4.72, 18.0),
        (-11.6, _TOWERS_END, 2.0, -_WALL, _WING, 13.0),
        (_WALL, _TOWERS_END, 2.0, 11.6, _WING, 13.0),
    ],
    "rear_wing": [(-10.12, _WING, 1.2, 10.1, 48.32, 16.0)],
    "surroundings": [
        (-20.0, -14.0, -2.0, 20.0, -4.05, 12.0),
        (-20.0, -4.05, -2.0, -4.98, -1.40, 12.0),
        (4.93, -4.05, -2.0, 20.0, -1.40, 12.0),
        (-20.0, -1.40, -2.0, -13.13, 60.0, 25.0),
        (13.03, -1.40, -2.0, 20.0, 60.0, 25.0),
        (-13.13, _TOWERS_END, -2.0, -11.6, _WING, 12.0),
        (11.6, _TOWERS_END, -2.0, 13.03, _WING, 12.0),
        (-11.6, _TOWERS_END, -2.0, -_WALL, _WING, 2.0),
        (_WALL, _TOWERS_END, -2.0, 11.6, _WING, 2.0),
        (-13.13, 4.72, -2.0, -_WALL, _TOWERS_END, 1.0),  # the ground behind the towers
        (_WALL, 4.72, -2.0, 13.03, _TOWERS_END, 1.0),
        (-13.13, _WING, -2.0, -10.12, 60.0, 25.0),
        (10.1, _WING, -2.0, 13.03, 60.0, 25.0),
        (-10.12, 48.32, -2.0, 10.1, 60.0, 25.0),
    ],
}


# --- rough shapes. They stand in for a region until its script builds something.


def loft(name: str, along: Axis, stations: Sequence[tuple[float, Outline]]) -> Shape:
    """A skin around outlines with the same number of points, one after the other along an axis.

    Its sides are triangles, because a wall that twists is not flat.
    """
    count = len(stations[0][1])
    vertices = np.concatenate(
        [np.insert(np.array(flat, float), along.number, at, axis=1) for at, flat in stations]
    )
    faces: list[tuple[int, ...]] = [tuple(reversed(range(count)))]
    for ring in range(len(stations) - 1):
        for i in range(count):
            a, b = ring * count + i, ring * count + (i + 1) % count
            faces += [(a, b, b + count), (a, b + count, a + count)]
    faces.append(tuple(range(len(vertices) - count, len(vertices))))
    result = Shape(name, vertices, faces)
    if result.volume < 0:
        return Shape(name, vertices, [tuple(reversed(face)) for face in faces])
    return result


def rough() -> dict[str, list[Shape]]:
    return {
        "front": _front(),
        "towers": [*_tower("left", LEFT_TOWER), *_tower("right", RIGHT_TOWER)],
        "nave": _nave(),
        "rear_wing": _rear_wing(),
        "surroundings": _surroundings(),
    }


# The gable's top, from left to right.
_GABLE = [
    (GABLE_REACH.left, 13.65),
    (-6.00, 13.70), (-5.65, 13.93), (-5.10, 14.03), (-4.86, 14.30), (-4.95, 14.72),
    (-4.40, 14.95), (-3.90, 15.42), (-3.62, 15.95), (-3.58, 16.30), (-3.00, 16.15), (-2.50, 16.27),
    (-2.10, 16.60), (-1.95, 16.95), (-1.75, 17.20), (-1.45, 17.22), (-1.15, 17.02), (-0.90, 16.90),
    (-0.65, 16.93), (-0.50, 17.15), (-0.47, 17.38), (-0.20, 17.45), (0.00, 17.62),
    (0.12, GABLE_TOP),
    (0.25, 17.62), (0.45, 17.45), (0.78, 17.40), (0.77, 17.15), (0.95, 16.92), (1.25, 16.88),
    (1.60, 17.10), (1.90, 17.18), (2.15, 17.05), (2.15, 16.75), (2.40, 16.38), (2.75, 16.12),
    (3.20, 16.05), (3.70, 16.22), (3.78, 15.90), (4.05, 15.40), (4.45, 14.98), (5.10, 14.65),
    (5.00, 14.35), (5.10, 14.02), (5.40, 13.90), (5.75, 13.90), (6.00, 13.66),
    (GABLE_REACH.right, 13.59),
]  # fmt: skip


def _front() -> list[Shape]:
    def wall(ends: tuple[float, float]) -> Outline:
        """In y and z, on to where nobody sees it."""
        low, high = FRONT.heights
        rise = (ends[1] - ends[0]) / (high - low)
        return [(0.9, 0.5), (0.9, 11.2)] + [(ends[0] + (z - low) * rise, z) for z in (11.2, 0.5)]

    def cornice(x: float, z: float) -> Outline:
        face = float(np.interp(x, (-FRONT_EDGE, FRONT_EDGE), (FRONT.left[1], FRONT.right[1])))
        top = z + CORNICE_PROFILE[-1][1]
        return [(0.4, z), *((face - out, z + up) for out, up in CORNICE_PROFILE), (0.4, top)]

    # The platform and the steps end just below the ground, or the front camera would see what is
    # buried.
    x0, y0, x1, y1 = PLATFORM
    step = (PLATFORM_STEP - 0.005, PLATFORM_STEP + 0.005)
    along = (y1, 3.7, 2.7, 1.7, 0.7, *reversed(step), -0.8, y0)
    platform = [
        (x, [(y0, -0.1), (y1, -0.1), *((y, platform_top(x, y)) for y in along)])
        for x in (x0, -12.05, -11.75, -11.65, -7.0, -3.0, 0.0, 3.0, 7.0, 10.0, 11.65, 11.75, x1)
    ]
    steps = [
        (-4.95, -4.00, 4.90, 0.15),
        (-4.60, -3.65, 4.52, 0.29),
        (-4.25, -3.30, 4.17, 0.44),
        (-3.90, -2.95, 3.81, 0.58),
        (-3.54, -2.60, 3.46, 0.73),
        (-3.19, -2.25, 3.10, 0.86),
    ]
    return [
        loft(
            "Rough front wall",
            Axis.X,
            [(-FRONT_REACH, wall(FRONT.left)), (FRONT_REACH, wall(FRONT.right))],
        ),
        loft("Rough cornice of the front", Axis.X, [(x, cornice(x, z)) for x, z in CORNICE_RUN]),
        extruded(
            "Rough gable",
            [(GABLE_REACH.right, 11.0), (GABLE_REACH.left, 11.0), *_GABLE],
            Axis.Y,
            min(GABLE_INSIDE),
            GABLE_BACK,
        ),
        loft("Rough platform", Axis.X, platform),
        *(
            box(f"Rough step {i}", (x0, y0, -0.1, x1, -1.3, top))
            for i, (x0, y0, x1, top) in enumerate(steps, start=1)
        ),
    ]


def _octagon(middle: tuple[float, float], half: float) -> Outline:
    """Eight sides, four of them along the axes, `half` away from the middle."""
    corner = half * np.tan(np.pi / 8)
    around = [(half, -corner), (half, corner), (corner, half), (-corner, half)]
    around += [(-x, -y) for x, y in around]
    return [(middle[0] + x, middle[1] + y) for x, y in around]


def _tower(side: str, tower: Tower) -> list[Shape]:
    a0, b0, a1, b1 = _ends(tower.belfry.corners(tower.eaves))
    middle = ((a0 + a1) / 2, (b0 + b1) / 2)
    eaves = (a0 - 0.24, b0 - 0.30, a1 + 0.24, b1 + 0.20)
    gables = [(-1.13, tower.eaves), (1.13, tower.eaves), (0.0, tower.gable)]
    wide = [[(centre + offset, z) for offset, z in gables] for centre in middle]
    name = f"Rough {side}"
    x0, y0, x1, y1 = _ends(tower.shaft.corners(tower.plinth))
    left, right = x0 - 0.13, x1 + 0.13
    if side == "left":
        right = PLINTH_SIDE.left
    else:
        left = PLINTH_SIDE.right
    lip = CORNICE_PROFILE[-1][0]
    foot = tower.cornice - 0.55
    shaft = tower.shaft.corners(foot)

    def upright(part: str, walls: Walls, foot: float, top: float) -> Shape:
        return loft(f"{name} {part}", Axis.Z, [(z, walls.corners(z)) for z in (foot, top)])

    def eight(z: float, half: float) -> tuple[float, Outline]:
        x, y = (
            at + lean * (z - AXIS_AT) for at, lean in zip(tower.axis, tower.axis_lean, strict=True)
        )
        return z, _octagon((x, y), half)

    return [
        box(f"{name} plinth", (left, y0 - 0.14, 0.6, right, y1 + 0.18, tower.plinth)),
        upright("shaft", tower.shaft, 0.6, tower.cornice - 0.1),
        loft(
            f"{name} cornice",
            Axis.Z,
            [
                (foot, shaft),
                (tower.cornice - 0.30, _wider(shaft, 0.7 * lip)),
                (tower.cornice - 0.08, _wider(shaft, lip)),
                (tower.cornice, _wider(shaft, lip)),
            ],
        ),
        upright("belfry", tower.belfry, tower.cornice - 0.2, tower.eaves - 0.1),
        box(f"{name} eaves", (eaves[0], eaves[1], tower.eaves - 0.25, *eaves[2:], tower.eaves)),
        extruded(f"{name} gables to the front", wide[0], Axis.Y, eaves[1], eaves[3]),
        extruded(f"{name} gables to the sides", wide[1], Axis.X, eaves[0], eaves[2]),
        loft(
            f"{name} drum",
            Axis.Z,
            [
                eight(tower.eaves, 1.43),
                eight(tower.drum - 0.34, 1.43),
                eight(tower.drum - 0.14, 1.64),
                eight(tower.drum, 1.64),
            ],
        ),
        loft(
            f"{name} spire",
            Axis.Z,
            [
                eight(tower.drum, 1.31),
                eight(tower.drum + 0.27, 1.31),
                eight(tower.drum + 0.45, 1.10),
                eight(tower.drum + 0.65, 0.94),
                eight(tower.drum + 0.85, 0.87),
                eight(tower.drum + 1.00, 0.88),
                eight(tower.spire - 0.20, 1.00),
                eight(tower.spire, 0.99),
                eight(tower.tip - 0.47, 0.15),
                eight(tower.tip - 0.36, 0.22),
                eight(tower.tip - 0.12, 0.22),
                eight(tower.tip, 0.08),
            ],
        ),
    ]


def _ends(corners: Outline) -> tuple[float, float, float, float]:
    """The box around an outline: its lowest x and y and its highest."""
    x, y = zip(*corners, strict=True)
    return min(x), min(y), max(x), max(y)


def _wider(corners: Outline, out: float) -> Outline:
    """Four corners, from the front left one on, moved outwards along both sides."""
    ways = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    return [(x + a * out, y + b * out) for (x, y), (a, b) in zip(corners, ways, strict=True)]


def _square(ends: tuple[float, float, float, float]) -> Outline:
    x0, y0, x1, y1 = ends
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _nave_roof(y: float, left: float, right: float) -> Outline:
    """The roof's section at y, between two places of x. Its ridge is a line of round tiles."""
    ridge = float(np.interp(y, [1, 3, 8, 14, 20, 28], [16.05, 16.08, 16.23, 16.28, 16.33, 16.35]))
    eaves = [
        float(np.interp(y, [8, 16, 20, 24, 31], [10.80, 10.84, 10.85, 10.92, 11.02])),
        float(np.interp(y, [8, 12, 16, 24, 28, 31], [10.58, 10.66, 10.73, 10.75, 10.70, 10.69])),
    ]
    at = [RIDGE - 0.17, RIDGE + 0.17]  # where the slopes end under the ridge
    low = ridge - float(np.interp(y, [4, 8], [0.21, 0.14]))
    return [
        (left, 10.2),
        (left, low - (low - eaves[0]) * (left - at[0]) / (-10.4 - at[0])),
        (at[0], low),
        (RIDGE - 0.1, ridge),
        (RIDGE + 0.1, ridge),
        (at[1], low),
        (right, low - (low - eaves[1]) * (right - at[1]) / (10.4 - at[1])),
        (right, 10.2),
    ]


def _nave() -> list[Shape]:
    start = 4.43  # of the roof
    inside = RIGHT_TOWER.shaft.corners(10.6)[2][1] - 0.03  # the towers, whose backs lean forward
    foot, top = NAVE_RIGHT, NAVE_RIGHT_TOP
    end = NAVE_BACK - 0.1  # the low walls end inside the back wall, which closes the gutters
    walls = [
        (NAVE_LEFT, 0.5), (foot, 0.5), (foot, 3.0), (foot + 0.02, 5.0), (foot + 0.065, 7.0),
        (foot + 0.09, 8.0), (foot + 0.125, 9.0), (top, 9.5), (top, 10.6), (NAVE_LEFT, 10.6),
    ]  # fmt: skip
    left = [(-10.7, 10.42), (-10.95, 10.42), (-11.25, 10.62), (-11.25, 10.78), (-10.7, 10.9)]
    right = [(10.7, 10.12), (11.05, 10.12), (11.31, 10.33), (11.31, 10.48), (10.7, 10.6)]
    gable = [
        (-10.86, 10.6), (10.98, 10.6), (11.0, 11.42), (10.4, 11.50), (10.0, 11.74), (8.0, 12.72),
        (6.0, 13.71), (4.0, 14.69), (2.0, 15.69), (1.0, 16.20), (RIDGE, 16.59), (-1.0, 16.09),
        (-2.0, 15.61), (-4.0, 14.65), (-6.0, 13.71), (-8.0, 12.82), (-10.0, 11.94), (-10.4, 11.69),
        (-11.0, 11.62),
    ]  # fmt: skip
    return [
        extruded("Rough nave walls", walls, Axis.Y, inside, NAVE_BACK),
        loft(
            "Rough nave roof between the towers",
            Axis.Y,
            [(y, _nave_roof(y, -7.45, 7.6)) for y in (GABLE_BACK - 0.03, 3.0, start + 0.1)],
        ),
        loft(
            "Rough nave roof",
            Axis.Y,
            [
                (y, _nave_roof(y, -10.6, 10.6))
                for y in (start, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0, 31.7)
            ],
        ),
        *(
            loft(
                f"Rough cornice of the nave, {side}",
                Axis.Y,
                [(inside, low), (NAVE_BACK + 0.2, [(x, z + 0.08) for x, z in low])],
            )
            for side, low in (("left", left), ("right", right))
        ),
        *(
            loft(
                f"Rough low wall of the nave, {side}",
                Axis.Y,
                [
                    (y, [(x0, foot), (x1, foot), (x1, top), (x0, top)])
                    for y, top in ((inside, tops[0]), (end, tops[1]))
                ],
            )
            for side, x0, x1, foot, tops in (
                ("left", -11.0, -10.75, 10.6, (11.55, 11.69)),
                ("right", 10.75, 11.05, 10.4, (11.28, 11.41)),
            )
        ),
        extruded("Rough back gable of the nave", gable, Axis.Y, 31.66, NAVE_BACK),
    ]


def _rear_wing() -> list[Shape]:
    start, back, upper = NAVE_BACK - 0.05, WING_BACK, WING_UPPER
    end = back - 0.1  # as on the nave
    ridge = [(-0.17, 13.83), (-0.1, WING_RIDGE), (0.1, WING_RIDGE), (0.17, 13.83)]
    gable = [
        (WING_LEFT, 6.95), (WING_RIGHT, 6.95), (9.45, 7.55), (9.0, 7.58), (8.0, 7.92),
        (7.0, 8.31), (6.0, 8.73),
        (5.0, 9.15), (4.6, 9.30), (4.65, 12.15), (4.0, 12.18), (3.0, 12.67), (2.0, 13.12),
        (1.0, 13.66), (0.6, 14.09), (0.4, 14.23), (0.0, 14.35), (-0.4, 14.23), (-0.6, 14.06),
        (-1.0, 13.67), (-2.0, 13.13), (-3.0, 12.69), (-4.0, 12.24), (-4.65, 12.27), (-4.6, 9.42),
        (-5.0, 9.26), (-6.0, 8.84), (-7.0, 8.46), (-8.0, 8.08), (-9.0, 7.68), (-9.45, 7.67),
    ]  # fmt: skip
    strips = {
        "left": [(-10.05, 32.1, 2.42, 2.49), (-9.3, 32.1, 2.42, 2.49)],
        "right": [(9.3, 32.1, 2.25, 2.35), (10.0, 32.1, 2.25, 2.35)],
    }
    return [
        box("Rough rear wing walls", (WING_LEFT, start, 1.0, WING_RIGHT, back, 6.95)),
        box("Rough rear wing walls, upper part", (-upper, start, 6.95, upper, 47.12, 11.9)),
        *(
            loft(
                f"Rough rear wing roof{part}",
                Axis.Y,
                [
                    (y, [bottom[0], *((x, z - drop) for x, z in top), bottom[1]])
                    for y, drop in (
                        (start, 0.09),
                        (36.0, 0.06),
                        (40.0, 0.03),
                        (44.0, 0.0),
                        (47.2, 0.0),
                    )
                ],
            )
            for part, bottom, top in (
                (", left", [(-9.1, 6.5), (-4.4, 6.5)], [(-9.1, 6.95), (-4.4, 8.69)]),
                (", right", [(4.4, 6.5), (9.1, 6.5)], [(4.4, 8.58), (9.1, 6.80)]),
                ("", [(-4.2, 11.2), (4.2, 11.2)], [(-4.2, 11.62), *ridge, (4.2, 11.55)]),
            )
        ),
        box("Rough low wall of the rear wing, left", (-9.44, start, 6.9, -9.15, end, 7.66)),
        box("Rough low wall of the rear wing, right", (9.12, start, 6.8, 9.40, end, 7.54)),
        box("Rough cornice of the rear wing, left", (-9.62, start, 6.72, -9.3, back + 0.02, 7.02)),
        box("Rough cornice of the rear wing, right", (9.3, start, 6.52, 9.58, back + 0.02, 6.90)),
        box("Rough upper low wall, left", (-4.48, start, 11.4, -4.2, end, 12.21)),
        box("Rough upper low wall, right", (4.2, start, 11.3, 4.52, end, 12.12)),
        box("Rough upper cornice", (-4.65, start, 11.15, 4.68, back + 0.25, 11.45)),
        extruded("Rough back gable of the rear wing", gable, Axis.Y, 47.12, back),
        *(
            loft(
                f"Rough raised strip, {side}",
                Axis.Y,
                [
                    (32.1, [(x0, 1.0), (x1, 1.0), (x1, z0), (x0, z0)]),
                    (47.4, [(x0, 1.0), (x1, 1.0), (x1, z1), (x0, z1)]),
                ],
            )
            for side, ((x0, _, z0, z1), (x1, *_)) in strips.items()
        ),
        loft(
            "Rough raised strip, back",
            Axis.X,
            [
                (x, [(47.4, 1.0), (48.2, 1.0), (48.2, z - 0.02), (47.4, z + 0.02)])
                for x, z in ((-10.05, 2.70), (-3.0, 2.58), (3.0, 2.52), (10.0, 2.44))
            ],
        ),
    ]


# The ground's height in centimetres, for each y at the places of x. Under the church it is a guess.
_GROUND_X = [-18.0, -15.0, -12.3, -9.0, -6.0, 0.0, 6.0, 9.0, 12.0, 13.5, 15.0, 17.0, 19.4]
_GROUND = {
    -12.5: [-36, -36, -36, -36, -29, -25, -40, -49, -50, -50, -52, -54, -56],
    -10.5: [-30, -30, -24, -24, -27, -25, -36, -39, -43, -45, -48, -51, -53],
    -9.0: [-22, -18, -15, -15, -14, -18, -25, -29, -33, -37, -42, -44, -46],
    -7.0: [-16, -8, -7, -5, -4, -9, -15, -19, -24, -26, -30, -35, -37],
    -5.0: [-10, 0, 3, 4, 3, -2, -5, -6, -12, -16, -20, -23, -27],
    -3.0: [2, 8, 10, 11, 12, 5, 6, 3, 0, -3, -8, -14, -21],
    -1.6: [6, 14, 22, 18, 18, 15, 14, 11, 9, 5, 1, -8, -16],
    0.0: [10, 23, 29, 29, 29, 20, 20, 20, 15, 13, 8, -1, -12],
    3.0: [28, 37, 43, 40, 40, 30, 30, 30, 29, 27, 21, 8, -5],
    6.0: [45, 54, 60, 50, 50, 40, 40, 40, 44, 40, 35, 14, 5],
    10.0: [62, 68, 76, 70, 70, 60, 60, 60, 64, 60, 49, 38, 26],
    14.0: [80, 87, 86, 80, 80, 70, 70, 70, 75, 65, 58, 49, 42],
    18.0: [96, 100, 104, 100, 100, 90, 90, 90, 90, 81, 72, 65, 53],
    22.0: [110, 115, 116, 110, 110, 100, 100, 100, 99, 94, 86, 81, 70],
    26.0: [124, 127, 131, 120, 120, 110, 110, 110, 110, 105, 103, 105, 91],
    30.0: [142, 144, 146, 140, 140, 130, 130, 120, 123, 117, 120, 112, 120],
    34.0: [162, 164, 157, 150, 150, 140, 140, 130, 130, 131, 134, 131, 132],
    38.0: [182, 184, 176, 170, 170, 160, 160, 150, 152, 147, 151, 154, 155],
    42.0: [190, 192, 189, 180, 180, 170, 170, 160, 165, 162, 167, 172, 175],
    46.0: [210, 212, 202, 200, 200, 190, 190, 180, 184, 181, 181, 179, 179],
    49.0: [218, 218, 220, 216, 215, 212, 209, 206, 191, 191, 202, 215, 215],
    50.3: [224, 224, 226, 220, 218, 215, 210, 198, 200, 204, 218, 226, 226],
    51.0: [236, 236, 229, 242, 231, 226, 218, 214, 205, 215, 227, 230, 230],
    52.0: [256, 256, 247, 263, 260, 256, 248, 240, 217, 222, 240, 250, 250],
    53.0: [286, 286, 271, 280, 288, 283, 275, 260, 249, 238, 255, 270, 270],
    54.0: [305, 305, 298, 299, 312, 311, 295, 282, 281, 265, 275, 290, 290],
    55.0: [330, 332, 321, 330, 329, 327, 315, 305, 296, 296, 297, 300, 300],
    57.0: [336, 336, 338, 338, 329, 328, 325, 320, 319, 319, 319, 319, 319],
}  # fmt: skip


def _surroundings() -> list[Shape]:
    def across(row: list[int]) -> Outline:
        """A sheet of 10 cm: the side cameras cut a thick block open and show its dark inside."""
        top = [(x, z / 100) for x, z in zip(_GROUND_X, row, strict=True)]
        return [*top, *((x, z - 0.1) for x, z in reversed(top))]

    ground = [(y, across(row)) for y, row in _GROUND.items()]
    left = [(4.7, 1.14), (8.0, 1.21), (16.0, 1.32), (24.0, 1.40), (32.6, 1.60)]
    right = [(4.7, 0.95), (6.0, 1.03), (7.5, 1.19), (9.5, 1.21), (11.0, 1.16), (20.0, 1.20)]
    right += [(28.0, 1.29), (32.0, 1.36)]
    ramp = [(1.8, 0.72), (3.0, 0.80), (4.4, 0.93), (6.0, 0.96), (8.0, 0.83), (11.1, 0.68)]

    # They end just below the ground, as the platform does.
    def path(name: str, x0: float, x1: float, heights: list[tuple[float, float]]) -> Shape:
        return loft(name, Axis.Y, [(y, _square((x0, 0.1, x1, z))) for y, z in heights])

    return [
        loft("Rough ground", Axis.Y, ground),
        path("Rough path on the left", -12.06, -10.8, left),
        path("Rough path on the right", 10.8, 11.96, right),
        path("Rough ramp", 11.9, 12.95, ramp),
        box("Rough step behind the platform", (-13.05, 4.65, 0.0, -12.0, 5.18, 0.84)),
    ]
