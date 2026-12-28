"""The marks that were traced from the scan, on the things of a region. Runs in Blender only."""

from collections.abc import Mapping, Sequence
from functools import cache
from typing import Any

import numpy as np

from rebuild.church.kit import cracks
from rebuild.for_blender import marks
from rebuild.for_blender.site import Site, world_places


def put(
    site: Site,
    things: Sequence[Any],
    files: Sequence[str],
    walls: Mapping[int, Sequence[Any]],
    lines: Any = None,
    cell: float = marks.CELL,
    whole: Sequence[int] = (),
) -> None:
    """Put the outlines of some files on the things. `lines` is the material of cracks, and `cell`
    how long the faces at an edge may be, in metres.

    A mark without an entry of its own has that of the wall it lies on, and hangs below it: `walls`
    says which things have that number. `whole` has the numbers whose marks are one thing although
    several files have them. The areas of a thing can be put on only once, so a file that has only
    lines comes first.
    """
    own: dict[int, Any] = {}
    for name in files:
        box_of = cache(_box)  # the marks of the next file cut the walls again
        for piece in cracks.put(things, site.outlines(name), cell, lines):
            if piece.entry in walls:
                there = walls[piece.entry]
                away = _away(piece.thing, [box_of(wall) for wall in there])
                parent = there[int(np.argmin(away))]
            else:
                parent = own.get(piece.entry)
                if piece.entry in whole:
                    own.setdefault(piece.entry, piece.thing)
            site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen, parent=parent)


def _box(thing: Any) -> np.ndarray:
    """The lowest and the highest place of its corners."""
    places = world_places(thing)
    return np.stack([places.min(axis=0), places.max(axis=0)])


def _away(mark: Any, boxes: Sequence[np.ndarray]) -> np.ndarray:
    """How far the middle of a mark lies outside of each box."""
    middle = world_places(mark).mean(axis=0)
    lowest, highest = np.moveaxis(np.array(boxes), 1, 0)
    outside = np.maximum(lowest - middle, middle - highest)
    return np.linalg.norm(np.maximum(outside, 0), axis=1)
