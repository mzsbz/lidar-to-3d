"""The OBJ files that the stages hand over and that the user gets."""

from pathlib import Path

import models
import numpy as np
import pytest

from lidar_to_3d import LidarTo3dError, obj

# Two triangles, the first of them once more from behind, and one that names a corner twice.
VERTICES = np.array([(0, 0, 0), (3, 0, 0), (3, 0, 2), (0.1, 1 / 3, 2)], dtype=np.float32)
TRIANGLES = np.array([(0, 1, 2), (0, 2, 3), (2, 1, 0), (0, 1, 1)])


def random_numbers(*shape: int) -> np.ndarray:
    random = np.random.default_rng(0)
    values = random.uniform(-1, 1, shape) * 10.0 ** random.integers(-30, 31, shape)
    return values.astype(np.float32)


def random_uvs(triangles: int) -> np.ndarray:
    return np.random.default_rng(1).random((triangles, 3, 2)).astype(np.float32)


def written(folder: Path, vertices, triangles, uvs=None, normals=None) -> Path:
    path = folder / "mesh.obj"
    obj.write(path, folder / "mesh.mtl", vertices, triangles, uvs, normals)
    return path


@pytest.mark.parametrize("has_uvs", [True, False])
def test_what_is_written_is_read_again(tmp_path: Path, has_uvs: bool) -> None:
    random = np.random.default_rng(2).integers(0, 600, (400, 3))
    for vertices, triangles in ((VERTICES, TRIANGLES), (random_numbers(600, 3), random)):
        uvs = random_uvs(len(triangles)) if has_uvs else None

        found = obj.read(written(tmp_path, vertices, triangles, uvs))

        np.testing.assert_array_equal(found[0], vertices)
        assert found[0].dtype == np.float32
        np.testing.assert_array_equal(found[1], triangles)
        if uvs is None:
            assert found[2] is None
        else:
            assert found[2] is not None
            np.testing.assert_array_equal(found[2], uvs)


@pytest.mark.parametrize("has_uvs", [True, False])
def test_another_reader_finds_the_normal_of_each_vertex(tmp_path: Path, has_uvs: bool) -> None:
    vertices = random_numbers(600, 3)
    triangles = np.random.default_rng(2).integers(0, 600, (400, 3))
    uvs = random_uvs(400) if has_uvs else None
    normals = np.random.default_rng(3).normal(size=(600, 3))
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)

    path = written(tmp_path, vertices, triangles, uvs, normals)

    seen = models.read_obj(path)
    np.testing.assert_array_equal(seen.positions.astype(np.float32), vertices[triangles])
    assert seen.normals is not None
    np.testing.assert_allclose(seen.normals, normals[triangles], atol=1e-4)
    if uvs is None:
        assert seen.uvs is None
    else:
        assert seen.uvs is not None
        np.testing.assert_array_equal(seen.uvs.astype(np.float32), uvs)
    faces = [line.split()[1:] for line in path.read_text().splitlines() if line[0] == "f"]
    assert all(word.split("/")[0] == word.split("/")[2] for face in faces for word in face)


def test_a_file_that_ends_early_is_refused(tmp_path: Path) -> None:
    path = written(tmp_path, VERTICES, TRIANGLES, random_uvs(4))
    content = path.read_bytes()
    cuts = [cut for cut in range(0, len(content), 50) if content[cut - 1 : cut] != b"\n"]
    assert len(cuts) >= 5

    for cut in cuts:
        path.write_bytes(content[:cut])
        with pytest.raises(LidarTo3dError, match=r"mesh\.obj is damaged"):
            obj.read(path)


@pytest.mark.parametrize(
    ("line", "instead"),
    [
        ("v 3 0 0", "v 3 0"),
        ("v 3 0 0", "v 3 0 0 1"),
        ("v 3 0 0", "v 3 0 nan"),
        ("v 3 0 0", "v 3 0 1e99"),
        ("v 3 0 0", "v 3 0 1-2"),
        ("v 3 0 0", "vn 3 0 0"),
        ("v 3 0 0", ""),
        ("v 3 0 0", "\xff\xfe"),
        ("f 1/1 2/2 3/3", "f 1/1 2/2 3/3 4/4"),
        ("f 1/1 2/2 3/3", "f 1 2 3"),
        ("f 1/1 2/2 3/3", "f 1/1 2/2 5/3"),
        ("f 1/1 2/2 3/3", "f 1/1 0/2 3/3"),
        ("f 1/1 2/2 3/3", "f 1/1 2/2 3/99"),
        ("f 1/1 2/2 3/3", "f 1/1 2/2 3/99999999999999999999999"),
        ("f 1/1 2/2 3/3", None),
        ("usemtl scan", None),
    ],
)
def test_a_damaged_file_is_refused(tmp_path: Path, line: str, instead: str | None) -> None:
    uvs = np.sort(random_uvs(1), axis=1)
    path = written(tmp_path, VERTICES, TRIANGLES[:1], uvs)
    text = path.read_text()
    assert text.count(f"{line}\n") == 1
    changed = text.replace(f"{line}\n", "" if instead is None else f"{instead}\n")
    path.write_bytes(changed.encode("latin-1"))

    with pytest.raises(LidarTo3dError, match=r"mesh\.obj is damaged"):
        obj.read(path)


def test_a_file_that_is_missing_is_named(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match=r"mesh\.obj could not be read: No such file"):
        obj.read(tmp_path / "mesh.obj")


def test_a_full_disk_is_reported_with_the_file(tmp_path: Path) -> None:
    for name in ("mesh.obj", "mesh.mtl"):
        (tmp_path / name).symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=r"mesh\.obj could not be written: No space left"):
        written(tmp_path, VERTICES, TRIANGLES)
    with pytest.raises(LidarTo3dError, match=r"mesh\.mtl could not be written: No space left"):
        obj.write_material(tmp_path / "mesh.mtl", "Kd 1 1 1")
