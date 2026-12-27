"""Holes that are cut into a finished body, and a body that is cut into small faces."""

from pathlib import Path

import numpy as np
import pytest

from lidar_to_3d.blender import run_script
from rebuild.volumes import Shape

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]
CELL = 0.13

# A slab that stands with its face at y 0. Two round holes go 0.3 m into it.
CUTS = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
import numpy as np
from rebuild.church.kit.cuts import cut_out, dice
from rebuild.church.kit.objects import made
from rebuild.church.kit import Material
from rebuild.for_blender.site import RefusedError
from rebuild.shapes import tube
from rebuild.volumes import box

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
thing = made(box("Slab", (0, 0, 0, 1.0, 0.5, 0.6)), Material.CEMENT)


def keep(name):
    mesh = thing.data
    faces = [tuple(face.vertices) for face in mesh.polygons]
    np.savez(
        f"{{out}}/{{name}}.npz",
        places=np.array([corner.co[:] for corner in mesh.vertices]),
        faces=np.concatenate([np.array(face) for face in faces]),
        sizes=np.array([len(face) for face in faces]),
    )


holes = [tube("Hole", [(x, -0.1, 0.3), (x, 0.3, 0.3)], 0.05, 24) for x in (0.3, 0.7)]
cut_out(thing, holes)
keep("cut")
dice(thing, {CELL})
keep("diced")
assert len(thing.data.materials) == 1, thing.data.materials[:]
try:
    cut_out(thing, [box("Beside", (2, 0, 0, 3, 1, 1))])
except RefusedError as error:
    assert "do not touch" in str(error)
else:
    raise AssertionError("a hole beside the thing was not refused")
"""


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("cuts")
    script = folder / "cuts.py"
    script.write_text(CUTS, encoding="utf-8")
    run_script(script, str(folder))
    return folder


def read(path: Path) -> Shape:
    saved = np.load(path)
    ends = np.cumsum(saved["sizes"])[:-1]
    faces = [tuple(face.tolist()) for face in np.split(saved["faces"], ends)]
    return Shape(path.stem, saved["places"], faces)


@pytest.mark.parametrize("name", ["cut", "diced"])
def test_a_body_with_holes_stays_closed(built: Path, name: str) -> None:
    body = read(built / f"{name}.npz")
    round_hole = 24 / 2 * np.sin(2 * np.pi / 24) * 0.05**2 * 0.3

    assert body.is_closed
    assert body.volume == pytest.approx(1.0 * 0.5 * 0.6 - 2 * round_hole, rel=1e-4)


def test_only_what_one_can_see_is_cut_into_small_faces(built: Path) -> None:
    body = read(built / "diced.npz")
    long, in_the_back = [], 0
    for face in body.faces:
        corners = body.vertices[list(face)]
        size = np.ptp(corners, axis=0).max()
        if np.allclose(corners[:, 1], 0.5):
            in_the_back += 1
        elif size > CELL + 1e-4:
            long.append(size)

    assert long == []
    assert in_the_back < 10
