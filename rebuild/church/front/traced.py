"""The marks that were traced from the scan, on the things of the front. Runs in Blender only."""

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import cracks
from rebuild.for_blender import marks
from rebuild.for_blender.site import Site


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
        for piece in cracks.put(things, site.outlines(name), cell, lines):
            if piece.entry in walls:
                parent = min(walls[piece.entry], key=lambda wall: _away(piece.thing, wall))
            else:
                parent = own.get(piece.entry)
                if piece.entry in whole:
                    own.setdefault(piece.entry, piece.thing)
            site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen, parent=parent)


def _away(mark: Any, wall: Any) -> float:
    """How far the middle of a mark lies outside of the box of a wall."""
    middle = _corners(mark).mean(axis=0)
    corners = _corners(wall)
    outside = np.maximum(corners.min(axis=0) - middle, middle - corners.max(axis=0))
    return float(np.linalg.norm(np.maximum(outside, 0)))


def _corners(thing: Any) -> np.ndarray:
    return np.array([(thing.matrix_world @ corner.co)[:] for corner in thing.data.vertices])
