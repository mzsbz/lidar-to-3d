"""Film pictures: the recorded cameras, and the two lights in which the look is judged."""

import shutil
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
from PIL import Image

from lidar_to_3d import InputError, LidarTo3dError
from lidar_to_3d.blender import run_script
from rebuild import drawings, film
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.building import CHURCH, Building
from rebuild.drawings import Light, Shot
from rebuild.views import Camera, Side, View


@pytest.fixture
def house(tmp_path: Path) -> Path:
    return Path(shutil.copytree(scene.FOLDER, tmp_path / "house"))


def without_film(folder: Path) -> Building:
    text = (folder / "building.toml").read_text()
    assert "[[film]]" in text
    (folder / "building.toml").write_text(text[: text.index("[[film]]")])
    return Building.read(folder)


# --- the cameras


def test_the_six_cameras_of_the_church() -> None:
    """As docs/arcs/open/agent-rebuild/design-look.md has them."""
    size = (1920, 1080)

    assert Building.read(CHURCH).film == [
        Camera("main", (29, -31, 1.5), (1, 5, 11.2), 28, size),
        Camera("straight-on", (0, -70, 4), (0, 0, 13), 52, size),
        Camera("right-side", (26, 34, 2.8), (9.5, 13, 7), 24, size),
        Camera("door", (3.8, -12.5, 1.2), (-0.4, 0, 5), 28, size),
        Camera("belfry", (-4, -19, 19), (-9.3, 2, 17.5), 52, size),
        Camera("air", (-34, -36, 32), (0, 17, 7), 32, size),
    ]


def test_a_film_camera_stands_somewhere(house: Path) -> None:
    with (house / "building.toml").open("a") as file:
        file.write(
            '\n[[film]]\nname = "flat"\nside = "front"\nbox = [0, 0, 0, 1, 1, 1]\nscale = 9\n'
        )

    with pytest.raises(LidarTo3dError, match=r"\[\[film\]\] 2: 'position' is missing"):
        Building.read(house)


def test_every_camera_in_both_lights(tmp_path: Path) -> None:
    shots = film.shots(Building.read(CHURCH), tmp_path)

    assert len(shots) == 12
    assert {shot.light for shot in shots} == {Light.AFTERNOON, Light.OVERCAST}
    assert shots[0].path == tmp_path / "film" / "main-afternoon.png"
    assert len({shot.path for shot in shots}) == 12


def test_one_camera_and_one_light(tmp_path: Path) -> None:
    building = Building.read(CHURCH)

    (shot,) = film.shots(building, tmp_path, ["door"], Light.OVERCAST)

    assert (shot.camera.name, shot.light) == ("door", Light.OVERCAST)
    assert len(film.shots(building, tmp_path, ["door", "air"])) == 4
    with pytest.raises(InputError, match=r"no film camera 'roof'.*'main', .* or 'air'"):
        film.shots(building, tmp_path, ["roof"])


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
def test_without_a_gpu(plain: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    shots = [
        Shot(CORNER, light, tmp_path / f"{light}.png")
        for light in (Light.AFTERNOON, Light.OVERCAST)
    ]

    assert drawings.render(plain / "white.blend", shots) == "CPU"

    for shot in shots:
        assert np.ptp(pixels(shot.path)) > 20  # not blank. White on a white sky has about 48
