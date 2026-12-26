"""Cracks, and joints with dirt in them. Runs in Blender only.

Followed along the cracks of the platform and the joints of the steps, the scan's pictures say how
they look. Within 5 mm of its middle a crack takes as much light as a black line of 1 to 4 mm would,
and about as much again within 18 mm, where dirt has settled beside it. That changes threefold along
one crack: it opens and closes, and breaks off.

So the line of an outline becomes a strip that is wider than its crack. The strip knows how far away
the middle is, and the material draws the crack and its dirt from that. How it bends and crumbles
between the points of the outline, and where it is closed, is invented.
"""

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit.patterns import Patterns
from rebuild.for_blender import attributes, marks
from rebuild.for_blender.marks import Piece
from rebuild.for_blender.nodes import Colour, srgb
from rebuild.outlines import Outline, Wall

REACH = 0.022  # how far beside a crack its strip reaches, in metres
# What a strip stores: how far a place is to the left (above 0) or to the right of the middle, how
# wide the outline says that the crack is, and how far the nearer end of it is. All in metres.
AWAY, WIDE, END = "crack_away", "crack_wide", "crack_end"

_USUAL = 0.0034  # metres: the crack whose dirt is as strong as in `material`
_DIRT = srgb(217, 212, 205)  # how much light the dirt beside it leaves


def put(things: Sequence[Any], wall: Wall, cell: float, lines: Any) -> list[Piece]:
    """`marks.put` for a wall that may have cracks. `lines` is a `material`, or None without any."""
    strips = {
        outline.number: replace(outline, width=outline.width + 2 * REACH)
        for outline in wall.outlines
        if outline.line
    }
    wider = tuple(strips.get(outline.number, outline) for outline in wall.outlines)
    pieces = marks.put(things, replace(wall, outlines=wider), cell, lines)
    if strips:
        for piece in pieces:
            _measure(piece.thing, wall, [o for o in wall.outlines if o.number in strips], lines)
    return pieces


def _measure(thing: Any, wall: Wall, cracks: Sequence[Outline], lines: Any) -> None:
    """Store on the strips of a thing where their cracks are."""
    mesh = thing.data
    own = mesh.materials.find(lines.name)
    faces = np.array([face.vertices[:] for face in mesh.polygons if face.material_index == own])
    if not len(faces):
        return
    corners, faces = np.unique(faces, return_inverse=True)
    faces = faces.reshape(-1, 3)
    places = np.array([(thing.matrix_world @ mesh.vertices[int(i)].co)[:] for i in corners])
    found = np.array([_beside(crack, wall.side.flat(places)) for crack in cracks])
    # Each corner lies on the rim of its own strip. Where two cross it can lie on both, so all
    # corners of one strip decide together.
    half = np.array([[crack.width / 2 + REACH] for crack in cracks])
    wrong = np.abs(np.abs(found[:, 0]) - half)
    strip = _connected(faces, len(corners))
    which = np.empty(len(corners), int)
    for name in np.unique(strip):
        which[strip == name] = np.median(wrong[:, strip == name], axis=1).argmin()
    away, end = found[which, :, np.arange(len(corners))].T
    values = {
        AWAY: np.sign(away) * half[which, 0],
        WIDE: np.array([crack.width for crack in cracks])[which],
        END: end,
    }
    for key, some in values.items():
        stored = np.zeros(len(mesh.vertices))
        stored[corners] = some
        attributes.write(mesh, key, "FLOAT", "POINT", stored)


def _beside(crack: Outline, places: np.ndarray) -> np.ndarray:
    """How far each place is to the left of the line, and how far the nearer end is from there."""
    line = np.array(crack.line, dtype=float)
    ways = np.diff(line, axis=0)
    lengths = np.linalg.norm(ways, axis=1)
    from_start = places[:, None] - line[:-1]
    share = np.clip((from_start * ways).sum(axis=2) / lengths**2, 0, 1)
    gap = from_start - share[..., None] * ways
    piece = np.linalg.norm(gap, axis=2).argmin(axis=1)
    rows = np.arange(len(places))
    (across, up), (x, y) = ways[piece].T, gap[rows, piece].T
    along = np.concatenate([[0], np.cumsum(lengths)])[piece] + share[rows, piece] * lengths[piece]
    left = np.sign(across * y - up * x) * np.hypot(x, y)
    return np.stack([left, np.minimum(along, lengths.sum() - along)])


def _connected(faces: np.ndarray, count: int) -> np.ndarray:
    """A number for each corner, the same for all that hang together."""
    result = np.arange(count)
    while True:
        lowest = result[faces].min(axis=1)
        before = result.copy()
        for corner in faces.T:
            np.minimum.at(result, corner, lowest)
        if (result == before).all():
            return result


def material(name: str, colour: Colour) -> Any:
    """What a strip leaves of the light: `colour` where the crack is open."""
    result = bpy.data.materials.get(name)
    if result is not None:
        return result
    result = bpy.data.materials.new(name)
    s = Patterns(result)
    n = s.n
    wide = n.attribute(WIDE)
    # It bends within centimetres, and its rims crumble within millimetres.
    middle = s.total(
        n.attribute(AWAY),
        s.times(s.clouds(17, 42, 3, 0.55), 0.0017),
        s.times(s.clouds(110, 41, 4, 0.6), 0.0006),
    )
    away = n.math("ABSOLUTE", middle)
    opens = s.clouds(10, 40, 4, 0.65)
    part = s.times(n.step(opens, -1.5, 1.9, -0.5, 1.0), n.step(n.attribute(END), 0, 0.05, 0.4, 1))
    half = s.times(s.times(wide, part), 0.5)
    core = n.step(away, n.add(half, 0.0007), n.subtract(half, 0.0007))
    # The dirt reaches further in some places, and holds best where the crack is open.
    reach = n.step(s.clouds(14, 43, 3, 0.5), -1.6, 1.6, 0.008, 0.019)
    holds = n.step(s.total(s.times(opens, 0.7), s.clouds(48, 44, 4, 0.66)), -1.9, 2.1, 0.1, 1)
    strong = n.smaller(s.times(wide, 1 / _USUAL), 1.3)
    dirt = s.times(s.times(n.step(away, reach, 0), holds), strong)
    left = n.mix(core, n.mix(dirt, (1, 1, 1), _DIRT), colour)
    n.node_output(n.node("ShaderNodeBsdfTransparent", {"Color": left}))
    return result
