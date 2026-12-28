"""What every builder of the kit needs to turn a shape into an object. Runs in Blender only."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import radians
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils import Matrix  # pyright: ignore[reportMissingImports]

from rebuild.church.kit.materials import get
from rebuild.for_blender.site import RefusedError, Site, mesh_object
from rebuild.views import Side
from rebuild.volumes import Shape

_CORNER = radians(28)  # faces that meet at less are one round surface
_SAME = 1e-4  # metres: corners that are so near to each other are one
_NOTHING = 2e-5  # metres: an edge as short as this is what is left of a rounding


@dataclass(frozen=True)
class Spot:
    """Where a builder puts its thing, and from which side that is seen.

    Builders count from here: x to the right as seen from outside, y into the wall, z up.
    """

    side: Side
    at: tuple[float, float, float]

    @property
    def matrix(self) -> Any:
        axes = np.eye(4)
        axes[:3, 0], axes[:3, 1], axes[:3, 2] = self.side.right, -self.side.outwards, self.side.up
        axes[:3, 3] = self.at
        return Matrix(axes.tolist())


def made(
    shape: Shape, material: str, spot: Spot | None = None, soft: float = 0.0, cell: float = 0.0
) -> Any:
    """An object of one material. `soft` is the radius of its outer edges, in metres. With a `cell`
    what looks outside is cut into pieces of that size, for tones that change along it."""
    thing = mesh_object(shape)
    if soft:
        _soften(thing.data, soft)
    if cell:
        _cut(thing.data, cell)
    finish(thing, material)
    if soft:
        straighten(thing)
    if spot is not None:
        thing.matrix_world = spot.matrix
    return thing


def together(*things: Any) -> Any:
    """Several objects as one that keeps their materials. It is the first of them."""
    first = things[0]
    with bpy.context.temp_override(
        active_object=first, object=first, selected_editable_objects=list(things)
    ):
        bpy.ops.object.join()
    return first


def finish(thing: Any, *materials: str) -> None:
    """Its materials, and round surfaces that look round."""
    for material in materials:
        thing.data.materials.append(get(material))
    thing.data.shade_smooth()
    thing.data.set_sharp_from_angle(angle=_CORNER)


def below(top: Any, *things: Any) -> None:
    """Hang things below another one that has the same place."""
    for thing in things:
        thing.parent = top
        thing.matrix_basis = Matrix.Identity(4)


def hand_over(
    site: Site,
    thing: Any,
    name: str,
    entry: int,
    seen: str,
    details: Mapping[str, str] | None = None,
) -> Any:
    """Give a region's thing and everything below it to the build, and get it back.

    What is below is named after the thing, such as 'Window 3, panes', or 'Door, leaf 1' and
    'Door, leaf 2' if there are several. `details` says what the scan shows less clearly, by the
    last part of that name: `{"panes": "invented"}`.
    """
    parts = thing.children_recursive
    kinds = [part.name.split(".")[0].lower() for part in parts]
    names = [
        f"{kind} {kinds[: i + 1].count(kind)}" if kinds.count(kind) > 1 else kind
        for i, kind in enumerate(kinds)
    ]
    marks = dict(details or {})
    for unknown in marks.keys() - set(names):
        raise RefusedError(
            f"'{name}' has no '{unknown}' below it. It has {', '.join(names) or 'nothing'}"
        )
    above = {part: part.parent for part in parts}
    site.add(thing, name, entry=entry, seen=seen)
    for part, kind in zip(parts, names, strict=True):
        site.add(part, f"{name}, {kind}", seen=marks.get(kind), parent=above[part])
    return thing


def joined(name: str, shapes: Sequence[Shape]) -> Shape:
    """Several bodies as one shape."""
    starts = np.cumsum([0, *(len(shape.vertices) for shape in shapes)])
    faces = [
        tuple(int(start) + corner for corner in face)
        for start, shape in zip(starts, shapes, strict=False)
        for face in shape.faces
    ]
    return Shape(name, np.concatenate([shape.vertices for shape in shapes]), faces)


def straighten(thing: Any) -> None:
    """Shade a flat face as flat, though its rounded edges are smooth: the largest face counts.
    Whoever moves the corners afterwards has to do it again."""
    modifier = thing.modifiers.new("Straighten", "WEIGHTED_NORMAL")
    modifier.mode, modifier.weight, modifier.keep_sharp = "FACE_AREA", 100, True
    old = thing.data
    # In a scene of its own, because Blender works out the whole scene for it.
    alone = bpy.data.scenes.new("Straighten")
    alone.collection.objects.link(thing)
    layer = alone.view_layers[0]
    layer.update()
    thing.data = bpy.data.meshes.new_from_object(thing.evaluated_get(layer.depsgraph))
    bpy.data.scenes.remove(alone)
    thing.modifiers.remove(modifier)
    name = old.name
    bpy.data.meshes.remove(old)
    thing.data.name = name


def _soften(mesh: Any, radius: float) -> None:
    form = _rounded(mesh, radius)
    if min(edge.calc_length() for edge in form.edges) < _NOTHING:
        # Somewhere there was no room, and Blender gave up the rounding of the whole thing.
        form.free()
        form = _rounded(mesh, radius, is_tight=True)
    form.to_mesh(mesh)
    form.free()


def _rounded(mesh: Any, radius: float, is_tight: bool = False) -> Any:
    form = bmesh.new()
    form.from_mesh(mesh)
    # Flat surfaces in one piece, because an edge gives way to the smallest face beside it.
    bmesh.ops.dissolve_limit(
        form, angle_limit=radians(0.05), verts=form.verts[:], edges=form.edges[:]
    )
    if is_tight:
        bmesh.ops.remove_doubles(form, verts=form.verts[:], dist=_SAME)
        radius = min(radius, 0.8 * min(edge.calc_length() for edge in form.edges))
    edges = [e for e in form.edges if e.is_convex and e.calc_face_angle(0.0) > radians(40)]
    # The smaller radius has room everywhere, so Blender need not look for it.
    more = {"segments": 2, "profile": 0.5, "clamp_overlap": not is_tight}
    bmesh.ops.bevel(form, geom=edges, offset=radius, affect="EDGES", **more)
    return form


def _cut(mesh: Any, cell: float) -> None:
    form = bmesh.new()
    form.from_mesh(mesh)
    # A plane that crosses a bent face more than twice would tear a hole into it.
    bmesh.ops.connect_verts_concave(form, faces=form.faces[:])
    for axis in (0, 2):
        way = np.eye(3)[axis]
        ends = [corner.co[axis] for corner in form.verts]
        for place in np.arange(min(ends) + cell, max(ends), cell):
            faces = [face for face in form.faces if face.normal.y < -0.05]
            edges = {edge for face in faces for edge in face.edges}
            corners = {corner for face in faces for corner in face.verts}
            # In the order of the mesh, so that each build cuts alike.
            parts = [
                *(corner for corner in form.verts if corner in corners),
                *(edge for edge in form.edges if edge in edges),
                *faces,
            ]
            bmesh.ops.bisect_plane(form, geom=parts, dist=1e-5, plane_co=way * place, plane_no=way)
    form.to_mesh(mesh)
    form.free()
