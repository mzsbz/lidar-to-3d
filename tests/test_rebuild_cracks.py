"""The cracks of the kit: they open and close, break off, and have dirt beside them."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from lidar_to_3d.blender import run_script
from rebuild import drawings
from rebuild.box import Box
from rebuild.drawings import Light, Shot
from rebuild.views import Side, View

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]
SCALE = 400  # pixels for each metre

# A wall of cement with an upright crack and a finer one that branches off from its middle. Both are
# at one place, and so one thing. Below them is a long level crack, and beside them a stain.
WALL = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
import numpy as np
from rebuild.church import kit
from rebuild.church.kit import cracks, stone
from rebuild.for_blender import attributes
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen
from rebuild.views import Side

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = bpy.data.meshes.new("wall")
mesh.from_pydata([(1, 0, 0), (1, 3, 0), (1, 3, 1), (1, 0, 1)], [], [(0, 1, 2, 3)])
wall = bpy.data.objects.new("wall", mesh)
bpy.context.scene.collection.objects.link(wall)
mesh.materials.append(kit.material(kit.Material.CEMENT))
upright = tuple((0.5 + 0.004 * (i % 2), 0.45 + 0.025 * i) for i in range(21))
branch = ((0.503, 0.7), (0.7, 0.72), (0.9, 0.68))
square = ((2.0, 0.5), (2.4, 0.5), (2.4, 0.9), (2.0, 0.9))
level = ((0.1, 0.2), (2.9, 0.2))
outlines = (
    Outline(1, Mark.CRACK, 5, Seen.SEEN, line=upright, width=0.006, place=1),
    Outline(2, Mark.CRACK, 5, Seen.SEEN, line=branch, width=0.002, place=1),
    Outline(3, Mark.STAIN, 6, Seen.SEEN, square, tone=0.1),
    Outline(4, Mark.CRACK, 7, Seen.SEEN, line=level, width=0.0034),
)
pieces = cracks.put([wall], Wall("right", Side.RIGHT, outlines), 0.05, stone.crack())
assert [(piece.entry, piece.name) for piece in pieces] == [
    (5, "Crack 1 of right"), (6, "Stain 3 of right"), (7, "Crack 4 of right"),
]
crack = pieces[0].thing
stored = {{
    key: attributes.read(crack.data.attributes[key])[:, 0]
    for key in (cracks.AWAY, cracks.WIDE, cracks.END)
}}
np.savez(
    f"{{out}}/crack.npz",
    places=np.array([(crack.matrix_world @ v.co)[:] for v in crack.data.vertices]),
    reach=cracks.REACH,
    **stored,
)
bpy.ops.wm.save_as_mainfile(filepath=f"{{out}}/wall.blend")
"""


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("cracks")
    script = folder / "wall.py"
    script.write_text(WALL, encoding="utf-8")
    run_script(script, str(folder))
    return folder


def test_a_crack_knows_how_far_its_middle_is(built: Path) -> None:
    crack = np.load(built / "crack.npz")
    _, y, z = crack["places"].T
    away, wide, end = crack["crack_away"], crack["crack_wide"], crack["crack_end"]

    # Two of its rims meet the other crack, and each corner still belongs to its own one.
    is_upright = np.abs(y - 0.502) < 0.03
    is_upright &= (np.abs(z - 0.7) > 0.06) | (wide > 0.004)
    assert np.allclose(wide[is_upright], 0.006) and np.allclose(wide[~is_upright], 0.002)
    assert np.allclose(np.abs(away), wide / 2 + crack["reach"], atol=1e-6)
    left, right = y[is_upright & (away > 0)], y[is_upright & (away < 0)]
    assert left.max() < right.min() or right.max() < left.min()
    assert end[is_upright] == pytest.approx(np.minimum(z - 0.45, 0.95 - z)[is_upright], abs=0.012)


def test_a_crack_opens_and_closes_and_has_dirt_beside_it(built: Path) -> None:
    view = View("wall", Side.RIGHT, Box.of([0.5, 0.2, 0, 1.5, 2.8, 0.4]), SCALE)
    shown = built / "wall.png"
    drawings.render(built / "wall.blend", [Shot(view, Light.OVERCAST, shown)])
    with Image.open(shown) as picture:
        light = (np.asarray(picture.convert("RGB"), float) / 255).mean(axis=2) ** 2.2
    # The level crack in pieces of a centimetre.
    light = light.reshape(len(light), 260, -1).mean(axis=2)
    middle = len(light) // 2
    clean = np.median(np.concatenate([light[: middle - 20], light[middle + 20 :]]), axis=0)
    lost = 1 - light / clean  # the share of the light
    millimetres = lost * 1000 / SCALE
    core = millimetres[middle - 2 : middle + 2].sum(axis=0)
    all_of_it = millimetres[middle - 7 : middle + 7].sum(axis=0)

    # In the scan it takes three times as much light in some places as in others.
    low, high = np.percentile(core, [10, 90])
    assert high > 2.5 * low
    assert core.min() < 0.2 * np.median(core)
    # Where it is open it is as dark as in the scan, where a black line of up to 4 mm does the same.
    assert 3.5 < high < 6
    # Half as much again is lost beside it, and nothing 3 cm away.
    assert np.median(all_of_it - core) > 0.4 * np.median(core)
    assert abs(np.median(lost[middle - 40 : middle - 12])) < 0.01
    assert abs(np.median(lost[middle + 12 : middle + 40])) < 0.01
