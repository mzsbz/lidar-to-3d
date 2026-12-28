"""The white cross on the back gable. Runs in Blender only.

Entry 157 of the parts list. The scanner on the ground behind the church saw its upper half against
the sky, and the one in the air two rods of its foot. What there is has the forms of the blue cross
on the curved gable, `front/cross.py`, about three quarters as large: two rods with a gap, ends of
an oval ring with a disc on it. So it is built like that one. Its arm is open as well, for all
points of it lie along two lines, and braces cut the corners where it crosses the upright.

The rods between both parts and the thickness are guesses, and so is the brace at the top left.
"""

from rebuild.church.kit import Material
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, Pair, bar, disc, rectangle, relief
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

_AROUND = rectangle(-0.30, 14.25, 0.40, 15.40)
_WIDE = 0.011  # how wide a rod is
# The upright leans to the left side of the church, and its rods stand closer together below.
_RODS: tuple[tuple[Pair, Pair], ...] = (
    ((-0.0245, 14.29), (0.0262, 15.250)), ((0.0105, 14.29), (0.0722, 15.250)),
    # The arm is nearly level.
    ((-0.140, 15.0755), (0.250, 15.0765)), ((-0.140, 15.0345), (0.250, 15.0300)),
    # The braces around the middle.
    ((-0.030, 15.032), (0.022, 14.972)), ((0.075, 14.970), (0.128, 15.027)),
    ((-0.030, 15.081), (0.024, 15.139)), ((0.071, 15.141), (0.125, 15.082)),
)  # fmt: skip
# The rings: their middle, and how far they reach to the sides and upwards. Then their discs.
_RINGS = (
    (0.262, 15.051, 0.027, 0.0415),
    (-0.152, 15.055, 0.024, 0.0405),
    (0.0532, 15.262, 0.039, 0.0235),
)
_DISCS = ((0.3065, 15.055, 0.027), (-0.2055, 15.055, 0.023), (0.0510, 15.309, 0.0275))
_RIM = 0.010
_BOSS = (0.041, 15.058, 0.019)  # a few points lie inside the crossing
_BACK, _TURNED = 47.4540, -0.0516  # its back at x = 0, and how it is turned: y for each metre of x
_THICK = 0.012


def build(site: Site) -> None:
    cross = made(_shape(), Material.PAINTED_METAL)
    site.add(cross, "Cross on the back gable", entry=157, seen="partly seen")


def _shape() -> Shape:
    parts = [_oval(*place, 0.0) for place in _RINGS]
    parts += [disc((x, z), radius, 28) for x, z, radius in _DISCS]
    holes = [_oval(*place, -_RIM) for place in _RINGS]
    layers = [Layer(_AROUND, None), *(Layer(part, 0.0) for part in parts)]
    layers += [Layer(hole, None) for hole in holes]
    layers += [Layer(bar(start, end, _WIDE), 0.0) for start, end in _RODS]
    x, z, radius = _BOSS
    layers.append(Layer(disc((x, z), radius, 20), 0.0))
    flat = relief("Cross", layers, _THICK)
    places = flat.vertices.copy()
    places[:, 1] += _BACK - _THICK + _TURNED * places[:, 0]
    return Shape("Cross", places, flat.faces)


def _oval(x: float, z: float, wide: float, high: float, more: float) -> list[Pair]:
    return [(x + (wide + more) * u, z + (high + more) * v) for u, v in disc((0, 0), 1, 32)]
