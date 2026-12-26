"""The blue cross on the curved gable. Runs in Blender only.

Entry 38 of the parts list. The points show both edges of its upright and nothing between them, for
more than a metre and in every row, but the arm is whole. So the upright is two rods.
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
    (-0.162, 18.724, 0.027), (-0.162, 18.652, 0.027), (-0.197, 18.688, 0.028),
    (0.428, 18.720, 0.026), (0.425, 18.652, 0.028), (0.463, 18.688, 0.028),
    (0.109, 18.977, 0.024), (0.177, 18.977, 0.024), (0.139, 19.018, 0.036),
)  # fmt: skip
_COLLARS = (  # where the arm and the upright widen to a bud: from one corner to the other
    (-0.133, 18.640, -0.112, 18.734), (0.388, 18.635, 0.407, 18.738),
    (0.102, 18.922, 0.178, 18.945),
)  # fmt: skip
# Each bud is open in its middle.
_OPEN = ((-0.150, 18.688, 0.014), (0.418, 18.688, 0.013), (0.139, 18.976, 0.013))
_THICK = 0.012  # a guess


def build(site: Site) -> None:
    cross = made(_shape(), kit.Material.BLUE_METAL)
    site.add(cross, "Cross on the curved gable", entry=38, seen="seen")


def _shape() -> Shape:
    parts = [bar(start, end, wide) for start, end, wide in _RODS]
    parts += [bar((-0.13, _ARM + 0.001), (0.41, _ARM - 0.001), 0.045)]
    parts += [rectangle(0.112, 18.236, 0.152, 18.252)]  # one rung, seen in one row of points
    parts += [rectangle(0.100, 18.648, 0.180, 18.726)]  # the plate where they cross
    parts += [rectangle(*collar) for collar in _COLLARS]
    parts += [rectangle(x - 0.03, z - 0.03, x + 0.03, z + 0.03) for x, z, _ in _OPEN]
    parts += [disc((x, z), radius, 20) for x, z, radius in _LEAVES]
    layers = [Layer(_AROUND, None), *(Layer(part, 0.0) for part in parts)]
    layers += [Layer(disc((x, z), radius, 16), None) for x, z, radius in _OPEN]
    flat = relief("Cross", layers, 1.0)
    x, y, z = flat.vertices.T
    # It leans back by 1 cm.
    y = 0.6635 + 0.0095 * (z - 17.9) + np.where(y < 0.5, 0, _THICK)
    return Shape("Cross", np.stack([x, y, z], axis=1), flat.faces)
