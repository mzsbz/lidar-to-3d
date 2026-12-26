"""Proposes outlines of repairs from the colours of the scan, and draws outlines beside it.

A program proposes and whoever models decides: shadows, glare and leaves have other colours too.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lidar_to_3d import LidarTo3dError, explained
from rebuild.box import Box
from rebuild.outlines import Loop, Mark, Outline, Wall
from rebuild.parts import PartsList, Seen
from rebuild.views import Side, View

GAP = 20  # pixels between the scan alone and the one with the outlines

# Metres.
_SHARP = 0.008  # colours are mixed over about this distance, against noise
_AROUND = 0.35  # the wall's own hue is taken from this far around a place
_CLOSE = 0.06  # how far around a repair its edge is looked for
_STEP = 0.005  # points that are left out of a line lie at most this far from it
_AREA = 0.004  # square metres; anything smaller is not proposed
_GREYER = 0.30  # how much less red than the wall, as a difference of logarithms

_MARGIN = 0.2  # around the outlines in a picture
_IN_FRONT = 0.3  # of the places of their entries, and behind them

_DARK = 1e-3  # light below which a pixel has no hue of its own

_COLOURS = {
    Mark.REPAIR: (0, 255, 255),
    Mark.FADED: (255, 235, 0),
    Mark.STAIN: (0, 255, 90),
    Mark.WRITING: (255, 120, 255),
    Mark.CRACK: (255, 255, 255),
}


@dataclass(frozen=True)
class Proposal:
    """An area that has another hue than the wall around it."""

    kind: Mark
    points: Loop
    holes: tuple[Loop, ...]
    inside: tuple[int, int, int]  # the median colour of the scan
    around: tuple[int, int, int]

    @property
    def size(self) -> tuple[float, float]:
        width, height = np.ptp(np.array(self.points), axis=0)
        return float(width), float(height)


def propose(picture: Image.Image, view: View) -> list[Proposal]:
    """Areas that are greyer than the wall around them, the largest first.

    What is only darker or lighter has the same share of red and is left alone.
    """
    pixels = np.array(picture.convert("RGBA"))
    is_seen = pixels[..., 3] > 127
    if not is_seen.any():
        return []
    hue = _hue(pixels[..., :3], is_seen, view.scale)
    wall = _hue_of_the_wall(hue, is_seen, view.scale)
    is_greyer = (hue < wall - _GREYER) & is_seen
    found = np.zeros_like(is_greyer)
    for loops in _areas(is_greyer, view.scale):
        _settle_the_edge(found, _filled(loops, is_seen.shape), hue, wall, is_seen, view.scale)
    found = _blurred(found.astype(float), _SHARP * view.scale) > 0.5  # without fringes
    result = []
    margin = max(2, round(_CLOSE * view.scale))
    for loops in _areas(found, view.scale):
        area = _filled(loops, is_seen.shape)
        near = _grown(area, 2 * margin) & ~_grown(found, margin // 2) & is_seen
        lines = [_simple(loop, max(1.0, _STEP * view.scale)) for loop in loops]
        outer, *holes = (
            tuple((float(x), float(y)) for x, y in view.places(line).round(3))
            for line in lines
            if len(line) > 2
        )
        inside, around = _median(pixels, area & is_seen), _median(pixels, near)
        result.append(Proposal(Mark.REPAIR, outer, tuple(holes), inside, around))
    return result


def _hue(colours: np.ndarray, is_seen: np.ndarray, scale: float) -> np.ndarray:
    """How much red there is for each blue, whatever the light. As a logarithm."""
    shown = colours / 255
    light = np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)
    # Mixed only after the logarithm: else the brighter side of an edge would push it away.
    hue = np.log((light[..., 0] + _DARK) / (light[..., 2] + _DARK))
    weight = is_seen.astype(float)
    amount = _blurred(weight, _SHARP * scale)
    return _blurred(hue * weight, _SHARP * scale) / np.maximum(amount, 1e-6)


def _hue_of_the_wall(hue: np.ndarray, is_seen: np.ndarray, scale: float) -> np.ndarray:
    """It changes slowly. The repairs are left out, step by step."""
    usual = float(np.percentile(hue[is_seen], 80))
    wall = np.full_like(hue, usual)
    for _ in range(6):
        weight = ((hue > wall - _GREYER * 0.8) & is_seen).astype(float)
        if not weight.any():
            break
        # Far away from any of it, what is known elsewhere counts a little.
        usual = float(np.median(hue[weight > 0]))
        amount = _blurred(weight, _AROUND * scale) + 1e-3
        wall = (_blurred(hue * weight, _AROUND * scale) + 1e-3 * usual) / amount
    return wall


def _settle_the_edge(
    found: np.ndarray,
    area: np.ndarray,
    hue: np.ndarray,
    wall: np.ndarray,
    is_seen: np.ndarray,
    scale: float,
) -> None:
    """Put the edge of an area half way between its own hue and that of the wall."""
    margin = max(2, round(_CLOSE * scale))
    rows, columns = np.nonzero(area)
    window = tuple(
        slice(max(0, int(n.min()) - margin), int(n.max()) + margin + 1) for n in (rows, columns)
    )
    area, near = area[window], _grown(area[window], margin)
    difference = (wall - hue)[window]
    own = float(np.percentile(difference[area], 70))
    least = max(own / 2, _GREYER * 0.8)
    found[window] |= near & (difference > least) & is_seen[window]


def _areas(mask: np.ndarray, scale: float) -> list[list[np.ndarray]]:
    """The connected areas of a mask, the largest first. Each is its outer loop and its holes."""
    loops = [loop for loop in _loops(mask) if abs(_area(loop)) >= _AREA * scale**2]
    outer = sorted((loop for loop in loops if _area(loop) > 0), key=_area, reverse=True)
    holes = [loop for loop in loops if _area(loop) < 0]
    result = [[loop] for loop in outer]
    for hole in holes:
        # The smallest area around it is the one that it belongs to.
        inside = hole[0] + (0.5, 0.5)
        around = [a for a in result if _holds(a[0], inside) or _holds(a[0], hole.mean(axis=0))]
        if around:
            around[-1].append(hole)
    return result


def _loops(mask: np.ndarray) -> list[np.ndarray]:
    """The borders of a mask, along the edges of its pixels. The mask is always on the right."""
    padded = np.pad(mask, 1)
    following: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for step, start, end in (
        ((-1, 0), (0, 0), (1, 0)),
        ((0, 1), (1, 0), (1, 1)),
        ((1, 0), (1, 1), (0, 1)),
        ((0, -1), (0, 1), (0, 0)),
    ):
        is_border = padded & ~np.roll(padded, (-step[0], -step[1]), axis=(0, 1))
        for y, x in np.argwhere(is_border).tolist():
            here = x + start[0] - 1, y + start[1] - 1
            following.setdefault(here, []).append((x + end[0] - 1, y + end[1] - 1))
    result = []
    while following:
        first = place = next(iter(following))
        loop = []
        while True:
            loop.append(place)
            ends = following[place]
            after = ends.pop()
            if not ends:
                del following[place]
            place = after
            if place == first:
                break
        result.append(np.array(loop, dtype=float))
    return result


def _area(loop: np.ndarray) -> float:
    """In square pixels, below zero for a hole."""
    x, y = loop.T
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) / 2)


def _holds(loop: np.ndarray, place: np.ndarray) -> bool:
    outline = Outline(1, Mark.REPAIR, None, Seen.SEEN, tuple(map(tuple, loop.tolist())))
    return bool(outline.inside(place[None])[0] > 0)


def _filled(loops: Sequence[np.ndarray], shape: tuple[int, ...]) -> np.ndarray:
    """The pixels inside the first loop and outside of the others."""
    picture = Image.new("1", (shape[1], shape[0]))
    draw = ImageDraw.Draw(picture)
    for loop, value in zip(loops, [1, *[0] * (len(loops) - 1)], strict=True):
        draw.polygon([tuple(point) for point in (loop - 0.5).tolist()], fill=value)
    return np.array(picture)


def _simple(loop: np.ndarray, tolerance: float) -> np.ndarray:
    """Without the points that are hardly off the line between their neighbours."""
    points = np.concatenate([loop, loop[:1]])
    keep = np.zeros(len(points), dtype=bool)
    # The point that is farthest from the first one, so that no part begins and ends in one place.
    far = int(np.linalg.norm(points - points[0], axis=1).argmax())
    keep[[0, far, -1]] = True
    parts = [(0, far), (far, len(points) - 1)]
    while parts:
        first, last = parts.pop()
        if last <= first + 1:
            continue
        side, offset = points[last] - points[first], points[first + 1 : last] - points[first]
        length = float(np.hypot(*side))
        away = np.abs(side[0] * offset[:, 1] - side[1] * offset[:, 0]) / max(length, 1e-9)
        worst = int(away.argmax())
        if away[worst] > tolerance:
            middle = first + 1 + worst
            keep[middle] = True
            parts += [(first, middle), (middle, last)]
    return points[keep][:-1]


def _blurred(values: np.ndarray, reach: float) -> np.ndarray:
    """Mixed with what is around, about as by a Gaussian of this size in pixels.

    Beyond the border there is more of what is at the border.
    """
    half = max(1, round(reach * 0.87))  # three times a mean over 2 x half + 1 pixels
    for axis in (0, 1) * 3:
        values = np.moveaxis(values, axis, 0)
        ends = [values[:1]] * (half + 1), [values[-1:]] * half
        sums = np.cumsum(np.concatenate([*ends[0], values, *ends[1]]), axis=0)
        values = np.moveaxis(
            (sums[2 * half + 1 :] - sums[: -2 * half - 1]) / (2 * half + 1), 0, axis
        )
    return values


def _grown(mask: np.ndarray, by: int) -> np.ndarray:
    return _blurred(mask.astype(float), max(1, by / 2.6)) > 1e-9


def _median(pixels: np.ndarray, mask: np.ndarray) -> tuple[int, int, int]:
    if not mask.any():
        return 0, 0, 0
    red, green, blue = np.median(pixels[mask][:, :3], axis=0)
    return round(red), round(green), round(blue)


def write(path: Path, side: Side, proposals: Sequence[Proposal]) -> None:
    """A file of outlines that still needs an entry of the parts list for each."""
    lines = [
        "# Proposed by a program from the colours of the scan. Look at each outline beside the",
        "# scan, correct it, leave out shadows, and give it the 'entry' that it belongs to.",
        f'side = "{side}"',
    ]
    for number, found in enumerate(proposals, 1):
        lines += [
            "",
            "[[outline]]",
            f"number = {number}",
            f'kind = "{found.kind}"',
            f'seen = "{Seen.SEEN}"',
            f"points = {_listed(found.points)}",
        ]
        if found.holes:
            lines.append(f"holes = [{', '.join(map(_listed, found.holes))}]")
    with explained(f"{path} could not be written"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n")


def _listed(loop: Loop) -> str:
    return f"[{', '.join(f'[{x:.3f}, {y:.3f}]' for x, y in loop)}]"


def draw(
    scan: Image.Image, view: View, outlines: Sequence[Outline], with_numbers: bool = True
) -> Image.Image:
    """The scan alone on the left, and with outlines and their numbers on the right."""
    alone = Image.new("RGB", scan.size, (255, 255, 255))
    alone.paste(scan, mask=scan.getchannel("A") if scan.mode == "RGBA" else None)
    marked = alone.copy()
    pen = ImageDraw.Draw(marked)
    font = ImageFont.load_default(max(14, scan.size[1] // 45))
    labels = []
    for outline in outlines:
        colour = _COLOURS[outline.kind]
        loops = [(*loop, loop[0]) for loop in (outline.points, *outline.holes) if loop]
        for loop in loops or [outline.line]:
            # Pillow counts from the middle of the first pixel, and a view from its corner.
            line = [tuple(p) for p in (view.pixels(view.side.deep(np.array(loop))) - 0.5).tolist()]
            pen.line(line, fill=(0, 0, 0), width=4, joint="curve")
            pen.line(line, fill=colour, width=2, joint="curve")
        labels.append((_label_place(outline, view), str(outline.number), colour))
    for place, number, colour in labels if with_numbers else []:
        pen.text(place, number, fill=colour, font=font, anchor="mm", stroke_width=3, stroke_fill=0)
    width, height = scan.size
    both = Image.new("RGB", (2 * width + GAP, height), (255, 255, 255))
    both.paste(alone, (0, 0))
    both.paste(marked, (width + GAP, 0))
    return both


def box_around(wall: Wall, parts: PartsList) -> Box:
    """What to look at when only the file is given: as deep as the places of the entries."""
    boxes = [outline.box for outline in wall.outlines]
    depths = [_depth(outline, wall.side, parts) for outline in wall.outlines if outline.entry]
    if not depths:
        raise LidarTo3dError(
            f"nothing in the outlines of '{wall.name}' says how deep the wall is, because none has "
            "an entry of the parts list. Say what to look at with --box"
        )
    lower, upper = np.zeros(3), np.zeros(3)
    lower[wall.side.shown] = np.min([low for low, _ in boxes], axis=0) - _MARGIN
    upper[wall.side.shown] = np.max([high for _, high in boxes], axis=0) + _MARGIN
    axis = int(np.flatnonzero(wall.side.outwards)[0])
    lower[axis] = min(low for low, _ in depths) - _IN_FRONT
    upper[axis] = max(high for _, high in depths) + _IN_FRONT
    return Box.of([*lower, *upper])


def _depth(outline: Outline, side: Side, parts: PartsList) -> tuple[float, float]:
    """From where to where the place of its entry reaches on the axis that the side looks along."""
    entry = parts.find(outline.entry or 0)
    assert entry is not None
    places = [entry.places[outline.place - 1]] if outline.place else entry.places
    low, high = outline.box
    near = [
        place
        for place in places
        if (side.flat(np.array(place.lower)) < high).all()
        and (side.flat(np.array(place.upper)) > low).all()
    ]
    axis = int(np.flatnonzero(side.outwards)[0])
    # Of two walls with the same number the one that is seen from this side.
    place = max(near or places, key=lambda p: p.middle @ side.outwards)
    return place.lower[axis], place.upper[axis]


def _label_place(outline: Outline, view: View) -> tuple[float, float]:
    """In the middle of the widest part, or at the middle of a line."""
    if outline.line:
        place = np.array(outline.line[len(outline.line) // 2])
    else:
        lower, upper = outline.box
        grid = np.stack(np.meshgrid(*np.linspace(lower, upper, 40).T), axis=-1).reshape(-1, 2)
        place = grid[outline.inside(grid).argmax()]
    x, y = view.pixels(view.side.deep(place)).tolist()
    width, height = view.size
    return min(max(x, 15), width - 15), min(max(y, 15), height - 15)
