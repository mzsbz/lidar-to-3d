import shutil
from pathlib import Path

import numpy as np
import pytest
import scene
from in_blender import look_at

from lidar_to_3d import LidarTo3dError, StageNotBuiltError, texturing

LOOK = """
def look(path):
    bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
    (thing,) = bpy.data.objects
    mesh = thing.data
    (material,) = mesh.materials
    (image,) = {node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE"}
    pixels = image.pixels[:]
    width, height = image.size

    def corner(loop):
        u, v = mesh.uv_layers.active.data[loop].uv
        column = min(int(u * width), width - 1)
        row = min(int(v * height), height - 1)
        start = (row * width + column) * image.channels
        position = thing.matrix_world @ mesh.vertices[mesh.loops[loop].vertex_index].co
        return {"position": list(position), "uv": [u, v], "colour": pixels[start : start + 3]}

    return {
        "vertices": [list(thing.matrix_world @ v.co) for v in mesh.vertices],
        "triangles": [[corner(loop) for loop in face.loop_indices] for face in mesh.polygons],
        "image size": [width, height],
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


def test_the_stage_is_not_built(tmp_path: Path) -> None:
    with pytest.raises(StageNotBuiltError):
        texturing.run(scene.mesh(tmp_path), scene.colour_cloud(tmp_path), 512, tmp_path)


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
