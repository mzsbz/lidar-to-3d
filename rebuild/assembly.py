"""Builds the church file from the scripts in git, and compares two builds."""

import ast
import json
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass, field, replace
from functools import cached_property
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError, blender, explained, interrupts
from rebuild.building import Building
from rebuild.parts import Region
from rebuild.surface import Surface, farthest

NAME, FILE = "church", "church.blend"
BUILD_IT = "python -m rebuild build"

_SCRIPT = Path(__file__).with_name("for_blender") / "build.py"
_SHOWN = 5  # differences in a message
_FITTING = 0.06  # metres: how far a part may lie from the mean surface that it states


@dataclass(frozen=True)
class Part:
    """One object of the church file."""

    name: str
    parent: str | None
    region: str
    entry: int | None  # its own or inherited. None for a rough shape and a region's top
    seen: str | None
    thing: str | None  # the topmost object of the thing that it belongs to
    rough: bool
    materials: list[str]
    # A hash of what is stored on its mesh under each name, such as the outlines of repairs.
    values: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Church:
    """What was built: every part, and every triangle after all modifiers."""

    parts: list[Part]
    materials: dict[str, Any]
    surface: Surface
    part_of: np.ndarray  # the number of the part of each triangle
    # Of the parts whose relief is finer than the scan shows. The checks measure these instead.
    means: Surface
    mean_of: np.ndarray  # the number of the part of each of their triangles
    # What each region's script took and, as 'rest', everything else. Only right after a build.
    seconds: dict[str, float] = field(default_factory=dict)

    @classmethod
    def read(cls, folder: Path, name: str = NAME) -> "Church":
        triangles, parts_file = folder / f"{name}.npz", folder / f"{name}.json"
        if not (triangles.is_file() and parts_file.is_file()):
            raise LidarTo3dError(f"{folder} has no church yet. Build it with: {BUILD_IT}")
        with explained(f"the church in {folder} could not be read"):
            described = json.loads(parts_file.read_text())
            with np.load(triangles) as arrays:
                if "mean_part" not in arrays:
                    raise LidarTo3dError(
                        f"{triangles} is from an earlier version. Build it with: {BUILD_IT}"
                    )
                surface = Surface(arrays["vertices"], arrays["triangles"])
                means = Surface(arrays["mean_vertices"], arrays["mean_triangles"])
                part_of, mean_of = arrays["part"], arrays["mean_part"]
        parts = [Part(**part) for part in described["parts"]]
        return cls(parts, described["materials"], surface, part_of, means, mean_of)

    @cached_property
    def rough(self) -> set[Region]:
        """The regions that show their rough shapes."""
        return {Region(part.region) for part in self.parts if part.rough}

    @property
    def built(self) -> list[Region]:
        return [region for region in Region if region not in self.rough]

    @cached_property
    def measured(self) -> "Church":
        """The same with the mean surface of each part that states one, in place of the part."""
        if not len(self.mean_of):
            return self
        built = ~np.isin(self.part_of, self.mean_of)
        surface = Surface(
            np.concatenate([self.surface.vertices, self.means.vertices]),
            np.concatenate(
                [
                    self.surface.triangles[built],
                    self.means.triangles + len(self.surface.vertices),
                ]
            ),
        )
        return replace(
            self, surface=surface, part_of=np.concatenate([self.part_of[built], self.mean_of])
        )

    def mean_of_part(self, number: int) -> Surface:
        """The mean surface that a part states, without a triangle if it states none."""
        return Surface(self.means.vertices, self.means.triangles[self.mean_of == number])

    def triangles_of(self, number: int) -> np.ndarray:
        """The corners of one part's triangles, n x 3 x 3."""
        return self.surface.vertices[self.surface.triangles[self.part_of == number]]


def build(building: Building, out: Path, twice: bool = False) -> Church:
    """Build the church file and put it into the output folder once it is complete.

    With `twice` it is built a second time, and a difference between the two is an error.
    """
    return run(_SCRIPT, building, out, NAME, twice)


def run(script: Path, building: Building, out: Path, name: str, twice: bool) -> Church:
    """Let a script build a Blender file with this name, and what is recorded about it."""
    with explained(f"{out} cannot be written to"):
        out.mkdir(parents=True, exist_ok=True)
        temporary = TemporaryDirectory(dir=out, prefix="build-", ignore_cleanup_errors=True)
    with temporary as folder:
        first = Path(folder) / "first"
        result = _run_once(script, building, first, name)
        if twice:
            second = _run_once(script, building, Path(folder) / "second", name)
            found = differences(result, second)
            if found:
                more = len(found) - _SHOWN
                shown = [*found[:_SHOWN], *([f"and {more} more"] if more > 0 else [])]
                raise LidarTo3dError(
                    f"a second build gave another {name}.blend, so a script depends on chance or "
                    "on the time. Noise needs a seed. What differs:\n- " + "\n- ".join(shown)
                )
        with explained(f"{out} could not be written"), interrupts.held():
            for ending in ("npz", "json", "blend"):
                (first / f"{name}.{ending}").replace(out / f"{name}.{ending}")
    return result


def _run_once(script: Path, building: Building, folder: Path, name: str) -> Church:
    folder.mkdir()
    printed = blender.run_script(script, str(building.folder.resolve()), str(folder.resolve()))
    refused = folder / "refused.txt"
    if refused.exists():
        raise LidarTo3dError(refused.read_text())
    if not (folder / f"{name}.blend").is_file():
        raise LidarTo3dError(f"Blender did not write {name}.blend")
    result = Church.read(folder, name)
    _check_means(result)
    lines = (line.split() for line in printed.splitlines() if line.startswith("SECONDS "))
    return replace(result, seconds={what: float(seconds) for _, what, seconds in lines})


def _check_means(church: Church) -> None:
    """Refuse a mean surface that is not that of its part, because the checks rely on it."""
    for number in np.unique(church.mean_of):
        far, place = farthest(church.triangles_of(number), church.mean_of_part(number))
        if far > _FITTING:
            where = ", ".join(f"{value:.2f}" for value in place)
            raise LidarTo3dError(
                f"the part '{church.parts[number].name}' lies up to {far * 100:.0f} cm away, at "
                f"{where}, from the mean surface that it states. It has to cover the whole part "
                f"and to lie within {_FITTING * 100:.0f} cm of it"
            )


def differences(first: Church, second: Church) -> list[str]:
    """What differs between two builds, one sentence each.

    Parts, marks, triangles, the values stored on meshes, and materials.
    """
    result = []
    numbers = [{part.name: i for i, part in enumerate(c.parts)} for c in (first, second)]
    for here, there, which in ((0, 1, "first"), (1, 0, "second")):
        for name in numbers[here]:
            if name not in numbers[there]:
                result.append(f"the part '{name}' is only in the {which} build")
    for name in numbers[0]:
        if name not in numbers[1]:
            continue
        one, two = (n[name] for n in numbers)
        old, new = asdict(first.parts[one]), asdict(second.parts[two])
        stored = old.pop("values"), new.pop("values")
        for key in old:
            if old[key] != new[key]:
                result.append(f"the part '{name}' has {key} {old[key]!r}, then {new[key]!r}")
        before, after = first.triangles_of(one), second.triangles_of(two)
        if len(before) != len(after):
            result.append(f"the part '{name}' has {len(before)} triangles, then {len(after)}")
        elif before.tobytes() != after.tobytes():  # bit for bit
            result.append(f"the part '{name}' has its corners in other places")
        before, after = first.mean_of_part(one).corners, second.mean_of_part(two).corners
        if before.tobytes() != after.tobytes():
            result.append(f"the part '{name}' states another mean surface")
        for value in sorted({*stored[0], *stored[1]}):
            if value not in stored[0] or value not in stored[1]:
                which = "first" if value in stored[0] else "second"
                result.append(
                    f"the part '{name}' has values stored as '{value}' only in the {which} build"
                )
            elif stored[0][value] != stored[1][value]:
                result.append(f"the part '{name}' has other values stored as '{value}'")
    for name in sorted({*first.materials, *second.materials}):
        old, new = first.materials.get(name), second.materials.get(name)
        if old != new:
            where = next(_first_difference(old, new), "")
            result.append(f"the material '{name}' differs: {where}")
    return result


def _first_difference(old: Any, new: Any, path: str = "") -> Iterator[str]:
    """Where two descriptions differ, and how."""
    if isinstance(old, dict) and isinstance(new, dict):
        for key in [*old, *(key for key in new if key not in old)]:
            yield from _first_difference(old.get(key), new.get(key), f"{path}/{key}")
    elif isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        for i, (one, two) in enumerate(zip(old, new, strict=True)):
            yield from _first_difference(one, two, f"{path}/{i}")
    elif old != new:
        yield f"{path.removeprefix('/')} is {old!r}, then {new!r}"


def imports_between_regions(folder: Path) -> list[tuple[str, str]]:
    """Which region's files import which other region's, found by reading them.

    `folder` holds the script of each region. Beside it, a region may have a folder of its own.
    """
    found = set()
    for region in Region:
        own = folder.with_name(region)
        for path in (folder / f"{region}.py", *own.rglob("*.py")):
            found |= {(str(region), other) for other in _regions_in(path, folder.parent)}
    return sorted((region, other) for region, other in found if region != other)


def imports_of_regions(folder: Path) -> list[tuple[str, str]]:
    """Which file of the kit imports which region's files, found by reading them."""
    return sorted(
        (str(path.relative_to(folder)), region)
        for path in folder.rglob("*.py")
        for region in _regions_in(path, folder.parent)
    )


def _regions_in(path: Path, building: Path) -> set[str]:
    """The regions of which a file imports the script, or a file in the region's folder."""
    regions = [str(region) for region in Region]
    package = path.relative_to(building.parent).parent.parts
    # After these a region's name means its files. An import without a package begins with ''.
    above = {"", "regions", building.name}
    return {
        name
        for node in ast.walk(ast.parse(path.read_text()))
        for module in _imported(node, package)
        for before, name in pairwise(["", *module])
        if before in above and name in regions
    }


def _imported(node: ast.AST, package: Sequence[str]) -> Iterator[list[str]]:
    """Every module that an import in a file of this package may mean, as its names."""
    if isinstance(node, ast.Import):
        for name in node.names:
            yield name.name.split(".")
    elif isinstance(node, ast.ImportFrom):
        above = package[: len(package) - node.level + 1] if node.level else ()
        module = [*above, *(node.module.split(".") if node.module else [])]
        for name in node.names:
            yield [*module, name.name]
