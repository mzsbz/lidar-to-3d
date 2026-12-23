from pathlib import Path

import numpy as np
import open3d as o3d
import pytest
import scene
from in_blender import look_at

from lidar_to_3d import LidarTo3dError, StageNotBuiltError, meshing
from lidar_to_3d.meshing import Mesh

LOOK = """
def look(path):
    bpy.ops.wm.ply_import(filepath=path)
    (thing,) = bpy.data.objects
    return {
        "vertices": [list(thing.matrix_world @ v.co) for v in thing.data.vertices],
        "triangles": [list(face.vertices) for face in thing.data.polygons],
    }
"""


def test_a_mesh_survives(tmp_path: Path) -> None:
    mesh = scene.mesh(tmp_path)

    read = o3d.io.read_triangle_mesh(tmp_path / "mesh.ply")

    assert mesh.path == tmp_path / "mesh.ply"
    np.testing.assert_array_equal(np.asarray(read.vertices), scene.VERTICES)
    np.testing.assert_array_equal(np.asarray(read.triangles), scene.TRIANGLES)


def test_a_mesh_is_a_binary_ply_of_positions_and_triangles_only(tmp_path: Path) -> None:
    mesh = scene.mesh(tmp_path)

    header = mesh.path.read_bytes().split(b"end_header")[0].decode().splitlines()
    assert header == [
        "ply",
        "format binary_little_endian 1.0",
        "element vertex 4",
        "property float x",
        "property float y",
        "property float z",
        "element face 2",
        "property list uchar int vertex_indices",
    ]


def test_a_mesh_without_triangles_is_not_written(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="no triangles"):
        Mesh.write(tmp_path, np.array(scene.VERTICES), np.empty((0, 3), dtype=np.int32))

    assert list(tmp_path.iterdir()) == []


def test_a_full_disk_is_reported_with_the_file(tmp_path: Path) -> None:
    (tmp_path / "mesh.ply").symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=f"{tmp_path}/mesh.ply.*No space left on device"):
        scene.mesh(tmp_path)


@pytest.mark.parametrize(
    ("vertices", "triangles"),
    [
        (scene.VERTICES, [(0, 1, 4)]),
        (scene.VERTICES, [(0, 1, -1)]),
        (scene.VERTICES, [(0, 1, 2, 3)]),
        (scene.VERTICES, [(0.0, 1.0, 2.0)]),
        ([(0, 0), (1, 0), (1, 1)], [(0, 1, 2)]),
    ],
    ids=["index too high", "index negative", "quads", "fractional indices", "flat vertices"],
)
def test_arrays_that_do_not_fit_are_not_written(tmp_path: Path, vertices, triangles) -> None:
    with pytest.raises(ValueError, match="must be"):
        Mesh.write(tmp_path, np.array(vertices), np.array(triangles))

    assert list(tmp_path.iterdir()) == []


def test_the_stage_is_not_built(tmp_path: Path) -> None:
    with pytest.raises(StageNotBuiltError):
        meshing.run(scene.working_cloud(tmp_path), 1_000, tmp_path)


@pytest.mark.blender
def test_blender_reads_the_same_mesh(tmp_path: Path) -> None:
    seen = look_at(scene.mesh(tmp_path).path, LOOK, tmp_path)

    np.testing.assert_allclose(seen["vertices"], scene.VERTICES)
    assert seen["triangles"] == [list(triangle) for triangle in scene.TRIANGLES]
