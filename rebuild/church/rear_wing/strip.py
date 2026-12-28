"""The raised strip of concrete around the rear wing, with the ends of the drain pipes in it.

Entry 122 of the parts list. Where it runs is in `left.py`, `right.py` and `middle.py`. Runs in
Blender only.
"""

from typing import Any

import numpy as np

from rebuild.church.kit import Material, plaster, traced, worn_plaster
from rebuild.church.kit.cuts import cut_out, dice
from rebuild.church.kit.objects import Spot, made
from rebuild.church.kit.runs import Edge, bodies, places
from rebuild.church.rear_wing import left, middle, pipes, right
from rebuild.church.rear_wing.walls import OPENINGS, START
from rebuild.for_blender.site import Site
from rebuild.views import Side
from rebuild.volumes import Shape

_FAR = 60.0  # beyond the corner, so that the mitre decides where a side ends
_CELL = 0.13  # as on the walls above it
_EDGE = 0.05  # metres, the faces at the edge of a mark

# How the concrete drifts from tone to tone: across, up, how far to both sides, hue, light, dust,
# and how rough it is, as in plaster.Tint. Read by hand beside the scan, against the frames of the
# windows in the same shade or sun.
_LEFT = (
    (32.3, 2.1, 0.7, 0.5, 0.6, -1.1, 0, 0.1), (33.4, 2.1, 0.6, 0.18, 0.7, 0.6, 0.15, 0.2),
    (34.4, 2.12, 0.6, 0.18, 0.5, 0.4, 0.15, 0.2), (35.2, 2.1, 0.4, 0.2, 0.6, 0.5, 0.15, 0.2),
    (33.4, 2.36, 0.8, 0.06, 0.3, -1.2, 0, 0.2), (34.6, 2.37, 0.8, 0.06, 0.3, -1.1, 0, 0.2),
    (33.8, 1.78, 1.0, 0.1, -0.4, -1.0, 0, 0.3), (35.4, 1.80, 0.8, 0.1, -0.5, -0.9, 0.1, 0.3),
    (36.5, 2.1, 0.5, 0.2, 0.2, -0.4, 0.15, 0.2), (37.6, 2.2, 0.5, 0.2, -0.2, -0.9, 0.1, 0.2),
    (38.6, 2.1, 0.5, 0.3, 0.0, -0.6, 0.15, 0.2), (39.6, 2.2, 0.5, 0.2, 0.2, -1.0, 0, 0.2),
    (40.7, 2.15, 0.35, 0.2, -0.5, -0.2, 0.15, 0.2), (41.5, 2.2, 0.4, 0.3, 0.6, -1.1, 0, 0.2),
    (42.4, 2.3, 0.4, 0.1, 0.5, -1.2, 0, 0.2), (42.9, 2.2, 0.3, 0.2, -0.7, -0.2, 0.15, 0.2),
    (43.9, 2.2, 0.6, 0.3, 0.4, -1.2, 0, 0.2), (45.0, 2.2, 0.6, 0.3, 0.5, -1.3, 0, 0.2),
    (46.2, 2.3, 0.6, 0.2, 0.3, -1.1, 0.1, 0.2), (47.4, 2.3, 0.8, 0.3, 0.4, -1.3, 0, 0.2),
)  # fmt: skip
_RIGHT = (
    (32.4, 1.9, 0.6, 0.4, 0.7, 0.2, 0.15, 0.1), (33.3, 1.8, 0.4, 0.3, 0.8, -0.1, 0.15, 0.1),
    (34.6, 2.0, 0.6, 0.3, 0.9, 0.7, 0.15, 0.05), (35.4, 1.7, 0.6, 0.2, 0.9, 0.6, 0.15, 0.05),
    (36.2, 2.0, 0.4, 0.3, 0.9, 0.3, 0.15, 0.05), (36.9, 2.0, 0.3, 0.4, 0.4, 0.3, 0.15, 0.6),
    (37.8, 2.0, 0.5, 0.3, 0.5, 0.6, 0.15, 0.9), (38.9, 2.1, 0.6, 0.3, 0.3, 0.5, 0.15, 1.0),
    (40.0, 2.0, 0.6, 0.3, 0.2, 0.3, 0.15, 1.0), (41.1, 2.0, 0.6, 0.15, 0.0, 0.2, 0.15, 1.0),
    (41.5, 2.22, 0.8, 0.07, 0.0, -0.7, 0, 1.0), (42.7, 2.0, 0.6, 0.2, -0.2, 0.3, 0.15, 1.0),
    (43.6, 2.24, 0.7, 0.07, 0.0, -0.5, 0.1, 1.0), (43.9, 2.0, 0.6, 0.2, -0.5, 0.1, 0.1, 1.0),
    (45.0, 2.1, 0.6, 0.3, -0.6, -0.2, 0, 1.0), (46.0, 2.1, 0.5, 0.3, -0.5, -0.4, 0, 1.0),
    (47.2, 2.2, 0.7, 0.3, -0.4, -0.1, 0, 1.0),
)  # fmt: skip
_BACK = (
    (-9.6, 2.45, 0.6, 0.3, 0.2, -1.2, -0.2, 0.2), (-8.0, 2.45, 0.8, 0.3, 0.1, -1.4, -0.2, 0.2),
    (-6.2, 2.4, 0.9, 0.3, 0.3, -1.5, -0.2, 0.2), (-4.4, 2.4, 0.9, 0.3, 0.1, -1.5, -0.2, 0.2),
    (-2.6, 2.4, 0.9, 0.3, 0.2, -1.6, -0.2, 0.2), (-0.8, 2.35, 0.9, 0.3, 0.0, -1.5, -0.2, 0.2),
    (1.0, 2.35, 0.9, 0.3, -0.2, -1.6, -0.2, 0.2), (2.9, 2.3, 0.9, 0.3, -0.3, -1.6, -0.2, 0.2),
    (4.8, 2.3, 0.9, 0.3, -0.2, -1.7, -0.2, 0.2), (6.6, 2.25, 0.9, 0.3, -0.4, -1.7, -0.2, 0.2),
    (8.6, 2.25, 1.0, 0.3, -0.6, -1.6, -0.2, 0.2),
)  # fmt: skip
_TONES = {Side.LEFT: _LEFT, Side.RIGHT: _RIGHT, Side.BACK: _BACK}
_CONCRETE = {
    Side.LEFT: worn_plaster.kerb,
    Side.RIGHT: worn_plaster.render,
    Side.BACK: worn_plaster.dark_kerb,
}


def build(site: Site) -> None:
    runs = (Side.RIGHT, right), (Side.BACK, middle), (Side.LEFT, left)
    edges = [Edge(side, own.STRIP, foot=((700, 0),)) for side, own in runs]
    at = [
        places(right.STRIP, START, _FAR, every=0.25),
        places(middle.STRIP, _FAR, -_FAR, every=2 * _FAR),
        places(left.STRIP, _FAR, START, every=0.25),
    ]
    for edge, shape in zip(edges, bodies("Strip", edges, at), strict=True):
        side = edge.side
        spot = Spot(side, (0.0, 0.0, 0.0))
        thing = made(_turned(shape, spot), Material.CEMENT, spot)
        if side in OPENINGS:
            own = OPENINGS[side]
            cut_out(thing, pipes.cuts(side, own.ENDS, own.HOLES))
        dice(thing, _CELL)
        site.add(thing, f"Raised strip of the rear wing, {side}", entry=122, seen="seen")
        _paint(site, thing, side)


def _turned(shape: Shape, spot: Spot) -> Shape:
    """A shape of the church as one sees it from a side."""
    axes = np.array(spot.matrix)[:3, :3]
    return Shape(shape.name, np.asarray(shape.vertices) @ axes, shape.faces)


def _paint(site: Site, thing: Any, side: Side) -> None:
    plaster.tint([thing], side, [plaster.Tint(*values) for values in _TONES[side]])
    thing.data.materials[0] = _CONCRETE[side]()
    if side is not Side.BACK:
        marks = [f"rear-wing-{side}-strip"]
        traced.put(site, [thing], marks, {122: [thing]}, plaster.crack(), _EDGE)
