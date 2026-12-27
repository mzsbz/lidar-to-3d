"""The wall between the towers with its band, its mouldings and its fields. Runs in Blender only.

Entries 1, 2, 3, 25 to 29 and 215 of the parts list. All bodies go on into the towers, which are
built from the same volumes, and overlap where they meet.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.front import faces, lines
from rebuild.church.kit import plaster, stone, traced
from rebuild.church.kit.bodies import along, plain, slab
from rebuild.church.kit.objects import made, together
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

type Pair = tuple[float, float]

_REACH = volumes.FRONT_REACH
_PLACES = np.linspace(-_REACH, _REACH, 75).tolist()  # of the sections of what lies along the wall
_GABLE_PLACES = np.linspace(*volumes.GABLE_REACH, 75).tolist()

# The holes for the door and the windows. Their edges lie behind the flat outer part of the frames,
# which cover them: 3 to 6 cm inside of the outer edge at the door, and 11 cm at the windows.
_DOOR = (
    (-1.51, 0.0), (1.51, 0.0),
    (1.52, 5.05), (1.50, 5.24), (1.42, 5.42), (1.29, 5.57), (1.14, 5.71), (0.95, 5.82),
    (0.74, 5.91), (0.51, 5.97), (0.26, 6.01), (0.01, 6.03), (-0.23, 6.01), (-0.48, 5.97),
    (-0.71, 5.91), (-0.92, 5.82), (-1.11, 5.71), (-1.26, 5.57), (-1.39, 5.42), (-1.47, 5.24),
    (-1.50, 5.05),
)  # fmt: skip
_WINDOWS = (  # left, foot, right, where the arch begins, top
    (-4.335, 6.74, -3.035, 8.97, 9.62),
    (-0.665, 6.70, 0.790, 8.92, 9.65),
    (3.145, 6.65, 4.425, 8.89, 9.53),
)

# The upper edge of the band. At a tower it goes down in a hollow curve to the edge of the plinth.
_BAND_LEFT = (
    (-1.70, 2.200), (-3.0, 2.200), (-3.2, 2.210), (-4.4, 2.210), (-5.0, 2.220), (-5.8, 2.220),
    (-6.83, volumes.BAND_TOP.left), (-6.83, 2.150), (-6.85, 2.100), (-6.88, 2.070), (-6.92, 2.045),
    (-6.97, 2.020), (-7.03, 2.000), (volumes.PLINTH_SIDE.left - 0.1, 1.990),
)  # fmt: skip
_BAND_RIGHT = (
    (volumes.PLINTH_SIDE.right + 0.1, 1.840), (7.0, 1.850), (6.94, 1.870), (6.90, 1.890),
    (6.86, 1.915), (6.82, 1.950), (6.80, 1.980), (6.79, 2.010), (6.79, volumes.BAND_TOP.right),
    (6.2, 2.080), (5.9, 2.090), (5.3, 2.100), (4.7, 2.110), (4.2, 2.120), (3.6, 2.130),
    (2.9, 2.140), (2.6, 2.150), (2.0, 2.165), (1.7, 2.165),
)  # fmt: skip

# The large cornice is uneven. How much further out its lip and its upright face stand than in the
# shared profile, and how much higher the undersides of both are: in millimetres, every 40 cm from
# -6.8 to 6.8. Smaller differences than these are noise of the scan.
_LIP_OUT = (
    -22, -13, -14, -14, -13, -12, -4, -6, -6, -3, -5, -8, -8, -8, -9, -7, -2, 0, 1, 3, 4, 2, 2, 3,
    4, 3, 0, -2, -6, -8, -13, -15, -6, -1, -2,
)  # fmt: skip
_LIP_UP = (
    2, 6, 6, 8, 5, 2, -4, 0, -2, -4, -1, 1, 0, -1, -1, -3, -5, -4, -3, -3, -4, -1, -2, -3, -4, -2,
    -2, -4, -4, 1, 8, 9, 6, -1, -2,
)  # fmt: skip
_FACE_OUT = (
    3, 5, 3, 5, 6, 9, 4, -4, -2, -1, -1, -4, -3, -1, -2, -1, 1, 4, 5, 4, 3, 3, 1, 2, 1, 3, 3, 2, 1,
    -2, -1, 3, 1, 1, 0,
)  # fmt: skip
_FACE_UP = (
    4, 2, 1, 3, 0, 2, -4, 0, -2, -2, -1, -1, 0, -1, 0, -1, -1, 0, 2, 2, 2, 3, 1, 1, 1, 1, 1, -1, -1,
    -2, -4, 1, 1, 1, 2,
)  # fmt: skip

# The mortar on the cornice: for each y how high it lies over the cornice's lower edge, in
# millimetres, every metre from -7 to 7.
_MORTAR = {
    -0.35: (527, 509, 504, 498, 497, 499, 495, 500, 492, 490, 494, 497, 500, 503, 492),
    -0.25: (531, 524, 515, 512, 508, 505, 504, 500, 503, 505, 503, 502, 511, 515, 498),
    -0.10: (540, 529, 528, 513, 512, 511, 515, 504, 512, 515, 506, 508, 517, 521, 509),
    0.05: (545, 539, 535, 523, 528, 515, 519, 508, 516, 521, 511, 520, 520, 534, 524),
    0.15: (562, 545, 542, 539, 542, 522, 529, 520, 533, 535, 524, 540, 533, 535, 538),
    0.20: (583, 554, 548, 550, 557, 530, 541, 535, 551, 548, 553, 568, 555, 550, 554),
}  # fmt: skip

# Beside the right tower, from one x to the other, it sinks by so many metres into the mortar of the
# tower's cornice, which goes on at the same height. Else its end stood as a step on that.
_MORTAR_ENDS = (7.2, 7.45), (0, 0.015)

_DUST = 0.25  # how much of the red dust of the tiles lies on it

# Where the low band at the foot of the gable lies along y, in millimetres, every 80 cm from -7.2.
_FOOT = (
    225, 222, 220, 222, 229, 233, 234, 229, 228, 229, 226, 226, 227, 222, 215, 207, 201, 202, 206,
)  # fmt: skip
_WHITE = 0.07  # how much of that face is white, below its upper edge


def build(site: Site) -> None:
    wall = plain(_wall(), kit.Material.WHITE_PLASTER)
    site.add(wall, "Front wall", entry=1, seen="seen")
    lines.tone(wall)
    lines.on_the_wall(site, wall)
    bands = [plain(shape, kit.Material.BLUE_PLASTER) for shape in (_band_left(), _band_right())]
    for band, side in zip(bands, ("left", "right"), strict=True):
        site.add(band, f"Blue band, {side}", entry=2, seen="seen")
    on_the_wall = {1: [wall], 2: bands}
    traced.put(site, [wall, *bands], ["front-wall"], on_the_wall, plaster.crack(plaster.BLUE))
    string = made(along("Narrow moulding", _PLACES, _string), kit.Material.WHITE_PLASTER)
    site.add(string, "Narrow moulding of the front", entry=25, seen="seen")
    for i, (left, right) in enumerate(_FIELDS, start=1):
        thing = plain(_field(f"Blue field {i}", left, right), kit.Material.BLUE_PLASTER)
        site.add(thing, f"Blue field {i}", entry=26, seen="seen")
    cornice = made(along("Large cornice", _PLACES, _cornice), kit.Material.WHITE_PLASTER)
    site.add(cornice, "Large cornice of the front", entry=27, seen="seen")
    traced.put(site, [cornice], ["front-cornice"], {27: [cornice]}, plaster.crack(plaster.WHITE))
    mortar = made(along("Mortar", _PLACES, _mortar), kit.Material.CEMENT)
    # Dust of the tiles above it colours it. The scan's points on it have 1.13 times as much red as
    # blue, and those of the cement below have 1.05 times.
    dust = np.full(len(mortar.data.vertices), _DUST)
    attributes.write(mortar.data, stone.DUST, "FLOAT", "POINT", dust)
    site.add(mortar, "Top of the large cornice", entry=29, seen="partly seen")
    traced.put(site, [mortar], ["front-cornice-top"], {29: [mortar]}, cell=0.05)
    foot = together(
        made(along("Edge", _GABLE_PLACES, _gable_foot), kit.Material.WHITE_PLASTER),
        made(along("Face", _GABLE_PLACES, _below_its_edge), kit.Material.LIGHT_BLUE_PLASTER),
    )
    site.add(foot, "Foot of the gable", entry=215, seen="partly seen")


def _wall() -> Shape:
    def face(x: np.ndarray, z: np.ndarray) -> np.ndarray:
        # Behind the band it stays back, so that it never comes through.
        return faces.WALL.at(x, z) + 0.012 * np.clip((1.8 - z) / 0.1, 0, 1)

    outline = [(-_REACH, 0.8), (_REACH, 0.8), (_REACH, 11.45), (-_REACH, 11.45)]
    return slab(
        "Front wall", outline, face, 0.35, [_DOOR, *(_arched(*window) for window in _WINDOWS)]
    )


def _arched(left: float, foot: float, right: float, spring: float, top: float) -> list[Pair]:
    """A hole with a round top, which is half an ellipse."""
    angle = np.linspace(0, np.pi, 25)
    x = (left + right) / 2 + (right - left) / 2 * np.cos(angle)
    z = spring + (top - spring) * np.sin(angle)
    return [(left, foot), (right, foot), *((float(a), float(b)) for a, b in zip(x, z, strict=True))]


def _band_left() -> Shape:
    outline = [(_BAND_LEFT[-1][0], 0.86), (-1.50, 0.86), (-1.50, 2.2), *_BAND_LEFT]
    return slab("Band", outline, faces.BAND.at, 0.07, soft=0.004)


def _band_right() -> Shape:
    outline = [(1.50, 0.80), (_BAND_RIGHT[0][0], 0.80), *_BAND_RIGHT, (1.50, 2.165)]
    return slab("Band", outline, faces.BAND.at, 0.06, soft=0.004)


# From where to where the five blue fields reach. The outer ones run into the towers.
_FIELDS = ((-7.30, -6.22), (-4.05, -2.03), (-1.00, 1.09), (2.15, 4.22), (6.29, 7.365))


def _field(name: str, left: float, right: float) -> Shape:
    """Paint, built as a thin body that stands 1 mm out.

    Its lower edge is hidden behind the narrow moulding, up to 7 cm above it, so it is guessed.
    """
    ends = (left, right)
    foot = np.interp(ends, *_columns(volumes.STRING_RUN)) + 0.112
    top = np.interp(ends, *_columns(volumes.CORNICE_RUN)) + 0.005
    outline = [(left, foot[0]), (right, foot[1]), (right, top[1]), (left, top[0])]
    return slab(name, outline, lambda x, z: faces.WALL.at(x, z) - 0.001, 0.03)


def _string(x: float) -> list[Pair]:
    foot = float(np.interp(x, *_columns(volumes.STRING_RUN)))
    face = float(faces.WALL.at(x, foot - 0.05))
    # Its top is seen from nowhere. A little slope lets the rain run off.
    top = [(0.075, 0.110), (0.070, 0.112), (0.0, 0.122), (-0.02, 0.122)]
    points = [(-0.02, 0.0), *volumes.STRING_PROFILE, *top]
    return [(face - out, foot + up) for out, up in points]


def _cornice(x: float) -> list[Pair]:
    foot, face = _cornice_foot(x)
    lip, lip_up = _uneven(_LIP_OUT, x), _uneven(_LIP_UP, x)
    front, front_up = _uneven(_FACE_OUT, x), _uneven(_FACE_UP, x)

    def moved(out: float, up: float) -> Pair:
        further = np.interp(out, (0.28, 0.30, 0.32, 0.39), (0, front, front, lip))
        higher = np.interp(out, (0.19, 0.21, 0.30, 0.32, 0.40), (0, front_up, front_up, 0, lip_up))
        return face - out - float(further), foot + up + float(higher)

    under = [moved(*point) for point in volumes.CORNICE_PROFILE[:-1]]
    top = [(volumes.CORNICE_PROFILE[-1][0], 0.475), (0.455, 0.480)]
    return [
        (face + 0.05, foot),
        *under,
        *((face - out - lip, foot + up) for out, up in top),
        (face + 0.05, foot + 0.480),
    ]


def _mortar(x: float) -> list[Pair]:
    foot, face = _cornice_foot(x)
    out = face - _uneven(_LIP_OUT, x)
    lip = [(0.40, 0.45), (0.458, 0.472), (0.4575, 0.480), (0.452, 0.487), (0.440, 0.4915)]
    foot -= float(np.interp(x, *_MORTAR_ENDS))
    heights = [float(np.interp(x, range(-7, 8), row)) / 1000 for row in _MORTAR.values()]
    return [
        *((out - far, foot + up) for far, up in lip),
        *((y, foot + up) for y, up in zip(_MORTAR, heights, strict=True)),
        (0.235, foot + heights[-1] + 0.03),
        (0.27, foot + heights[-1] + 0.03),
        (0.27, foot + 0.45),
    ]


def _uneven(row: Sequence[int], x: float) -> float:
    return float(np.interp(x, np.linspace(-6.8, 6.8, len(row)), row)) / 1000


def _cornice_foot(x: float) -> tuple[float, float]:
    """The height of its lower edge there, and where the wall below it lies along y."""
    foot = float(np.interp(x, *_columns(volumes.CORNICE_RUN)))
    return foot, float(faces.WALL.at(x, foot - 0.05))


def _face_of_the_foot(x: float) -> Pair:
    """Where the upright face of the gable's foot lies along y, and z of its upper edge."""
    ends = -volumes.FRONT_EDGE, volumes.FRONT_EDGE
    face = float(np.interp(x, np.linspace(*ends, len(_FOOT)), _FOOT)) / 1000
    return face, float(np.interp(x, ends, volumes.GABLE_FOOT_TOP))


def _below_its_edge(x: float) -> list[Pair]:
    """The light blue part of that face. At the towers it goes on at the same height."""
    face, top = _face_of_the_foot(x)
    # It begins inside the cornice. At the right that of the tower beside it lies 5 cm lower.
    start = float(np.interp(x, *_columns(volumes.CORNICE_RUN))) + 0.44
    border = top - _WHITE
    return [(face + 0.086, start), (face, start), (face, border), (face + 0.086, border)]


def _gable_foot(x: float) -> list[Pair]:
    """Its white upper edge, which ends inside the light blue part."""
    face, top = _face_of_the_foot(x)
    # Its upper edge is worn round, and mortar slopes up from it to the gable, 8 cm behind its face.
    # Below that height the scan has no points on the gable.
    high = float(np.interp(x, (-6.6, -4.8), (0.076, 0.064)))
    edge_points = [
        (0.0, -0.030), (0.003, -0.016), (0.010, -0.006), (0.022, 0.004), (0.038, 0.016),
        (0.058, 0.6 * high), (0.079, high),
    ]  # fmt: skip
    # It ends just inside the gable, which goes on behind it.
    return [
        (face + 0.086, top - _WHITE - 0.02),
        (face + 0.04, top - _WHITE - 0.02),
        (face, top - _WHITE),
        *((face + back, top + up) for back, up in edge_points),
        (face + 0.086, top + high),
    ]


def _columns(pairs: Sequence[Pair]) -> tuple[list[float], list[float]]:
    return [a for a, _ in pairs], [b for _, b in pairs]
