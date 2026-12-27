"""How the parts of an opening get from a flat drawing to their place in a long wall of the nave.

A frame or a leaf is first drawn flat: how far along the wall and how high each corner is, as the
scan has it, and how deep it lies behind its own face. Then it is set on that face, which leans and
is turned a little. Runs in Blender only.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rebuild.church.kit.objects import Spot, straighten
from rebuild.church.kit.relief import Pair
from rebuild.views import Side

# How far out something is, for places along and up.
type Out = Callable[[np.ndarray, np.ndarray], np.ndarray]


@dataclass(frozen=True)
class Place:
    """Where an opening is: the side of the church, and its middle along it."""

    side: Side
    middle: float

    @property
    def sense(self) -> int:
        """-1 where along goes to the left as one stands before the wall."""
        return round(sum(self.side.right))

    @property
    def spot(self) -> Spot:
        return Spot(self.side, (0.0, self.middle, 0.0))

    def x(self, along: Any) -> Any:
        """Along the church as x of the flat drawing."""
        return self.sense * (along - self.middle)

    def along(self, x: Any) -> Any:
        return self.middle + self.sense * x

    def flat(self, places: Sequence[Pair]) -> list[Pair]:
        """An outline of the flat drawing."""
        return [(self.x(along), up) for along, up in places][:: self.sense]

    def stand(self, thing: Any, out: Out) -> None:
        """Set it on a face, and to its place in the church."""

        def moved(corners: np.ndarray) -> np.ndarray:
            x, deep, z = corners.T
            return np.stack([x, deep - out(self.along(x), z), z], axis=1)

        move(thing, moved)
        thing.matrix_world = self.spot.matrix


def move(thing: Any, where: Callable[[np.ndarray], np.ndarray]) -> None:
    """Move the corners of a mesh, which count from the spot of the thing."""
    corners = thing.data.vertices
    places = np.empty(3 * len(corners))
    corners.foreach_get("co", places)
    corners.foreach_set("co", where(places.reshape(-1, 3)).ravel())
    thing.data.update()
    if thing.data.has_custom_normals:
        straighten(thing)


def fine(outline: Sequence[Pair], step: float = 0.3) -> list[Pair]:
    """The same outline with more corners, so that a warped face can follow its warp."""
    result = []
    for (a, b), (c, d) in zip(outline, [*outline[1:], outline[0]], strict=True):
        count = max(1, int(np.ceil(np.hypot(c - a, d - b) / step)))
        result += [(a + (c - a) * i / count, b + (d - b) * i / count) for i in range(count)]
    return result
