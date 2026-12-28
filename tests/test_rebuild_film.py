"""Film pictures: the recorded cameras, and the two lights in which the look is judged."""

import shutil
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from PIL import Image
from rebuild_church import Made

from lidar_to_3d import InputError, LidarTo3dError
from lidar_to_3d.blender import run_script
from rebuild import assembly, blueprint, drawings, film, floor
from rebuild.__main__ import main
from rebuild.assembly import Church
from rebuild.box import Box
from rebuild.building import CHURCH, Building
from rebuild.drawings import Light, Shot
from rebuild.parts import PartsList, Region
from rebuild.surface import Solid, Surface
from rebuild.views import Camera, Side, View
from rebuild.volumes import Volumes


@pytest.fixture
def house(tmp_path: Path) -> Path:
    return Path(shutil.copytree(scene.FOLDER, tmp_path / "house"))


def without_film(folder: Path) -> Building:
    text = (folder / "building.toml").read_text()
    assert "[[film]]" in text
    (folder / "building.toml").write_text(text[: text.index("[[film]]")])
    return Building.read(folder)


# --- the cameras


def test_the_nine_cameras_of_the_church() -> None:
    """As docs/arcs/closed/2026-12-29-agent-rebuild/design-look.md has them."""
    size = (1920, 1080)
    mirrored = (-1, -0.42)

    assert Building.read(CHURCH).film == [
        Camera("main", (29, -31, 1.5), (1, 5, 12.8), 25, size),
        Camera("straight-on", (0, -70, 4), (0, 0, 13), 50, size),
        Camera("right-side", (26, 34, 2.8), (9.5, 13, 7), 24, size),
        Camera("door", (3.8, -12.5, 1.2), (-0.4, 0, 4.4), 23, size),
        Camera("belfry", (-4, -19, 19), (-9.3, 2, 17.5), 52, size),
        Camera("air", (-34, -36, 32), (0, 17, 7), 32, size, mirrored),
        Camera("left-side", (-26, 34, 2.8), (-9.5, 13, 7), 24, size, mirrored),
        Camera("back-right", (27, 66, 5), (3, 38, 8.6), 32, size, (1, 0.35)),
        Camera("back-left", (-27, 64, 5), (-4, 38, 8.6), 32, size, (-1, 0.35)),
    ]


def seen_from(camera: Camera, places: np.ndarray) -> np.ndarray:
    """On which pixel each place is, from the upper left corner."""
    axes = camera.for_blender()
    right, up = np.array(axes["right"]), np.array(axes["up"])
    towards = np.asarray(places, dtype=float) - camera.position
    ahead = towards @ np.cross(up, right)
    assert (ahead > 0).all()
    width, height = camera.size
    scale = camera.lens / 36 * width / ahead
    return np.stack(
        [width / 2 + scale * (towards @ right), height / 2 - scale * (towards @ up)], axis=-1
    )


# What each picture has to show whole.
WHOLE = {
    "main": ["rods", "lowest step"],
    "straight-on": ["rods", "lowest step"],
    "door": ["lowest step", "front windows"],
}


@pytest.mark.parametrize("name", list(WHOLE))
def test_nothing_of_the_front_is_cut_off(name: str) -> None:
    building = Building.read(CHURCH)
    volumes, parts = Volumes.read(building.volumes), PartsList.read(building.parts)
    towers = (volumes.module.LEFT_TOWER, volumes.module.RIGHT_TOWER)
    (step,) = [shape for shape in volumes.rough[Region.FRONT] if shape.name == "Rough step 1"]
    frames = parts.find(19)
    assert frames is not None and "frames of the three front windows" in frames.name
    places = {
        "rods": [(*tower.axis, tower.rod) for tower in towers],
        # The part of it below z 0 is buried.
        "lowest step": np.maximum(step.vertices, (-np.inf, -np.inf, 0)),
        "front windows": [
            (x, place.lower[1], place.upper[2])
            for place in frames.places
            for x in (place.lower[0], place.upper[0])
        ],
    }
    (camera,) = [camera for camera in building.film if camera.name == name]

    found = np.concatenate([seen_from(camera, np.array(places[what])) for what in WHOLE[name]])

    assert found.min() >= 10
    assert (found <= np.array(camera.size) - 10).all()


@pytest.fixture(scope="module")
def shares() -> dict[tuple[str, str], float]:
    """How much of each picture shows a surface, by the camera and what is seen of the rough church.

    That is a region alone, or a region and where its surface faces.
    """
    building = Building.read(CHURCH)
    rough = Volumes.read(building.volumes).rough
    shapes = [(region, shape) for region in Region for shape in rough[region]]
    starts = np.cumsum([0, *(len(shape.vertices) for _, shape in shapes)])
    surface = Surface(
        np.concatenate([shape.vertices for _, shape in shapes]),
        np.concatenate(
            [shape.triangles + start for (_, shape), start in zip(shapes, starts, strict=False)]
        ),
    )
    region_of = np.repeat(
        [str(region) for region, _ in shapes], [len(shape.triangles) for _, shape in shapes]
    )
    solid, result = Solid(surface), {}
    for camera in building.film:
        axes = camera.for_blender()
        right, up = np.array(axes["right"]), np.array(axes["up"])
        width, height = camera.size
        # Every tenth pixel, both ways.
        x, y = np.meshgrid(np.arange(5, width, 10), np.arange(5, height, 10))
        ways = (
            np.cross(up, right) * camera.lens / 36 * width
            + (x.ravel() - width / 2)[:, None] * right
            + (height / 2 - y.ravel())[:, None] * up
        )
        ways /= np.linalg.norm(ways, axis=1, keepdims=True)
        length, triangle = solid.first_hit(np.tile(camera.position, (len(ways), 1)), ways)
        is_hit = np.isfinite(length)
        normal, region = surface.normals[triangle[is_hit]], region_of[triangle[is_hit]]
        for name in Region:
            is_seen = region == str(name)
            result[camera.name, str(name)] = is_seen.sum() / len(ways)
            for side, faces in (("left", -normal[:, 0]), ("right", normal[:, 0])):
                share = (is_seen & (faces > 0.9)).sum() / len(ways)
                result[camera.name, f"{name} {side}"] = share
            result[camera.name, f"{name} roof"] = (
                is_seen & (normal[:, 2] > 0.8) & (normal[:, 2] < 0.95)
            ).sum() / len(ways)
    return result


@pytest.mark.parametrize(
    ("camera", "what", "least"),
    [
        ("right-side", "nave right", 0.25),
        ("left-side", "nave left", 0.25),
        ("back-right", "rear_wing", 0.10),
        ("back-left", "rear_wing", 0.10),
        ("belfry", "nave roof", 0.05),
    ],
)
def test_the_film_cameras_show_every_side(
    shares: dict[tuple[str, str], float], camera: str, what: str, least: float
) -> None:
    assert shares[camera, what] > least


def test_a_film_camera_stands_somewhere(house: Path) -> None:
    with (house / "building.toml").open("a") as file:
        file.write(
            '\n[[film]]\nname = "flat"\nside = "front"\nbox = [0, 0, 0, 1, 1, 1]\nscale = 9\n'
        )

    with pytest.raises(LidarTo3dError, match=r"\[\[film\]\] 2: 'position' is missing"):
        Building.read(house)


def test_a_sun_without_a_side(house: Path) -> None:
    text = (house / "building.toml").read_text()
    (house / "building.toml").write_text(text.replace("[[film]]", "[[film]]\nsun = [0, 0]"))

    with pytest.raises(LidarTo3dError, match=r"\[\[film\]\] 1: 'sun' .* 0, 0"):
        Building.read(house)


def test_every_camera_in_both_lights(tmp_path: Path) -> None:
    shots = film.shots(Building.read(CHURCH), tmp_path)

    assert len(shots) == 18
    assert {shot.light for shot in shots} == {Light.AFTERNOON, Light.OVERCAST}
    assert shots[0].path == tmp_path / "film" / "main-afternoon.png"
    assert len({shot.path for shot in shots}) == 18


def test_one_camera_and_one_light(tmp_path: Path) -> None:
    building = Building.read(CHURCH)

    (shot,) = film.shots(building, tmp_path, ["door"], Light.OVERCAST)

    assert (shot.camera.name, shot.light) == ("door", Light.OVERCAST)
    assert len(film.shots(building, tmp_path, ["door", "air"])) == 4
    with pytest.raises(InputError, match=r"no film camera 'roof'.*'main', .* or 'back-left'"):
        film.shots(building, tmp_path, ["roof"])


def test_the_late_afternoon_with_other_temperatures(tmp_path: Path) -> None:
    building = Building.read(CHURCH)

    shots = film.shots(building, tmp_path, ["main"], kelvin=[4300, 5000, 4300])

    assert [(shot.path.name, shot.light, shot.kelvin) for shot in shots] == [
        ("main-afternoon-4300K.png", Light.AFTERNOON, 4300),
        ("main-afternoon-5000K.png", Light.AFTERNOON, 5000),
    ]
    assert film.shots(building, tmp_path, ["main"], Light.AFTERNOON, [4300]) == shots[:1]
    assert {shot.kelvin for shot in film.shots(building, tmp_path)} == {None}


def test_a_large_picture_of_one_camera(
    house: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (camera,) = Building.read(house).film
    out, drawn = tmp_path / "out", []
    out.mkdir()
    (out / assembly.FILE).touch()

    def render(_: Path, shots: Sequence[Shot], __: object) -> None:
        drawn.extend(shots)

    monkeypatch.setattr(drawings, "render", render)
    where = ["--building", str(house), "--out", str(out)]
    assert main(["film", *where, "--only", "corner", "--light", "afternoon", "--large"]) == 0

    larger = replace(camera, size=(1280, 720))
    path = out / "film" / "corner-afternoon-large.png"
    assert drawn == [Shot(larger, Light.AFTERNOON, path)]


@pytest.mark.parametrize("kelvin", [2000, 10000])
def test_the_ends_of_the_temperatures(tmp_path: Path, kelvin: int) -> None:
    assert film.shots(Building.read(CHURCH), tmp_path, ["main"], kelvin=[kelvin])


@pytest.mark.parametrize(
    ("options", "message"),
    [
        (["--kelvin", "4300", "--light", "overcast"], "only the late afternoon has a temperature"),
        (["--kelvin", "1999"], "from 2000 to 10000 kelvin, and 1999"),
        (["--kelvin", "4300", "10001"], "from 2000 to 10000 kelvin, and 10001"),
        (["--scan", "--kelvin", "4300"], "the scan is drawn without any light"),
        (["--scan", "--light", "overcast"], "the scan is drawn without any light"),
        (["--scan", "--only", "roof"], "no film camera 'roof'"),
    ],
)
def test_options_of_film_that_make_no_sense(
    house: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    options: list[str],
    message: str,
) -> None:
    with pytest.raises(SystemExit) as caught:
        main(["film", "--building", str(house), "--out", str(tmp_path / "out"), *options])

    assert caught.value.code == 2
    assert message in capsys.readouterr().err


def test_the_scan_from_the_film_cameras(tmp_path: Path) -> None:
    building = Building.read(CHURCH)

    shots = film.shots_of_scan(building, tmp_path, ["door", "main"])

    assert [shot.path for shot in shots] == [
        tmp_path / "film" / "main-scan.png",
        tmp_path / "film" / "door-scan.png",
    ]
    assert {shot.light for shot in shots} == {Light.NONE}
    assert [shot.camera for shot in shots] == [building.film[0], building.film[3]]


def test_the_scan_without_a_blueprint(
    house: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["film", "--scan", "--building", str(house), "--out", str(tmp_path / "out")])

    assert code == 1
    assert "python -m rebuild blueprint --scan" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_a_building_without_film_cameras(
    house: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    building = without_film(house)
    assert building.film == []

    code = main(["film", "--building", str(house), "--out", str(tmp_path / "out")])

    assert code == 1
    printed = capsys.readouterr().err
    assert "building.toml" in printed
    assert "[[film]]" in printed
    assert not (tmp_path / "out").exists()


# --- the lights, with Blender

PLAIN_HOUSE = """
import sys
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
material = bpy.data.materials.new("plain")
material.use_nodes = True
shader = material.node_tree.nodes["Principled BSDF"]
shader.inputs["Base Color"].default_value = (*map(float, sys.argv[-3:]), 1)
shader.inputs["Roughness"].default_value = 1
shader.inputs["Specular IOR Level"].default_value = 0
bpy.ops.mesh.primitive_cube_add(size=4, location=(0, 0, 2))
bpy.context.object.data.materials.append(material)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-4])
"""

SIDES = {
    side: View(str(side), side, Box.of([-2.5, -2.5, 0.5, 2.5, 2.5, 3.5]), 40)
    for side in (Side.LEFT, Side.RIGHT, Side.FRONT)
}
CORNER = Camera("corner", (9, -9, 2), (0, 0, 2), 35, (320, 180))


@pytest.fixture(scope="module")
def plain(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A white house, a grey one, and one in the red of the church's plaster."""
    folder = tmp_path_factory.mktemp("plain")
    (folder / "house.py").write_text(PLAIN_HOUSE)
    colours = {"white": (0.8,) * 3, "grey": (0.18,) * 3, "red": (0.42, 0.20, 0.13)}
    for name, colour in colours.items():
        run_script(folder / "house.py", str(folder / f"{name}.blend"), *map(str, colour))
    return folder


def pixels(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB")).astype(float)


def middle(path: Path) -> np.ndarray:
    """The mean colour in the middle of a picture, where the wall is."""
    picture = pixels(path)
    height, width = picture.shape[:2]
    return picture[height // 3 : -height // 3, width // 3 : -width // 3].mean(axis=(0, 1))


@pytest.mark.blender
def test_the_right_side_is_lit_in_the_late_afternoon(plain: Path, tmp_path: Path) -> None:
    shots = [
        Shot(SIDES[side], light, tmp_path / f"{side}-{light}.png")
        for side, light in (
            (Side.LEFT, Light.AFTERNOON),
            (Side.RIGHT, Light.AFTERNOON),
            (Side.RIGHT, Light.OVERCAST),
        )
    ]
    drawings.render(plain / "white.blend", shots)
    left, right, overcast = (middle(shot.path) for shot in shots)

    assert right.mean() > left.mean() + 40
    # A white wall is 1.11 times as red, measured by its share to blue.
    assert right[0] / right[2] > 1.08 * overcast[0] / overcast[2]


@pytest.mark.blender
def test_the_late_afternoon_does_not_bleach(plain: Path, tmp_path: Path) -> None:
    """Too much light turns a red wall into salmon, and too little a white one into grey."""
    lit = {}
    for house in ("red", "white"):
        shots = [
            Shot(SIDES[Side.RIGHT], light, tmp_path / f"{house}-{light}.png")
            for light in (Light.AFTERNOON, Light.OVERCAST)
        ]
        drawings.render(plain / f"{house}.blend", shots)
        lit[house] = [middle(shot.path) for shot in shots]
    afternoon, overcast = lit["red"]

    assert afternoon.mean() < 1.05 * overcast.mean()
    assert afternoon[0] - afternoon[2] > 1.4 * (overcast[0] - overcast[2])
    assert lit["white"][0].mean() > 190


@pytest.mark.blender
def test_a_cooler_sun_is_less_red(plain: Path, tmp_path: Path) -> None:
    shots = [
        Shot(SIDES[Side.RIGHT], Light.AFTERNOON, tmp_path / f"{kelvin}.png", kelvin=kelvin)
        for kelvin in (None, 4300, 3700, 5000)
    ]
    drawings.render(plain / "white.blend", shots)
    usual, chosen, warm, cool = (middle(shot.path) for shot in shots)

    assert usual == pytest.approx(chosen, abs=0.5)  # 4300 is the recorded one
    assert warm[0] / warm[2] > 1.05 * cool[0] / cool[2]


def in_squares(path: Path) -> np.ndarray:
    """The mean colour of each square of 10 pixels."""
    picture = pixels(path)
    height, width = picture.shape[:2]
    return picture.reshape(height // 10, 10, width // 10, 10, 3).mean(axis=(1, 3))


@pytest.mark.blender
def test_a_camera_with_a_sun_of_its_own(plain: Path, tmp_path: Path) -> None:
    x, y, z = CORNER.position
    other = replace(CORNER, name="other", position=(-x, y, z), sun=(-1, -0.42))
    cameras = (other, CORNER)  # so its sun has to be gone from the picture after it
    shots = [Shot(each, Light.AFTERNOON, tmp_path / f"{each.name}.png") for each in cameras]
    drawings.render(plain / "white.blend", shots)
    mirrored, usual = (in_squares(shot.path) for shot in shots)

    assert np.abs(mirrored[:, ::-1] - usual).max() <= 3


WITH_SHADOW = """
import sys
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
material = bpy.data.materials.new("plain")
bpy.ops.mesh.primitive_plane_add(size=40)
bpy.context.object.data.materials.append(material)
bpy.ops.mesh.primitive_cube_add(size=2, location=(3, 0, 0))
bpy.context.object.data.materials.append(material)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
"""


@pytest.mark.blender
def test_a_cooler_sun_throws_the_same_shadow(tmp_path: Path) -> None:
    (tmp_path / "house.py").write_text(WITH_SHADOW)
    run_script(tmp_path / "house.py", str(tmp_path / "house.blend"))
    above = View("above", Side.TOP, Box.of([-4, -4, -0.1, 5, 5, 3]), 40)
    shots = [
        Shot(above, Light.AFTERNOON, tmp_path / f"{kelvin}.png", kelvin=kelvin)
        for kelvin in (3700, 5000)
    ]

    drawings.render(tmp_path / "house.blend", shots)

    dark = []
    for shot in shots:
        light = pixels(shot.path).mean(axis=2)
        assert np.ptp(light) > 40
        dark.append(light < (light.min() + light.max()) / 2)
    assert 0.05 < dark[0].mean() < 0.6
    assert np.mean(dark[0] != dark[1]) < 0.002
    # A shift of 3 pixels, 7.5 cm, would be noticed.
    assert np.mean(dark[0] != np.roll(dark[1], 3, axis=1)) > 0.002


@pytest.mark.blender
def test_the_overcast_light_does_not_tint(plain: Path, tmp_path: Path) -> None:
    shots = [Shot(view, Light.OVERCAST, tmp_path / f"{view.name}.png") for view in SIDES.values()]
    drawings.render(plain / "grey.blend", shots)

    for shot in shots:
        wall = pixels(shot.path)[:, 40:160]  # the house without the sky beside it
        assert np.ptp(wall, axis=2).max() <= 2
        # 18 % grey is 118 of 255 in an even light.
        assert wall.mean() == pytest.approx(118, abs=12)


@pytest.mark.blender
def test_the_sky_is_visible(plain: Path, tmp_path: Path) -> None:
    drawings.render(plain / "white.blend", [Shot(CORNER, Light.AFTERNOON, tmp_path / "sky.png")])

    picture = np.array(Image.open(tmp_path / "sky.png").convert("RGBA"))
    assert picture[..., 3].min() == 255  # no hole where nothing stands
    assert picture[5, :, :3].mean() > 30


@pytest.mark.blender
@pytest.mark.parametrize("light", [Light.SOFT, Light.GREY])
@pytest.mark.parametrize("may_use_gpu", [False, True])
def test_a_comparison_picture_after_a_film_picture(
    plain: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, light: Light, may_use_gpu: bool
) -> None:
    if not may_use_gpu:
        monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    alone, after = tmp_path / "alone.png", tmp_path / "after.png"
    drawings.render(plain / "white.blend", [Shot(CORNER, light, alone)])

    film_shots = [
        Shot(CORNER, kind, tmp_path / f"{kind}.png") for kind in (Light.AFTERNOON, Light.OVERCAST)
    ]
    device = drawings.render(plain / "white.blend", [*film_shots, Shot(CORNER, light, after)])

    difference = np.abs(np.array(Image.open(after)).astype(int) - np.array(Image.open(alone)))
    if device == "CPU":
        assert not difference.any()
        return
    # Two pictures that a GPU draws alone differ as well, in a few values of a million.
    assert difference.max() <= 1
    assert np.count_nonzero(difference) < 1e-4 * difference.size


# --- the floor

SIDE = 12  # the entry of the side of the ground
GROUND = """
from rebuild.for_blender.site import mesh_object
from rebuild.volumes import box


def build(site):
    ground = mesh_object(box("ground", (-7, -6, -0.1, 7, 12, 0)))
    site.add(ground, "Ground", entry=13, seen="seen")
    side = mesh_object(box("side", (-7, -6, -0.4, 7, 12, -0.1)))
    site.add(side, "Side of the ground", entry=12, seen="invented")
"""
FLOOR = """
[floor]
entry = 12
colour = [205, 203, 200]
bounce = [124, 117, 113]
fade = [30, 110]

[frame]"""


@pytest.fixture
def on_ground(house: Path) -> Building:
    """The small house on a piece of ground, whose side is entry 12."""
    text = (house / "building.toml").read_text()
    (house / "building.toml").write_text(text.replace("\n[frame]", FLOOR))
    (house / "regions" / "surroundings.py").write_text(GROUND)
    with (house / "parts.toml").open("a") as file:
        for number, seen, box in (
            (12, "invented", [-7, -6, -0.4, 7, 12, -0.1]),
            (13, "seen", [-7, -6, -0.1, 7, 12, 0]),
        ):
            file.write(
                f'\n[[part]]\nnumber = {number}\nname = "Ground {number}"\n'
                f'region = "surroundings"\naction = "build"\nseen = "{seen}"\nplaces = [{box}]\n'
            )
    return Building.read(house)


def uneven_ground() -> Church:
    """A church whose ground rises by 2 m to the back, with a mound of 50 cm at its right edge."""
    y = np.linspace(-6, 12, 73)
    right = np.column_stack([np.full(73, 7.0), y, (y + 6) / 9 + 0.5 * np.exp(-((y - 3) ** 2))])
    top = np.concatenate([[(-7, -6, 0)], right, [(-7, 12, 2)]])
    here = np.arange(len(top))
    beside, below = np.roll(here, -1), len(top)
    faces = [[here + below, beside + below, beside], [here + below, beside, here]]
    vertices = np.concatenate([top, top - (0, 0, 0.4)])
    side = scene.Surface(vertices, np.concatenate([np.stack(f, 1) for f in faces]), vertices)
    return churches.church([Made("Side", "surroundings", side, SIDE)])


def test_the_floor_is_one_plane_below_the_ground(on_ground: Building) -> None:
    church = uneven_ground()
    sheet = floor.of(on_ground, church)

    assert sheet is not None

    # The highest plane that is nowhere above the lower edge touches it all around but at the mound.
    def plane(places: np.ndarray) -> np.ndarray:
        return (places[..., 1] + 6) / 9 - 0.4

    np.testing.assert_allclose(sheet.corners[:, 2], plane(sheet.corners), atol=1e-5)
    assert np.abs(sheet.corners[:, :2] - sheet.middle).min() >= 110
    # Upright faces go down to it from the whole edge, each from where the one before it ended.
    low, high = sheet.strip[:, :2], sheet.strip[:, 2:]
    vertices = church.surface.vertices
    edge = vertices[len(vertices) // 2 :].astype(float)
    begin = next(i for i in range(len(edge)) if np.allclose(edge[i], high[0, 1]))
    np.testing.assert_allclose(high[:, 1], np.roll(edge, -begin, axis=0), atol=1e-6)
    np.testing.assert_allclose(high[:, 0], np.roll(high[:, 1], -1, axis=0), atol=1e-6)
    np.testing.assert_allclose(low[..., :2], high[:, ::-1, :2], atol=1e-6)
    assert (low[..., 2] <= plane(low)).all()


def test_a_floor_needs_the_side_of_the_ground(on_ground: Building) -> None:
    """While the ground is rough there is no floor. Once it is built, its side has to be there."""
    rough = churches.church(churches.built_house())
    ground = scene.slab((-7, -6, -0.1, 7, 12, 0), cells=1)
    without = churches.church([Made("Ground", "surroundings", ground, 13)])

    assert floor.of(on_ground, rough) is None
    with pytest.raises(LidarTo3dError, match=r"floor.*entry 12.*no part"):
        floor.of(on_ground, without)


@pytest.mark.blender
def test_the_floor_has_no_line_at_the_horizon(on_ground: Building, tmp_path: Path) -> None:
    church = assembly.build(on_ground, tmp_path)
    # It looks past the right side of the house. The shadow falls to the left.
    camera = Camera("level", (9, -20, 2), (9, 0, 2), 25, (960, 540))
    shots = [Shot(camera, light, tmp_path / f"{light}.png") for light in film.LIGHTS]

    drawings.render(tmp_path / assembly.FILE, shots, floor.of(on_ground, church))

    for shot in shots:
        rows = pixels(shot.path)[270 - 40 : 270 + 40, 560:940].mean(axis=(1, 2))
        assert np.abs(np.diff(rows)).max() <= 6, shot.light
        assert rows.min() > 100, shot.light  # neither a dark plain nor the dark lower sky


@pytest.mark.blender
def test_the_floor_is_only_in_film_pictures(on_ground: Building, tmp_path: Path) -> None:
    church = assembly.build(on_ground, tmp_path)
    assert not [part.name for part in church.parts if "floor" in part.name.lower()]
    camera = Camera("street", (6, -16, 3), (0, 0, 2), 28, (320, 180))
    shots = {
        name: Shot(camera, light, tmp_path / f"{name}.png")
        for name, light in (
            ("alone", Light.SOFT),
            ("before", Light.OVERCAST),
            ("film", Light.OVERCAST),
            ("after", Light.SOFT),
        )
    }

    drawings.render(tmp_path / assembly.FILE, [shots["alone"], shots["before"]])
    sheet = floor.of(on_ground, church)
    drawings.render(tmp_path / assembly.FILE, [shots["film"], shots["after"]], sheet)

    drawn = {name: np.array(Image.open(shot.path)).astype(int) for name, shot in shots.items()}
    assert np.abs(drawn["film"] - drawn["before"])[150:].max() > 20
    assert np.abs(drawn["after"] - drawn["alone"]).max() <= 1  # a GPU differs by that much


@pytest.mark.blender
def test_the_command_draws_only_what_is_asked_for(tmp_path: Path) -> None:
    where = ["--building", str(scene.FOLDER), "--out", str(tmp_path)]
    assert main(["build", *where]) == 0
    assert main(["film", *where]) == 0
    pictures = tmp_path / "film"
    names = ["corner-afternoon.png", "corner-overcast.png"]
    assert sorted(path.name for path in pictures.iterdir()) == names
    for name in names:
        assert Image.open(pictures / name).size == (640, 360)
        (pictures / name).write_bytes(b"earlier")

    assert main(["film", *where, "--only", "corner", "--light", "overcast"]) == 0

    assert (pictures / "corner-afternoon.png").read_bytes() == b"earlier"
    assert Image.open(pictures / "corner-overcast.png").size == (640, 360)


@pytest.mark.blender
def test_other_temperatures_leave_the_usual_picture(tmp_path: Path) -> None:
    where = ["--building", str(scene.FOLDER), "--out", str(tmp_path)]
    assert main(["build", *where]) == 0
    pictures = tmp_path / "film"
    pictures.mkdir()
    (pictures / "corner-afternoon.png").write_bytes(b"earlier")

    assert main(["film", *where, "--kelvin", "4300", "5000"]) == 0

    assert (pictures / "corner-afternoon.png").read_bytes() == b"earlier"
    assert sorted(path.name for path in pictures.iterdir()) == [
        "corner-afternoon-4300K.png",
        "corner-afternoon-5000K.png",
        "corner-afternoon.png",
    ]


@pytest.mark.blender
def test_the_scan_lies_on_the_film_picture(tmp_path: Path) -> None:
    building = Building.read(scene.FOLDER)
    files = scene.write_scan(tmp_path / "house.ply"), scene.write_model(tmp_path / "house.glb")
    out = tmp_path / "out"
    blueprint.make(building, *files, out)
    where = ["--building", str(scene.FOLDER), "--out", str(out)]

    assert main(["film", *where, "--scan"]) == 0  # before anything was built

    scan = np.array(Image.open(out / "film" / "corner-scan.png"))
    assert sorted(path.name for path in (out / "film").iterdir()) == ["corner-scan.png"]
    assert main(["build", *where]) == 0
    assert main(["film", *where, "--light", "afternoon"]) == 0
    built = np.array(Image.open(out / "film" / "corner-afternoon.png")).astype(int)
    assert scan.shape == built.shape == (360, 640, 4)
    # The upper right corner of the front stands before the sky, which is blue, in the warm light.
    (camera,) = building.film
    across, down = seen_from(camera, np.array([[3, 0, 6]]))[0]
    corner = {}
    is_house = scan[:, :, 3] > 127, built[:, :, 0] > built[:, :, 2]
    for name, house in zip(("scan", "built"), is_house, strict=True):
        near = house[:, int(across) - 30 : int(across) + 30]
        rows, columns = np.nonzero(near)
        corner[name] = columns[rows == rows.min()].mean() + int(across) - 30, rows.min()
        assert corner[name] == pytest.approx((across, down), abs=5), name
    assert corner["scan"] == pytest.approx(corner["built"], abs=5)
    # In the colours of the scan, without any light.
    side = seen_from(camera, np.array([[1, 0, 1]]))[0].astype(int)
    assert scan[side[1], side[0], :3].tolist() == pytest.approx(scene.COLOURS["walls"], abs=6)


@pytest.mark.blender
def test_without_a_gpu(plain: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    shots = [
        Shot(CORNER, light, tmp_path / f"{light}.png")
        for light in (Light.AFTERNOON, Light.OVERCAST)
    ]

    assert drawings.render(plain / "white.blend", shots) == "CPU"

    for shot in shots:
        assert np.ptp(pixels(shot.path)) > 20  # not blank. White on a white sky has about 48
