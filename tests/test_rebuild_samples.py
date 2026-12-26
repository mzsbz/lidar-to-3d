"""Samples: everything of the kit, built without a region, in both lights and on one sheet."""

import shutil
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
from PIL import Image

from lidar_to_3d import InputError, LidarTo3dError
from lidar_to_3d.blender import run_script
from rebuild import assembly, blueprint, drawings, samples
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.building import Building
from rebuild.samples import Picture, Sample
from rebuild.views import Camera, Side, View

ROOT = Path(__file__).parents[1]

# A red ball without a place, and a copy of a piece of the right wall with its second window.
KIT = """
from rebuild.box import Box
from rebuild.samples import Sample
from rebuild.views import Camera, Side, View


def ball(stage):
    import bpy
    from rebuild.for_blender.nodes import Nodes, srgb

    # Blender's UV sphere begins its faces at another corner each time.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.5)
    thing = bpy.context.object
    material = bpy.data.materials.new("Red")
    nodes = Nodes(material)
    grain = nodes.noise(nodes.position, scale=9)
    colour = nodes.mix(nodes.step(grain, 0.4, 0.6), srgb(180, 60, 40), srgb(150, 50, 40))
    nodes.finish(colour, roughness=0.8, normal=nodes.bump(grain, 0.01))
    thing.data.materials.append(material)
    stage.add(thing, "Ball")
    # MORE


def window(stage):
    from rebuild.for_blender.site import mesh_object
    from rebuild.volumes import box

    assert stage.outlines("right").name == "right"
    wall = stage.add(mesh_object(box("wall", (2.8, 2, 1, 3, 3.6, 3))), "Wall")
    pane = mesh_object(box("pane", (3, 2.4, 1.4, 3.06, 3.2, 2.6)))
    pane.parent = wall
    # What is below a thing comes with it.


CLOSE = Camera("close", (2, -2, 1), (0, 0, 0), 50, (320, 240))
SAMPLES = [
    Sample("ball", "Red ball", CLOSE, ball),
    Sample(
        "window",
        "Window of the right wall",
        Camera("window", (6, 0, 2), (3, 2.8, 2), 35, (320, 240)),
        window,
        View("window", Side.RIGHT, Box.of([2.7, 2, 1, 3.2, 3.6, 3]), 100),
    ),
]
"""

type House = Callable[..., Path]


@pytest.fixture
def house(tmp_path: Path) -> House:
    """A copy of the small house with a kit, whose text can be changed."""

    def made(old: str = "", new: str = "") -> Path:
        folder = tmp_path / "house"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(scene.FOLDER, folder)
        assert old in KIT
        (folder / "kit").mkdir()
        (folder / "kit" / "samples.py").write_text(KIT.replace(old, new, 1) if old else KIT)
        return folder

    return made


# --- the list, without Blender


def test_the_list_of_samples(house: House) -> None:
    ball, window = samples.read(Building.read(house()))

    assert (ball.name, ball.title, ball.place) == ("ball", "Red ball", None)
    assert window.place is not None
    assert window.place.side is Side.RIGHT


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('Sample(\n        "window"', 'Sample(\n        "ball"', "the name 'ball' is used twice"),
        ('Sample("ball"', 'Sample("Red ball"', "'Red ball'.*a-z"),
        ("SAMPLES = [", "LIST = [", "does not define 'SAMPLES'"),
    ],
)
def test_a_mistake_in_the_list(house: House, old: str, new: str, message: str) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        samples.read(Building.read(house(old, new)))


def test_a_building_without_a_kit() -> None:
    with pytest.raises(LidarTo3dError, match=r"samples\.py"):
        samples.read(Building.read(scene.FOLDER))


def test_an_unknown_name(house: House, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    where = ["--building", str(house()), "--out", str(tmp_path / "out")]

    with pytest.raises(SystemExit):
        main(["samples", *where, "--only", "door"])

    assert "there is no sample 'door'. It has to be 'ball' or 'window'" in capsys.readouterr().err


def test_a_copied_place_needs_the_blueprint(
    house: House, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    where = ["--building", str(house()), "--out", str(tmp_path / "out")]

    assert main(["samples", *where, "--only", "window"]) == 1

    assert blueprint.MAKE_IT in capsys.readouterr().err
    assert not (tmp_path / "out" / "samples").exists()


# --- the sheet, without Blender

COLOURS = {
    Picture.OVERCAST: (10, 20, 200),
    Picture.AFTERNOON: (200, 20, 10),
    Picture.SCAN: (10, 200, 20),
    Picture.BESIDE: (200, 200, 20),
}


def plain(name: str, title: str, place: View | None = None) -> Sample:
    return Sample(name, title, Camera(name, (0, -5, 1), (0, 0, 1), 35, (640, 480)), print, place)


def write_pictures(folder: Path, sample: Sample) -> None:
    folder.mkdir(exist_ok=True)
    for kind in sample.pictures:
        size = (640, 480) if kind in (Picture.OVERCAST, Picture.AFTERNOON) else (300, 500)
        Image.new("RGB", size, COLOURS[kind]).save(samples.path(folder, sample, kind))


def where(sheet: Image.Image, kind: Picture) -> tuple[int, int, int, int]:
    """Left, top, right and bottom of the first picture of a kind."""
    is_it = (np.array(sheet) == COLOURS[kind]).all(axis=2)
    rows, columns = np.nonzero(is_it.any(axis=1))[0], np.nonzero(is_it.any(axis=0))[0]
    end = rows[np.argmax(np.diff(rows, append=rows[-1] + 2) > 1)]
    return int(columns[0]), int(rows[0]), int(columns[-1]) + 1, int(end) + 1


PLACE = View("piece", Side.RIGHT, Box.of([0, 0, 0, 1, 3, 5]), 100)


def test_both_lights_are_side_by_side(tmp_path: Path) -> None:
    listed = [plain("wall", "Red wall", PLACE), plain("tile", "Roof tile")]
    for sample in listed:
        write_pictures(tmp_path, sample)

    sheet = samples.sheet(listed, tmp_path)

    assert sheet.width == 1080
    overcast, afternoon = where(sheet, Picture.OVERCAST), where(sheet, Picture.AFTERNOON)
    assert overcast[1] == afternoon[1]
    assert overcast[2] <= afternoon[0]  # overcast on the left
    # Two columns and no more, each nearly half as wide as the sheet.
    assert overcast[2] - overcast[0] == afternoon[2] - afternoon[0] >= 500
    # In their own shape.
    assert (overcast[2] - overcast[0]) / (overcast[3] - overcast[1]) == pytest.approx(4 / 3, 0.01)
    # The copied place is in a row above: the scan on the left, the sample on the right.
    scan, beside = where(sheet, Picture.SCAN), where(sheet, Picture.BESIDE)
    assert scan[1] == beside[1] < scan[3] < overcast[1]
    assert scan[2] <= beside[0]
    assert (scan[2] - scan[0], scan[3] - scan[1]) == (beside[2] - beside[0], beside[3] - beside[1])


def test_the_name_can_be_read_on_a_phone(tmp_path: Path) -> None:
    sample = plain("wall", "H")
    write_pictures(tmp_path, sample)

    sheet = np.array(samples.sheet([sample], tmp_path)).astype(int)

    _, top, _, _ = where(Image.fromarray(sheet.astype(np.uint8)), Picture.OVERCAST)
    ink = np.abs(sheet[:top] - sheet[0, 0]).max(axis=2) > 100
    rows = np.nonzero(ink.any(axis=1))[0]
    letter = np.argmax(np.diff(rows, append=rows[-1] + 9) > 1) + 1  # the first line of text
    assert letter >= 40
    assert letter * 390 / 1080 >= 14


def test_a_long_name_stays_on_the_sheet(tmp_path: Path) -> None:
    short, long = plain("a", "Wall"), plain("b", "A window of the nave with its frame and balcony")
    for sample in (short, long):
        write_pictures(tmp_path, sample)

    one, two = (np.array(samples.sheet([sample], tmp_path)) for sample in (short, long))

    assert len(two) > len(one)  # it has a second line
    assert (two[:, -10:] == two[0, 0]).all()


def test_a_tall_picture_does_not_make_the_sheet_long(tmp_path: Path) -> None:
    tall = Sample("door", "Door", Camera("door", (0, -5, 1), (0, 0, 1), 35, (300, 900)), print)
    for kind in tall.pictures:
        path = samples.path(tmp_path, tall, kind)
        Image.new("RGB", (300, 900), COLOURS[kind]).save(path)

    sheet = samples.sheet([tall], tmp_path)

    left, top, right, foot = where(sheet, Picture.OVERCAST)
    assert foot - top == 510  # no taller than its column is wide
    assert (right - left) / (foot - top) == pytest.approx(1 / 3, abs=0.01)  # the whole picture
    assert left + right == pytest.approx(20 + 530, abs=2)  # in the middle of its column
    assert where(sheet, Picture.AFTERNOON)[1] == top


def test_a_sample_takes_little_more_room_than_its_pictures(tmp_path: Path) -> None:
    """So that a phone shows a whole one, and the next one is not far away."""
    listed = [plain(f"tile-{i}", "Roof tile") for i in range(5)]
    for sample in listed:
        write_pictures(tmp_path, sample)

    one, all_ = (samples.sheet(some, tmp_path).height for some in (listed[:1], listed))

    pictures = round(510 * 480 / 640)
    assert (all_ - one) / 4 <= pictures + 120


def test_a_sample_without_pictures_is_not_on_the_sheet(tmp_path: Path) -> None:
    one, other = plain("wall", "Red wall"), plain("tile", "Roof tile")
    write_pictures(tmp_path, one)

    alone = samples.sheet([one], tmp_path)

    np.testing.assert_array_equal(np.array(samples.sheet([one, other], tmp_path)), np.array(alone))


# --- the kit


def test_the_kit_reads_no_region() -> None:
    kit = Path(assembly.__file__).with_name("church") / "kit"
    assert (kit / "samples.py").is_file()

    assert assembly.imports_of_regions(kit) == []


@pytest.mark.parametrize(
    ("line", "is_found"),
    [
        ("from rebuild.church.regions import towers", True),
        ("import rebuild.church.regions.towers as t", True),
        ("from ..regions.towers import HEIGHT", True),
        ("def build():\n    from rebuild.church.regions.towers import HEIGHT", True),
        ("from rebuild.church.kit import windows", False),
        ("from rebuild.region import Region", False),
    ],
)
def test_a_kit_that_reads_a_region_is_found(tmp_path: Path, line: str, is_found: bool) -> None:
    (tmp_path / "doors.py").write_text(line)

    assert assembly.imports_of_regions(tmp_path) == ([("doors.py", "towers")] if is_found else [])


# --- with Blender


@pytest.fixture(scope="module")
def scan(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An output folder with a blueprint of the small house."""
    folder = tmp_path_factory.mktemp("scan")
    building = Building.read(scene.FOLDER)
    model, cloud = scene.write_model(folder / "house.glb"), scene.write_scan(folder / "house.ply")
    made = blueprint.make(building, cloud, model, folder / "out", with_pictures=False)
    drawings.write_scan_file(model, building.frame, made.scan_file)
    return folder / "out"


def pixels(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB")).astype(int)


@pytest.mark.blender
def test_samples_in_both_lights_without_a_region(
    house: House, scan: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, out = house(), tmp_path / "out"
    shutil.copytree(scan, out)
    for script in (folder / "regions").glob("*.py"):
        script.write_text("def build(site):\n    pass\n")
    where = ["--building", str(folder), "--out", str(out)]
    assert main(["build", *where]) == 0
    church = {path.name: path.read_bytes() for path in out.glob("church.*")}
    assert len(church) == 3

    assert main(["samples", *where, "--twice"]) == 0

    assert "no difference" in capsys.readouterr().out
    assert {path.name: path.read_bytes() for path in out.glob("church.*")} == church
    made = out / "samples"
    assert sorted(path.name for path in made.iterdir()) == [
        "ball-afternoon.png", "ball-overcast.png", "samples.blend", "samples.json", "samples.npz",
        "sheet.png", "window-afternoon.png", "window-beside.png", "window-overcast.png",
        "window-scan.png",
    ]  # fmt: skip
    assert Image.open(made / "sheet.png").width == 1080
    # The ball is alone in its pictures, and red.
    ball = pixels(made / "ball-overcast.png")
    assert ball[120, 160, 0] > 1.5 * ball[120, 160, 2]
    assert np.ptp(ball[:10], axis=2).max() < 20
    assert (pixels(made / "ball-afternoon.png") != ball).any()
    # Scan and sample show the same box at the same scale: the window begins at the same pixel.
    for name in ("window-scan", "window-beside"):
        assert pixels(made / f"{name}.png").shape == (200, 160, 3)
    is_pane = pixels(made / "window-scan.png")[:, :, 0] < 130
    down, across = np.nonzero(is_pane)
    assert [across.min(), across.max() + 1, down.min(), down.max() + 1] == pytest.approx(
        [40, 120, 40, 160], abs=2
    )

    # One of them again. The others stay as they are.
    before = {path.name: path.stat().st_mtime_ns for path in made.glob("*.png")}
    assert main(["samples", *where, "--only", "ball"]) == 0
    after = {path.name: path.stat().st_mtime_ns for path in made.glob("*.png")}
    changed = {name for name in after if after[name] != before[name]}
    assert changed == {"ball-afternoon.png", "ball-overcast.png", "sheet.png"}


@pytest.mark.blender
@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("bpy.data.images.new('photo', 8, 8)", "the sample 'ball' uses the image 'photo'"),
        ("bpy.ops.mesh.primitive_cube_add()", "the sample 'ball' made 'Cube' and neither handed"),
        ("raise ValueError('no such size')", r"the sample 'ball' failed(.|\n)*no such size"),
        ("stage.outlines('north')", "'ball' asks for the outlines of the wall 'north'.*right"),
    ],
)
def test_what_a_sample_may_not_do(house: House, tmp_path: Path, line: str, message: str) -> None:
    building = Building.read(house("# MORE", line))

    with pytest.raises(LidarTo3dError, match=message):
        samples.build(building, tmp_path / "out")

    assert not list((tmp_path / "out").glob("**/*.blend"))


@pytest.mark.blender
def test_noise_with_the_clock_as_its_seed_is_found(house: House, tmp_path: Path) -> None:
    line = "import time; thing.modifiers.new('x', 'DISPLACE').strength = time.time_ns() % 997 / 1e4"
    building = Building.read(house("# MORE", line))

    with pytest.raises(LidarTo3dError, match="part 'Ball' has its corners in other places"):
        samples.build(building, tmp_path / "out", twice=True)


MATERIALS = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
from rebuild.church import kit
from rebuild.church.kit import materials
from rebuild.for_blender.nodes import Nodes, srgb
from rebuild.for_blender.site import RefusedError

bpy.ops.wm.read_factory_settings(use_empty=True)
made = []


def make():
    made.append(1)
    return bpy.data.materials.new("anything")


materials.MAKERS["test plaster"] = make
first, second = kit.material("test plaster"), kit.material("test plaster")
assert first == second and len(made) == 1
assert [material.name for material in bpy.data.materials] == ["test plaster"]

nodes = Nodes(first)
x, y, z = nodes.split(nodes.position)
place = nodes.vector(nodes.add(x, 1), nodes.multiply(y, 2), nodes.subtract(z, 1))
depth = nodes.larger(nodes.smaller(nodes.attribute("repair"), 1), nodes.noise(place, 3, seed=2))
colour = nodes.mix(depth, srgb(255, 0, 0), srgb(0, 0, 0))
nodes.finish(colour, 0.5, normal=nodes.bump(depth, 0.01), Metallic=1, Specular_IOR_Level=0.2)
surface = next(n for n in first.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
assert surface.inputs["Metallic"].default_value == 1
assert all(surface.inputs[name].is_linked for name in ("Base Color", "Normal"))
assert srgb(255, 0, 0) == (1, 0, 0)

try:
    kit.material("gold")
except RefusedError as error:
    assert "'gold'" in str(error)
else:
    raise AssertionError("no material is called gold")
"""


@pytest.mark.blender
def test_a_material_of_the_kit_is_made_once(tmp_path: Path) -> None:
    (tmp_path / "script.py").write_text(MATERIALS)

    run_script(tmp_path / "script.py")


def test_the_red_wall_of_the_church_is_beside_the_scan() -> None:
    """The list is read without Blender, though its materials are made there."""
    building = Building.read(Path(assembly.__file__).with_name("church"))

    (wall,) = samples.chosen(samples.read(building), ["red-wall"])

    assert wall.rows[0] == (Picture.SCAN, Picture.BESIDE)
    assert wall.place is not None
    # The bay of the right nave wall between two of its pilasters, 5 m wide.
    assert wall.place.side is Side.RIGHT
    _, y0, z0, _, y1, z1 = wall.place.box.numbers
    assert (y0, z0, y1, z1) == (18.71, 2.04, 23.80, 6.61)


def test_only_known_samples() -> None:
    listed = [plain("a", "A"), plain("b", "B")]

    assert samples.chosen(listed, []) == listed
    assert samples.chosen(listed, ["b"]) == listed[1:]
    with pytest.raises(InputError, match="no sample 'c'"):
        samples.chosen(listed, ["c"])
