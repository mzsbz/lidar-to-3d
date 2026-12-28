"""Bodies that lie on the ground and follow it. Runs in Blender only."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit import cracks
from rebuild.church.kit.bodies import floor
from rebuild.church.kit.objects import made
from rebuild.church.surroundings.plan import Pair
from rebuild.for_blender import attributes
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

type Level = Callable[[np.ndarray], np.ndarray]  # how high it is at places, n x 2

_SKIRT = 0.30


def body(
    name: str,
    outline: Sequence[Pair],
    top: Level,
    under: Level,
    cell: float = 0.125,
    soft: float | Sequence[float] = 0.0,
    holes: Sequence[Sequence[Pair]] = (),
    lines: Sequence[Sequence[Pair]] = (),
) -> Shape:
    """A closed body whose top and underside follow two surfaces. The rest is as in
    `bodies.floor`."""
    flat = floor(name, outline, lambda x, _: np.zeros(len(x)), -1.0, holes, cell, soft, lines)
    places, z = flat.vertices[:, :2], flat.vertices[:, 2]
    high = np.where(z > -0.5, top(places) + z, under(places))
    return Shape(name, np.column_stack([places, high]), flat.faces)


def sheet(
    name: str,
    outline: Sequence[Pair],
    top: Level,
    material: str,
    cell: float = 0.25,
    skirt: Callable[[np.ndarray], np.ndarray] | None = None,
    lines: Sequence[Sequence[Pair]] = (),
) -> Any:
    """Only the upper side of such a body. Its border lies in or below something else, or on the
    edge of the ground. Where `skirt` says so of places on the border, it goes straight down."""
    whole = body(name, outline, top, lambda at: np.full(len(at), -9.0), cell, lines=lines)
    upper = [face for face in whole.faces if (whole.vertices[list(face), 2] > -8).all()]
    used = np.unique(np.concatenate([np.array(face) for face in upper]))
    number = np.zeros(len(whole.vertices), int)
    number[used] = np.arange(len(used))
    faces = [tuple(number[list(face)].tolist()) for face in upper]
    vertices = whole.vertices[used]
    if skirt is not None:
        edges = {(a, b) for face in faces for a, b in zip(face, (*face[1:], face[0]), strict=True)}
        border = sorted((a, b) for a, b in edges if (b, a) not in edges)
        goes_down = skirt(vertices[:, :2])
        border = [(a, b) for a, b in border if goes_down[a] and goes_down[b]]
        corners = sorted({corner for edge in border for corner in edge})
        below = {corner: len(vertices) + i for i, corner in enumerate(corners)}
        faces += [(b, a, below[a], below[b]) for a, b in border]
        vertices = np.concatenate([vertices, vertices[corners] - (0, 0, _SKIRT)])
    return made(Shape(name, vertices, faces), material)


def show(thing: Any, **shares: np.ndarray | float) -> None:
    """Store numbers at the corners of a thing, by the names under which its material knows them."""
    count = len(thing.data.vertices)
    for name, share in shares.items():
        attributes.write(thing.data, name, "FLOAT", "POINT", np.broadcast_to(share, count).copy())


def corners(thing: Any) -> np.ndarray:
    """Where the corners of a thing are that lies at the origin."""
    places = np.empty(3 * len(thing.data.vertices), np.float32)
    thing.data.vertices.foreach_get("co", places)
    return places.reshape(-1, 3).astype(float)


def put(
    site: Site, thing: Any, entry: int, crack: Any, wall: str = "ground", cell: float = 0.05
) -> list[Any]:
    """The marks of one entry, as parts of its thing, which was handed over before."""
    marks = site.outlines(wall)
    own = tuple(mark for mark in marks.outlines if mark.entry == entry)
    pieces = cracks.put([thing], replace(marks, outlines=own), cell, crack)
    for piece in pieces:
        site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen, parent=thing)
    return [piece.thing for piece in pieces]


def apart(thing: Any, name: str, is_part: Callable[[np.ndarray], np.ndarray]) -> Any:
    """Take some faces of a thing out as a new one. `is_part` gets their middles, n x 3."""
    middles = np.empty(3 * len(thing.data.polygons), np.float32)
    thing.data.polygons.foreach_get("center", middles)
    mine = is_part(middles.reshape(-1, 3).astype(float))
    other = bpy.data.objects.new(name, thing.data.copy())
    other.matrix_world = thing.matrix_world
    bpy.context.scene.collection.objects.link(other)
    _delete(thing, mine)
    _delete(other, ~mine)
    return other


def open_below(thing: Any, ground: Level) -> None:
    """Take away the underside of a thing that stands in the ground. Nobody sees it, and the points
    of the ground would be held against it."""
    count = len(thing.data.polygons)
    middles, normals = np.empty(3 * count, np.float32), np.empty(3 * count, np.float32)
    thing.data.polygons.foreach_get("center", middles)
    thing.data.polygons.foreach_get("normal", normals)
    x, y, z = middles.reshape(-1, 3).astype(float).T
    is_below = z < ground(np.column_stack([x, y])) - 0.06
    _delete(thing, (normals.reshape(-1, 3)[:, 2] < -0.7) & is_below)


def _delete(thing: Any, gone: np.ndarray) -> None:
    form = bmesh.new()
    form.from_mesh(thing.data)
    form.faces.ensure_lookup_table()
    faces = [form.faces[int(i)] for i in np.flatnonzero(gone)]
    bmesh.ops.delete(form, geom=faces, context="FACES")
    form.to_mesh(thing.data)
    form.free()
