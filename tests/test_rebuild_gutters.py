"""The mortar between a roof and the low wall in front of it."""

from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from in_blender import look_at

from rebuild.church.kit.faces import Face

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]
# How high the tiles and the mortar lie, in millimetres. The mortar falls outwards and to the front.
TILES = [(4000, 5000), (3900, 4900)]
MORTAR = {1: [(4020, 3950, 3900), (3900, 3850, 3700)], -1: [(3900, 3950, 4020), (3700, 3850, 3900)]}
# The lip of the low wall, which comes closer to the roof towards the front.
LOW_WALL = [(0, 10300, 4500), (4, 10320, 4500), (8, 10500, 4500)]

LOOK = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit.faces import Face
    from rebuild.church.kit.gutters import gutter
    from rebuild.church.kit.runs import Run

    tiles = Face(-12.0, 0.0, (24.0, 8.0), {TILES})
    mortar = Face(FIRST, 0.0, (0.1, 8.0), ROWS)
    shape = gutter(EAVES, tiles, mortar, Run([[(10300, 4500)]], {LOW_WALL}), (1.0, 7.0))
    return [shape.vertices.tolist(), [list(map(int, face)) for face in shape.faces]]
"""


@pytest.mark.parametrize("sign", [1, -1])
def test_the_mortar_lies_as_measured_and_goes_on_below_the_tiles(sign: int, tmp_path: Path) -> None:
    first, eaves = sign * 10.0 - (0.2 if sign < 0 else 0), sign * 10.0
    look = LOOK.replace("FIRST", str(first)).replace("ROWS", str(MORTAR[sign]))
    vertices, faces = look_at(tmp_path, look.replace("EAVES", str(eaves)), tmp_path)

    x, y, z = np.array(vertices).T
    away = sign * x - 10.0
    ends = away.min(), y.min(), y.max()
    assert ends == pytest.approx((-0.1, 1.0, 7.0), abs=1e-5)
    # It ends inside the low wall, whose body begins 9 cm behind the lip and is some 30 cm thick.
    far = np.array([away[np.isclose(y, place)].max() for place in np.unique(y)])
    lip = np.interp(np.unique(y), *np.array(LOW_WALL).T[:2] / [[1], [1000]]) - 10.0
    assert ((far > lip - 0.25) & (far < lip - 0.15)).all()
    # A flat bottom, and a top that follows the table from the ends of the tiles outwards.
    top = z > z.min() + 1e-6
    level = Face(first, 0.0, (0.1, 8.0), MORTAR[sign]).at(x, y)
    outside, inside = top & (away > -1e-5), top & (away < -0.03)
    assert z[outside] == pytest.approx(level[outside], abs=1e-5)
    # Below the tiles nothing of it may come through them.
    tiles = Face(-12.0, 0.0, (24.0, 8.0), TILES).at(np.full_like(y, eaves), y)
    assert (z[inside] < tiles[inside] - 0.05).all()
    assert (z[inside] < level[inside] - 0.05).all()

    edges = Counter()
    for face in faces:
        edges.update(zip(face, [*face[1:], face[0]], strict=True))
    assert all((b, a) in edges for a, b in edges)
