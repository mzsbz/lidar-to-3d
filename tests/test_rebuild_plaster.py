"""The plaster of the kit: where it is grey, and where the lines scored into it lie."""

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

BEGIN = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
import numpy as np
from rebuild.church import kit
from rebuild.church.kit import plaster
from rebuild.for_blender import marks
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen
from rebuild.views import Side

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)


def sheet(name, corners):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], [(0, 1, 2, 3)])
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing
"""

LINES = """
# It leans out by 10 cm over 2 m, and in front of its foot stands a band.
wall = sheet("wall", [(1, 0, 0), (1, 3, 0), (1.1, 3, 2), (1.1, 0, 2)])
band = sheet("band", [(1.5, 0, 0), (1.5, 3, 0), (1.5, 3, 0.43), (1.5, 0, 0.43)])
before = [v.co[:] for v in wall.data.vertices]
level = plaster.Scored(((0.5, 1.0, 1.0), (2.5, 1.0, 0.2)))
upright = plaster.Scored(((1.0, 0.2, 0.5), (1.0, 1.8, 0.5)))
beyond = plaster.Scored(((2.0, 1.5, 1.0), (4.0, 1.5, 1.0)))
lines = plaster.score([wall, band], Side.RIGHT, [level, upright, beyond], "lines")
assert [v.co[:] for v in wall.data.vertices] == before
assert lines.name == "lines"
mesh = lines.data
stored = {
    key: np.array([value.value for value in mesh.attributes[key].data])
    for key in ("across", "clear", "upright")
}
np.savez(
    f"{out}/lines.npz",
    places=np.array([v.co[:] for v in mesh.vertices]),
    normals=np.array([p.normal[:] for p in mesh.polygons]),
    **stored,
)
"""

PLASTER = """
walls = [sheet(name, [(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)])
         for name, y in (("plain", 0), ("repaired", 3))]
for wall in walls:
    wall.data.materials.append(kit.material(kit.Material.RED_PLASTER))
corners = ((3.5, 0.5), (4.5, 0.5), (4.5, 1.5), (3.5, 1.5))
mark = Outline(1, Mark.REPAIR, 7, Seen.SEEN, corners, tone=0.5, edge=0.1)
assert len(marks.put([walls[1]], Wall("right", Side.RIGHT, (mark,)))) == 1
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""


def in_blender(folder: Path, script: str) -> None:
    path = folder / "script.py"
    path.write_text(BEGIN + script)
    run_script(path, str(folder))


def test_scored_lines_lie_just_in_front_of_what_is_seen(tmp_path: Path) -> None:
    in_blender(tmp_path, LINES)

    with np.load(tmp_path / "lines.npz") as arrays:
        x, y, z = arrays["places"].T
        across, clear, upright = arrays["across"], arrays["clear"], arrays["upright"]
        normals = arrays["normals"]
    is_band = z < 0.43
    surface = np.where(is_band, 1.5, 1 + 0.05 * z)
    assert is_band.any()
    assert (x - surface > 0.0005).all()
    assert (x - surface < 0.0015).all()
    assert (normals[:, 0] > 0.9).all()  # and none hangs in the air above the band
    # The line that goes on beyond the wall ends with it.
    assert 2.9 < y.max() <= 3
    level = (upright == 0) & (np.abs(z - 1) < 0.1)
    assert np.allclose(z[level], 1 + 0.014 * across[level], atol=1e-5)
    assert np.allclose(clear[level], 1 - 0.4 * (y[level] - 0.5), atol=1e-5)
    assert np.allclose(y[upright == 1], 1 + 0.014 * across[upright == 1], atol=1e-5)


def test_red_plaster_is_grey_only_where_it_was_repaired(tmp_path: Path) -> None:
    in_blender(tmp_path, PLASTER)

    def redness(name: str, y: float, z: float, size: float) -> np.ndarray:
        """Red over blue, in squares of 2 cm."""
        view = View(name, Side.RIGHT, Box.of([0.5, y, z, 1.5, y + size, z + size]), 50)
        path = tmp_path / f"{name}.png"
        drawings.render(tmp_path / "walls.blend", [Shot(view, Light.OVERCAST, path)])
        with Image.open(path) as picture:
            colours = np.asarray(picture.convert("RGB"), float)
        return colours[..., 0] / colours[..., 2]

    assert np.percentile(redness("plain", 0.1, 0.1, 1.8), 1) > 1.2
    assert np.percentile(redness("mortar", 3.6, 0.6, 0.8), 95) < 1.2
    # Away from the smeared cement around it the wall is as before.
    assert np.median(redness("beside", 3.05, 0.05, 0.3)) > 1.3
