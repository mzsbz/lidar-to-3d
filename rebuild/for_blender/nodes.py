"""A short notation for the nodes of a material. Runs in Blender only.

    nodes = Nodes(bpy.data.materials.new("Plaster"))
    clouds = nodes.noise(nodes.position, scale=0.4, seed=1)
    colour = nodes.mix(nodes.step(clouds, 0.4, 0.6), srgb(190, 70, 45), srgb(170, 60, 40))
    nodes.finish(colour, roughness=0.9, normal=nodes.bump(clouds, 0.002))

Every method returns an output, and takes an output or a number for each value.
"""

from collections.abc import Mapping
from functools import cached_property
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]

Colour = tuple[float, float, float]


def srgb(red: float, green: float, blue: float) -> Colour:
    """A colour as a picture has it, 0 to 255, in the numbers that Blender counts with."""

    def linear(value: float) -> float:
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return linear(red), linear(green), linear(blue)


class Nodes:
    """The nodes of one material. They replace those that it has."""

    def __init__(self, material: Any) -> None:
        material.use_nodes = True
        self.tree = material.node_tree
        self.tree.nodes.clear()

    def node(
        self,
        kind: str,
        inputs: Mapping[Any, Any] | None = None,
        output: int | str = 0,
        **settings: Any,
    ) -> Any:
        """Any node by Blender's own name for it, for what has no method here."""
        node = self.tree.nodes.new(kind)
        # Blender goes through the whole material each time, also for a value that is there.
        for name, value in settings.items():
            if getattr(node, name) != value:
                setattr(node, name, value)
        for name, value in (inputs or {}).items():
            socket = node.inputs[name]
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            elif socket.type == "RGBA" and len(value) == 3:
                socket.default_value = (*value, 1)
            elif not isinstance(value, (int, float)) or socket.default_value != value:
                socket.default_value = value
        return node.outputs[output]

    # --- where, and what is stored there

    @cached_property
    def position(self) -> Any:
        """The place in the world. A pattern from it runs on from one object to the next."""
        return self.node("ShaderNodeNewGeometry", output="Position")

    def attribute(self, name: str) -> Any:
        """A number that is stored on the mesh, such as 'repair'."""
        return self.node("ShaderNodeAttribute", output="Fac", attribute_name=name)

    def split(self, vector: Any) -> tuple[Any, Any, Any]:
        """Its x, y and z."""
        x = self.node("ShaderNodeSeparateXYZ", {0: vector})
        return x, x.node.outputs[1], x.node.outputs[2]

    def vector(self, x: Any, y: Any, z: Any) -> Any:
        return self.node("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z})

    # --- numbers

    def math(self, operation: str, a: Any, b: Any = 0.0, c: Any = 0.0) -> Any:
        return self.node("ShaderNodeMath", {0: a, 1: b, 2: c}, operation=operation)

    def add(self, a: Any, b: Any) -> Any:
        return self.math("ADD", a, b)

    def subtract(self, a: Any, b: Any) -> Any:
        return self.math("SUBTRACT", a, b)

    def multiply(self, a: Any, b: Any) -> Any:
        return self.math("MULTIPLY", a, b)

    def smaller(self, a: Any, b: Any) -> Any:
        return self.math("MINIMUM", a, b)

    def larger(self, a: Any, b: Any) -> Any:
        return self.math("MAXIMUM", a, b)

    def step(self, value: Any, start: Any, end: Any, low: Any = 0.0, high: Any = 1.0) -> Any:
        """Smoothly from `low` at `start` to `high` at `end`. The start may be the larger one."""
        return self.node(
            "ShaderNodeMapRange",
            {0: value, 1: start, 2: end, 3: low, 4: high},
            interpolation_type="SMOOTHSTEP",
            clamp=True,
        )

    # --- patterns, colours and the surface

    def noise(
        self, place: Any, scale: Any, detail: float = 4, roughness: float = 0.55, seed: float = 0
    ) -> Any:
        """Clouds around 0.5, about 1 / `scale` metres large. Another seed gives other ones."""
        values = {"Vector": place, "W": seed, "Scale": scale, "Detail": detail}
        return self.node(
            "ShaderNodeTexNoise", values | {"Roughness": roughness}, noise_dimensions="4D"
        )

    def mix(self, share: Any, first: Any, second: Any, how: str = "MIX") -> Any:
        """The first colour where the share is 0, the second where it is 1."""
        # The node has sockets for numbers and vectors as well, under the same names.
        values = {0: share, 6: first, 7: second}
        return self.node("ShaderNodeMix", values, output=2, data_type="RGBA", blend_type=how)

    def bump(self, height: Any, distance: Any, normal: Any = None) -> Any:
        """Unevenness: a height of 1 stands out by `distance` metres."""
        values = {"Height": height, "Distance": distance}
        return self.node("ShaderNodeBump", values | ({} if normal is None else {"Normal": normal}))

    def finish(self, colour: Any, roughness: Any, normal: Any = None, **more: Any) -> None:
        """Make it the surface. `more` are inputs of Principled BSDF, with _ for a space:
        Metallic=1, IOR=1.5, Transmission_Weight=1."""
        values = {"Base Color": colour, "Roughness": roughness}
        values |= {name.replace("_", " "): value for name, value in more.items()}
        if normal is not None:
            values["Normal"] = normal
        surface = self.node("ShaderNodeBsdfPrincipled", values)
        self.node_output(surface)

    def node_output(self, surface: Any) -> None:
        output = self.tree.nodes.new("ShaderNodeOutputMaterial")
        self.tree.links.new(surface, output.inputs["Surface"])
