"""Cornices and other mouldings along a wall. Runs in Blender only."""

from collections.abc import Sequence
from typing import Any

from rebuild.church.kit.objects import made
from rebuild.shapes import swept

type Pair = tuple[float, float]
type Place = tuple[float, float, float]


def moulding(
    profile: Sequence[Pair], path: Sequence[Place], material: str, is_closed: bool = False
) -> Any:
    """A profile along a level path, in one piece with a mitre at each corner.

    Each point of the profile is how far it stands out from the path, and how high it is above it.
    The path runs around the building against the clock as seen from above.
    """
    return made(swept("Moulding", profile, path, is_closed=is_closed), material)
