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
from rebuild.for_blender.site import RefusedError
from rebuild.outlines import Mark, Outline, Runs, Wall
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

TINTS = """
def grid(name, y, step):
    along, up = np.arange(y, y + 3 + 1e-6, step), np.arange(0, 2 + 1e-6, step)
    corners = [(1, a, z) for z in up for a in along]
    n = len(along)
    faces = [(i * n + k, i * n + k + 1, i * n + n + k + 1, i * n + n + k)
             for i in range(len(up) - 1) for k in range(n - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], faces)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.data.materials.append(kit.material(kit.Material.RED_PLASTER))
    return thing


wall = grid("wall", 0, 0.05)
spots = [plaster.Tint(0.5, 1, 0.3, 0.6, hue=-1), plaster.Tint(1.5, 1, 0.3, 0.6, hue=1, dust=1)]
plaster.tint([wall], Side.RIGHT, spots)
np.savez(
    f"{out}/tints.npz",
    places=np.array([v.co[:] for v in wall.data.vertices]),
    **{key: np.array([v.value for v in wall.data.attributes[f"tint_{key}"].data])
       for key in ("hue", "light", "dust")},
)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/tinted.blend")
refused = []
for thing, side in ((grid("coarse", 5, 1.0), Side.RIGHT), (wall, Side.FRONT)):
    try:
        plaster.tint([thing], side, spots)
    except RefusedError as error:
        refused.append(str(error))
open(f"{out}/refused.txt", "w").write("\\n".join(refused))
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


WRITING = """
corners = ((0.5, 0.5), (1.5, 0.5), (1.5, 1.5), (0.5, 1.5))
for name, y in (("red", 0), ("white", 3)):
    wall = sheet(name, [(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)])
    wall.data.materials.append(kit.material(f"{name} plaster"))
    points = tuple((y + a, z) for a, z in corners)
    mark = Outline(1, Mark.WRITING, 7, Seen.SEEN, points, tone=0.0, edge=0.2)
    marks.put([wall], Wall(name, Side.RIGHT, (mark,)))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

STREAKS = """
for name, y, more in (("down", 0, {}), ("across", 3, {"runs": Runs.ACROSS})):
    wall = sheet(name, [(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)])
    wall.data.materials.append(kit.material(kit.Material.WHITE_PLASTER))
    points = ((y + 0.4, 0.4), (y + 1.6, 0.4), (y + 1.6, 1.6), (y + 0.4, 1.6))
    mark = Outline(1, Mark.STAIN, 7, Seen.SEEN, points, tone=0.5, edge=0.5, **more)
    marks.put([wall], Wall(name, Side.RIGHT, (mark,)))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

SMEARS = """
for i, tone in enumerate((0.5, 0.75, 0.9)):
    y = 3 * i
    wall = sheet(f"smear {i}", [(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)])
    wall.data.materials.append(kit.material(kit.Material.WHITE_PLASTER))
    points = ((y + 0.4, 0.4), (y + 1.6, 0.4), (y + 1.6, 1.6), (y + 0.4, 1.6))
    mark = Outline(1, Mark.STAIN, 7, Seen.SEEN, points, tone=tone, edge=0.7, runs=Runs.ACROSS)
    marks.put([wall], Wall("smear", Side.RIGHT, (mark,)))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

FLAKES = """
for name, y, material in (("usual", 0, kit.material(kit.Material.RED_PLASTER)),
                          ("flaked", 3, plaster.flaked())):
    along = np.linspace(y, y + 2, 21)
    corners = [(1, a, z) for z in np.linspace(0, 2, 21) for a in along]
    faces = [(i * 21 + k, i * 21 + k + 1, i * 21 + k + 22, i * 21 + k + 21)
             for i in range(20) for k in range(20)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], faces)
    wall = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(wall)
    wall.data.materials.append(material)
    plaster.tint([wall], Side.RIGHT, [plaster.Tint(y + 1, 1, 3, 3, rough=1)])
assert plaster.flaked() is plaster.flaked()
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

WORN = """
for name, y, material in (("usual", 0, kit.material(kit.Material.WHITE_PLASTER)),
                          ("worn", 3, plaster.worn_white())):
    wall = sheet(name, [(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)])
    wall.data.materials.append(material)
    sliver = ((y + 0.494, 0.8), (y + 0.506, 0.8), (y + 0.506, 1.2), (y + 0.494, 1.2))
    run = ((y + 1.2, 0.7), (y + 1.8, 0.7), (y + 1.8, 1.3), (y + 1.2, 1.3))
    found = (Outline(1, Mark.REPAIR, 7, Seen.SEEN, sliver, tone=0.7, edge=0.17),
             Outline(2, Mark.STAIN, 7, Seen.SEEN, run, tone=0.45, edge=0.4))
    marks.put([wall], Wall(name, Side.RIGHT, found))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/walls.blend")
"""

COLOURS = """
for name, y in (("white", 0), ("blue", 3), ("cream", 6), ("red", 9)):
    wall = sheet(name, [(1, y, 0), (1, y + 2, 0), (1, y + 2, 2), (1, y, 2)])
    wall.data.materials.append(kit.material(f"{name} plaster"))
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


def test_the_paint_drifts_softly_from_one_tint_to_the_next(tmp_path: Path) -> None:
    in_blender(tmp_path, TINTS)

    with np.load(tmp_path / "tints.npz") as arrays:
        _, y, z = arrays["places"].T
        hue, light, dust = arrays["hue"], arrays["light"], arrays["dust"]
    level = np.isclose(z, 1)
    across, found = y[level], hue[level]
    assert found[np.isclose(across, 0.5)] < -0.8
    assert found[np.isclose(across, 1.5)] > 0.8
    assert abs(found[np.isclose(across, 1.0)]) < 0.1
    assert abs(found[across > 2.6]).max() < 0.05  # the usual paint, far from every tint
    between = found[(across > 0.5) & (across < 1.5)]
    assert (np.diff(between) > 0).all()
    assert np.diff(between).max() < 0.2 * np.ptp(between)  # and no border: 25 cm at least
    assert dust[level][np.isclose(across, 1.5)] > 0.8
    assert not light.any()


def test_a_wall_that_cannot_carry_tints_is_refused(tmp_path: Path) -> None:
    in_blender(tmp_path, TINTS)

    coarse, turned_away = (tmp_path / "refused.txt").read_text().splitlines()
    assert "'coarse' has faces up to 1.41 m" in coarse
    assert turned_away == "'wall' has no face that is seen from the side 'front'"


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


def test_a_freshly_painted_wall_is_calm_and_keeps_its_hue(tmp_path: Path) -> None:
    in_blender(tmp_path, COLOURS)
    found = {}
    for i, name in enumerate(("white", "blue", "cream", "red")):
        view = View(name, Side.RIGHT, Box.of([0.5, 3 * i + 0.1, 0.1, 1.5, 3 * i + 1.9, 1.9]), 50)
        path = tmp_path / f"{name}.png"
        drawings.render(tmp_path / "walls.blend", [Shot(view, Light.OVERCAST, path)])
        with Image.open(path) as picture:
            found[name] = np.asarray(picture.convert("RGB"), float).reshape(-1, 3)

    hue = {name: np.median(colours[:, 0] / colours[:, 2]) for name, colours in found.items()}
    # White is a little warm and no grey, and cream lies between it and the red.
    assert hue["blue"] < 0.85 < 1.0 < hue["white"] < hue["cream"] < hue["red"]
    green = {name: colours[:, 1] for name, colours in found.items()}
    assert np.median(green["white"]) > np.median(green["cream"]) > np.median(green["blue"])

    def unrest(name: str) -> float:
        low, high = np.percentile(green[name], [2, 98])
        return (high - low) / np.median(green[name])

    assert max(unrest("white"), unrest("blue")) < 0.5 * unrest("red")
    # But no wall is as even as a sheet of paper.
    assert min(unrest("white"), unrest("blue"), unrest("cream")) > 0.01


def test_writing_is_dark_paint_on_the_plaster(tmp_path: Path) -> None:
    in_blender(tmp_path, WRITING)

    for name, start in (("red", 0), ("white", 3)):
        view = View(name, Side.RIGHT, Box.of([0.5, start, 0, 1.5, start + 2, 2]), 50)
        path = tmp_path / f"{name}.png"
        drawings.render(tmp_path / "walls.blend", [Shot(view, Light.OVERCAST, path)])
        with Image.open(path) as picture:
            colours = np.asarray(picture.convert("RGB"), float)
        inside, beside = colours[35:65, 35:65], colours[35:65, 5:18]
        assert np.median(inside) < 0.6 * np.median(beside), name
        red, _, blue = np.median(inside.reshape(-1, 3), axis=0)
        assert blue > red, name  # as both writings on the church are


def test_the_streaks_of_a_stain_run_down_or_across(tmp_path: Path) -> None:
    in_blender(tmp_path, STREAKS)
    lean = {}
    for name, start in (("down", 0), ("across", 3)):
        view = View(name, Side.RIGHT, Box.of([0.5, start + 0.5, 0.5, 1.5, start + 1.5, 1.5]), 100)
        path = tmp_path / f"{name}.png"
        drawings.render(tmp_path / "walls.blend", [Shot(view, Light.OVERCAST, path)])
        with Image.open(path) as picture:
            green = np.asarray(picture.convert("RGB"), float)[..., 1]
        # Upright streaks make the columns differ from each other, and level ones the rows.
        lean[name] = green.mean(axis=0).std() / green.mean(axis=1).std()

    assert lean["down"] > 1.5
    assert lean["across"] < 1 / 1.5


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


def test_a_smear_is_a_film_that_gets_thinner_and_never_lime(tmp_path: Path) -> None:
    in_blender(tmp_path, SMEARS)
    darker = []
    for i in range(3):
        view = View(f"smear {i}", Side.RIGHT, Box.of([0.5, 3 * i, 0, 1.5, 3 * i + 2, 2]), 50)
        path = tmp_path / f"{i}.png"
        drawings.render(tmp_path / "walls.blend", [Shot(view, Light.OVERCAST, path)])
        with Image.open(path) as picture:
            green = np.asarray(picture.convert("RGB"), float)[..., 1]
        darker.append(1 - np.median(green[35:65, 35:65]) / np.median(green[35:65, 3:12]))

    assert darker[0] > 1.5 * darker[1] > 1.5 * 1.5 * darker[2] > 0
