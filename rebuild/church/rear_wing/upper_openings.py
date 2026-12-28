"""The measures of the windows and the drain pipes on the upper walls of the rear wing, and of the
mortar at the feet of these walls, and nothing else. NumPy alone.

Along is y and up is z as they are in the scan, in metres. How far something stands out is counted
from the face of the wall, in millimetres, and what lies behind it is negative.

On the left the ground scanners saw what lies above z 9.7. All else was seen from the air alone. The
scanner in the air lies 5 to 15 cm too far to the front there, which the edges of the windows show,
so its y were moved back to those of the ground. On the right nothing of the walls was seen from the
ground in front of y 41, so there its y stand as they are.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from rebuild.church.kit.faces import Face
from rebuild.views import Side

type Pair = tuple[float, float]


@dataclass(frozen=True)
class UpperWindow:
    """Three flat boards around an opening: two jambs, whose feet stand in the mortar, and a head.
    Behind them is one leaf with small panes, and in most of them a larger pane in a border of its
    own, which opens, I suppose.

    `hole` is what the boards leave free: its near and far edge, its foot and its top. `outer` is
    the near and the far edge of the boards, and their top. `feet` are the lower ends of the near
    and the far jamb. `head` is where the head begins and ends, and its lower edge.
    `stile` is how much of the leaf's edge shows, and `out` how far the boards, the bars and the
    panes stand out. `large` has the middles of the border around the larger pane: the near one, the
    foot, the far one, the top. `tone` is how light its glass is, -1 to 1.
    No glass is left above `broken`.
    """

    name: str
    hole: tuple[float, float, float, float]
    outer: tuple[float, float, float]
    feet: Pair
    head: tuple[float, float, float]
    out: tuple[float, float, float]
    uprights: Sequence[float]
    levels: Sequence[float]
    seed: int
    stile: float = 0.022
    bar: float = 0.028
    large: tuple[float, float, float, float] | None = None
    tone: float = 0.0
    broken: float | None = None
    seen: str = "seen"


@dataclass(frozen=True)
class UpperPipe:
    """A drain pipe that comes out of the upper wall, goes down to the low roof and lies on it.

    `way` are places of its middle before the wall, from the top: z, y, and how far out. `roof` are
    places of its middle on the roof, from above to its end: x, y and z.
    """

    way: Sequence[tuple[float, float, float]]
    roof: Sequence[tuple[float, float, float]]


@dataclass(frozen=True)
class Sill:
    """White mortar before a window: from where to where along the wall, and the line of its top,
    from inside to its foot: how far out it is, in millimetres, and how high.

    `dirt` is how much growth lies on it, 0 to 1.
    """

    along: Pair
    top: Sequence[Pair]
    dirt: float
    seen: str = "seen"


# fmt: off
WINDOWS: dict[Side, tuple[UpperWindow, ...]] = {
    Side.LEFT: (
        UpperWindow(
            name="First", hole=(34.066, 35.243, 8.730, 10.190), outer=(33.870, 35.430, 10.370),
            feet=(8.655, 8.665), head=(33.870, 35.430, 10.213), out=(-4, -33, -42),
            uprights=(34.194, 34.345, 34.495, 34.652, 34.798, 34.950, 35.093),
            levels=(8.850, 8.978, 9.107, 9.236, 9.365, 9.500, 9.640, 9.775, 9.900, 10.030),
            large=(34.345, 8.978, 34.950, 9.775), seed=1321,
        ),
        UpperWindow(
            name="Second", hole=(38.820, 40.030, 8.770, 10.225), outer=(38.660, 40.220, 10.400),
            feet=(8.680, 8.685), head=(38.660, 40.220, 10.240), out=(-6, -36, -46),
            uprights=(38.965, 39.118, 39.270, 39.420, 39.572, 39.728, 39.877),
            levels=(8.885, 9.018, 9.148, 9.278, 9.408, 9.540, 9.668, 9.798, 9.935, 10.070),
            large=(39.118, 9.018, 39.728, 9.798), tone=1.0, seed=1322,
        ),
        # The scanners on the ground looked through its uppermost row at the lintel behind it.
        UpperWindow(
            name="Third", hole=(43.600, 44.857, 8.800, 10.250), outer=(43.460, 45.050, 10.435),
            feet=(8.700, 8.710), head=(43.600, 45.050, 10.268), out=(-3, -53, -61),
            uprights=(43.815, 44.020, 44.232, 44.440, 44.655), bar=0.034, stile=0.050,
            levels=(8.967, 9.182, 9.397, 9.616, 9.832, 10.050), broken=10.050, seed=1323,
        ),
    ),
    Side.RIGHT: (
        UpperWindow(
            name="First", hole=(33.950, 35.150, 8.585, 10.090), outer=(33.770, 35.340, 10.230),
            feet=(8.700, 8.700), head=(33.770, 35.340, 10.090), out=(-10, -30, -38),
            uprights=(34.098, 34.245, 34.395, 34.550, 34.700, 34.855, 35.004),
            levels=(8.717, 8.850, 8.987, 9.120, 9.255, 9.390, 9.523, 9.655, 9.788, 9.922),
            large=(34.245, 8.850, 34.855, 9.655), seed=1324, seen="partly seen",
        ),
        UpperWindow(
            name="Second", hole=(38.720, 39.900, 8.620, 10.135), outer=(38.520, 40.110, 10.260),
            feet=(8.735, 8.715), head=(38.520, 40.110, 10.135), out=(5, -14, -24),
            uprights=(38.867, 39.017, 39.165, 39.311, 39.455, 39.612, 39.758),
            levels=(8.752, 8.886, 9.022, 9.158, 9.292, 9.427, 9.560, 9.692, 9.832, 9.963),
            large=(39.017, 8.886, 39.612, 9.692), tone=0.8, seed=1325, seen="partly seen",
        ),
        # Of its bars only four light spots near the top are seen. The levels are a guess after the
        # third one on the left, whose panes are as large.
        UpperWindow(
            name="Third", hole=(43.500, 44.700, 8.654, 10.135), outer=(43.330, 44.880, 10.300),
            feet=(8.780, 8.800), head=(43.330, 44.880, 10.135), out=(-11, -47, -55),
            uprights=(43.728, 43.945, 44.190, 44.435), bar=0.034, stile=0.035,
            levels=(8.870, 9.086, 9.302, 9.518, 9.734, 9.950), seed=1326, seen="partly seen",
        ),
    ),
}

PIPES: dict[Side, tuple[UpperPipe, ...]] = {
    Side.LEFT: (
        UpperPipe(
            way=((10.745, 32.925, 33), (10.2, 32.928, 42), (9.8, 32.920, 50), (8.80, 32.893, 86)),
            roof=((-4.95, 32.880, 8.500), (-5.85, 32.856, 8.128), (-6.75, 32.830, 7.768),
                  (-7.95, 32.810, 7.318), (-9.02, 32.808, 6.930)),
        ),
        UpperPipe(
            way=((10.785, 40.585, 45), (10.1, 40.582, 53), (9.8, 40.575, 58), (8.82, 40.510, 80)),
            roof=((-4.95, 40.493, 8.560), (-5.85, 40.485, 8.215), (-6.75, 40.488, 7.848),
                  (-7.95, 40.491, 7.380), (-9.06, 40.500, 6.990)),
        ),
        UpperPipe(
            way=((10.910, 46.765, 49), (10.1, 46.766, 54), (9.5, 46.745, 62), (8.84, 46.660, 80)),
            roof=((-4.95, 46.603, 8.578), (-5.85, 46.590, 8.230), (-6.75, 46.578, 7.880),
                  (-7.95, 46.562, 7.418), (-9.10, 46.560, 6.990)),
        ),
    ),
    Side.RIGHT: (
        UpperPipe(
            way=((10.700, 32.905, 70), (9.8, 32.920, 66), (8.75, 32.950, 66)),
            roof=((4.95, 32.991, 8.462), (5.85, 33.046, 8.075), (6.75, 33.085, 7.675),
                  (7.95, 33.120, 7.188), (8.97, 33.150, 6.790)),
        ),
        UpperPipe(
            way=((10.740, 40.376, 62), (9.8, 40.375, 66), (8.78, 40.375, 60)),
            roof=((4.95, 40.376, 8.470), (5.85, 40.370, 8.095), (6.75, 40.360, 7.738),
                  (7.95, 40.376, 7.260), (9.04, 40.392, 6.840)),
        ),
        UpperPipe(
            way=((10.780, 46.113, 68), (9.8, 46.078, 78), (8.84, 46.030, 82)),
            roof=((4.95, 46.008, 8.535), (5.85, 45.960, 8.135), (6.75, 45.908, 7.740),
                  (7.95, 45.860, 7.272), (8.91, 45.822, 6.905)),
        ),
    ),
}

# On the left there is only a narrow strip inside the opening: white at the third window, faint at
# the second, and black at the first, where it is a guess.
SILLS: dict[Side, tuple[Sill, ...]] = {
    Side.LEFT: (
        Sill((34.062, 35.247), ((-60, 8.733), (-38, 8.730), (-4, 8.708), (12, 8.660)), 0.9,
             "partly seen"),
        Sill((38.816, 40.034), ((-60, 8.774), (-38, 8.770), (-4, 8.742), (12, 8.680)), 0.55),
        Sill((43.596, 44.861), ((-75, 8.796), (-55, 8.790), (-40, 8.766), (0, 8.740), (14, 8.690)),
             0.05),
    ),
    Side.RIGHT: (
        Sill((33.945, 35.155), (
            (-55, 8.612), (10, 8.602), (30, 8.576), (50, 8.558), (70, 8.547), (110, 8.534),
            (150, 8.521), (190, 8.508), (230, 8.497), (270, 8.478), (288, 8.440),
        ), 0.1),
        Sill((38.700, 39.925), (
            (-40, 8.628), (10, 8.616), (30, 8.604), (50, 8.590), (90, 8.580), (130, 8.578),
            (150, 8.573), (190, 8.567), (230, 8.552), (250, 8.540), (272, 8.514), (290, 8.460),
        ), 0.1),
        Sill((43.490, 44.750), (
            (-70, 8.660), (-10, 8.639), (10, 8.630), (30, 8.617), (50, 8.611), (90, 8.605),
            (110, 8.598), (150, 8.591), (190, 8.576), (210, 8.561), (230, 8.543), (245, 8.500),
        ), 0.1),
    ),
}

# How high the mortar lies that closes the gap between the wall and the low roof, at places before
# the wall and along it. The pipes, and on the right the sills, were taken out before.
MORTAR: dict[Side, Face] = {
    Side.LEFT: Face(0.02, 32, (0.04, 1), (
        (8741, 8695, 8660, 8630, 8606, 8584, 8567, 8551),
        (8732, 8702, 8682, 8656, 8629, 8602, 8582, 8565),
        (8731, 8695, 8672, 8648, 8620, 8594, 8578, 8561),
        (8712, 8687, 8661, 8639, 8612, 8587, 8565, 8548),
        (8708, 8676, 8649, 8627, 8603, 8576, 8557, 8541),
        (8716, 8681, 8644, 8614, 8587, 8564, 8551, 8535),
        (8719, 8675, 8643, 8614, 8585, 8560, 8548, 8533),
        (8713, 8666, 8644, 8618, 8591, 8566, 8549, 8532),
        (8691, 8658, 8638, 8620, 8595, 8569, 8546, 8523),
        (8693, 8658, 8630, 8609, 8584, 8559, 8532, 8506),
        (8686, 8650, 8620, 8595, 8570, 8543, 8517, 8502),
        (8700, 8657, 8628, 8602, 8576, 8549, 8526, 8512),
        (8689, 8634, 8599, 8570, 8545, 8528, 8513, 8494),
        (8664, 8607, 8579, 8554, 8531, 8514, 8497, 8480),
        (8664, 8612, 8584, 8555, 8537, 8517, 8500, 8480),
        (8664, 8618, 8592, 8566, 8546, 8528, 8510, 8488),
    )),
    Side.RIGHT: Face(0.02, 32, (0.04, 1), (
        (8670, 8630, 8600, 8575, 8558, 8535, 8510, 8492),
        (8653, 8607, 8574, 8557, 8545, 8524, 8499, 8480),
        (8612, 8589, 8570, 8557, 8542, 8523, 8498, 8475),
        (8610, 8584, 8562, 8550, 8537, 8517, 8491, 8467),
        (8615, 8580, 8554, 8543, 8530, 8510, 8484, 8459),
        (8629, 8582, 8553, 8538, 8523, 8506, 8479, 8454),
        (8603, 8572, 8549, 8531, 8515, 8498, 8473, 8453),
        (8615, 8580, 8552, 8530, 8512, 8492, 8470, 8450),
        (8618, 8582, 8548, 8524, 8506, 8487, 8467, 8447),
        (8622, 8585, 8545, 8521, 8503, 8486, 8465, 8444),
        (8611, 8571, 8540, 8519, 8502, 8480, 8462, 8444),
        (8602, 8560, 8540, 8512, 8492, 8473, 8454, 8439),
        (8606, 8562, 8538, 8518, 8500, 8482, 8462, 8438),
        (8600, 8560, 8532, 8510, 8488, 8468, 8446, 8422),
        (8590, 8553, 8530, 8500, 8475, 8453, 8430, 8406),
        (8590, 8550, 8528, 8505, 8480, 8452, 8428, 8405),
    )),
}
# Where it ends on the tiles, whose colour begins there: along the wall, and how far out in metres.
MORTAR_ENDS: dict[Side, Sequence[Pair]] = {
    Side.LEFT: (
        (32, 0.31), (33.5, 0.30), (34.5, 0.28), (36, 0.25), (36.5, 0.28), (38, 0.27), (39.5, 0.25),
        (40.5, 0.23), (41.5, 0.21), (42.5, 0.24), (44, 0.25), (46, 0.23), (47, 0.20),
    ),
    Side.RIGHT: (
        (32, 0.38), (33, 0.37), (34, 0.34), (35, 0.31), (36, 0.33), (37, 0.31), (39, 0.31),
        (41, 0.30), (42.5, 0.28), (43.5, 0.26), (45, 0.28), (46.5, 0.29), (47, 0.32),
    ),
}
# fmt: on
