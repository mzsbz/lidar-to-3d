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

# --- shared dimensions

FRONT = 0.01  # the wall between the towers. It leans forward: 0.04 at the foot, -0.02 at the top
FRONT_EDGE = 7.2  # half its width, where the shafts of the towers begin
GABLE_FACE = 0.33  # the wall of the curved gable
GABLE_TOP = 17.84  # under the cross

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


class Tower(NamedTuple):
    """The towers are twins, but the right one is 25 cm lower. So each has its own numbers."""

    shaft: tuple[float, float, float, float]  # x0, y0, x1, y1 at half its height
    lean: tuple[float, float]  # how far x and y move from the shaft's foot to its top
    axis: tuple[float, float]  # x and y of the middle of drum and spire
    plinth: float  # its top, with the rounded moulding
    cornice: float  # the top of the large cornice
    belfry: tuple[float, float, float, float]  # x0, y0, x1, y1 of the bell chamber
    string: float  # the narrow moulding over the bell chamber
    eaves: float  # the top of the gabled cornice at the corners
    gable: float  # the tops of the four gables
    drum: float  # the top of the drum's cornice
    spire: float  # where the straight part of the spire begins
    tip: float  # the top of the ball. The rod stands on it
    rod: float  # the top of the rod


LEFT_TOWER = Tower(
    shaft=(-11.77, -0.11, -7.20, 4.48),
    lean=(0.0, -0.10),
    axis=(-9.51, 1.96),
    plinth=2.20,
    cornice=11.68,
    belfry=(-11.44, 0.08, -7.50, 4.06),
    string=17.05,
    eaves=17.65,
    gable=19.15,
    drum=20.36,
    spire=21.70,
    tip=25.62,
    rod=27.43,
)
RIGHT_TOWER = Tower(
    shaft=(7.25, -0.14, 11.79, 4.43),
    lean=(0.11, -0.10),
    axis=(9.79, 1.97),
    plinth=2.03,
    cornice=11.50,
    belfry=(7.64, 0.07, 11.61, 4.01),
    string=16.80,
    eaves=17.40,
    gable=18.90,
    drum=20.05,
    spire=21.45,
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
    (-7.55, 13.70), (-6.00, 13.70), (-5.65, 13.93), (-5.10, 14.03), (-4.86, 14.30), (-4.95, 14.72),
    (-4.40, 14.95), (-3.90, 15.42), (-3.62, 15.95), (-3.58, 16.30), (-3.00, 16.15), (-2.50, 16.27),
    (-2.10, 16.60), (-1.95, 16.95), (-1.75, 17.20), (-1.45, 17.22), (-1.15, 17.02), (-0.90, 16.90),
    (-0.65, 16.93), (-0.50, 17.15), (-0.47, 17.38), (-0.20, 17.45), (0.00, 17.62),
    (0.12, GABLE_TOP),
    (0.25, 17.62), (0.45, 17.45), (0.78, 17.40), (0.77, 17.15), (0.95, 16.92), (1.25, 16.88),
    (1.60, 17.10), (1.90, 17.18), (2.15, 17.05), (2.15, 16.75), (2.40, 16.38), (2.75, 16.12),
    (3.20, 16.05), (3.70, 16.22), (3.78, 15.90), (4.05, 15.40), (4.45, 14.98), (5.10, 14.65),
    (5.00, 14.35), (5.10, 14.02), (5.40, 13.90), (5.75, 13.90), (6.00, 13.66), (7.70, 13.60),
]  # fmt: skip


def _front() -> list[Shape]:
    edge = FRONT_EDGE
    # In y and z, from the wall out along the cornice. It falls to the right by 10 cm.
    cornice = [
        (0.4, 11.15),
        (0.0, 11.15),
        (-0.40, 11.40),
        (-0.54, 11.58),
        (-0.54, 11.65),
        (0.4, 11.67),
    ]
    # The platform falls to the front, and to the right by 18 cm. It and the steps end just below
    # the ground, or the front camera would see what is buried.
    platform = [
        (-13.10, [(-1.36, -0.1), (4.70, -0.1), (4.70, 1.10), (-1.36, 0.93)]),
        (0.00, [(-1.36, -0.1), (4.70, -0.1), (4.70, 1.05), (-1.36, 0.89)]),
        (7.00, [(-1.36, -0.1), (4.70, -0.1), (4.70, 0.90), (-1.36, 0.82)]),
        (13.00, [(-1.36, -0.1), (4.70, -0.1), (4.70, 0.74), (-1.36, 0.74)]),
    ]
    steps = [
        (-4.95, -4.00, 4.90, 0.18),
        (-4.60, -3.65, 4.52, 0.33),
        (-4.25, -3.30, 4.15, 0.47),
        (-3.90, -2.95, 3.78, 0.60),
        (-3.55, -2.60, 3.40, 0.74),
        (-3.18, -2.23, 3.05, 0.87),
    ]
    return [
        box("Rough front wall", (-edge - 0.1, FRONT, 0.5, edge + 0.1, 0.9, 11.5)),
        loft(
            "Rough cornice of the front",
            Axis.X,
            [(-edge, cornice), (edge, [(y, z - 0.10) for y, z in cornice])],
        ),
        extruded("Rough gable", [(7.7, 11.0), (-7.55, 11.0), *_GABLE], Axis.Y, GABLE_FACE, 0.92),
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
    x0, y0, x1, y1 = tower.shaft
    a0, b0, a1, b1 = tower.belfry
    axis, middle = tower.axis, ((a0 + a1) / 2, (b0 + b1) / 2)
    outer, inner = (0.41, 0.0) if side == "left" else (0.0, 0.54)  # not over the front wall
    eaves = (a0 - 0.24, b0 - 0.30, a1 + 0.24, b1 + 0.20)
    gables = [(-1.13, tower.eaves), (1.13, tower.eaves), (0.0, tower.gable)]
    wide = [[(centre + offset, z) for offset, z in gables] for centre in middle]
    name = f"Rough {side}"
    return [
        box(f"{name} plinth", (x0 - 0.13, y0 - 0.12, 0.6, x1 + 0.13, y1 + 0.2, tower.plinth)),
        box(f"{name} shaft", (x0, y0, 0.6, x1, y1, tower.cornice - 0.1)),
        loft(
            f"{name} cornice",
            Axis.Z,
            [
                (tower.cornice - 0.55, _square((x0, y0, x1, y1))),
                (tower.cornice - 0.30, _square(_wider(tower.shaft, outer, inner, 0.7))),
                (tower.cornice - 0.08, _square(_wider(tower.shaft, outer, inner, 1.0))),
                (tower.cornice, _square(_wider(tower.shaft, outer, inner, 1.0))),
            ],
        ),
        box(f"{name} belfry", (a0, b0, tower.cornice - 0.2, a1, b1, tower.eaves - 0.1)),
        box(f"{name} eaves", (eaves[0], eaves[1], tower.eaves - 0.25, *eaves[2:], tower.eaves)),
        extruded(f"{name} gables to the front", wide[0], Axis.Y, eaves[1], eaves[3]),
        extruded(f"{name} gables to the sides", wide[1], Axis.X, eaves[0], eaves[2]),
        loft(
            f"{name} drum",
            Axis.Z,
            [
                (tower.eaves, _octagon(axis, 1.47)),
                (tower.drum - 0.34, _octagon(axis, 1.47)),
                (tower.drum - 0.14, _octagon(axis, 1.64)),
                (tower.drum, _octagon(axis, 1.64)),
            ],
        ),
        loft(
            f"{name} spire",
            Axis.Z,
            [
                (tower.drum, _octagon(axis, 1.33)),
                (tower.drum + 0.27, _octagon(axis, 1.32)),
                (tower.drum + 0.45, _octagon(axis, 1.10)),
                (tower.drum + 0.65, _octagon(axis, 0.94)),
                (tower.drum + 0.85, _octagon(axis, 0.87)),
                (tower.drum + 1.00, _octagon(axis, 0.88)),
                (tower.spire - 0.18, _octagon(axis, 1.02)),
                (tower.spire, _octagon(axis, 1.02)),
                (tower.tip - 0.47, _octagon(axis, 0.16)),
                (tower.tip - 0.36, _octagon(axis, 0.23)),
                (tower.tip - 0.12, _octagon(axis, 0.23)),
                (tower.tip, _octagon(axis, 0.08)),
            ],
        ),
    ]


def _wider(
    shaft: tuple[float, float, float, float], outer: float, inner: float, share: float
) -> tuple[float, float, float, float]:
    """The outline of the large cornice, of which this share stands out from the shaft."""
    x0, y0, x1, y1 = shaft
    return (x0 - outer * share, y0 - 0.51 * share, x1 + inner * share, y1 + 0.43 * share)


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
    start = LEFT_TOWER.shaft[3] - 0.05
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
        extruded("Rough nave walls", walls, Axis.Y, start, NAVE_BACK),
        loft(
            "Rough nave roof between the towers",
            Axis.Y,
            [(y, _nave_roof(y, -7.45, 7.6)) for y in (0.9, 3.0, start + 0.1)],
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
                [(start, low), (NAVE_BACK + 0.2, [(x, z + 0.08) for x, z in low])],
            )
            for side, low in (("left", left), ("right", right))
        ),
        *(
            loft(
                f"Rough low wall of the nave, {side}",
                Axis.Y,
                [
                    (y, [(x0, foot), (x1, foot), (x1, top), (x0, top)])
                    for y, top in ((start, tops[0]), (end, tops[1]))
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
