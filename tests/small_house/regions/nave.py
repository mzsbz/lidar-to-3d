"""The side walls, the roof, the windows and the conductor."""

import bpy  # pyright: ignore[reportMissingImports]

from rebuild.for_blender.site import Site, mesh_object
from rebuild.volumes import box


def plaster():
    """A material with a pattern that Blender computes."""
    material = bpy.data.materials.new("Plaster")
    material.use_nodes = True
    tree = material.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.8, 0.75, 0.6, 1)
    ramp.color_ramp.elements[1].color = (0.9, 0.85, 0.7, 1)
    tree.links.new(noise.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    return material


def build(site: Site) -> None:
    v = site.volumes
    walls = mesh_object(box("walls", (-v.HALF, v.FRONT_BACK, 0, v.HALF, v.NAVE_BACK, 3.9)))
    walls.data.materials.append(plaster())
    site.add(walls, "Side walls", entry=7, seen="seen")
    roof = box("roof", (-v.HALF, v.FRONT_BACK, 3.9, v.HALF, v.NAVE_BACK, v.WALLS))
    site.add(mesh_object(roof), "Roof", entry=8, seen="seen")
    conductor = box("conductor", (-3.06, 2.0, 0, -3.0, 2.06, 5.0))
    site.add(mesh_object(conductor), "Conductor", entry=3, seen="partly seen")
    for i, y in enumerate((1.0, 2.4, 3.8, 5.2, 6.6), 1):
        frame = mesh_object(box("frame", (3.0, y, 1.4, 3.06, y + 0.8, 2.6)))
        site.add(frame, f"Window {i}", entry=4, seen="seen")
        bar = mesh_object(box("bar", (3.05, y + 0.39, 1.4, 3.065, y + 0.41, 2.6)))
        site.add(bar, f"Window {i}, bar", seen="invented", parent=frame)
