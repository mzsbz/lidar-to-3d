"""What the materials of the kit are made of: clouds, veils and streaks. Runs in Blender only.

All patterns come from the place in the world, so they run on from one part to the next.
"""

from functools import cached_property
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.for_blender.marks import EDGE
from rebuild.for_blender.nodes import Colour, Nodes
from rebuild.outlines import Mark


class Patterns:
    """The nodes of one material, and what the patterns of the kit are made of."""

    def __init__(self, material: Any) -> None:
        self.n = n = Nodes(material)
        self.x, self.y, self.z = n.split(n.position)

    def clouds(
        self,
        scale: float,
        seed: float,
        detail: float,
        roughness: float,
        stretch: tuple[float, float, float] = (1, 1, 1),
        warp: float = 0.0,
        place: Any = None,
    ) -> Any:
        """Clouds about 1 / `scale` metres large, around 0. Two thirds lie between -1 and 1.

        `stretch` makes them smaller along x, y and z. A `place` of the caller's own stands for it.
        """
        n = self.n
        if place is None:
            axes = zip((self.x, self.y, self.z), stretch, strict=True)
            place = n.vector(*(self.times(axis, by) for axis, by in axes))
        values = {"Vector": place, "W": seed, "Scale": scale, "Detail": detail}
        values |= {"Roughness": roughness, "Distortion": warp}
        noise = n.node("ShaderNodeTexNoise", values, noise_dimensions="4D")
        # The more octaves, the closer Blender's noise stays to its middle.
        octaves = roughness ** np.arange(detail + 1)
        spread = 0.125 * float(np.sqrt((octaves**2).sum()) / octaves.sum())
        return n.math("MULTIPLY_ADD", noise, 1 / spread, -0.5 / spread)

    def times(self, value: Any, factor: Any) -> Any:
        return self.n.multiply(value, factor)

    def total(self, *values: Any) -> Any:
        result = values[0]
        for value in values[1:]:
            result = self.n.add(result, value)
        return result

    def between(self, share: Any, low: float, high: float) -> Any:
        return self.n.math("MULTIPLY_ADD", share, high - low, low)

    def scale(self, colour: Any, by: Any) -> Any:
        """Lighter or darker, without another hue."""
        return self.n.mix(1.0, colour, self.n.vector(by, by, by), "MULTIPLY")

    # --- what more than one material has

    @cached_property
    def upward(self) -> Any:
        """1 on what looks up, 0 on what is upright, -1 on what looks down."""
        way = self.n.node("ShaderNodeNewGeometry", output="Normal")
        return self.n.split(way)[2]

    def veil(
        self, colour: Any, other: Any, clouds: Any, start: float, end: float, most: Any
    ) -> Any:
        """Another colour where the clouds are thick. Softly, and up to a share of `most`."""
        return self.n.mix(self.times(self.n.step(clouds, start, end), most), colour, other)

    def shaken(self, colour: Any, *by: Any) -> Any:
        """A little lighter and darker, by the sum of some clouds."""
        return self.scale(colour, self.n.add(1, self.total(*by)))


class Marked(Patterns):
    """For a material that shows the outlines which `marks.put` has put on a mesh.

    It has to say how the edge of a mark wanders, as `fray`: clouds around 0.
    """

    fray: Any

    def depth(self, kind: Mark) -> Any:
        """How far inside a mark, in metres. Outside it is below 0, down to -0.1."""
        return self.n.subtract(self.n.attribute(kind), EDGE)

    def inside(
        self,
        kind: Mark,
        wander: tuple[float, float],
        soft: tuple[float, float],
        inwards: float = 0.0,
    ) -> Any:
        """Where a mark is, 0 to 1. Both pairs are in metres, for a sharp and for a soft edge."""
        n = self.n
        edge = n.attribute(f"{kind}_edge")
        depth = n.subtract(self.depth(kind), inwards)
        away = n.add(depth, self.times(self.fray, self.between(edge, *wander)))
        width = self.between(edge, *soft)
        found = n.step(away, self.times(width, -1), width)
        return self.times(found, n.step(depth, -0.098, -0.07))  # nothing far away from every mark

    def blend(self, share: Any, first: Any, second: Any) -> Any:
        """A number between two others."""
        return self.n.add(first, self.times(share, self.n.subtract(second, first)))

    def streaks(self, down: Any, across: Any) -> Any:
        """The clouds of a stain: those that run down, or those that run across if it does."""
        return self.blend(self.n.attribute(f"{Mark.STAIN}_across"), down, across)


def crack(name: str, colour: Colour, least: float) -> Any:
    """For the lines of `marks.put`: how much light a crack leaves. It is closed in places, down
    to a share of `least`."""
    result = bpy.data.materials.get(name)
    if result is not None:
        return result
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    left = n.step(s.clouds(35, 40, 5, 0.7), -1.0, 0.6, least, 0.95)
    through = n.node("ShaderNodeBsdfTransparent", {"Color": (1, 1, 1)})
    dark = n.node("ShaderNodeBsdfTransparent", {"Color": colour})
    n.node_output(n.node("ShaderNodeMixShader", {0: left, 1: through, 2: dark}))
    return result
