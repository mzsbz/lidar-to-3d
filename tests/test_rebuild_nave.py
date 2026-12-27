"""What stands in the openings of the two long walls of the nave: closed bodies, right side out, and
flat where they are flat."""

import json
from pathlib import Path

import pytest

from lidar_to_3d.blender import run_script

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]

LOOK = f"""
import json
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bmesh
import bpy
import numpy as np
from rebuild.church.regions import nave
from rebuild.for_blender.site import Site
from rebuild.parts import Region


def faults(thing):
    mesh = bmesh.new()
    mesh.from_mesh(thing.data)
    mesh.transform(thing.matrix_world)
    found = []
    holes = [edge for edge in mesh.edges if not (edge.is_manifold and edge.is_contiguous)]
    if holes:
        place = [round(number, 2) for number in holes[0].verts[0].co]
        found.append(f"open at {{len(holes)}} edges, the first one at {{place}}")
    # Each body for itself, so that a large one does not hide a small one inside out.
    left = set(mesh.verts)
    while left:
        body, edge = set(), [next(iter(left))]
        while edge:
            corner = edge.pop()
            if corner not in body:
                body.add(corner)
                edge += [e.other_vert(corner) for e in corner.link_edges]
        left -= body
        volume, near = 0.0, next(iter(body)).co.copy()
        for face in {{face for corner in body for face in corner.link_faces}}:
            a, *others = [corner.co - near for corner in face.verts]
            volume += sum(a.dot(b.cross(c)) for b, c in zip(others, others[1:])) / 6
        if volume <= 0:
            found.append("a body that faces inwards")
    mesh.free()
    return sorted(set(found))


def bent(thing):
    # How far the shading of its large faces is off their own direction, in degrees.
    mesh, most = thing.data, 0.0
    for face in mesh.polygons:
        if face.area > 0.05:
            turned = [mesh.corner_normals[i].vector.dot(face.normal) for i in face.loop_indices]
            most = max(most, float(np.degrees(np.arccos(np.clip(min(turned), -1, 1)))))
    return most


out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
site = Site(Region.NAVE, None, {{}})
nave.fill_openings(site)
bpy.context.view_layer.update()
things = [thing for thing in site.parts if thing.type == "MESH"]
found = {{thing.name: [faults(thing), bent(thing)] for thing in things}}
json.dump(found, open(out, "w"))
"""


@pytest.fixture(scope="module")
def looked_at(tmp_path_factory: pytest.TempPathFactory) -> dict[str, tuple[list[str], float]]:
    folder = tmp_path_factory.mktemp("openings")
    (folder / "look.py").write_text(LOOK, encoding="utf-8")
    run_script(folder / "look.py", str(folder / "found.json"))
    return json.loads((folder / "found.json").read_text(encoding="utf-8"))


def test_everything_in_the_openings_is_closed_and_faces_outwards(
    looked_at: dict[str, tuple[list[str], float]],
) -> None:
    assert len(looked_at) > 140
    assert {name: faults for name, (faults, _) in looked_at.items() if faults} == {}


def test_a_flat_frame_is_shaded_as_flat(looked_at: dict[str, tuple[list[str], float]]) -> None:
    """Otherwise the board over a window looks bent, and darker than its jambs."""
    frames = {name: most for name, (_, most) in looked_at.items() if name.startswith("Frame")}
    assert len(frames) == 14
    assert {name: most for name, most in frames.items() if most > 1.0} == {}
