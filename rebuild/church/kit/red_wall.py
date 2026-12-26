"""The sample of the red wall: a piece of the right wall of the nave, at its true place.

Every number was measured in the scan's points, in metres of the building. The marks are in
outlines/nave-right.toml.
"""

from typing import Any

import numpy as np

from rebuild.views import Side
from rebuild.volumes import Shape

START, END = 18.71, 23.80  # along y
FOOT, TOP = 2.04, 6.61
BACK = 10.45  # what is behind the face is not copied

# How far the face stands out at each height: it leans outwards. Along y it is even to 3 mm.
FACE = (
    (2.04, 10.790), (2.25, 10.795), (2.75, 10.800), (3.25, 10.805), (3.75, 10.810), (4.25, 10.816),
    (4.75, 10.823), (5.25, 10.828), (5.75, 10.834), (6.25, 10.851), (6.61, 10.873),
)  # fmt: skip

# The level lines between the courses, from below: y, z, and how clear the line is there. The
# courses are 50 cm high and rise by 3 cm over the piece.
LEVEL = (
    (
        (18.71, 2.137, 0.6), (19.1, 2.14, 0.5), (19.15, 2.14, 0.1), (19.6, 2.143, 0.2),
        (19.65, 2.143, 0.9), (20.1, 2.145, 0.9), (20.6, 2.150, 0.7), (21.0, 2.154, 0.75),
        (21.3, 2.156, 0.9), (22.0, 2.160, 0.95), (22.6, 2.165, 1.0), (23.8, 2.175, 1.0),
    ),
    (
        (18.71, 2.635, 0.9), (19.2, 2.646, 0.9), (19.45, 2.647, 0.9), (20.0, 2.649, 0.75),
        (20.5, 2.652, 0.5), (20.95, 2.655, 0.4), (21.05, 2.656, 0.95), (22.1, 2.661, 1.0),
        (22.7, 2.665, 0.95), (22.8, 2.666, 0.4), (22.95, 2.667, 0.9), (23.6, 2.672, 1.0),
        (23.8, 2.673, 0.9),
    ),
    (
        (18.71, 3.133, 0.85), (19.5, 3.136, 0.85), (20.0, 3.141, 0.85), (20.2, 3.141, 1.0),
        (21.4, 3.146, 1.0), (21.9, 3.151, 0.7), (22.4, 3.153, 0.6), (22.9, 3.156, 0.55),
        (23.8, 3.158, 0.5),
    ),
    (
        (18.71, 3.635, 0.8), (18.95, 3.636, 0.7), (19.0, 3.636, 0.3), (19.15, 3.637, 0.9),
        (20.0, 3.641, 0.9), (20.6, 3.646, 0.95), (20.75, 3.647, 0.4), (21.05, 3.648, 0.2),
        (21.2, 3.649, 0.5), (22.0, 3.657, 0.6), (22.3, 3.665, 0.8), (22.8, 3.667, 0.75),
        (23.5, 3.662, 0.7), (23.8, 3.662, 0.65),
    ),
    (
        (18.75, 4.136, 0.75), (19.0, 4.137, 0.7), (19.4, 4.139, 0.6), (19.6, 4.140, 0.85),
        (20.5, 4.144, 0.95), (20.7, 4.144, 0.6), (20.8, 4.144, 0.2), (21.15, 4.147, 0.25),
        (21.25, 4.149, 0.75), (22.0, 4.158, 0.8), (22.6, 4.167, 0.95), (22.8, 4.169, 0.95),
        (22.95, 4.168, 0.6), (23.8, 4.163, 0.55),
    ),
    (
        (18.71, 4.633, 0.85), (19.15, 4.645, 0.85), (19.3, 4.648, 0.6), (19.6, 4.651, 0.6),
        (19.7, 4.652, 0.25), (20.2, 4.656, 0.25), (20.9, 4.660, 0.15), (21.3, 4.663, 0.35),
        (22.1, 4.669, 0.55), (22.5, 4.674, 0.7), (22.72, 4.675, 0.85), (22.9, 4.673, 0.5),
        (23.8, 4.666, 0.5),
    ),
    (
        (18.78, 5.138, 0.4), (19.0, 5.139, 0.3), (19.03, 5.139, 0.85), (19.15, 5.14, 0.85),
        (19.2, 5.14, 0.6), (19.6, 5.144, 0.6), (20.4, 5.146, 0.4), (20.6, 5.147, 0.2),
        (21.0, 5.149, 0.4), (21.9, 5.152, 0.45), (22.05, 5.153, 0.65), (22.55, 5.157, 0.6),
        (22.7, 5.159, 0.35), (23.8, 5.161, 0.45),
    ),
    (
        (18.85, 5.641, 0.55), (19.3, 5.643, 0.5), (19.4, 5.643, 0.3), (19.45, 5.644, 0.8),
        (19.6, 5.645, 0.75), (19.65, 5.645, 0.15), (20.9, 5.658, 0.15), (21.0, 5.66, 0.4),
        (21.9, 5.668, 0.45), (21.95, 5.668, 0.7), (22.75, 5.671, 0.65), (22.85, 5.671, 0.35),
        (23.8, 5.667, 0.35),
    ),
    (
        (18.9, 6.163, 0.3), (19.04, 6.163, 0.4), (19.07, 6.163, 0.95), (19.15, 6.164, 0.8),
        (19.25, 6.165, 0.85), (19.4, 6.166, 0.85), (19.45, 6.166, 0.3), (19.62, 6.167, 0.25),
        (19.7, 6.167, 0.05), (19.98, 6.169, 0.1), (20.03, 6.169, 0.7), (20.3, 6.170, 0.8),
        (20.35, 6.170, 0.2), (20.54, 6.170, 0.2), (20.57, 6.170, 0.7), (20.66, 6.170, 0.3),
        (20.98, 6.170, 0.3), (21.02, 6.170, 0.85), (21.15, 6.171, 0.6), (21.35, 6.173, 0.6),
        (21.45, 6.174, 0.25), (22.1, 6.179, 0.35), (22.2, 6.180, 0.8), (22.75, 6.181, 0.8),
        (22.85, 6.181, 0.45), (23.8, 6.181, 0.35),
    ),
)  # fmt: skip

# The upright joints: y, from z to z, and how clear the joint is. They stand 1 m apart, and in each
# course over the middle of the blocks below.
UPRIGHT = (
    (19.93, 2.04, 2.13, 0.4), (20.925, 2.04, 2.14, 0.65), (21.925, 2.04, 2.15, 0.9),
    (22.930, 2.04, 2.16, 1.0),
    (19.423, 2.15, 2.64, 0.8), (20.426, 2.16, 2.64, 0.65), (21.427, 2.17, 2.65, 1.0),
    (22.434, 2.18, 2.66, 1.0), (23.430, 2.18, 2.66, 1.0),
    (18.945, 2.65, 3.12, 0.3), (19.325, 2.66, 3.12, 0.3), (19.930, 2.66, 3.13, 0.9),
    (20.928, 2.69, 3.13, 0.85), (21.931, 2.67, 3.14, 0.7), (23.005, 2.68, 3.15, 0.7),
    (19.416, 3.15, 3.62, 1.0), (20.426, 3.15, 3.63, 0.75), (21.428, 3.16, 3.64, 0.55),
    (22.427, 3.16, 3.65, 0.65), (23.430, 3.17, 3.65, 0.5),
    (18.932, 3.66, 3.92, 0.6), (19.933, 3.69, 4.13, 0.9), (21.956, 3.67, 4.14, 0.8),
    (23.001, 3.68, 4.15, 0.5),
    (19.433, 4.15, 4.64, 0.9), (21.424, 4.16, 4.60, 0.5), (22.421, 4.17, 4.66, 0.7),
    (23.427, 4.17, 4.65, 0.3),
    (18.952, 4.66, 4.92, 0.3), (19.944, 4.70, 5.00, 0.35), (22.981, 4.68, 5.14, 0.35),
    (21.415, 5.16, 5.64, 0.15), (22.410, 5.17, 5.66, 0.35), (23.428, 5.17, 5.64, 0.15),
    (18.930, 5.66, 6.14, 0.2), (21.945, 5.90, 6.16, 0.15),
    (19.432, 6.18, 6.61, 1.0), (20.431, 6.36, 6.61, 1.0), (21.426, 6.45, 6.61, 0.9),
    (22.439, 6.20, 6.61, 0.2), (23.437, 6.38, 6.61, 0.8),
    (20.067, 6.56, 6.61, 0.6),
)  # fmt: skip

# One joint leans.
LEANING = ((19.447, 5.17, 0.95), (19.452, 5.35, 1.0), (19.463, 5.58, 0.95), (19.460, 5.64, 0.6))


def build(stage: Any) -> None:
    from rebuild.church import kit
    from rebuild.church.kit import plaster
    from rebuild.for_blender import marks
    from rebuild.for_blender.site import mesh_object

    wall = mesh_object(_shape())
    wall.data.materials.append(kit.material(kit.Material.RED_PLASTER))
    lines = [plaster.Scored(points) for points in (*LEVEL, LEANING)]
    lines += [
        plaster.Scored(((y, low, clear), (y, high, clear))) for y, low, high, clear in UPRIGHT
    ]
    scored = plaster.score([wall], Side.RIGHT, lines, "Lines of the red wall")
    stage.add(scored, "Lines of the red wall")
    for piece in marks.put([wall], stage.outlines("nave-right"), 0.01, plaster.crack()):
        stage.add(piece.thing, piece.name)
    stage.add(wall, "Red wall")


def _shape() -> Shape:
    """A slab with the measured face, in squares of 10 cm, so that its bends are soft.

    `marks.put` halves the sides of a face until they are short. Long, narrow faces would become
    thousands of splinters.
    """
    heights = np.linspace(FOOT, TOP, 46)
    near = heights[:, None] + np.linspace(-0.2, 0.2, 9)
    known, out = np.array(FACE).T
    face = np.interp(near, known, out).mean(axis=1)
    outline = np.array([(BACK, FOOT), *zip(face, heights, strict=True), (BACK, TOP)])
    along = np.linspace(START, END, 52)
    n = len(outline)
    vertices = np.concatenate([np.insert(outline, 1, y, axis=1) for y in along])
    faces = [
        (k * n + i, k * n + n + i, k * n + n + (i + 1) % n, k * n + (i + 1) % n)
        for k in range(len(along) - 1)
        for i in range(n)
    ]
    last = (len(along) - 1) * n
    ends = [tuple(range(n)), tuple(last + i for i in reversed(range(n)))]
    return Shape("Red wall", vertices, [*faces, *ends])
