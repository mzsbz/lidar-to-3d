"""Cuts through things that are already built. Runs in Blender only."""

from collections.abc import Sequence
from math import radians
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit.objects import joined
from rebuild.for_blender.site import RefusedError, mesh_object
from rebuild.volumes import Shape

_CORNER = radians(28)  # as in objects.py
_TWINS = 1e-7  # metres
_BEHIND = 0.5  # how far a face looks into the church that nobody sees


def cut_out(thing: Any, holes: Sequence[Shape]) -> None:
    """Take these bodies away from a thing. They are given in the church, and may not touch."""
    if not holes:
        return
    tool = mesh_object(joined("Tool", holes))
    for material in thing.data.materials:  # so that the sides of a hole are not left without one
        tool.data.materials.append(material)
    modifier = thing.modifiers.new("Cut", "BOOLEAN")
    modifier.operation, modifier.solver, modifier.object = "DIFFERENCE", "EXACT", tool
    bpy.context.view_layer.update()
    old = thing.data
    layers = bpy.context.evaluated_depsgraph_get()
    thing.data = bpy.data.meshes.new_from_object(thing.evaluated_get(layers))
    thing.modifiers.remove(modifier)
    used = tool.data
    bpy.data.objects.remove(tool)
    bpy.data.meshes.remove(used)
    if len(thing.data.vertices) == len(old.vertices):
        raise RefusedError(f"the holes do not touch '{thing.name}'")
    name = old.name
    bpy.data.meshes.remove(old)
    thing.data.name = name
    thing.data.set_sharp_from_angle(angle=_CORNER)


def without_twins(thing: Any) -> None:
    """Make one of the corners in the same place, so that no face has lost its width.

    With such faces Blender may take a body's outside for its inside when it cuts, and which one it
    takes depends on how many processors it has. The faces have to be small ones: a large one that
    touches itself would go.
    """
    form = bmesh.new()
    form.from_mesh(thing.data)
    bmesh.ops.remove_doubles(form, verts=form.verts[:], dist=_TWINS)
    form.to_mesh(thing.data)
    form.free()


def dice(thing: Any, cell: float) -> None:
    """Cut a thing into pieces of this size, so that tones can change across it.

    Its back stays whole. The thing has to stand at a `Spot`, so that it knows where that is.
    """
    form = bmesh.new()
    form.from_mesh(thing.data)
    # A plane that crosses a bent face more than twice would tear a hole into it.
    bmesh.ops.connect_verts_nonplanar(form, angle_limit=radians(0.1), faces=form.faces[:])
    bmesh.ops.connect_verts_concave(form, faces=form.faces[:])
    for axis in range(3):
        way = np.eye(3)[axis]
        ends = [corner.co[axis] for corner in form.verts]
        for place in np.arange(min(ends) + cell, max(ends), cell):
            faces = [face for face in form.faces if face.normal.y < _BEHIND]
            edges = {edge for face in faces for edge in face.edges}
            corners = {corner for face in faces for corner in face.verts}
            # In the order of the mesh, so that each build cuts alike.
            parts = [
                *(corner for corner in form.verts if corner in corners),
                *(edge for edge in form.edges if edge in edges),
                *faces,
            ]
            bmesh.ops.bisect_plane(form, geom=parts, dist=1e-5, plane_co=way * place, plane_no=way)
    form.to_mesh(thing.data)
    form.free()
    thing.data.set_sharp_from_angle(angle=_CORNER)
