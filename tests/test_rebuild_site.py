"""Where things are in the world, told without working out the whole scene each time."""

from pathlib import Path

import numpy as np
import pytest

from lidar_to_3d.blender import run_script

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]

# Three things below each other, each moved, turned and made larger or smaller. Then the region hands
# them over, the lowest one below a thing that was handed over just before.
SCRIPT = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
import numpy as np
from mathutils import Matrix
from rebuild.for_blender.site import Site, world_places
from rebuild.parts import Region

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
random = np.random.default_rng(7)
things = []
for name in ("Top", "Middle", "Low"):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((random.normal(size=(5000, 3)) * (30, 1, 0.01)).tolist(), [], [])
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.parent = things[-1] if things else None
    thing.matrix_basis = (
        Matrix.Translation(random.normal(size=3) * 9)
        @ Matrix.Rotation(random.normal(), 4, random.normal(size=3))
        @ Matrix.Scale(random.uniform(0.7, 1.3), 4)
    )
    things.append(thing)
bpy.context.view_layer.update()


def places():
    return np.array([[(t.matrix_world @ v.co)[:] for v in t.data.vertices] for t in things])


before = places()
fast = np.array([world_places(thing) for thing in things])
site = Site(Region.NAVE, 1, {{}})
top, middle, low = things
site.add(top, "Top", 1, "seen")
site.add(middle, "Middle", 1, "seen", parent=top)
site.add(low, "Low", 1, "seen", parent=middle)
bpy.context.view_layer.update()
np.savez(f"{{out}}/places.npz", before=before, fast=fast, after=places())
"""


@pytest.fixture(scope="module")
def places(tmp_path_factory: pytest.TempPathFactory) -> dict[str, np.ndarray]:
    folder = tmp_path_factory.mktemp("site")
    script = folder / "site_test.py"
    script.write_text(SCRIPT, encoding="utf-8")
    run_script(script, str(folder))
    return dict(np.load(folder / "places.npz"))


def test_the_places_are_those_of_blender_to_the_last_digit(places) -> None:
    np.testing.assert_array_equal(places["fast"], places["before"])


def test_what_is_handed_over_stays_where_it_is(places) -> None:
    np.testing.assert_allclose(places["after"], places["before"], rtol=0, atol=1e-4)
