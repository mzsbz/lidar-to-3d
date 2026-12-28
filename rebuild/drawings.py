"""Sections drawn to scale, and pictures drawn by Blender."""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lidar_to_3d import InputError, LidarTo3dError, blender, explained
from rebuild import surface
from rebuild.building import Frame
from rebuild.floor import Sheet
from rebuild.points import Points
from rebuild.surface import Surface
from rebuild.views import Camera, Section, View

FOR_BLENDER = Path(__file__).with_name("for_blender")

NEAR_THE_CUT = 0.005  # metres on each side in which the scan's points are drawn
POINT = 0.006  # metres: how wide a point is in a view of the points
NO_POINT = (255, 0, 255)  # magenta, which no wall has. A white gap would look like a white wire
_LARGEST = 12_000  # pixels along one side

_WHITE, _BLACK, _RED = (255, 255, 255), (0, 0, 0), (225, 0, 0)
_METRE, _PART, _LABEL = (165, 175, 215), (226, 230, 243), (70, 80, 140)


class Light(StrEnum):
    """How Blender lights a picture. for_blender/pictures.py says what each does."""

    NONE = "none"
    SOFT = "soft"
    GREY = "grey"
    AFTERNOON = "afternoon"
    OVERCAST = "overcast"


@dataclass(frozen=True)
class Shot:
    """One picture to draw."""

    camera: View | Camera
    light: Light
    path: Path
    collection: str | None = None  # draw only this one of the file
    kelvin: int | None = None  # another temperature of the afternoon's sun than the recorded one


def check_size(view: View) -> None:
    if max(view.size) > _LARGEST:
        width, height = view.size
        raise InputError(
            f"The picture '{view.name}' would have {width:,} x {height:,} pixels, and "
            f"{_LARGEST:,} is the most along a side. Choose a smaller box or scale."
        )


def write_scan_file(model: Path, frame: Frame, target: Path) -> None:
    """Today's model with its colours, in the frame, as a Blender file."""
    script = FOR_BLENDER / "scan_file.py"
    blender.run_script(
        script, str(model.resolve()), json.dumps(frame.matrix()), str(target.resolve())
    )
    if not target.is_file():
        raise LidarTo3dError(f"Blender did not write {target}")


def render(file: Path, shots: Sequence[Shot], floor: Sheet | None = None) -> str:
    """Draw pictures of a Blender file. Returns whether the GPU or the CPU computed them.

    The floor is only in those of the two film lights.
    """
    if not shots:
        return ""
    if not file.is_file():
        raise LidarTo3dError(f"{file} does not exist")
    for shot in shots:
        if isinstance(shot.camera, View):
            check_size(shot.camera)
        with explained(f"{shot.path.parent} could not be made"):
            shot.path.parent.mkdir(parents=True, exist_ok=True)
    job = {
        "file": str(file.resolve()),
        "shots": [
            {
                "path": str(shot.path.resolve()),
                "light": str(shot.light),
                "camera": shot.camera.for_blender(),
                "collection": shot.collection,
                "kelvin": shot.kelvin,
            }
            for shot in shots
        ],
        "floor": floor.for_blender() if floor else None,
    }
    with TemporaryDirectory(prefix="rebuild-") as folder:
        path = Path(folder) / "job.json"
        path.write_text(json.dumps(job))
        printed = blender.run_script(FOR_BLENDER / "pictures.py", str(path))
    for shot in shots:
        if not shot.path.is_file():
            raise LidarTo3dError(f"Blender did not write {shot.path}. It printed:\n{printed}")
    (device,) = (line.split()[1] for line in printed.splitlines() if line.startswith("DEVICE "))
    return device


def draw_points(view: View, points: Points, target: Path) -> int:
    """A view of the scan's points themselves, the nearest in front. Returns how many it holds.

    Each is a square in its own colour. Where the scan has none, the picture has `NO_POINT`.
    """
    check_size(view)
    width, height = view.size
    pixels = np.full((height * width, 3), NO_POINT, np.uint8)
    nearest = np.full(height * width, -np.inf, np.float32)
    wide = max(1, round(POINT * view.scale))  # pixels
    count = 0
    for places, colours in points.each_cube([view.box]):
        inside = view.box.holds(places)
        places, colours = places[inside], colours[inside]
        count += len(places)
        near = (places @ view.side.outwards).astype(np.float32)
        # The nearest last, because of several values for one pixel the last one stays.
        order = np.argsort(near, kind="stable")
        near, colours = near[order], colours[order]
        left_top = np.floor(view.pixels(places[order]) - (wide - 1) / 2).astype(np.int64)
        for across, down in np.ndindex(wide, wide):
            column, row = (left_top + np.array([across, down])).T
            seen = (column >= 0) & (column < width) & (row >= 0) & (row < height)
            pixel = (row * width + column)[seen]
            is_nearer = near[seen] > nearest[pixel]
            pixel = pixel[is_nearer]
            nearest[pixel] = near[seen][is_nearer]
            pixels[pixel] = colours[seen][is_nearer]
    with explained(f"{target} could not be written"):
        target.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(pixels.reshape(height, width, 3)).save(target)
    return count


def draw_section(
    section: Section,
    target: Path,
    scan: Surface | None = None,
    points: Points | None = None,
    rebuild: Surface | None = None,
) -> None:
    """The scan's surface in black, its points near the cut in their colours, the rebuild in red."""
    view = section.view
    check_size(view)
    picture = Image.new("RGB", view.size, _WHITE)
    draw = ImageDraw.Draw(picture)
    _draw_grid(draw, view)
    if points is not None:
        _draw_points(picture, section, points)
        draw = ImageDraw.Draw(picture)
    for shown, colour in ((scan, _BLACK), (rebuild, _RED)):
        if shown is not None:
            _draw_lines(draw, view, surface.cut(shown, section.axis.number, section.at), colour)
    with explained(f"{target} could not be written"):
        target.parent.mkdir(parents=True, exist_ok=True)
        picture.save(target)


def _draw_lines(draw: ImageDraw.ImageDraw, view: View, lines: np.ndarray, colour) -> None:
    # Pillow counts from the middle of the first pixel, and a view from its corner.
    for start, end in view.pixels(lines) - 0.5:
        draw.line([*start, *end], fill=colour)


def _draw_points(picture: Image.Image, section: Section, points: Points) -> None:
    near = section.box.numbers
    axis = section.axis.number
    near[axis], near[axis + 3] = section.at - NEAR_THE_CUT, section.at + NEAR_THE_CUT
    places, colours = points.in_box(type(section.box).of(near))
    width, height = section.view.size
    across, down = np.floor(section.view.pixels(places)).astype(int).T
    inside = (across >= 0) & (across < width) & (down >= 0) & (down < height)
    pixels = np.array(picture)
    pixels[down[inside], across[inside]] = colours[inside]
    picture.paste(Image.fromarray(pixels))


def _draw_grid(draw: ImageDraw.ImageDraw, view: View) -> None:
    """A line at every whole metre with its number, and finer ones where there is room."""
    width, height = view.size
    font = ImageFont.load_default(12)
    step = next((s for s in (0.05, 0.1, 0.25, 0.5) if s * view.scale >= 20), 1.0)
    every = next(s for s in (1, 2, 5, 10, 20, 50, 100, 1000) if s * view.scale >= 30)
    corners = np.array([view.box.lower, view.box.upper])
    for direction, is_across in ((view.side.right, True), (view.side.up, False)):
        low, high = np.sort(corners @ direction)
        numbers = np.arange(np.ceil(low / step - 1e-6), np.floor(high / step + 1e-6) + 1) * step
        # The finer lines first, so that they do not cover the others.
        for number in sorted(numbers, key=lambda n: _is_whole(n)):
            across, down = view.pixels(number * direction) - 0.5
            line = [across, 0, across, height] if is_across else [0, down, width, down]
            draw.line(line, fill=_METRE if _is_whole(number) else _PART)
            if _is_whole(number) and round(number) % every == 0:
                # By the building's own axes, which a picture can show from right to left.
                shown = f"{round(number * direction.sum()):d}"
                at = (across + 3, height - 15) if is_across else (3, down + 1)
                draw.text(at, shown, fill=_LABEL, font=font)


def _is_whole(number: float) -> bool:
    return abs(number - round(number)) < 1e-6
