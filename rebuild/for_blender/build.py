"""Runs in Blender: builds the church file from the scripts of a building.

    blender ... --python build.py -- BUILDING RESULT

RESULT is an empty folder. It gets church.blend, and what rebuild/assembly.py reads: church.npz
with every triangle and church.json with every part. When the build is refused, it gets
refused.txt with the reason and nothing else. It prints a line for each region with the seconds
that its script took, and one for the rest.
"""

import sys
import time
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]

ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from lidar_to_3d import LidarTo3dError  # noqa: E402
from rebuild import heights, outlines  # noqa: E402
from rebuild.for_blender import contents  # noqa: E402
from rebuild.for_blender.site import RefusedError, Site  # noqa: E402
from rebuild.heights import Heights  # noqa: E402
from rebuild.outlines import Wall  # noqa: E402
from rebuild.parts import PartsList, Region  # noqa: E402
from rebuild.volumes import Volumes, load  # noqa: E402


def build_region(
    region: Region,
    building: Path,
    volumes: Volumes,
    walls: dict[str, Wall],
    tables: dict[str, Heights],
    is_reviewed: bool,
) -> Site:
    """Run a region's script, or put its rough shapes there when it builds nothing."""
    who = f"the region '{region}'"
    script = building / "regions" / f"{region}.py"
    before = set(bpy.data.objects)
    site = Site(region, volumes.module, walls, tables)
    contents.run(f"the script of {who}", lambda: load(script).build(site))
    contents.check(who, before, [site.top, *site.parts], "site.add")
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
        result.append(contents.record(site.top, site.region) | {"parent": None})
        for thing in site.parts:
            part = contents.record(thing, site.region)
            if "rough" in thing:
                part["rough"] = True
            else:
                entry, seen, belongs_to = site.mark(thing)
                # So that they can be read in Blender on every object.
                thing["entry"], thing["seen"] = entry, str(seen)
                part |= {"entry": entry, "seen": str(seen), "thing": belongs_to}
            result.append(part)
    return result


def build(building: Path, result: Path) -> None:
    start = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = PartsList.read(building / "parts.toml")
    volumes = Volumes.read(building / "volumes.py")
    walls = outlines.read_all(building / "outlines", parts)
    tables = heights.read_all(building / "heights")
    is_reviewed = parts.reviewed is not None
    sites, spent = [], 0.0
    for region in Region:
        before = time.perf_counter()
        sites.append(build_region(region, building, volumes, walls, tables, is_reviewed))
        seconds = time.perf_counter() - before
        spent += seconds
        print(f"SECONDS {region} {seconds:.3f}")
    bpy.context.view_layer.update()
    contents.write(describe_parts(sites), result, "church")
    print(f"SECONDS rest {time.perf_counter() - start - spent:.3f}")


def main() -> None:
    building, result = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    try:
        build(building, result)
    except (RefusedError, LidarTo3dError) as error:
        (result / "refused.txt").write_text(str(error))


main()
