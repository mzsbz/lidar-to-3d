"""Dirt that gathers in the corners of a body, and marks on more than one of its sides.

Runs in Blender only. A border that the scan shows is an outline and comes from `outlines/`. What
gathers under every lip has none, so it is a number at each corner of the mesh, and the plaster
breaks it up into a film and specks.
"""

from collections.abc import Sequence
from typing import Any

import bmesh  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit.plaster import DIRT
from rebuild.for_blender import attributes
from rebuild.for_blender.marks import FACING
from rebuild.for_blender.site import RefusedError
from rebuild.views import Side

_SHARP = np.radians(40)  # a corner that is bent by so much is full of dirt
_LEAST = np.radians(8)  # and one of a round hollow, which is bent by less, has none
_NORMALS = "normals_of_the_whole"


def hollows(thing: Any) -> np.ndarray:
    """For each corner of the mesh how deep it lies between its faces, from 0 to 1."""
    form = bmesh.new()
    form.from_mesh(thing.data)
    result = np.zeros(len(form.verts))
    for edge in form.edges:
        if len(edge.link_faces) != 2:
            continue
        one, two = edge.link_faces
        if (two.calc_center_median() - one.calc_center_median()).dot(one.normal) <= 0:
            continue
        share = np.clip((edge.calc_face_angle(0.0) - _LEAST) / (_SHARP - _LEAST), 0, 1)
        for corner in edge.verts:
            result[corner.index] = max(result[corner.index], share)
    form.free()
    return result


def uneven(thing: Any, seed: Sequence[int], size: float = 0.7) -> np.ndarray:
    """A number from 0 to 1 for each corner of the mesh, that changes slowly from place to place.

    Dirt never lies equally thick along a whole moulding. Where there is more of it is invented.
    """
    places = np.array([(thing.matrix_world @ corner.co)[:] for corner in thing.data.vertices])
    random = np.random.default_rng(seed)
    ways = random.normal(size=(7, 3)) * 2 * np.pi / (2.5 * size)
    waves = np.sin(places @ ways.T + random.uniform(0, 2 * np.pi, 7))
    return np.clip(0.5 + 1.3 * waves.mean(axis=1), 0, 1)


def soil(thing: Any, amount: np.ndarray) -> None:
    """Lay dirt on a thing, one number for each corner of its mesh. The larger one counts."""
    mesh = thing.data
    old = mesh.attributes.get(DIRT)
    if old is not None:
        amount = np.maximum(amount, attributes.read(old)[:, 0])
        mesh.attributes.remove(old)
    attributes.write(mesh, DIRT, "FLOAT", "POINT", np.asarray(amount, np.float32))


def apart(thing: Any, side: Side) -> Any:
    """The faces of a thing that look towards a side, as a thing of its own, and the rest stays.

    `marks.put` lays the outlines of one side on a thing, and only once. No seam shows, because the
    light falls on both as on the whole.
    """
    mesh = thing.data
    turned = np.array(thing.matrix_world.to_3x3())
    normals = np.empty(3 * len(mesh.polygons), np.float32)
    mesh.polygons.foreach_get("normal", normals)
    faces_it = normals.reshape(-1, 3) @ turned.T @ side.outwards > FACING
    if not faces_it.any():
        raise RefusedError(f"'{thing.name}' has no face that is seen from the side '{side}'")
    whole = np.empty(3 * len(mesh.loops), np.float32)
    mesh.corner_normals.foreach_get("vector", whole)
    attributes.write(mesh, _NORMALS, "FLOAT_VECTOR", "CORNER", whole)
    other = thing.copy()
    other.data = mesh.copy()
    for part, goes in ((thing, faces_it), (other, ~faces_it)):
        form = bmesh.new()
        form.from_mesh(part.data)
        form.faces.ensure_lookup_table()
        old = [form.faces[i] for i in np.flatnonzero(goes)]
        bmesh.ops.delete(form, geom=old, context="FACES")
        form.to_mesh(part.data)
        form.free()
        stored = part.data.attributes[_NORMALS]
        kept = attributes.read(stored)
        part.data.attributes.remove(stored)
        part.data.normals_split_custom_set(kept.tolist())
    for collection in thing.users_collection:
        collection.objects.link(other)
    return other
