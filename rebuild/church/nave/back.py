"""The back wall of the nave over the rear wing, with its cover. Runs in Blender only.

Entries 83 and 114 of the parts list.
"""

from rebuild.church.kit import Material
from rebuild.church.kit.runs import Edge, bodies, places, starts
from rebuild.church.kit.walls import coated, upright, wall
from rebuild.church.nave import middle
from rebuild.church.nave.walls import corner
from rebuild.for_blender.site import Site
from rebuild.views import Side

_FOOT = 0.5  # below the ground
_INSIDE = 31.78  # its inner side, hidden behind that of the cover
_LEVELS = (0.5, 2.0, 4.0, 6.0, 8.0, 9.5, 10.7)  # the last one is inside the corner blocks
_UP = 0.06  # how far the wall goes up inside its cover
_ENDS = (-10.54, 10.65)  # of the cover, inside the corner blocks
_SOFT = 0.004


def build(site: Site) -> None:
    left = [(corner(-1, z), z) for z in _LEVELS]
    right = [(corner(1, z), z) for z in _LEVELS]
    rows = [row[0] for row in middle.COVER.rows if _ENDS[0] < row[0] < _ENDS[1]]
    tops = [
        (x, float(middle.COVER.corners([x])[0, 0, 1]) + _UP) for x in (_ENDS[0], *rows, _ENDS[1])
    ]
    outline = [*right, *reversed(tops), *reversed(left)]
    soft = [*(_SOFT for _ in right), *(0 for _ in tops), *(_SOFT for _ in left)]
    shape = wall("Wall", Side.BACK, middle.FACE, outline, _INSIDE, soft=soft, cell=0.2)
    thing = upright(shape, Side.BACK, Material.RED_PLASTER)
    site.add(thing, "Back wall of the nave", entry=83, seen="seen")

    edge = Edge(Side.BACK, middle.COVER, middle.COVER_TOP)
    (shape,) = bodies("Cover", [edge], [places(middle.COVER, *_ENDS)])
    *_, top, foot, count = starts([edge])
    cover = coated(shape, count, (Material.WHITE_PLASTER, 0), (Material.CEMENT, top - 1))
    site.add(cover, "Cover of the nave's back wall", entry=114, seen="seen")
    assert foot == count
