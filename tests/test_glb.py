"""The GLB, read by others."""

import json
import mmap
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import gltf
import models
import numpy as np
import pytest
import surfaces
from surfaces import Surface

from lidar_to_3d import LidarTo3dError, glb, images, normals

SURVEY = (500040.0, 4100030.0, 812.0)
ZONE_NUMBER = (32500040.0, 5800031.0, 812.0)

KINDS = [
    pytest.param(make, with_uvs, id=f"{make.__name__}, {'colours' if with_uvs else 'grey'}")
    for make in (surfaces.rectangle, surfaces.odd_ball)
    for with_uvs in (True, False)
]


def jpeg(folder: Path) -> bytes:
    path = folder / "picture.jpg"
    images.write(path, np.random.default_rng(0).integers(0, 256, (32, 32, 3), dtype=np.uint8))
    return path.read_bytes()


def written(folder: Path, surface: Surface, shift: tuple[float, float, float] | None) -> Path:
    path = folder / "church.glb"
    picture = None if surface.uvs is None else jpeg(folder)
    smooth = normals.smooth(surface.vertices, surface.triangles)
    glb.write(path, *surface, picture, smooth, shift)
    gltf.assert_valid(path)
    return path


@pytest.mark.parametrize(("make", "with_uvs"), KINDS)
@pytest.mark.parametrize("shift", [None, SURVEY], ids=["near zero", "survey"])
def test_the_surface_is_unchanged(
    tmp_path: Path, make: Callable[[bool], Surface], with_uvs: bool, shift
) -> None:
    surface = make(with_uvs)

    seen = models.read(written(tmp_path, surface, shift))

    # In the same order, so the fronts are on the same side as well.
    np.testing.assert_array_equal(models.to_scan(seen.positions), surface.corners)
    if surface.uvs is None:
        assert seen.uvs is None
        assert seen.image is None
    else:
        assert seen.uvs is not None
        np.testing.assert_allclose(seen.uvs, surface.uvs, atol=1e-7)
        assert seen.image == jpeg(tmp_path)


@pytest.mark.parametrize("with_uvs", [True, False])
def test_the_normals(tmp_path: Path, with_uvs: bool) -> None:
    surface = surfaces.odd_ball(with_uvs)

    seen = models.read(written(tmp_path, surface, None))

    assert seen.normals is not None
    facing = models.to_scan(seen.normals)
    np.testing.assert_allclose(np.linalg.norm(facing, axis=2), 1, atol=1e-6)
    assert ((facing * surface.corners).sum(axis=2) > 0.99).all()
    smooth = normals.smooth(surface.vertices, surface.triangles)
    np.testing.assert_allclose(facing, smooth[surface.triangles], atol=1e-6)
    # The same one in every triangle at a vertex, also where the UVs differ.
    for vertex in range(len(surface.vertices)):
        assert len(np.unique(facing[surface.triangles == vertex], axis=0)) == 1


def test_vertices_are_split_only_where_the_uvs_differ(tmp_path: Path) -> None:
    surface = surfaces.odd_ball()
    assert surface.uvs is not None
    corners = zip(surface.triangles.ravel(), surface.uvs.reshape(-1, 2).tolist(), strict=True)
    pairs = {(vertex, *place) for vertex, place in corners}

    document, _ = models.glb_parts(written(tmp_path, surface, None))

    (mesh,) = document["meshes"]
    accessor = mesh["primitives"][0]["attributes"]["POSITION"]
    assert document["accessors"][accessor]["count"] == len(pairs)


@pytest.mark.parametrize("shift", [SURVEY, ZONE_NUMBER, (-4.0, -7.0, -54.0)])
def test_the_transform_is_exactly_the_shift(tmp_path: Path, shift) -> None:
    document, _ = models.glb_parts(written(tmp_path, surfaces.rectangle(), shift))

    x, y, z = shift
    (node,) = document["nodes"]
    assert node["translation"] == [x, z, -y]
    assert not {"matrix", "rotation", "scale"} & set(node)


def test_without_a_shift_there_is_no_transform(tmp_path: Path) -> None:
    document, _ = models.glb_parts(written(tmp_path, surfaces.rectangle(), None))

    (node,) = document["nodes"]
    assert not {"translation", "matrix", "rotation", "scale"} & set(node)


@pytest.mark.parametrize("with_uvs", [True, False])
def test_what_the_file_says_about_its_look(tmp_path: Path, with_uvs: bool) -> None:
    document, _ = models.glb_parts(written(tmp_path, surfaces.rectangle(with_uvs), SURVEY))

    (material,) = document["materials"]
    assert material["doubleSided"] is True
    look = material["pbrMetallicRoughness"]
    assert look["metallicFactor"] == 0
    assert look["roughnessFactor"] == 1
    if with_uvs:
        assert look["baseColorTexture"] == {"index": 0}
        assert "baseColorFactor" not in look
        (texture,), (sampler,) = document["textures"], document["samplers"]
        assert texture == {"source": 0, "sampler": 0}
        # Nothing repeats, and smaller copies of the image are used from afar.
        assert sampler == {"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}
    else:
        assert look["baseColorFactor"] == [0.6, 0.6, 0.6, 1]
        assert not {"textures", "samplers", "images"} & set(document)
    assert not {"extensionsUsed", "extensionsRequired", "extensions", "cameras"} & set(document)
    text = json.dumps(document)
    assert "light" not in text.lower()
    assert "uri" not in text
    assert str(tmp_path) not in text
    assert not re.search("/(tmp|home)/", text)


def test_a_model_the_format_cannot_hold_is_refused(tmp_path: Path) -> None:
    surface = surfaces.rectangle()
    smooth = normals.smooth(surface.vertices, surface.triangles)
    huge: Any = mmap.mmap(-1, 2**32)  # takes no memory until something is written into it

    with pytest.raises(LidarTo3dError, match=r"4\.3 GB.*4 GB.*--triangles"):
        glb.write(tmp_path / "church.glb", *surface, huge, smooth, None)

    assert list(tmp_path.iterdir()) == []


def test_a_full_disk_is_reported_with_the_file(tmp_path: Path) -> None:
    (tmp_path / "church.glb").symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=r"church\.glb could not be written: No space left"):
        written(tmp_path, surfaces.rectangle(), None)
