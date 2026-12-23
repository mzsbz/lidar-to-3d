"""Runs in Blender: Smart UV Project and Pack Islands, for when xatlas has failed.

    blender ... --python unwrap.py -- SURFACE RESULT SIZE

SURFACE is what `unwrapping.Prepared` saves. RESULT gets the UVs of every corner and the
margin around each patch in pixels. SIZE is the width of the image.
"""

import math
import sys

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

ANGLE = math.radians(66)
# Pixels around each patch, tried in this order. With many small patches a margin can take
# the whole image, and Blender then shrinks the patches to nothing or puts them outside.
MARGINS = (2, 1, 0.5)
# Rounding, and the triangles that are too thin for a place of their own.
OUTSIDE = 1e-5
LEAST_KEPT = 0.999
# Below this many patches they are packed as boxes. With their exact shapes, six patches of a
# plain box took two minutes and 18 as long, and filled no more of the image. From some
# hundred on it takes seconds, and on a scan it fills more.
FEW = 200


def build(vertices: np.ndarray, triangles: np.ndarray):
    """Not with `from_pydata`, which takes long, nor `validate`, which drops triangles."""
    mesh = bpy.data.meshes.new("surface")
    mesh.vertices.add(len(vertices))
    mesh.vertices.foreach_set("co", vertices.ravel())
    mesh.loops.add(3 * len(triangles))
    mesh.loops.foreach_set("vertex_index", triangles.ravel())
    mesh.polygons.add(len(triangles))
    mesh.polygons.foreach_set("loop_start", np.arange(0, 3 * len(triangles), 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.uv_layers.new(name="flat")
    thing = bpy.data.objects.new("surface", mesh)
    bpy.context.scene.collection.objects.link(thing)
    bpy.context.view_layer.objects.active = thing
    thing.select_set(True)
    return mesh


def read_uvs(mesh) -> np.ndarray:
    uvs = np.empty(2 * len(mesh.loops), dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uvs)
    return uvs.reshape(-1, 3, 2)


def with_area(uvs: np.ndarray) -> int:
    a, b, c = (uvs[:, i].astype(np.float64) for i in range(3))
    first, second = b - a, c - a
    return int(np.count_nonzero(first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]))


def count_patches(triangles: np.ndarray, uvs: np.ndarray) -> int:
    """Triangles hang together through corners that are one vertex at one place of the image."""
    corners = np.empty(triangles.size, dtype=[("vertex", "i4"), ("u", "f4"), ("v", "f4")])
    corners["vertex"] = triangles.ravel()
    corners["u"], corners["v"] = uvs.reshape(-1, 2).T
    names, corner = np.unique(corners, return_inverse=True)
    corner = corner.reshape(-1, 3)
    # Every corner gets the lowest number it can reach, a step further each time.
    group = np.arange(len(names))
    while True:
        lowest = group[corner].min(axis=1)
        lower = group.copy()
        for i in range(3):
            np.minimum.at(lower, corner[:, i], lowest)
            np.minimum.at(lower, group[corner[:, i]], lowest)
        lower = lower[lower]
        if np.array_equal(lower, group):
            return len(np.unique(group))
        group = lower


def project(mesh) -> None:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=ANGLE, island_margin=0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")


def pack(mesh, margin: float, shape: str) -> None:
    """The margin is a part of the image's width."""
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(
        rotate_method="AXIS_ALIGNED",
        margin_method="FRACTION",
        margin=margin,
        shape_method=shape,
    )
    bpy.ops.object.mode_set(mode="OBJECT")


def main() -> None:
    surface, result, size = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with np.load(surface) as arrays:
        triangles = arrays["triangles"]
        mesh = build(arrays["vertices"], triangles)
    project(mesh)
    projected = read_uvs(mesh)
    shape = "AABB" if count_patches(triangles, projected) < FEW else "CONCAVE"
    for margin in MARGINS:
        mesh.uv_layers.active.data.foreach_set("uv", projected.ravel())
        pack(mesh, margin / int(size), shape)
        uvs = read_uvs(mesh)
        inside = np.isfinite(uvs).all() and uvs.min() >= -OUTSIDE and uvs.max() <= 1 + OUTSIDE
        if inside and with_area(uvs) >= LEAST_KEPT * with_area(projected) > 0:
            np.savez(result, uvs=uvs, margin=margin)
            return
    raise RuntimeError("the patches do not fit into the image, whatever the margin")


main()
