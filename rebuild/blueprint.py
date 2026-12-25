"""Makes the blueprint of a building, and refuses one that belongs to another frame."""

import hashlib
import json
import shutil
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from lidar_to_3d import InputError, LidarTo3dError, explained, ingest, interrupts, messages, ply
from rebuild import drawings, points, surface
from rebuild.building import Building
from rebuild.drawings import Light, Shot
from rebuild.points import Points
from rebuild.surface import Surface
from rebuild.views import Section, View

NAME = "blueprint"
MAKE_IT = "python -m rebuild blueprint --scan SCAN --model MODEL"


@dataclass(frozen=True)
class Blueprint:
    """The files of a complete blueprint."""

    folder: Path

    @property
    def stamp(self) -> Path:
        return self.folder / "stamp.json"

    @property
    def points(self) -> Points:
        return Points(self.folder)

    @property
    def surface_file(self) -> Path:
        return self.folder / "surface.npz"

    @cached_property
    def surface(self) -> Surface:
        """The mesh of today's model, in the frame."""
        with (
            explained(f"{self.surface_file} could not be read"),
            np.load(self.surface_file) as data,
        ):
            return Surface(data["vertices"], data["triangles"])

    @property
    def scan_file(self) -> Path:
        """The same mesh with its colours, for Blender."""
        return self.folder / "scan.blend"

    def view(self, view: View, light: Light = Light.NONE) -> Path:
        """The picture of a view: in the scan's colours, or as plain grey shapes."""
        kind = "grey" if light is Light.GREY else "colour"
        return self.folder / "views" / f"{view.name}-{kind}.png"

    @property
    def views_file(self) -> Path:
        """Which place each pixel of the views shows."""
        return self.folder / "views" / "views.json"

    def draw_views(self, views: Sequence[View]) -> None:
        """Draw the views that are missing or were drawn from another place."""
        drawn = json.loads(self.views_file.read_text()) if self.views_file.is_file() else []
        lights = (Light.NONE, Light.GREY)
        shots = [
            Shot(view, light, self.view(view, light))
            for view in views
            if view.record() not in drawn
            for light in lights
        ]
        if not shots and len(drawn) == len(views):
            return
        drawings.render(self.scan_file, shots)
        with explained(f"{self.views_file} could not be written"):
            self.views_file.parent.mkdir(exist_ok=True)
            self.views_file.write_text(json.dumps([v.record() for v in views], indent=1) + "\n")

    def section(self, section: Section) -> Path:
        return self.folder / "sections" / f"{section.name}.png"

    def draw_sections(self, sections: Sequence[Section]) -> None:
        for section in sections:
            drawings.draw_section(section, self.section(section), self.surface, self.points)

    def read_stamp(self) -> dict[str, Any]:
        with explained(f"{self.stamp} could not be read"):
            return json.loads(self.stamp.read_text())


def read(building: Building, out: Path) -> Blueprint:
    """The blueprint in the output folder. Refuses one that was made from another frame."""
    result = Blueprint(out / NAME)
    if not result.stamp.is_file():
        raise LidarTo3dError(f"{result.folder} has no blueprint. Make it with: {MAKE_IT}")
    if result.read_stamp()["frame"] != building.frame.record():
        raise LidarTo3dError(
            f"the blueprint in {result.folder} was made from another frame than the one in "
            f"{building.file}. Make it again with: {MAKE_IT}"
        )
    return result


def make(
    building: Building, scan: Path, model: Path, out: Path, with_pictures: bool = True
) -> Blueprint:
    """Everything, in place of an earlier blueprint once it is complete."""
    check(building, scan)
    surface.read_model(model)
    with replacing(out / NAME) as folder:
        unfinished = write_data(building, scan, model, folder)
        if with_pictures:
            print("Drawing views and sections ...", flush=True)
            drawings.write_scan_file(model, building.frame, unfinished.scan_file)
            unfinished.draw_views(building.views)
            unfinished.draw_sections(building.sections)
        write_stamp(unfinished, building, scan, model)
    return Blueprint(out / NAME)


def write_data(building: Building, scan: Path, model: Path, folder: Path) -> Blueprint:
    """The points and the mesh of a blueprint, in a folder that is not complete yet."""
    header = check(building, scan)
    result = Blueprint(folder)
    frame = building.frame
    placed = surface.in_frame(surface.read_model(model), frame)
    with explained(f"{result.surface_file} could not be written"):
        np.savez(result.surface_file, vertices=placed.vertices, triangles=placed.triangles)
    print("Sorting the points of the scan by place ...", flush=True)
    kept = points.write(folder, scan, header, frame).count
    print(f"The blueprint has {messages.points(kept)} of {header.points:,}.", flush=True)
    return result


def write_stamp(blueprint: Blueprint, building: Building, scan: Path, model: Path) -> None:
    """The last file: a folder with it is complete."""
    with explained(f"{model} could not be read"), model.open("rb") as file:
        content = hashlib.file_digest(file, "sha256").hexdigest()
    frame = building.frame
    stamp = {
        "frame": frame.record(),
        "scan": {"name": scan.name, "points": frame.points, "bytes": frame.bytes},
        "model": {"name": model.name, "sha256": content},
        "points": blueprint.points.count,
    }
    with explained(f"{blueprint.stamp} could not be written"):
        blueprint.stamp.write_text(json.dumps(stamp, indent=2) + "\n")


def check(building: Building, scan: Path) -> ply.Header:
    """Refuse another scan than the one that the frame was measured on."""
    header = ingest.check_scan(scan)
    frame = building.frame
    found = header.points, scan.stat().st_size
    if found != (frame.points, frame.bytes):
        raise InputError(
            f"{scan} is not the scan that the frame was measured on: it has {found[0]:,} points "
            f"in {found[1]:,} bytes, and {building.file} records {frame.points:,} in "
            f"{frame.bytes:,}. If the scan has changed, measure the frame again with: "
            "python -m rebuild frame --write"
        )
    return header


@contextmanager
def replacing(target: Path) -> Iterator[Path]:
    """A new folder that takes the place of `target` at the end, unless something fails."""
    with explained(f"{target.parent} cannot be written to"):
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = TemporaryDirectory(
            dir=target.parent, prefix=f"{target.name}-unfinished-", ignore_cleanup_errors=True
        )
    with temporary as folder:
        fresh = Path(folder) / "new"
        fresh.mkdir()
        yield fresh
        with explained(f"{target} could not be replaced"), interrupts.held():
            if target.exists():
                target.rename(Path(folder) / "old")
            shutil.move(fresh, target)
