import json
import os
import re
from pathlib import Path

import gltf
import models
import numpy as np
import open3d as o3d
import pytest
import scene
import surfaces
from in_blender import look_at
from test_blender import FULL_DISK, stand_in

from lidar_to_3d import InputError, LidarTo3dError, export, normals, workers
from lidar_to_3d.export import Model, ModelFormat
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.texturing import TexturedMesh

SURVEY = (500040.0, 4100030.0, 812.0)
ZONE_NUMBER = (32500040.0, 5800031.0, 812.0)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("church.glb", ModelFormat.GLB),
        ("church.GLB", ModelFormat.GLB),
        ("church.fbx", ModelFormat.FBX),
        ("church.FBX", ModelFormat.FBX),
        ("church.Fbx", ModelFormat.FBX),
        ("church.obj", ModelFormat.OBJ),
        ("church.v2.Obj", ModelFormat.OBJ),
    ],
)
def test_the_extension_chooses_the_format(name: str, expected: ModelFormat) -> None:
    assert ModelFormat.of(Path(name)) is expected


@pytest.mark.parametrize("name", ["church.stl", "church", ".glb"])
def test_another_extension_is_refused(name: str) -> None:
    with pytest.raises(InputError, match=r"\.glb, \.fbx or \.obj") as refusal:
        ModelFormat.of(Path("models") / name)

    assert f"models/{name}" in str(refusal.value)


@pytest.mark.parametrize(
    ("name", "textured", "move_to_origin", "files"),
    [
        ("church.glb", True, False, ["church.glb"]),
        ("church.GLB", True, False, ["church.GLB"]),
        ("church.glb", False, False, ["church.glb"]),
        ("church.glb", True, True, ["church.offset.json", "church.glb"]),
        ("church.glb", False, True, ["church.offset.json", "church.glb"]),
        ("church.fbx", True, False, ["church.fbx"]),
        ("church.fbx", False, False, ["church.fbx"]),
        ("church.fbx", True, True, ["church.offset.json", "church.fbx"]),
        ("church.fbx", False, True, ["church.offset.json", "church.fbx"]),
        *(
            case
            for move in (False, True)
            for case in (
                (
                    "church.v2.obj",
                    True,
                    move,
                    ["church.v2.mtl", "church.v2.jpg", "church.v2.offset.json", "church.v2.obj"],
                ),
                ("church.obj", False, move, ["church.mtl", "church.offset.json", "church.obj"]),
            )
        ),
    ],
)
def test_the_files_of_a_model_with_the_main_file_last(
    tmp_path: Path, name: str, textured: bool, move_to_origin: bool, files: list[str]
) -> None:
    model = scene.model(tmp_path, name, textured, move_to_origin)

    folder = tmp_path / "model"
    assert model.path == folder / name
    assert model.files == [folder / file for file in files]
    offset_files = [folder / file for file in files if file.endswith(".offset.json")]
    assert [model.offset_file] == (offset_files or [None])
    assert set(folder.iterdir()) == set(model.files)
    model.check()


@pytest.mark.parametrize("name", ["church.mtl", "church.jpg", "church.offset.json", "church.obj"])
def test_a_missing_or_empty_file_is_named(tmp_path: Path, name: str) -> None:
    model = scene.model(tmp_path, "church.obj")
    file = tmp_path / "model" / name

    file.write_bytes(b"")
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is empty"):
        model.check()

    file.unlink()
    with pytest.raises(LidarTo3dError, match=rf"{name}.* is missing"):
        model.check()


@pytest.mark.parametrize(
    ("name", "move_to_origin"), [("church.obj", False), ("church.glb", True), ("church.fbx", True)]
)
@pytest.mark.parametrize(
    ("shift", "offset", "sums"),
    [
        (
            (500040.0, 4100030.0, 812.0),
            "[500040.0, 4100030.0, 812.0]",
            "scan x = model x + 500040, scan y = 4100030 - model z, scan z = model y + 812",
        ),
        (
            (-4.0, -7.0, -54.0),
            "[-4.0, -7.0, -54.0]",
            "scan x = model x - 4, scan y = -7 - model z, scan z = model y - 54",
        ),
    ],
)
def test_the_offset_file(
    tmp_path: Path, name: str, move_to_origin: bool, shift: scene.Shift, offset: str, sums: str
) -> None:
    Model(tmp_path / name, textured=True, move_to_origin=move_to_origin).write_offset(shift)

    text = (tmp_path / "church.offset.json").read_text()
    assert text == (
        "{\n"
        f'  "offset": {offset},\n'
        '  "note": "In metres. The offset is along the scan\'s axes, with Z up. '
        f"The model file has Y up: {sums}. In a program that turns the model so that Z is up, "
        'such as Blender: scan position = shown position + offset."\n'
        "}\n"
    )
    assert json.loads(text)["offset"] == list(shift)


def test_a_model_that_stands_at_the_scans_coordinates_gets_no_offset_file(tmp_path: Path) -> None:
    model = Model(tmp_path / "church.glb", textured=True, move_to_origin=False)

    with pytest.raises(ValueError, match="no offset file"):
        model.write_offset(scene.NO_SHIFT)

    assert list(tmp_path.iterdir()) == []


def test_a_model_is_also_the_files_at_the_output() -> None:
    model = Model(Path("out/church.obj"), textured=True, move_to_origin=False)

    assert model.files[0] == Path("out/church.mtl")


@pytest.fixture
def in_this_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let the stage work without a process of its own, whose start takes a second."""
    monkeypatch.setattr(workers, "alone", lambda function, *arguments: function(*arguments))


def names(folder: Path) -> set[str]:
    return {path.name for path in folder.iterdir()}


def surface_in(work: Path, textured: bool) -> TexturedMesh | Mesh:
    return scene.textured_mesh(work) if textured else scene.mesh(work)


def exported(
    work: Path,
    name: str,
    textured: bool = True,
    move_to_origin: bool = False,
    shift: scene.Shift = SURVEY,
) -> Model:
    """Run the stage on the scene and check what is true of every model."""
    surface = surface_in(work, textured)
    before = names(work)

    model = export.run(surface, shift, move_to_origin, work, name)

    assert model == Model.at(work, name, textured=textured, move_to_origin=move_to_origin)
    model.check()
    assert names(work) == before | {"model"}
    assert set(model.path.parent.iterdir()) == set(model.files)
    return model


def colours_at(image: bytes, uvs: np.ndarray, folder: Path) -> np.ndarray:
    """What the image shows at these places. V counts from the bottom."""
    path = folder / "seen.jpg"
    path.write_bytes(image)
    pixels = np.asarray(o3d.io.read_image(path))[::-1]
    assert pixels.shape == (scene.IMAGE_HEIGHT, scene.IMAGE_WIDTH, 3)
    size = np.array([scene.IMAGE_WIDTH, scene.IMAGE_HEIGHT])
    column, row = np.moveaxis((uvs * size).astype(int).clip(0, size - 1), -1, 0)
    return pixels[row, column].astype(int)


def check_content(model: Model, textured: bool, folder: Path) -> models.Seen:
    """Compare a model of the scene, read by others, with what the scene is."""
    seen = models.read(model.path)
    triangles = np.array(scene.TRIANGLES)
    np.testing.assert_array_equal(
        models.to_scan(seen.positions), np.array(scene.VERTICES)[triangles]
    )
    assert seen.normals is not None
    np.testing.assert_allclose(models.to_scan(seen.normals), np.tile((0, -1, 0), (2, 3, 1)))
    if textured:
        assert seen.uvs is not None
        assert seen.image is not None
        found = colours_at(seen.image, seen.uvs, folder)
        assert np.abs(found - np.array(scene.CORNER_COLOURS)[triangles]).max() <= 10
    else:
        assert seen.uvs is None
        assert seen.image is None
    return seen


def place_from_the_note(model: Model, positions: np.ndarray) -> np.ndarray:
    """Do the sums of the offset file's note, as a user would read them."""
    assert model.offset_file is not None
    note = json.loads(model.offset_file.read_text())["note"]
    sums = re.search(r"scan x = (.*), scan y = (.*), scan z = (.*?)\. ", note)
    assert sums is not None
    x, y, z = np.moveaxis(positions, -1, 0)
    return np.stack(
        [eval(text.replace("model ", ""), {"x": x, "y": y, "z": z}) for text in sums.groups()],
        axis=-1,
    )


MODELS = [("church.glb", False), ("church.glb", True), ("church.obj", False), ("church.obj", True)]


def check_place(model: Model, seen: models.Seen, shift: scene.Shift, printed: str) -> None:
    """The file leads back to the scan: by its transform, or by the note next to it."""
    in_the_scan = np.array(scene.VERTICES)[np.array(scene.TRIANGLES)] + shift
    if model.offset_file is None:
        x, y, z = shift
        assert seen.moved_by == (x, z, -y)
        np.testing.assert_array_equal(models.to_scan(seen.positions + seen.moved_by), in_the_scan)
        assert printed == ""
    else:
        assert seen.moved_by == (0, 0, 0)
        np.testing.assert_array_equal(place_from_the_note(model, seen.positions), in_the_scan)
        assert "near zero" in printed
        assert "church.offset.json" in printed


@pytest.mark.parametrize("shift", [SURVEY, (-4.0, -7.0, -54.0)], ids=["survey", "near zero"])
@pytest.mark.parametrize("textured", [True, False], ids=["colours", "grey"])
@pytest.mark.parametrize(("name", "move_to_origin"), MODELS)
@pytest.mark.usefixtures("in_this_process")
def test_a_glb_and_an_obj_without_blender(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys,
    name: str,
    move_to_origin: bool,
    textured: bool,
    shift: scene.Shift,
) -> None:
    validator_needs = os.environ["PATH"]
    monkeypatch.setenv("PATH", "")

    model = exported(tmp_path, name, textured, move_to_origin, shift)

    seen = check_content(model, textured, tmp_path)
    check_place(model, seen, shift, capsys.readouterr().out)
    if name == "church.glb":
        monkeypatch.setenv("PATH", validator_needs)
        gltf.assert_valid(model.path)


def test_the_work_is_done_in_a_process_of_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = []
    alone = workers.alone

    def noted(function, *arguments):
        started.append(function)
        return alone(function, *arguments)

    monkeypatch.setattr(workers, "alone", noted)

    exported(tmp_path, "church.glb")

    assert started == [export.build]


@pytest.mark.usefixtures("in_this_process")
def test_glb_and_obj_have_the_same_normals_and_image(tmp_path: Path) -> None:
    seen = []
    for name in ("church.glb", "church.obj"):
        (tmp_path / name).mkdir()
        seen.append(models.read(exported(tmp_path / name, name).path))

    glb, obj = seen
    assert glb.normals is not None
    np.testing.assert_allclose(obj.normals, glb.normals, atol=1e-4)
    assert obj.image == glb.image


@pytest.mark.parametrize("textured", [True, False], ids=["colours", "grey"])
@pytest.mark.usefixtures("in_this_process")
def test_the_files_of_an_obj_name_each_other(tmp_path: Path, textured: bool) -> None:
    model = exported(tmp_path, "my chürch v2.obj", textured)

    lines = model.path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "mtllib my chürch v2.mtl"
    assert [line for line in lines if line.startswith("usemtl")] == ["usemtl scan"]
    material = model.path.with_suffix(".mtl").read_text(encoding="utf-8")
    if textured:
        assert material == ("newmtl scan\nKd 1 1 1\nKs 0 0 0\nillum 1\nmap_Kd my chürch v2.jpg\n")
    else:
        assert material == "newmtl scan\nKd 0.8 0.8 0.8\nKs 0 0 0\nillum 1\n"


@pytest.mark.usefixtures("in_this_process")
def test_a_name_that_is_not_utf_8(tmp_path: Path) -> None:
    """Linux allows any bytes in the name of a file."""
    model = exported(tmp_path, os.fsdecode(b"caf\xe9.obj"))

    assert model.path.read_bytes().startswith(b"mtllib caf\xe9.mtl\n")
    assert model.path.with_suffix(".mtl").read_bytes().endswith(b"map_Kd caf\xe9.jpg\n")


@pytest.mark.parametrize(
    ("name", "full"),
    [
        ("church.glb", "colour.jpg"),
        ("church.glb", "model/church.glb"),
        ("church.obj", "model/church.jpg"),
        ("church.obj", "model/church.mtl"),
        ("church.obj", "model/church.obj"),
        ("church.obj", "model/church.offset.json"),
        ("church.fbx", "colour.jpg"),
        ("church.fbx", "surface.npz"),
    ],
)
def test_a_full_disk_is_explained_and_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, full: str
) -> None:
    def with_a_full_disk(function, *arguments):
        (folder,) = tmp_path.glob("export-*")
        (folder / full).symlink_to("/dev/full")
        return function(*arguments)

    monkeypatch.setattr(workers, "alone", with_a_full_disk)
    surface = scene.textured_mesh(tmp_path)

    with pytest.raises(LidarTo3dError, match=rf"{Path(full).name} .*(?i:no space (is )?left)"):
        export.run(surface, SURVEY, False, tmp_path, name)

    assert names(tmp_path) == {"textured-mesh"}


@pytest.mark.parametrize("damaged", ["mesh.obj", "colour.png"])
@pytest.mark.parametrize("name", ["church.glb", "church.obj", "church.fbx"])
@pytest.mark.usefixtures("in_this_process")
def test_a_textured_mesh_that_ends_early(tmp_path: Path, name: str, damaged: str) -> None:
    surface = scene.textured_mesh(tmp_path)
    file = surface.path.with_name(damaged)
    file.write_bytes(file.read_bytes()[:-5])

    with pytest.raises(LidarTo3dError, match=rf"{damaged} is damaged"):
        export.run(surface, SURVEY, False, tmp_path, name)

    assert names(tmp_path) == {"textured-mesh"}


@pytest.mark.parametrize("name", ["church.glb", "church.obj", "church.fbx"])
def test_ctrl_c_leaves_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    def interrupted(function, *arguments):
        function(*arguments)
        raise KeyboardInterrupt

    monkeypatch.setattr(workers, "alone", interrupted)
    surface = scene.textured_mesh(tmp_path)

    with pytest.raises(KeyboardInterrupt):
        export.run(surface, SURVEY, False, tmp_path, name)

    assert names(tmp_path) == {"textured-mesh"}


@pytest.mark.parametrize(
    ("script", "message"),
    [
        ("echo 'no such roof'; exit 1", r"(?s)export_fbx\.py.*no such roof"),
        (f"{FULL_DISK}; exit 1", r"export_fbx\.py: no space left on the disk\. Make room"),
        ("exit 0", r"church\.fbx.* No such file"),
    ],
)
@pytest.mark.usefixtures("in_this_process")
def test_a_script_that_fails_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str, message: str
) -> None:
    work = tmp_path / "work"
    work.mkdir()
    surface = scene.textured_mesh(work)
    stand_in(tmp_path / "bin", monkeypatch, script)

    with pytest.raises(LidarTo3dError, match=message):
        export.run(surface, SURVEY, False, work, "church.fbx")

    assert names(work) == {"textured-mesh"}


@pytest.mark.blender
@pytest.mark.parametrize("shift", [SURVEY, ZONE_NUMBER], ids=["survey", "zone number"])
@pytest.mark.parametrize("textured", [True, False], ids=["colours", "grey"])
@pytest.mark.parametrize("move_to_origin", [False, True])
@pytest.mark.usefixtures("in_this_process")
def test_an_fbx(
    tmp_path: Path, capsys, move_to_origin: bool, textured: bool, shift: scene.Shift
) -> None:
    work = tmp_path / "a folder of its own"
    work.mkdir()

    model = exported(work, "church.fbx", textured, move_to_origin, shift)

    seen = check_content(model, textured, tmp_path)
    check_place(model, seen, shift, capsys.readouterr().out)
    fbx = models.Fbx.read(model.path)
    assert fbx.transform["Lcl Rotation"] == [0, 0, 0]
    assert fbx.transform["Lcl Scaling"] == [1, 1, 1]
    assert fbx.settings["UpAxis"] == [1]
    assert fbx.settings["UpAxisSign"] == [1]
    assert fbx.settings["UnitScaleFactor"] == [100]  # centimetres in one unit
    look = fbx.look
    # White under the image. No gloss, also for a program that ignores its factor.
    assert look["DiffuseColor"] == pytest.approx([1.0] * 3 if textured else [0.8] * 3)
    assert look["SpecularColor"] == [0, 0, 0]
    assert look["ReflectionColor"] == [0, 0, 0]
    assert not fbx.objects("NodeAttribute")  # no lamp and no camera
    content = model.path.read_bytes()
    for private in (work.name, tmp_path.name, "export-", str(Path.home()), Path.home().name):
        assert private.encode() not in content


@pytest.mark.blender
@pytest.mark.usefixtures("in_this_process")
def test_an_fbx_keeps_every_triangle_and_our_normals(tmp_path: Path) -> None:
    surface = surfaces.odd_ball(with_uvs=False)
    mesh = Mesh.write(tmp_path, surface.vertices, surface.triangles)

    model = export.run(mesh, SURVEY, False, tmp_path, "ball.fbx")

    seen = models.read(model.path)
    np.testing.assert_array_equal(models.to_scan(seen.positions), surface.corners)
    smooth = normals.smooth(surface.vertices, surface.triangles)
    assert seen.normals is not None
    np.testing.assert_allclose(models.to_scan(seen.normals), smooth[surface.triangles], atol=1e-6)


@pytest.mark.blender
@pytest.mark.usefixtures("in_this_process")
def test_an_fbx_with_a_name_in_capitals_has_the_image_of_the_others(tmp_path: Path) -> None:
    images = []
    for name in ("church.FBX", "church.glb"):
        (tmp_path / name).mkdir()
        model = exported(tmp_path / name, name)
        assert model.path.name == name
        images.append(models.read(model.path).image)

    assert images[0] is not None
    assert images[0] == images[1]


LOOK = """
def look(path):
    if path.endswith(".glb"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.endswith(".fbx"):
        bpy.ops.wm.fbx_import(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path)
    (thing,) = [thing for thing in bpy.data.objects if thing.type == "MESH"]
    mesh = thing.data
    images = {
        node.image
        for node in mesh.materials[0].node_tree.nodes
        if node.type == "TEX_IMAGE" and node.image is not None
    }
    turned = thing.matrix_world.to_3x3()

    def colour(u, v):
        (image,) = images
        width, height = image.size
        column, row = min(int(u * width), width - 1), min(int(v * height), height - 1)
        start = (row * width + column) * image.channels
        return list(image.pixels[start : start + 3])

    corners = []
    for face in mesh.polygons:
        for loop in face.loop_indices:
            place = mesh.vertices[mesh.loops[loop].vertex_index].co
            corners.append(
                {
                    "position": list(turned @ place),
                    "normal": list((turned @ mesh.corner_normals[loop].vector).normalized()),
                    "colour": colour(*mesh.uv_layers.active.data[loop].uv) if images else None,
                }
            )
    return {"moved by": list(thing.matrix_world.translation), "corners": corners}
"""


@pytest.mark.blender
@pytest.mark.parametrize("textured", [True, False], ids=["colours", "grey"])
@pytest.mark.parametrize("name", ["my church.glb", "my church.fbx", "my church.obj"])
@pytest.mark.usefixtures("in_this_process")
def test_blender_opens_the_model(tmp_path: Path, name: str, textured: bool) -> None:
    model = exported(tmp_path, name, textured, shift=ZONE_NUMBER)

    seen = look_at(model.path, LOOK, tmp_path)

    corners = seen["corners"]
    positions = np.array([corner["position"] for corner in corners])
    triangles = np.array(scene.TRIANGLES).ravel()
    np.testing.assert_allclose(positions, np.array(scene.VERTICES)[triangles], atol=1e-5)
    facing = np.array([corner["normal"] for corner in corners])
    assert (facing @ (0, -1, 0) > np.cos(np.radians(1))).all()
    if textured:
        found = np.array([corner["colour"] for corner in corners])
        assert np.abs(found - np.array(scene.CORNER_COLOURS)[triangles] / 255).max() <= 0.05
    else:
        assert {corner["colour"] for corner in corners} == {None}
    offset = np.zeros(3)
    if model.offset_file is not None:
        offset = np.array(json.loads(model.offset_file.read_text())["offset"])
    np.testing.assert_allclose(np.array(seen["moved by"]) + offset, ZONE_NUMBER, rtol=0, atol=1e-6)
