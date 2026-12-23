import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path

import flat
import numpy as np
import open3d as o3d
import pytest
import scene
import worker_tasks
from in_blender import look_at
from test_colouring import read_obj

from lidar_to_3d import LidarTo3dError, colouring, texturing, unwrapping, workers
from lidar_to_3d.blender import BlenderError
from lidar_to_3d.ingest import ColourCloud
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.texturing import TexturedMesh

LOOK = """
COLOURS_AT = []


def look(path):
    bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
    (thing,) = bpy.data.objects
    mesh = thing.data
    (material,) = mesh.materials
    (image,) = {node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE"}
    pixels = image.pixels[:]
    width, height = image.size

    def colour(u, v):
        column = min(int(u * width), width - 1)
        row = min(int(v * height), height - 1)
        start = (row * width + column) * image.channels
        return pixels[start : start + 3]

    def corner(loop):
        u, v = mesh.uv_layers.active.data[loop].uv
        position = thing.matrix_world @ mesh.vertices[mesh.loops[loop].vertex_index].co
        return {"position": list(position), "uv": [u, v], "colour": colour(u, v)}

    return {
        "vertices": [list(thing.matrix_world @ v.co) for v in mesh.vertices],
        "triangles": [[corner(loop) for loop in face.loop_indices] for face in mesh.polygons],
        "image size": [width, height],
        "colours": [colour(u, v) for u, v in COLOURS_AT],
    }
"""


def test_the_files_of_a_textured_mesh(tmp_path: Path) -> None:
    textured = scene.textured_mesh(tmp_path)

    folder = tmp_path / "textured-mesh"
    assert textured.path == folder / "mesh.obj"
    assert set(textured.files) == {folder / "mesh.obj", folder / "mesh.mtl", folder / "colour.png"}
    assert set(folder.iterdir()) == set(textured.files)
    textured.check()


@pytest.mark.parametrize("name", ["mesh.obj", "mesh.mtl", "colour.png"])
def test_a_missing_or_empty_file_is_named(tmp_path: Path, name: str) -> None:
    textured = scene.textured_mesh(tmp_path)
    file = tmp_path / "textured-mesh" / name

    file.write_bytes(b"")
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is empty"):
        textured.check()

    file.unlink()
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is missing"):
        textured.check()


@pytest.fixture
def no_blender(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    monkeypatch.setenv("PATH", str(tmp_path_factory.mktemp("nothing")))


def work_of(folder: Path) -> tuple[Mesh, ColourCloud, Path]:
    """What meshing and ingest leave: the rectangle with four colours."""
    work = folder / "work"
    work.mkdir()
    return scene.mesh(work), scene.colour_cloud(work), work


# The middle of each quarter of the rectangle, in the order of its colours.
QUARTERS = [(10.5, 5, 1.75), (11.5, 5, 1.75), (11.5, 5, 3.25), (10.5, 5, 3.25)]


def uvs_at(places: list, vertices: np.ndarray, triangles: np.ndarray, uvs: np.ndarray) -> list:
    """Where these places of the surface lie in the image."""
    result = []
    for place in places:
        for corners, corner_uvs in zip(vertices[triangles].astype(np.float64), uvs, strict=True):
            sides = np.column_stack([corners[1] - corners[0], corners[2] - corners[0]])
            weights, _, _, _ = np.linalg.lstsq(sides, np.array(place) - corners[0])
            if weights.min() >= 0 and weights.sum() <= 1:
                whole = np.array([1 - weights.sum(), *weights])
                result.append((whole @ corner_uvs).tolist())
                break
    assert len(result) == len(places)
    return result


@pytest.mark.usefixtures("no_blender")
@pytest.mark.parametrize("size", [512, 5000])
def test_each_quarter_has_its_colour_in_its_place(tmp_path: Path, size: int) -> None:
    mesh, colours, work = work_of(tmp_path)

    textured = texturing.run(mesh, colours, size, work)

    assert textured == TexturedMesh.at(work)
    read = o3d.io.read_triangle_mesh(textured.path, enable_post_processing=False)
    vertices, triangles = np.asarray(read.vertices), np.asarray(read.triangles)
    np.testing.assert_array_equal(vertices[triangles], np.array(scene.VERTICES)[scene.TRIANGLES])
    uvs = np.asarray(read.triangle_uvs).reshape(-1, 3, 2)
    # Open3D turns the image round, so that its first row belongs to V = 0.
    (image,) = (np.asarray(texture) for texture in read.textures if not texture.is_empty())
    file = np.asarray(o3d.io.read_image(textured.path.with_name("colour.png")))
    assert file.shape == (size, size, 3)
    np.testing.assert_array_equal(image, file[::-1])
    places = np.array(uvs_at(QUARTERS, vertices, triangles, uvs))
    column, row = (places * size).astype(int).T
    assert image[row, column].tolist() == [list(colour) for colour in scene.CORNER_COLOURS]


@pytest.mark.blender
def test_blender_reads_each_quarter_with_its_colour(tmp_path: Path) -> None:
    mesh, colours, work = work_of(tmp_path)

    textured = texturing.run(mesh, colours, 700, work)

    vertices, triangles, uvs = read_obj(textured.path)
    places = uvs_at(QUARTERS, vertices, triangles, uvs)
    look = LOOK.replace("COLOURS_AT = []", f"COLOURS_AT = {places}")
    assert look != LOOK
    seen = look_at(textured.path, look, tmp_path)
    assert seen["image size"] == [700, 700]
    np.testing.assert_allclose(seen["vertices"], scene.VERTICES)
    np.testing.assert_allclose(
        [[corner["uv"] for corner in triangle] for triangle in seen["triangles"]], uvs, atol=1e-6
    )
    np.testing.assert_allclose(seen["colours"], np.array(scene.CORNER_COLOURS) / 255, atol=0.002)


@pytest.mark.usefixtures("no_blender")
def test_the_user_reads_what_happens_and_how_sharp_it_is(tmp_path: Path, capfd) -> None:
    """On a square metre."""
    corners = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])
    mesh = Mesh.write(tmp_path, corners, np.array(scene.TRIANGLES))
    cloud = scene.colour_cloud(tmp_path)

    textured = texturing.run(mesh, cloud, 1024, tmp_path)

    printed, errors = capfd.readouterr()
    _, _, uvs = read_obj(textured.path)
    share = flat.areas(uvs.astype(np.float64)).sum()  # of the image
    width = 1 / (1024 * share**0.5)
    assert 0.00097 < width < 0.0015
    assert printed.splitlines() == [
        "Unwrapping the surface",
        "Colouring the pixels",
        f"The colour image has 1,024 x 1,024 pixels. One pixel covers about {width:.3g} m.",
    ]
    assert errors == ""


def test_an_image_that_is_too_small_is_mentioned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    unwrap = unwrapping.run

    def tight(*arguments) -> unwrapping.Unwrapped:
        return unwrapping.Unwrapped(unwrap(*arguments).uvs, True)

    monkeypatch.setattr(unwrapping, "run", tight)
    mesh, colours, work = work_of(tmp_path)

    texturing.run(mesh, colours, 512, work).check()

    assert (
        "The image is small for this surface, so colours of neighbouring patches can run "
        "together. A larger --texture-size or a smaller --triangles helps.\n"
    ) in capsys.readouterr().out


KEPT = ["colour-cloud.ply", "mesh.ply"]


def names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


@pytest.mark.usefixtures("no_blender")
def test_only_the_textured_mesh_is_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    monkeypatch.setattr(tempfile, "tempdir", str(elsewhere))
    mesh, colours, work = work_of(tmp_path)

    textured = texturing.run(mesh, colours, 512, work)

    assert names(work) == [*KEPT, "textured-mesh"]
    assert names(work / "textured-mesh") == ["colour.png", "mesh.mtl", "mesh.obj"]
    textured.check()
    assert names(elsewhere) == []


def damage_the_mesh(mesh: Mesh, *_) -> None:
    mesh.path.write_bytes(mesh.path.read_bytes()[:-1])


def damage_the_colour_cloud(_, colours: ColourCloud, *__) -> None:
    colours.path.write_bytes(colours.path.read_bytes()[:-1])


def let_xatlas_fail(_, __, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(unwrapping, "xatlas_alone", worker_tasks.let_xatlas_raise)


def let_colouring_have_a_bug(_, __, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(colouring, "build", worker_tasks.have_a_bug)


def let_the_disk_fill_up(_, __, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(colouring, "build", worker_tasks.build_on_a_full_disk)


def press_ctrl_c(_, __, monkeypatch: pytest.MonkeyPatch) -> None:
    def pressed(*_) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(workers, "alone_within", pressed)


@pytest.mark.usefixtures("no_blender")
@pytest.mark.parametrize(
    ("break_it", "error", "message"),
    [
        (damage_the_mesh, LidarTo3dError, r"mesh\.ply is damaged"),
        (let_xatlas_fail, BlenderError, "Blender was not found.*development shell"),
        (damage_the_colour_cloud, LidarTo3dError, r"colour-cloud\.ply is damaged"),
        (let_colouring_have_a_bug, ZeroDivisionError, "a bug"),
        (let_the_disk_fill_up, LidarTo3dError, r"mesh\.obj could not be written: No space left"),
        (press_ctrl_c, KeyboardInterrupt, None),
    ],
)
def test_nothing_is_left_after_a_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    break_it: Callable,
    error: type[BaseException],
    message: str | None,
) -> None:
    mesh, colours, work = work_of(tmp_path)
    break_it(mesh, colours, monkeypatch)

    with pytest.raises(error, match=message):
        texturing.run(mesh, colours, 512, work)

    assert names(work) == KEPT


@pytest.mark.parametrize("name", ["surface.npz", "uvs.npy"])
def test_a_full_disk_between_the_steps_is_explained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """The temporary folder has a link to a full disk in place of the file."""
    mesh, colours, work = work_of(tmp_path)
    make = tempfile.mkdtemp

    def with_link(*arguments, **options) -> str:
        folder = make(*arguments, **options)
        (Path(folder) / name).symlink_to("/dev/full")
        return folder

    monkeypatch.setattr(tempfile, "mkdtemp", with_link)

    with pytest.raises(LidarTo3dError, match=f"{name} could not be written: No space left"):
        texturing.run(mesh, colours, 512, work)

    assert names(work) == KEPT


@pytest.mark.blender
def test_blender_reads_the_same_textured_mesh_after_a_move(tmp_path: Path) -> None:
    work = tmp_path / "work"
    work.mkdir()
    textured = scene.textured_mesh(work)
    moved = shutil.move(work, tmp_path / "moved")

    seen = look_at(moved / textured.path.relative_to(work), LOOK, tmp_path)

    np.testing.assert_allclose(seen["vertices"], scene.VERTICES)
    assert seen["image size"] == [scene.IMAGE_WIDTH, scene.IMAGE_HEIGHT]
    assert len(seen["triangles"]) == len(scene.TRIANGLES)
    for triangle, expected in zip(seen["triangles"], scene.TRIANGLES, strict=True):
        for corner, vertex in zip(triangle, expected, strict=True):
            np.testing.assert_allclose(corner["position"], scene.VERTICES[vertex])
            np.testing.assert_allclose(corner["uv"], scene.UVS[vertex])
            np.testing.assert_allclose(
                corner["colour"], np.array(scene.CORNER_COLOURS[vertex]) / 255, atol=0.01
            )
