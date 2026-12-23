"""Runs in Blender: writes the surface and its image as an FBX with Y up.

    blender ... --python export_fbx.py -- SURFACE IMAGE RESULT X Y Z

SURFACE is what `export.build` saves, in the scan's axes. IMAGE is a JPEG, or empty for a grey
model. The FBX moves the model by X Y Z, in the scan's axes as well.
"""

import sys

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from io_scene_fbx import export_fbx_bin  # pyright: ignore[reportMissingImports]

GREY = (0.8, 0.8, 0.8, 1)
WHITE = (1, 1, 1, 1)
BLACK = (0.0, 0.0, 0.0)
# Blender writes white here with a factor of 0, and some programs ignore the factor.
GLOSS = (b"SpecularColor", b"ReflectionColor")


def build(vertices: np.ndarray, triangles: np.ndarray, normals: np.ndarray):
    """Not with `validate`, which drops triangles."""
    mesh = bpy.data.meshes.new("scan")
    mesh.vertices.add(len(vertices))
    mesh.vertices.foreach_set("co", vertices.ravel())
    mesh.loops.add(triangles.size)
    mesh.loops.foreach_set("vertex_index", triangles.ravel().astype(np.int32))
    mesh.polygons.add(len(triangles))
    mesh.polygons.foreach_set("loop_start", np.arange(0, triangles.size, 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    # Blender uses an attribute of this name instead of its own normals.
    ours = mesh.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
    ours.data.foreach_set("vector", normals.ravel())
    return mesh


def matt(image: str):
    """A material that is plain grey, or white under the image."""
    material = bpy.data.materials.new("scan")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    result = tree.nodes.new("ShaderNodeOutputMaterial")
    surface = tree.nodes.new("ShaderNodeBsdfPrincipled")
    surface.inputs["Base Color"].default_value = WHITE if image else GREY
    surface.inputs["Roughness"].default_value = 1
    surface.inputs["Specular IOR Level"].default_value = 0
    tree.links.new(surface.outputs["BSDF"], result.inputs["Surface"])
    if image:
        picture = tree.nodes.new("ShaderNodeTexImage")
        picture.image = bpy.data.images.load(image)
        picture.extension = "EXTEND"
        tree.links.new(picture.outputs["Color"], surface.inputs["Base Color"])
    return material


def replace_two_functions() -> None:
    """No option of the exporter does either. The version of Blender is fixed in nix/blender.nix."""
    set_property = export_fbx_bin.elem_props_template_set
    if not callable(export_fbx_bin._gen_vid_path) or not callable(set_property):
        raise RuntimeError("Blender's exporter has changed")

    def name_of_the_image(*_):
        """Without its folder, which would tell the user's name."""
        return "colour.jpg", "colour.jpg"

    def set_without_gloss(template, properties, kind, name, value, **more):
        value = BLACK if name in GLOSS else value
        return set_property(template, properties, kind, name, value, **more)

    export_fbx_bin._gen_vid_path = name_of_the_image
    export_fbx_bin.elem_props_template_set = set_without_gloss


def main() -> None:
    surface, image, result, *place = sys.argv[sys.argv.index("--") + 1 :]
    shift = tuple(map(float, place))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with np.load(surface) as arrays:
        mesh = build(arrays["vertices"], arrays["triangles"], arrays["normals"])
        if "uvs" in arrays:
            mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", arrays["uvs"].ravel())
    mesh.materials.append(matt(image))
    thing = bpy.data.objects.new("scan", mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.location = shift
    bpy.context.view_layer.update()
    # Blender keeps it in single precision.
    if tuple(thing.matrix_world.translation) != shift:
        raise RuntimeError(f"Blender would move the model by {thing.matrix_world.translation}")

    replace_two_functions()
    bpy.ops.export_scene.fbx(
        filepath=result,
        path_mode="COPY",
        embed_textures=True,
        object_types={"MESH"},
        bake_anim=False,
        mesh_smooth_type="OFF",
        # Metres stay metres, and the vertices themselves have Y up. Otherwise the file would
        # turn the model by 90.00000933 degrees.
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True,
    )


main()
