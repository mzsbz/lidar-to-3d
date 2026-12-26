"""The blue cross on the curved gable. Runs in Blender only.

Entry 38 of the parts list. It is open work. The laser hit it every 6 mm across and every 11 mm
upwards, and in a strip of 3 to 4 cm between the edges of its upright it found nothing, from the
gable up through the arm to the bud. That is no face without an echo: the arm, with the same paint
at the same angle, has points all over, and one rung in that strip has them too. So the upright is
two rods. Each bud has such an opening as well.
"""

import numpy as np

from rebuild.church import kit
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, bar, disc, rectangle, relief
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

_AROUND = rectangle(-0.30, 17.70, 0.60, 19.15)
_ARM = 18.687
# Its two rods lean, and stand 3.4 cm apart below and 4 cm above: start, end and width.
_RODS = (((0.1114, 17.75), (0.1197, 19.02), 0.010), ((0.1453, 17.75), (0.1593, 19.02), 0.010))
_LEAVES = (  # of the three buds: their middle as x and z, and their radius
    (-0.200, 18.688, 0.026), (0.464, 18.686, 0.027), (0.109, 18.977, 0.024),
    (0.177, 18.977, 0.024),
)  # fmt: skip
_COLLARS = (  # where the arm and the upright widen to a bud: from one corner to the other
    (-0.133, 18.640, -0.112, 18.734), (0.388, 18.635, 0.407, 18.738),
    (0.102, 18.922, 0.178, 18.945),
)  # fmt: skip
# The opening of each bud: its middle, and how far it reaches to the sides and upwards. The rim
# around it is a guess where it runs level, because no row of points met it there.
_OPEN = (
    (-0.153, 18.690, 0.022, 0.054), (0.425, 18.686, 0.019, 0.052), (0.139, 18.990, 0.016, 0.044),
)  # fmt: skip
_RIM = 0.009
_CROSSING = rectangle(0.1212, 18.60, 0.1506, 18.78)  # between the rods the arm is open as well
_THICK = 0.012  # a guess


def build(site: Site) -> None:
    cross = made(_shape(), kit.Material.BLUE_METAL)
    site.add(cross, "Cross on the curved gable", entry=38, seen="seen")


def _shape() -> Shape:
    parts = [bar(start, end, wide) for start, end, wide in _RODS]
    parts += [bar((-0.13, _ARM + 0.001), (0.41, _ARM - 0.001), 0.045)]
    parts += [rectangle(0.112, 18.236, 0.152, 18.252)]  # one rung, seen in one row of points
    parts += [rectangle(*collar) for collar in _COLLARS]
    parts += [disc((x, z), radius, 20) for x, z, radius in _LEAVES]
    parts += [_oval(x, z, wide + _RIM, high + _RIM) for x, z, wide, high in _OPEN]
    layers = [Layer(_AROUND, None), *(Layer(part, 0.0) for part in parts)]
    layers += [Layer(hole, None) for hole in (_CROSSING, *(_oval(*place) for place in _OPEN))]
    flat = relief("Cross", layers, 1.0)
    x, y, z = flat.vertices.T
    # It leans back by 1 cm.
    y = 0.6635 + 0.0095 * (z - 17.9) + np.where(y < 0.5, 0, _THICK)
    return Shape("Cross", np.stack([x, y, z], axis=1), flat.faces)


def _oval(x: float, z: float, wide: float, high: float) -> list[tuple[float, float]]:
    return [(x + wide * u, z + high * v) for u, v in disc((0, 0), 1, 24)]
