"""Runs in Blender: builds the church file from the scripts of a building.

    blender ... --python build.py -- BUILDING RESULT

RESULT is an empty folder. It gets church.blend, and what rebuild/assembly.py reads: church.npz
with every triangle and church.json with every part. When the build is refused, it gets
refused.txt with the reason and nothing else.
"""

import hashlib
import json
import sys
import traceback
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from lidar_to_3d import LidarTo3dError  # noqa: E402
from rebuild import outlines  # noqa: E402
from rebuild.for_blender import attributes  # noqa: E402
from rebuild.for_blender.site import RefusedError, Site  # noqa: E402
from rebuild.outlines import Wall  # noqa: E402
from rebuild.parts import PartsList, Region  # noqa: E402
from rebuild.volumes import Volumes, load  # noqa: E402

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


def build_region(
    region: Region,
    building: Path,
    volumes: Volumes,
    walls: dict[str, Wall],
    is_reviewed: bool,
) -> Site:
    """Run a region's script, or put its rough shapes there when it builds nothing."""
    script = building / "regions" / f"{region}.py"
    before = set(bpy.data.objects)
    site = Site(region, volumes.module, walls)
    try:
        load(script).build(site)
    except RefusedError:
        raise
    except Exception as error:
        raise RefusedError(
            f"the script of the region '{region}' failed:\n{traceback.format_exc()}"
        ) from error
    for thing in bpy.data.objects:
        if thing not in before and thing is not site.top and thing not in site.parts:
            raise RefusedError(
                f"the region '{region}' made '{thing.name}' and neither handed it over with "
                "site.add nor deleted it"
            )
    for image in bpy.data.images:
        raise RefusedError(
            f"the region '{region}' uses the image '{image.name}'. The church has none: nothing "
            "of the scan may be in it"
        )
    for library in bpy.data.libraries:
        raise RefusedError(
            f"the region '{region}' refers to another Blender file, {library.filepath}"
        )
    if not site.parts:
        for shape in volumes.rough[region]:
            site.add_rough(shape)
    elif not is_reviewed:
        raise RefusedError(
            f"the region '{region}' builds parts, but the user has to review the parts list "
            "first. The day of the review belongs into parts.toml as 'reviewed'"
        )
    return site


def describe_parts(sites: list[Site]) -> list[dict]:
    result = []
    for site in sites:
        result.append(_part(site, site.top) | {"parent": None})
        for thing in site.parts:
            part = _part(site, thing)
            if "rough" in thing:
                part["rough"] = True
            else:
                entry, seen, belongs_to = site.mark(thing)
                # So that they can be read in Blender on every object.
                thing["entry"], thing["seen"] = entry, str(seen)
                part |= {"entry": entry, "seen": str(seen), "thing": belongs_to}
            result.append(part)
    return result


def _part(site: Site, thing) -> dict:
    return {
        "name": thing.name,
        "parent": thing.parent.name if thing.parent else None,
        "region": str(site.region),
        "entry": None,
        "seen": None,
        "thing": None,
        "rough": False,
        "materials": [slot.material.name for slot in thing.material_slots if slot.material],
        "values": stored_values(thing),
    }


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
        matrix = np.array(instance.matrix_world)
        corners = corners.reshape(-1, 3)
        if np.linalg.det(matrix[:3, :3]) < 0:  # mirrored, which turns the inside out
            corners = corners[:, ::-1]
        world = places.reshape(-1, 3).astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]
        vertices.append(world.astype(np.float32))
        faces.append(corners + count)
        owners.append(np.full(len(corners), numbers[owner.original.name], np.int32))
        count += len(world)
    return {
        "vertices": np.concatenate(vertices),
        "triangles": np.concatenate([np.empty((0, 3), np.int32), *faces]),
        "part": np.concatenate([np.empty(0, np.int32), *owners]),
    }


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


def build(building: Path, result: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = PartsList.read(building / "parts.toml")
    volumes = Volumes.read(building / "volumes.py")
    walls = outlines.read_all(building / "outlines", parts)
    is_reviewed = parts.reviewed is not None
    sites = [build_region(region, building, volumes, walls, is_reviewed) for region in Region]
    bpy.context.view_layer.update()
    described = describe_parts(sites)
    numbers = {part["name"]: i for i, part in enumerate(described)}
    np.savez(result / "church.npz", allow_pickle=False, **triangles(numbers))
    summary = {"parts": described, "materials": describe_materials()}
    (result / "church.json").write_text(json.dumps(summary, indent=1) + "\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(result / "church.blend"), compress=True)


def main() -> None:
    building, result = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    try:
        build(building, result)
    except (RefusedError, LidarTo3dError) as error:
        (result / "refused.txt").write_text(str(error))


main()
