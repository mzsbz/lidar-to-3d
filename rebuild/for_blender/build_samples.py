"""Runs in Blender: builds the samples of a building's kit, each in a collection of its own.

    blender ... --python build_samples.py -- BUILDING RESULT

RESULT is an empty folder. It gets samples.blend, samples.npz and samples.json, or refused.txt,
like the result of build.py.
"""

import sys
from functools import partial
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]

ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from lidar_to_3d import LidarTo3dError  # noqa: E402
from rebuild import outlines, samples  # noqa: E402
from rebuild.building import Building  # noqa: E402
from rebuild.for_blender import contents  # noqa: E402
from rebuild.for_blender.site import RefusedError, Stage  # noqa: E402
from rebuild.parts import PartsList  # noqa: E402


def build(folder: Path, result: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    building = Building.read(folder)
    walls = outlines.read_all(building.outlines, PartsList.read(building.parts))
    parts = []
    for sample in samples.read(building):
        who = f"the sample '{sample.name}'"
        before = set(bpy.data.objects)
        stage = Stage(sample.name, walls)
        contents.run(who, partial(sample.build, stage))
        things = stage.gather()
        contents.check(who, before, things, "stage.add")
        bpy.context.view_layer.update()
        parts += [contents.record(thing, sample.name) for thing in things]
    contents.write(parts, result, "samples")


def main() -> None:
    building, result = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    try:
        build(building, result)
    except (RefusedError, LidarTo3dError) as error:
        (result / "refused.txt").write_text(str(error))


main()
