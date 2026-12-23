"""Which place of the surface each pixel covers, against numbers by hand, a plain rasteriser and
a bake in Blender."""

from collections.abc import Callable
from pathlib import Path

import flat
import numpy as np
import pytest
import scene
import test_unwrapping
from test_unwrapping import Surface

from lidar_to_3d import blender
from lidar_to_3d.places import Places

type Moved = Callable[[], Surface]


def every_row(places: Places, size: int, band: int) -> flat.Flat:
    """All rows, asked for in bands. The result says nothing about which triangle it was."""
    positions = np.full((size, size, 3), np.nan)
    covered = np.zeros((size, size), dtype=bool)
    for first in range(0, size, band):
        count = min(band, size - first)
        is_covered, found = places.rows(first, count)
        assert is_covered.shape == (count, size)
        covered[first : first + count] = is_covered
        positions[first : first + count][is_covered] = found
    return flat.Flat(np.where(covered, 0, -1), positions)


def test_the_places_of_the_rectangle() -> None:
    """2 by 3 m in an image of 8 x 8: a pixel is 0.25 m wide and 0.375 m high."""
    corners = np.array(scene.VERTICES, dtype=np.float32)
    triangles = np.array(scene.TRIANGLES)
    uvs = np.array(scene.UVS, dtype=np.float32)[triangles]

    covered, positions = Places(corners, triangles, uvs, 8).rows(0, 8)

    assert covered.all()
    assert positions.dtype == np.float32
    positions = positions.reshape(8, 8, 3)
    np.testing.assert_allclose(positions[0, 0], (10.125, 5, 1.1875), atol=1e-5)
    np.testing.assert_allclose(positions[0, 7], (11.875, 5, 1.1875), atol=1e-5)
    np.testing.assert_allclose(positions[6, 1], (10.375, 5, 3.4375), atol=1e-5)


def test_pixels_without_surface_are_empty() -> None:
    """The rectangle in the lower left quarter of the image."""
    corners = np.array(scene.VERTICES, dtype=np.float32)
    triangles = np.array(scene.TRIANGLES)
    uvs = np.array(scene.UVS, dtype=np.float32)[triangles] / 2
    places = Places(corners, triangles, uvs, 8)

    covered, positions = places.rows(2, 4)

    assert covered.tolist() == [[True] * 4 + [False] * 4] * 2 + [[False] * 8] * 2
    assert positions.shape == (8, 3)
    nothing, no_positions = places.rows(5, 3)
    assert not nothing.any()
    assert no_positions.shape == (0, 3)


def ball(radius: float = 1) -> Surface:
    """Moved so that some coordinates are negative."""
    vertices, triangles = test_unwrapping.ball(radius)
    return vertices + np.array([-0.5, 0.25, -3], dtype=np.float32) * radius, triangles


def box() -> Surface:
    vertices, triangles = test_unwrapping.box()
    return vertices - np.array([1, 4, 0.5], dtype=np.float32), triangles


def floor() -> Surface:
    vertices, triangles = test_unwrapping.rough(100, 100, 0.1)
    return vertices - np.array([5, 5, 5], dtype=np.float32), triangles


def small_ball() -> Surface:
    return ball(0.001)


def large_ball() -> Surface:
    return ball(100)


def unwrapped(surface: Surface, size: int) -> np.ndarray:
    return test_unwrapping.with_xatlas(surface, size).uvs


def compare(found: flat.Flat, expected: flat.Flat, most_apart: float, most_other: float) -> None:
    """At edges the two may differ on whether a pixel is covered."""
    both = found.covered & expected.covered
    assert (found.covered != expected.covered).sum() <= most_other * expected.covered.sum()
    assert both.sum() > 0.05 * both.size
    apart = np.linalg.norm(found.positions[both] - expected.positions[both], axis=1)
    assert apart.max() <= most_apart


@pytest.mark.parametrize("size", [512, 700])
@pytest.mark.parametrize("shape", [ball, box, floor, small_ball, large_ball])
def test_the_places_are_those_of_the_rasteriser(shape: Moved, size: int) -> None:
    vertices, triangles = shape()
    uvs = unwrapped((vertices, triangles), size)

    found = every_row(Places(vertices, triangles, uvs, size), size, 256)

    extent = np.ptp(vertices, axis=0).max()
    compare(found, flat.rasterise(vertices, triangles, uvs, size), 1e-5 * extent, 0.001)


def test_bands_change_nothing() -> None:
    surface = ball()
    places = Places(*surface, unwrapped(surface, 512), 512)

    whole = every_row(places, 512, 512)

    for band in (256, 100, 1):
        part = every_row(places, 512, band)
        np.testing.assert_array_equal(part.positions, whole.positions)


BAKE = """
import sys

import bpy
import numpy as np

surface, result, size = sys.argv[sys.argv.index("--") + 1 :]
size = int(size)
bpy.ops.wm.read_factory_settings(use_empty=True)
arrays = np.load(surface)
mesh = bpy.data.meshes.new("surface")
mesh.from_pydata(arrays["vertices"].tolist(), [], arrays["triangles"].tolist())
layer = mesh.uv_layers.new(name="flat")
layer.data.foreach_set("uv", arrays["uvs"].ravel())
thing = bpy.data.objects.new("surface", mesh)
scene = bpy.context.scene
scene.collection.objects.link(thing)
bpy.context.view_layer.objects.active = thing
thing.select_set(True)

material = bpy.data.materials.new("position")
material.use_nodes = True
mesh.materials.append(material)
nodes, links = material.node_tree.nodes, material.node_tree.links
nodes.clear()
emission = nodes.new("ShaderNodeEmission")
links.new(nodes.new("ShaderNodeNewGeometry").outputs["Position"], emission.inputs["Color"])
links.new(emission.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
image = bpy.data.images.new("places", size, size, float_buffer=True, alpha=True)
image.colorspace_settings.name = "Non-Color"
target = nodes.new("ShaderNodeTexImage")
target.image = image
nodes.active = target

scene.render.engine = "CYCLES"
scene.cycles.samples = 1
bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
pixels = np.empty(size * size * 4, dtype=np.float32)
image.pixels.foreach_get(pixels)
np.save(result, pixels.reshape(size, size, 4))
"""


@pytest.mark.blender
def test_the_places_are_those_of_a_bake(tmp_path: Path) -> None:
    vertices, triangles = ball()
    uvs = unwrapped((vertices, triangles), 512)
    np.savez(tmp_path / "surface.npz", vertices=vertices, triangles=triangles, uvs=uvs)
    script = tmp_path / "bake.py"
    script.write_text(BAKE)

    blender.run_script(script, str(tmp_path / "surface.npz"), str(tmp_path / "places.npy"), "512")

    baked = np.load(tmp_path / "places.npy")
    # Nothing on the ball has Z = 0, which is what the bake leaves in an empty pixel.
    covered = baked[:, :, 2] != 0
    positions = np.where(covered[:, :, None], baked[:, :, :3], np.nan)
    found = every_row(Places(vertices, triangles, uvs, 512), 512, 256)
    # The ball is 2 wide.
    compare(found, flat.Flat(np.where(covered, 0, -1), positions), 2e-4, 0.01)
