"""Runs in Blender: puts today's model into the building's frame and saves it.

    blender ... --python scan_file.py -- MODEL MATRIX RESULT

MATRIX is four rows as JSON. The material shines by itself, so it shows the scan's colours as they
are, without any light.
"""

import json
import sys

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix  # pyright: ignore[reportMissingImports]

GREY = (0.6, 0.6, 0.6, 1)


def shine(material) -> None:
    """Show the material's image, or grey, without light."""
    tree = material.node_tree
    images = [node.image for node in tree.nodes if node.type == "TEX_IMAGE"]
    tree.nodes.clear()
    result = tree.nodes.new("ShaderNodeOutputMaterial")
    light = tree.nodes.new("ShaderNodeEmission")
    light.inputs["Color"].default_value = GREY
    tree.links.new(light.outputs["Emission"], result.inputs["Surface"])
    if images:
        picture = tree.nodes.new("ShaderNodeTexImage")
        picture.image = images[0]
        picture.extension = "EXTEND"
        tree.links.new(picture.outputs["Color"], light.inputs["Color"])


def main() -> None:
    model, matrix, result = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=model)
    bpy.context.view_layer.update()
    for thing in bpy.data.objects:
        if thing.parent is None:
            thing.matrix_world = Matrix(json.loads(matrix)) @ thing.matrix_world
        if thing.type == "MESH":
            thing.name = "scan"
    for material in bpy.data.materials:
        shine(material)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=result)


main()
