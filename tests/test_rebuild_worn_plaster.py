"""The old plaster of the nave: its ledges, the coats on its red, its mortar, and its white."""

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
from rebuild.church.kit import plaster, worn_plaster
from rebuild.church.kit.worn_plaster import Spot, Wash
from rebuild.for_blender import marks
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen
from rebuild.views import Side

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)


def wall(name, y, material):
    # 2 m wide and high, and its squares are small enough for soft tones.
    along = np.linspace(y, y + 2, 21)
    corners = [(1, a, z) for z in np.linspace(0, 2, 21) for a in along]
    faces = [(i * 21 + k, i * 21 + k + 1, i * 21 + k + 22, i * 21 + k + 21)
             for i in range(20) for k in range(20)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], faces)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.data.materials.append(material)
    return thing


def square(number, kind, y, z, size, **more):
    corners = ((y, z), (y + size, z), (y + size, z + size), (y, z + size))
    return Outline(number, kind, 7, Seen.SEEN, corners, **more)
"""

FLAKES = """
for name, y, material in (("usual", 0, kit.material(kit.Material.RED_PLASTER)),
                          ("flaked", 3, worn_plaster.flaked())):
    thing = wall(name, y, material)
    plaster.tint([thing], Side.RIGHT, [plaster.Tint(y + 1, 1, 3, 3, rough=1)])
assert worn_plaster.flaked() is worn_plaster.flaked()
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

BARE = """
for name, y, material in (("flaked", 0, worn_plaster.flaked()), ("bare", 3, worn_plaster.bare())):
    thing = wall(name, y, material)
    # What a doorstep has: one part of it is darker.
    plaster.tint([thing], Side.RIGHT, [plaster.Tint(y + 1, 0.4, 3, 0.3, hue=1, light=-0.35),
                                       plaster.Tint(y + 1, 1.6, 3, 0.3)])
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

COATS = """
for i, share in enumerate((0.0, 0.5, 1.0)):
    thing = wall(f"orange {i}", 3 * i, worn_plaster.flaked())
    worn_plaster.orange([thing], Side.RIGHT, [Spot(3 * i + 1, 1, 3, 3, share)])
thing = wall("ochre", 9, worn_plaster.flaked())
worn_plaster.ochre([thing], Side.RIGHT, [Spot(10, 1, 3, 3, 1.0)])
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

REPAIRS = """
for name, y, paint, light, edge in (("bare", 0, 0, 0, 0.1), ("washed", 3, 0.6, 0, 0.1),
                                    ("light", 6, 0, 0.4, 0.1), ("soft", 9, 0, 0, 0.9)):
    thing = wall(name, y, worn_plaster.flaked())
    worn_plaster.wash([thing], Side.RIGHT, [Wash(y + 1, 1, 3, 3, paint, light)])
    mark = square(1, Mark.REPAIR, y + 0.5, 0.5, 1, tone=0.5, edge=edge)
    marks.put([thing], Wall(name, Side.RIGHT, (mark,)))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

WORN = """
for name, y, material in (("usual", 0, kit.material(kit.Material.WHITE_PLASTER)),
                          ("worn", 3, worn_plaster.worn_white())):
    thing = wall(name, y, material)
    sliver = ((y + 0.494, 0.8), (y + 0.506, 0.8), (y + 0.506, 1.2), (y + 0.494, 1.2))
    found = (Outline(1, Mark.REPAIR, 7, Seen.SEEN, sliver, tone=0.7, edge=0.17),
             square(2, Mark.STAIN, y + 1.2, 0.7, 0.6, tone=0.45, edge=0.4))
    marks.put([thing], Wall(name, Side.RIGHT, found))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

CHIPS = """
for name, y, share in (("whole", 0, 0.0), ("chipped", 3, 0.4)):
    thing = wall(name, y, worn_plaster.worn_white())
    worn_plaster.chip([thing], Side.RIGHT, [Spot(y + 1, 1, 3, 3, share)])
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""


CLIMBING = """
from rebuild.church.kit import stone
from rebuild.for_blender import attributes

for name, y, below in (("even", 0, None), ("climbing", 3, 0.8)):
    thing = wall(name, y, worn_plaster.sooty(plaster.WHITE))
    up = np.array([corner.co.z for corner in thing.data.vertices])
    stored = {stone.GROWTH: np.full(len(up), 0.05)}
    if below is not None:
        # From 1.3 m down the dirt from below begins, and at 0.9 m it covers all.
        stored[worn_plaster.CLIMBED] = (1.3 - up) / 0.4
        stored[worn_plaster.GROWTH_BELOW] = np.full(len(up), below)
    for key, values in stored.items():
        attributes.write(thing.data, key, "FLOAT", "POINT", values)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

TAR = """
thing = wall("wall", 0, worn_plaster.rained())
marks.put([thing], Wall("wall", Side.RIGHT, tuple(
    square(i + 1, Mark.STAIN, y, 0.7, 0.6, tone=tone, edge=0.4)
    for i, (y, tone) in enumerate(((0.2, 0.0), (1.2, 0.3)))
)))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""


def in_blender(folder: Path, script: str) -> None:
    path = folder / "script.py"
    path.write_text(BEGIN + script)
    run_script(path, str(folder))


def seen(folder: Path, name: str, box: list[float], scale: int) -> np.ndarray:
    """The colours of a part of the walls, in the even light."""
    path = folder / f"{name}.png"
    view = View(name, Side.RIGHT, Box.of(box), scale)
    drawings.render(folder / "walls.blend", [Shot(view, Light.OVERCAST, path)])
    with Image.open(path) as picture:
        return np.asarray(picture.convert("RGB"), float)


def test_the_long_flakes_of_the_nave_climb_to_the_right(tmp_path: Path) -> None:
    in_blender(tmp_path, FLAKES)
    lean, length = {}, {}
    for name, start in (("usual", 0), ("flaked", 3)):
        view = View(name, Side.RIGHT, Box.of([0.5, start, 0, 1.5, start + 2, 2]), 200)
        path = tmp_path / f"{name}.png"
        drawings.render(tmp_path / "walls.blend", [Shot(view, Light.OVERCAST, path)])
        with Image.open(path) as picture:
            # In pixels of 2 cm, because the ledges are to be judged and not the grain.
            grey = np.asarray(picture.convert("L").resize((100, 100), Image.Resampling.BOX), float)
        # Which way the picture changes: hardly along a ledge, and much across it.
        down, across = np.gradient(grey)
        both = np.array([[(across**2).mean(), (across * down).mean()],
                         [(across * down).mean(), (down**2).mean()]])  # fmt: skip
        least, most = np.linalg.eigvalsh(both)
        way = np.linalg.eigh(both)[1][:, 0]  # to the right, and down
        lean[name] = np.degrees(np.arctan(-way[1] / way[0]))
        length[name] = np.sqrt(most / least)

    # The usual ledges climb a little too, but they are hardly longer than high.
    assert 20 < lean["flaked"] < 50
    assert lean["flaked"] > lean["usual"] + 8
    assert length["flaked"] > 1.05 * length["usual"]


def test_bare_mortar_is_grey_and_takes_the_tones_of_a_wall(tmp_path: Path) -> None:
    in_blender(tmp_path, BARE)
    flaked, bare = (
        seen(tmp_path, name, [0.5, start + 0.2, 0.2, 1.5, start + 1.8, 1.8], 100)
        for name, start in (("flaked", 0), ("bare", 3))
    )

    assert np.median(bare[..., 0] / bare[..., 2]) < 0.8 * np.median(flaked[..., 0] / flaked[..., 2])
    upper, lower = (np.median(part, axis=(0, 1)) for part in (bare[:40], bare[-40:]))
    assert np.all(lower < 0.95 * upper)


def test_the_orange_covers_as_much_as_its_share_says(tmp_path: Path) -> None:
    in_blender(tmp_path, COATS)
    warm = {}
    for i, name in enumerate(("none", "half", "all", "ochre")):
        colours = seen(tmp_path, name, [0.5, 3 * i + 0.2, 0.2, 1.5, 3 * i + 1.8, 1.8], 50)
        warm[name] = colours[..., 0] / colours[..., 2]

    middle = {name: float(np.median(found)) for name, found in warm.items()}
    assert middle["all"] > 1.3 * middle["none"]
    assert 1.05 * middle["none"] < middle["half"] < middle["all"] / 1.05
    # Half of it is no even tone: it lies in patches, and the usual red shows between them.
    assert warm["half"].std() > 1.3 * warm["none"].std()
    assert middle["ochre"] < middle["all"]


def test_the_mortar_of_the_nave_takes_the_paint_that_ran_over_it(tmp_path: Path) -> None:
    in_blender(tmp_path, REPAIRS)
    found, rims = {}, {}
    for i, name in enumerate(("bare", "washed", "light", "soft")):
        colours = seen(tmp_path, name, [0.5, 3 * i, 0, 1.5, 3 * i + 2, 2], 100)
        found[name] = np.median(colours[70:130, 70:130], axis=(0, 1))
        hue = colours[70:130, 20:80, 0] / colours[70:130, 20:80, 2]
        paint, mortar = np.median(hue[:, :12]), np.median(hue[:, -12:])
        share = np.median(hue - mortar, axis=0) / (paint - mortar)
        rims[name] = ((share > 0.15) & (share < 0.85)).sum()  # centimetres
    warm = {name: red / blue for name, (red, _, blue) in found.items()}
    assert warm["washed"] > 1.15 * warm["bare"]
    assert found["light"][1] > 1.05 * found["bare"][1]
    assert rims["soft"] > rims["bare"] + 1


def test_worn_white_paint_flakes_in_slivers_and_rust_runs_over_it(tmp_path: Path) -> None:
    in_blender(tmp_path, WORN)
    left, edge, hue = {}, {}, {}
    for name, start in (("usual", 0), ("worn", 3)):
        view = View(name, Side.RIGHT, Box.of([0.5, start + 0.4, 0.9, 1.5, start + 0.6, 1.1]), 500)
        area = View(name, Side.RIGHT, Box.of([0.5, start + 1, 0.8, 1.5, start + 1.6, 1.2]), 100)
        paths = tmp_path / f"{name}.png", tmp_path / f"{name}-run.png"
        shots = [Shot(v, Light.OVERCAST, p) for v, p in zip((view, area), paths, strict=True)]
        drawings.render(tmp_path / "walls.blend", shots)
        with Image.open(paths[0]) as picture:
            row = np.median(np.asarray(picture.convert("L"), float), axis=0)
        paint = np.median(row[10:25])
        left[name] = row[48:52].mean() / paint  # in the middle of the sliver, which is 12 mm wide
        edge[name] = row[62:66].mean() / paint  # 7 mm beside it
        with Image.open(paths[1]) as picture:
            colours = np.asarray(picture.convert("RGB"), float)
        red, _, blue = (np.median(colours[:, 40:], axis=(0, 1))
                        / np.median(colours[:, :12], axis=(0, 1)))  # fmt: skip
        hue[name] = red / blue

    # The mortar shows across the whole sliver, and the paint is whole again just beside it.
    assert left["worn"] < 0.85 < left["usual"]
    assert edge["worn"] > 0.97
    assert hue["worn"] > 1.1 * hue["usual"]


def test_small_flakes_are_upright_and_only_where_the_paint_was_lost(tmp_path: Path) -> None:
    in_blender(tmp_path, CHIPS)
    dark, lean = {}, 0.0
    for i, name in enumerate(("whole", "chipped")):
        green = seen(tmp_path, name, [0.5, 3 * i + 0.6, 0.6, 1.5, 3 * i + 1.4, 1.4], 400)[..., 1]
        dark[name] = float((green < 0.85 * np.median(green)).mean())
        down, across = np.gradient(green)
        lean = float((across**2).mean() / (down**2).mean())  # of the last one, which has flakes

    assert dark["whole"] < 0.001
    assert 0.01 < dark["chipped"] < 0.25
    assert lean > 1.5


def test_dirt_climbs_up_a_panel_to_an_uneven_edge(tmp_path: Path) -> None:
    in_blender(tmp_path, CLIMBING)
    even = seen(tmp_path, "even", [0.5, 0.1, 0.1, 1.5, 1.9, 1.9], 100).mean(axis=2)
    climbing = seen(tmp_path, "climbing", [0.5, 3.1, 0.1, 1.5, 4.9, 1.9], 100).mean(axis=2)

    # The picture begins at 1.9 m. Above it is as clean as without, and below nearly all is dark.
    assert climbing[:50].mean() == pytest.approx(even[:50].mean(), rel=0.05)
    assert (climbing[110:] < 0.6 * np.median(even)).mean() > 0.9
    # Between them is no straight line: the edge goes up and down by some centimetres.
    dark = climbing[55:105] < 0.75 * np.median(even)
    height = dark.mean(axis=0) * 50  # centimetres
    assert 3 < height.std() < 14


def test_tar_hides_the_paint_that_growth_lets_through(tmp_path: Path) -> None:
    in_blender(tmp_path, TAR)
    paint = np.median(seen(tmp_path, "paint", [0.5, 0.2, 1.5, 1.5, 1.8, 1.9], 100).mean(axis=2))
    tar, growth = (
        seen(tmp_path, name, [0.5, y, 0.85, 1.5, y + 0.3, 1.15], 200).mean(axis=2)
        for name, y in (("tar", 0.35), ("growth", 1.35))
    )

    assert np.percentile(tar, 99) < 0.5 * paint
    assert np.percentile(growth, 99) > 0.6 * paint
    assert np.median(tar) < np.median(growth)
    # It was brushed on along a line, but growth follows the water down.
    borders = {}
    for name, y in (("tar", 0.35), ("growth", 1.35)):
        found = seen(tmp_path, f"border of the {name}", [0.5, y, 0.6, 1.5, y + 0.3, 0.8], 500)
        dark = found.mean(axis=2) < 0.6 * paint
        borders[name] = np.std(dark.mean(axis=0) * 0.2)  # metres
    assert borders["tar"] < 0.005
