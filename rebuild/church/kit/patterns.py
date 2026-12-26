"""What the materials of the kit are made of: clouds, veils and streaks. Runs in Blender only.

All patterns come from the place in the world, so they run on from one part to the next.
"""

from functools import cached_property
from typing import Any

import numpy as np

from rebuild.for_blender.nodes import Nodes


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
        lift: float = 0.0,
        warp: float = 0.0,
        place: Any = None,
    ) -> Any:
        """Clouds about 1 / `scale` metres large, around 0. Two thirds lie between -1 and 1.

        `stretch` makes them smaller along x, y and z, and `lift` shows those that are so much
        higher up. `place` stands for both.
        """
        n = self.n
        if place is None:
            z = n.add(self.z, lift) if lift else self.z
            place = n.vector(
                *(self.times(a, s) for a, s in zip((self.x, self.y, z), stretch, strict=True))
            )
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
