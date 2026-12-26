"""Builds the church file from the scripts in git, and compares two builds."""

import ast
import json
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError, blender, explained, interrupts
from rebuild.building import Building
from rebuild.parts import Region
from rebuild.surface import Surface

FILE, TRIANGLES, PARTS = "church.blend", "church.npz", "church.json"
BUILD_IT = "python -m rebuild build"

_SCRIPT = Path(__file__).with_name("for_blender") / "build.py"
_SHOWN = 5  # differences in a message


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

    @classmethod
    def read(cls, folder: Path) -> "Church":
        for name in (TRIANGLES, PARTS):
            if not (folder / name).is_file():
                raise LidarTo3dError(f"{folder} has no church yet. Build it with: {BUILD_IT}")
        with explained(f"the church in {folder} could not be read"):
            described = json.loads((folder / PARTS).read_text())
            with np.load(folder / TRIANGLES) as arrays:
                surface = Surface(arrays["vertices"], arrays["triangles"])
                part_of = arrays["part"]
        parts = [Part(**part) for part in described["parts"]]
        return cls(parts, described["materials"], surface, part_of)

    @cached_property
    def rough(self) -> set[Region]:
        """The regions that show their rough shapes."""
        return {Region(part.region) for part in self.parts if part.rough}

    @property
    def built(self) -> list[Region]:
        return [region for region in Region if region not in self.rough]

    def triangles_of(self, number: int) -> np.ndarray:
        """The corners of one part's triangles, n x 3 x 3."""
        return self.surface.vertices[self.surface.triangles[self.part_of == number]]


def build(building: Building, out: Path, twice: bool = False) -> Church:
    """Build the church file and put it into the output folder once it is complete.

    With `twice` it is built a second time, and a difference between the two is an error.
    """
    with explained(f"{out} cannot be written to"):
        out.mkdir(parents=True, exist_ok=True)
        temporary = TemporaryDirectory(dir=out, prefix="build-", ignore_cleanup_errors=True)
    with temporary as folder:
        first = Path(folder) / "first"
        result = _build_once(building, first)
        if twice:
            found = differences(result, _build_once(building, Path(folder) / "second"))
            if found:
                more = len(found) - _SHOWN
                shown = [*found[:_SHOWN], *([f"and {more} more"] if more > 0 else [])]
                raise LidarTo3dError(
                    "a second build gave another church, so a script depends on chance or on the "
                    "time. Noise needs a seed. What differs:\n- " + "\n- ".join(shown)
                )
        with explained(f"{out} could not be written"), interrupts.held():
            for name in (TRIANGLES, PARTS, FILE):
                (first / name).replace(out / name)
    return result


def _build_once(building: Building, folder: Path) -> Church:
    folder.mkdir()
    blender.run_script(_SCRIPT, str(building.folder.resolve()), str(folder.resolve()))
    refused = folder / "refused.txt"
    if refused.exists():
        raise LidarTo3dError(refused.read_text())
    if not (folder / FILE).is_file():
        raise LidarTo3dError(f"Blender did not write {FILE}")
    return Church.read(folder)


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
    """Which region's script imports which other one, found by reading the scripts."""
    regions = [str(region) for region in Region]
    found = []
    for region in regions:
        tree = ast.parse((folder / f"{region}.py").read_text())
        for node in ast.walk(tree):
            for module in _imported(node):
                *packages, last = module
                is_sibling = not packages or packages[-1] in ("", folder.name)
                if is_sibling and last in regions and last != region:
                    found.append((region, last))
    return sorted(set(found))


def _imported(node: ast.AST) -> Iterator[list[str]]:
    """Every module that an import may mean, as its names. A relative one begins with ''."""
    if isinstance(node, ast.Import):
        for name in node.names:
            yield name.name.split(".")
    elif isinstance(node, ast.ImportFrom):
        module = [*([""] if node.level else []), *(node.module.split(".") if node.module else [])]
        yield module or [""]
        for name in node.names:
            yield [*module, name.name]
