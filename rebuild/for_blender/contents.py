"""What the builds of the church and of the samples share: rules, and a record of what was made.

Runs in Blender only.
"""

import hashlib
import json
import traceback
from collections.abc import Callable, Collection
from pathlib import Path
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.for_blender import attributes, mean
from rebuild.for_blender.site import RefusedError

WITH_FACES = ("MESH", "CURVE", "SURFACE", "FONT", "META")
# Settings of a material's nodes that are objects of their own.
NESTED = (
    "TexMapping",
    "ColorRamp",
    "CurveMapping",
    "CurveMap",
    "CurveMapPoint",
    "ColorRampElement",
)


def run(who: str, script: Callable[[], None]) -> None:
    """Run what builds a region or a sample. An error names it."""
    try:
        script()
    except RefusedError:
        raise
    except Exception as error:
        raise RefusedError(f"{who} failed:\n{traceback.format_exc()}") from error


def check(who: str, before: Collection[Any], handed_over: Collection[Any], add: str) -> None:
    """Refuse objects that nobody handed over, images, and other Blender files."""
    for thing in bpy.data.objects:
        if thing not in before and thing not in handed_over:
            raise RefusedError(
                f"{who} made '{thing.name}' and neither handed it over with {add} nor deleted it"
            )
    for image in bpy.data.images:
        raise RefusedError(
            f"{who} uses the image '{image.name}'. The church has none: nothing of the scan may "
            "be in it"
        )
    for library in bpy.data.libraries:
        raise RefusedError(f"{who} refers to another Blender file, {library.filepath}")


def record(thing, region: str) -> dict[str, Any]:
    """An object as rebuild/assembly.py reads it."""
    return {
        "name": thing.name,
        "parent": thing.parent.name if thing.parent else None,
        "region": region,
        "entry": None,
        "seen": None,
        "thing": None,
        "rough": False,
        "materials": [slot.material.name for slot in thing.material_slots if slot.material],
        "values": stored_values(thing),
    }


def write(parts: list[dict[str, Any]], result: Path, name: str) -> None:
    """The Blender file, its triangles, and its parts with the materials."""
    numbers = {part["name"]: i for i, part in enumerate(parts)}
    arrays = triangles(numbers) | mean_surfaces(numbers)
    np.savez(result / f"{name}.npz", allow_pickle=False, **arrays)
    summary = {"parts": parts, "materials": describe_materials()}
    (result / f"{name}.json").write_text(json.dumps(summary, indent=1) + "\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(result / f"{name}.blend"), compress=True)


def stored_values(thing) -> dict[str, str]:
    """A hash of everything that is stored on a mesh after all modifiers, but the places."""
    if thing.type not in WITH_FACES:
        return {}
    evaluated = thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    if mesh is None:
        return {}
    result = {}
    for attribute in mesh.attributes:
        if not attribute.is_internal and attribute.name != "position":
            what = f"{attribute.domain} {attribute.data_type} ".encode()
            content = what + attributes.read(attribute).tobytes()
            result[attribute.name] = hashlib.sha256(content).hexdigest()[:16]
    evaluated.to_mesh_clear()
    return dict(sorted(result.items()))


def triangles(numbers: dict[str, int]) -> dict[str, np.ndarray]:
    """Every triangle after all modifiers, in the world, with the number of its part."""
    vertices, faces, owners, count = [np.empty((0, 3), np.float32)], [], [], 0
    layers = bpy.context.evaluated_depsgraph_get()
    for instance in layers.object_instances:
        thing = instance.object
        if thing.type not in WITH_FACES:
            continue
        # A copy that a modifier makes belongs to the part with the modifier.
        owner = instance.parent if instance.is_instance else thing
        mesh = thing.to_mesh()
        if mesh is None:
            continue
        mesh.calc_loop_triangles()
        places = np.empty(3 * len(mesh.vertices), np.float32)
        mesh.vertices.foreach_get("co", places)
        corners = np.empty(3 * len(mesh.loop_triangles), np.int32)
        mesh.loop_triangles.foreach_get("vertices", corners)
        thing.to_mesh_clear()
        world, corners = in_world(
            instance.matrix_world, places.reshape(-1, 3), corners.reshape(-1, 3)
        )
        vertices.append(world)
        faces.append(corners + count)
        owners.append(np.full(len(corners), numbers[owner.original.name], np.int32))
        count += len(world)
    return {
        "vertices": np.concatenate(vertices),
        "triangles": np.concatenate([np.empty((0, 3), np.int32), *faces]),
        "part": np.concatenate([np.empty(0, np.int32), *owners]),
    }


def mean_surfaces(numbers: dict[str, int]) -> dict[str, np.ndarray]:
    """The same for the mean surface of every part that states one."""
    vertices, faces, owners, count = [np.empty((0, 3), np.float32)], [], [], 0
    for name, number in numbers.items():
        thing = bpy.data.objects[name]
        said = mean.stated(thing)
        if said is None:
            continue
        world, corners = in_world(thing.matrix_world, *said)
        vertices.append(world)
        faces.append(corners + count)
        owners.append(np.full(len(corners), number, np.int32))
        count += len(world)
    return {
        "mean_vertices": np.concatenate(vertices),
        "mean_triangles": np.concatenate([np.empty((0, 3), np.int32), *faces]),
        "mean_part": np.concatenate([np.empty(0, np.int32), *owners]),
    }


def in_world(matrix, places: np.ndarray, corners: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where an object's places are in the world, and its triangles, whose outside stays outside."""
    turn = np.array(matrix)
    if np.linalg.det(turn[:3, :3]) < 0:  # mirrored, which turns the inside out
        corners = corners[:, ::-1]
    world = places.astype(np.float64) @ turn[:3, :3].T + turn[:3, 3]
    return world.astype(np.float32), corners


def settings(thing) -> dict:
    """What can be set on a node, a socket or the like, without where it is on the screen."""
    result = {}
    for rule in thing.bl_rna.properties:
        name = rule.identifier
        if rule.type == "COLLECTION":
            values = getattr(thing, name)
            if len(values) and values[0].bl_rna.identifier in NESTED:
                result[name] = [settings(value) for value in values]
        elif rule.type == "POINTER":
            value = getattr(thing, name)
            if value is None or name in ("rna_type", "active", "parent"):
                continue
            if value.bl_rna.identifier in NESTED:
                result[name] = settings(value)
            elif isinstance(value, bpy.types.ID):
                result[name] = value.name
        elif not rule.is_readonly and not name.startswith(("location", "select", "show_")):
            value = getattr(thing, name)
            if rule.type == "ENUM" and rule.is_enum_flag:
                value = sorted(value)
            elif getattr(rule, "is_array", False):
                value = np.array(value).ravel().tolist()
            result[name] = value
    return result


def describe_tree(tree) -> dict:
    nodes = {}
    for node in tree.nodes:
        nodes[node.name] = {
            "kind": node.bl_idname,
            "settings": settings(node),
            "values": [settings(socket) for socket in node.inputs],
            "results": [settings(socket) for socket in node.outputs],
        }
    links = [
        [end for s in (link.from_socket, link.to_socket) for end in (s.node.name, s.identifier)]
        for link in tree.links
    ]
    return {"nodes": nodes, "links": sorted(links)}


def describe_materials() -> dict:
    """Every material, and every group of nodes that materials share."""
    result = {}
    for material in bpy.data.materials:
        result[material.name] = {"settings": settings(material)}
        if material.node_tree is not None:
            result[material.name] |= describe_tree(material.node_tree)
    for group in bpy.data.node_groups:
        result[f"node group {group.name}"] = describe_tree(group)
    return result
