"""The painted metals and the glass of the kit, in the light for judging colours."""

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

SHEETS = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
from rebuild.church import kit

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)


def sheet(y, material):
    mesh = bpy.data.meshes.new("sheet")
    mesh.from_pydata([(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)], [], [(0, 1, 2, 3)])
    thing = bpy.data.objects.new("sheet", mesh)
    bpy.context.scene.collection.objects.link(thing)
    mesh.materials.append(kit.material(material))
    return thing


places = {{
    6: "PAINTED_METAL", 9: "BLUE_METAL", 12: "RUSTY_METAL", 15: "CLEAR_GLASS", 18: "DARK_GLASS",
}}
for y, name in places.items():
    sheet(y, kit.Material[name])
bpy.ops.wm.save_as_mainfile(filepath=f"{{out}}/sheets.blend")
"""


@pytest.fixture(scope="module")
def drawn(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("paint")
    (folder / "script.py").write_text(SHEETS)
    run_script(folder / "script.py", str(folder))
    return folder


def colours(folder: Path, name: str, y: float, z: float, size: float) -> np.ndarray:
    """A square of the sheets in the light for judging colours, in squares of 5 mm."""
    view = View(name, Side.RIGHT, Box.of([0.5, y, z, 1.5, y + size, z + size]), 200)
    path = folder / f"{name}.png"
    drawings.render(folder / "sheets.blend", [Shot(view, Light.OVERCAST, path)])
    with Image.open(path) as picture:
        return np.asarray(picture.convert("RGB"), float)


def test_each_metal_has_its_colour(drawn: Path) -> None:
    white, blue, rusty = (
        np.median(colours(drawn, name, y, 0.1, 1.8), axis=(0, 1))
        for name, y in (("white", 6.1), ("blue", 9.1), ("rusty", 12.1))
    )

    assert white[0] / white[2] < 1.12
    assert blue[0] / blue[2] < 0.65
    assert rusty.mean() < 0.8 * white.mean()
    assert rusty[0] / rusty[2] > 1.15


def test_dark_glass_is_darker_than_clear_glass(drawn: Path) -> None:
    clear, dark = (
        np.median(colours(drawn, name, y, 0.1, 1.8))
        for name, y in (("clear", 15.1), ("dark", 18.1))
    )

    assert dark < 0.75 * clear
