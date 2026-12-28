"""The painted wood and metal of the kit: worn only where the caller says so, and in his colours."""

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
from rebuild.church.kit import paint
from rebuild.for_blender import marks
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen
from rebuild.views import Side

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)


def sheet(y, material):
    mesh = bpy.data.meshes.new("sheet")
    mesh.from_pydata([(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)], [], [(0, 1, 2, 3)])
    thing = bpy.data.objects.new("sheet", mesh)
    bpy.context.scene.collection.objects.link(thing)
    mesh.materials.append(kit.material(material))
    return thing


def square(number, kind, y, z, size, **more):
    corners = ((y, z), (y + size, z), (y + size, z + size), (y, z + size))
    return Outline(number, kind, 7, Seen.SEEN, corners, **more)


places = {{
    0: "PAINTED_WOOD", 3: "PAINTED_WOOD", 6: "PAINTED_METAL", 9: "BLUE_METAL", 12: "RUSTY_METAL",
    15: "CLEAR_GLASS", 18: "DARK_GLASS", 21: "FLAKED_WOOD", 24: "PAINTED_WOOD",
    27: "PAINTED_METAL", 30: "PAINTED_WOOD",
}}
sheets = {{y: sheet(y, kit.Material[name]) for y, name in places.items()}}
worn = (
    square(1, Mark.FADED, 3.5, 1.2, 0.4, edge=0),
    square(2, Mark.STAIN, 3.5, 0.3, 0.4, tone=1, edge=0),
)
assert len(marks.put([sheets[3]], Wall("right", Side.RIGHT, worn))) == 2
paint.freshen(sheets[24], sheets[27])
paint.bare(sheets[30], tone=0.35)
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


def test_painted_wood_is_worn_only_where_the_caller_says(drawn: Path) -> None:
    plain = colours(drawn, "plain", 0.1, 0.1, 1.8)
    usual = np.median(plain, axis=(0, 1))
    # Neither a flake nor a crack nor dust that nobody asked for.
    assert (plain.mean(axis=2) > 0.93 * usual.mean()).all()

    peeled = np.median(colours(drawn, "peeled", 3.55, 1.25, 0.3), axis=(0, 1))
    dusty = np.median(colours(drawn, "dusty", 3.55, 0.35, 0.3), axis=(0, 1))
    beside = colours(drawn, "beside", 4.0, 0.1, 0.9)
    assert peeled.mean() < 0.8 * usual.mean()
    assert peeled[0] / peeled[2] > 1.2
    assert dusty.mean() < 0.95 * usual.mean()
    assert dusty[0] / dusty[2] > 1.1
    assert np.allclose(np.median(beside, axis=(0, 1)), usual, atol=4)


@pytest.mark.parametrize(("old", "new"), [(0, 24), (6, 27)], ids=["wood", "metal"])
def test_fresh_paint_is_lighter_and_calmer(drawn: Path, old: int, new: int) -> None:
    usual, fresh = (
        colours(drawn, f"sheet-{y}", y + 0.1, 0.1, 1.8).mean(axis=2) for y in (old, new)
    )

    assert np.median(fresh) > np.median(usual) + 6
    assert fresh.std() < 0.7 * usual.std()


def test_bare_wood_has_no_paint_left(drawn: Path) -> None:
    painted = colours(drawn, "painted", 0.1, 0.1, 1.8)
    bare = colours(drawn, "bare", 30.1, 0.1, 1.8)

    assert np.median(bare) < 0.85 * np.median(painted)
    # All of it is brown, and not only a patch.
    assert (bare[..., 0] > 1.08 * bare[..., 2]).mean() > 0.99


def test_flaked_wood_has_flakes_of_its_own(drawn: Path) -> None:
    flaked = colours(drawn, "flaked", 21.1, 0.1, 1.8).mean(axis=2)

    is_off = flaked < 0.8 * np.median(flaked)
    assert is_off.any()  # a few, and painted wood has none, as the test above shows
    assert is_off.mean() < 0.05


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
