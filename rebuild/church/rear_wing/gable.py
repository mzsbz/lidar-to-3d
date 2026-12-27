"""The top of the back wall: its moulding, its cover and the upper corner blocks.

Entries 148, 152 and 153 of the parts list. The moulding goes around both blocks as their cap, and
then rises to the ridge. Runs in Blender only.
"""

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.runs import Edge, Run, block, bodies, places, starts
from rebuild.church.kit.walls import coated, wall
from rebuild.church.rear_wing import left, middle, right
from rebuild.for_blender.site import Site
from rebuild.views import Side

_CUT = 4  # the corner of the profile where the white moulding ends and the dark cover begins
_INTO = ((250, 0),)
_BELOW = ((120, 0),)
_UNDER, _SIDE_UNDER = ((400, -20),), ((252, -20),)  # the cover's underside, inside the moulding
_START, _AROUND, _CORNER = 47.03, 49.0, 5.5
_BLOCK = (11300, 11950)  # from inside the cornice to inside the cap
_PROUD = 0.01  # The scan does not show how far a block stands out of the wall at the back.
# The mortar around the foot of a block: how far it reaches out, and how high over the cornice.
_MORTAR = ((60, 0), (36, 45), (0, 115))

# The piece on top with a scroll on both sides, only as a shape so far: x and z from the right to
# the left, as seen in the points from the air. It stands upright between two places of y.
_TOP = (
    (1.20, 13.45), (1.20, 13.55), (1.06, 13.69), (0.89, 13.785), (0.755, 13.89), (0.66, 14.05),
    (0.52, 14.20), (0.465, 14.23), (0.37, 14.235), (0.23, 14.24), (0.155, 14.28), (0.07, 14.377),
    (-0.04, 14.377), (-0.135, 14.27), (-0.21, 14.24), (-0.31, 14.265), (-0.425, 14.24),
    (-0.52, 14.145), (-0.64, 13.97), (-0.735, 13.835), (-1.0, 13.70), (-1.20, 13.55),
    (-1.20, 13.45),
)  # fmt: skip
_TOP_FACE, _TOP_BACK = 47530, 47.17


def build(site: Site) -> None:
    white, blue, cement = Material.WHITE_PLASTER, Material.BLUE_PLASTER, Material.CEMENT
    runs = [_side(right), middle.GABLE, _side(left)]
    sides = (Side.RIGHT, Side.BACK, Side.LEFT)
    at = [[_START, _AROUND], places(middle.GABLE, _CORNER, -_CORNER), [_AROUND, _START]]
    last = len(middle.GABLE.pieces) - 1
    edges = [Edge(s, r.part(0, _CUT), _INTO, _BELOW) for s, r in zip(sides, runs, strict=True)]
    mouldings = bodies("Moulding", edges, at)
    tops = middle.GABLE_SIDE_TOP, middle.GABLE_TOP, middle.GABLE_SIDE_TOP
    unders = _SIDE_UNDER, _UNDER, _SIDE_UNDER
    edges = [
        Edge(s, r.part(_CUT, last), top, under)
        for s, r, top, under in zip(sides, runs, tops, unders, strict=True)
    ]
    covers = bodies("Cover", edges, at)
    *_, top, _, count = starts(edges)

    for side, own, moulding, cover in (
        (Side.RIGHT, right, mouldings[0], covers[0]),
        (Side.LEFT, left, mouldings[2], covers[2]),
    ):
        name = f"Upper corner block of the rear wing, {side}"
        x0, y0, x1, _ = own.UPPER_BLOCK
        back = float(middle.FACE.at((x0 + x1) / 2, 11.5)) + _PROUD
        plan = (x0, y0, x1, back)
        thing = made(block("Block", plan, [(0, z) for z in _BLOCK]), blue)
        site.add(thing, name, entry=148, seen="seen")
        site.add(made(moulding, white), f"{name}, moulding", parent=thing)
        cap = coated(cover, count, (blue, 0), (cement, top - 1))
        site.add(cap, f"{name}, cover", parent=thing)
        lip = float(middle.CORNICE.corners([(x0 + x1) / 2])[0, -1, 1]) * 1000
        foot = made(block("Mortar", plan, [(out, lip + up) for out, up in _MORTAR]), cement)
        site.add(foot, f"{name}, mortar at its foot", parent=thing)

    thing = made(mouldings[1], white)
    site.add(thing, "Moulding of the back gable", entry=152, seen="seen")
    cover = coated(covers[1], count, (blue, 0), (cement, top - 1))
    site.add(cover, "Cover of the back gable", entry=153, seen="seen")
    flat = Face(-2.0, 13.0, (4.0, 2.0), [[_TOP_FACE] * 2] * 2)
    outline = [_TOP[-1], *_TOP[:-1]]
    shape = wall("Top", Side.BACK, flat, outline, _TOP_BACK, soft=0.015, cell=0.2)
    site.add(made(shape, cement), "Cover of the back gable, top", parent=cover)


def _side(own) -> Run:
    """The same moulding on the side of a block, where it is level."""
    return Run(middle.GABLE.pieces, ((47.3, *(v for point in own.GABLE_SIDE for v in point)),))
