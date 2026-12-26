"""Marks for one sample alone. Those of the church are in its outlines. Runs in Blender only."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from rebuild.church.kit import plaster
from rebuild.church.kit.relief import Pair
from rebuild.for_blender import marks
from rebuild.outlines import Mark, Outline, Runs, Wall
from rebuild.parts import Seen
from rebuild.views import Side

NO_ENTRY = 0  # a sample is no part of the church, so its marks belong to nothing on the parts list


@dataclass(frozen=True)
class Patch:
    """One mark, as seen from the side of its wall. A `width` makes its points a line."""

    kind: Mark
    points: Sequence[Pair]
    tone: float = 0.5
    edge: float = 0.5
    width: float = 0.0
    runs: Runs = Runs.DOWN


def put_marks(
    stage: Any,
    things: Sequence[Any],
    side: Side,
    patches: Sequence[Patch],
    seen: Seen,
    paint: plaster.Paint = plaster.WHITE,
) -> None:
    """Put them on the things that make up a wall, and hand over what was cut out."""
    outlines = []
    for number, patch in enumerate(patches, 1):
        points = tuple(patch.points)
        area, line = ((), points) if patch.width else (points, ())
        outlines.append(
            Outline(
                number, patch.kind, NO_ENTRY, seen, area,
                line=line, width=patch.width, tone=patch.tone, edge=patch.edge,
                runs=patch.runs,
            )
        )  # fmt: skip
    wall = Wall(f"the {paint.name} {stage.name} sample", side, tuple(outlines))
    for piece in marks.put(things, wall, 0.01, plaster.crack(paint)):
        stage.add(piece.thing, piece.name)
