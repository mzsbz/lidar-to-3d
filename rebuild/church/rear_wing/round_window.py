"""The round window in the back gable, with the raised ring around it. Runs in Blender only.

Entry 156 of the parts list. The scan shows the ring, how the plaster curves into the opening, and
the four bars. What lies deeper than the bars is a guess, and so is the edge of the leaf, which the
plaster hides.
"""

from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Layer, bar, disc, relief
from rebuild.church.kit.shaping import Place
from rebuild.church.kit.walls import bleached
from rebuild.church.kit.windows import WOOD, single_panes
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

# The plaster from inside the wall around the ring and into the opening: its radius, and how far
# out of the wall it is, in millimetres. The ring is a flat band with a round edge.
_RING = (
    (0.600, -40),
    (0.646, -6),
    (0.643, 9),
    (0.632, 20),
    (0.614, 26),
    (0.596, 23),
    (0.578, 12),
    (0.560, 5),
)
_OPENING = (
    (0.500, 0), (0.478, -4), (0.455, -11), (0.436, -22), (0.421, -36), (0.409, -50), (0.400, -66),
    (0.394, -90), (0.392, -230), (0.480, -230),
)  # fmt: skip
_RING_AT, _OPENING_AT = (0.000, 12.604), (-0.019, 12.622)  # x and z of their middles
_COUNT = 72
# The leaf: the middles of its bars, how wide they are, and how deep they and the glass lie.
_UPRIGHTS, _LEVELS = (-0.153, 0.108), (12.486, 12.747)
_BAR, _LEAF, _GLASS = 0.030, -0.166, 0.012
_BORDER = 0.012  # as much of the edge of the leaf as shows
_SEED = 1561


def build(site: Site, face: Face) -> None:
    place = Place(Side.BACK, 0.0)
    ring = made(_ring(face), Material.WHITE_PLASTER)
    bleached(ring, 0.1)
    site.add(ring, "Ring of the round window", entry=156, seen="seen")
    leaf, glass = _leaf(place, face)
    site.add(leaf, "Round window", seen="seen", parent=ring)
    site.add(glass, "Panes of the round window", seen="partly seen", parent=ring)


def outline(radius: float = 0.55) -> list[tuple[float, float]]:
    """The hole in the wall, which lies hidden behind the flat band."""
    return disc(_RING_AT, radius, _COUNT)


def _ring(face: Face) -> Shape:
    rings = []
    turn = np.linspace(0, 2 * np.pi, _COUNT + 1)[:-1]
    for (x, z), rows in ((_RING_AT, _RING), (_OPENING_AT, _OPENING)):
        for radius, out in rows:
            along, up = x + radius * np.cos(turn), z + radius * np.sin(turn)
            rings.append(np.column_stack([along, face.at(along, up) + out / 1000, up]))
    return lofted("Ring", rings, is_closed=True)


def _leaf(place: Place, face: Face) -> tuple[Any, Any]:
    x, z = _OPENING_AT
    inner = 0.392
    middle = place.x(x), z
    layers = [
        Layer(disc(middle, inner + 0.02, _COUNT), 0.0),
        Layer(disc(middle, inner - _BORDER, _COUNT), None),
    ]
    half = 0.45
    lines = [((place.x(a), z - half), (place.x(a), z + half)) for a in _UPRIGHTS]
    lines += [((middle[0] - half, up), (middle[0] + half, up)) for up in _LEVELS]
    layers += [Layer(bar(*ends, _BAR), 0.0) for ends in lines]
    leaf = made(relief("Leaf", layers, WOOD), Material.PAINTED_WOOD, soft=0.003)
    tones = np.random.default_rng(_SEED)

    def look(_: tuple[float, float]) -> tuple[str, float]:
        return Material.DARK_GLASS, float(tones.uniform(-1, 1))

    panes = single_panes(Layer(disc(middle, inner + 0.01, _COUNT), _GLASS), layers, look)
    out = float(face.at(x, z)) + _LEAF
    for part in (leaf, panes):
        place.stand(part, lambda y, z: np.full(np.shape(y), out))
    return leaf, panes
