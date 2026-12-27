"""What stands in the openings of the two long walls of the nave: closed bodies, right side out."""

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


out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
site = Site(Region.NAVE, None, {{}})
nave.fill_openings(site)
bpy.context.view_layer.update()
things = [thing for thing in site.parts if thing.type == "MESH"]
json.dump({{thing.name: faults(thing) for thing in things}}, open(out, "w"))
"""


def test_everything_in_the_openings_is_closed_and_faces_outwards(tmp_path: Path) -> None:
    script = tmp_path / "look.py"
    script.write_text(LOOK, encoding="utf-8")

    run_script(script, str(tmp_path / "faults.json"))

    found = json.loads((tmp_path / "faults.json").read_text(encoding="utf-8"))
    assert len(found) > 140
    assert {name: faults for name, faults in found.items() if faults} == {}
