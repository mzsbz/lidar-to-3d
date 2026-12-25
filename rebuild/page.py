"""Writes the page on which the user reviews a rebuild."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image

from lidar_to_3d import LidarTo3dError, explained
from rebuild.blueprint import Blueprint, replacing
from rebuild.box import Box
from rebuild.building import Building
from rebuild.checks import CHECK_IT, NEAR, Pictures, Report, State
from rebuild.parts import Entry, PartsList, Region, Seen
from rebuild.surface import Solid, Surface
from rebuild.thin import JUDGED, ThinSurface
from rebuild.views import Side, View

NAME = "page"

# What can be published as an artifact.
MOST_FILES = 256
LARGEST_FILE, LARGEST_PAGE = 32 * 2**20, 64 * 2**20  # bytes

# A picture with numbers is always shown at the same size, in CSS pixels, so that numbers which do
# not cover each other here do so nowhere. On a small screen it scrolls inside its frame.
_WIDEST, _HIGHEST = 1100, 1200
_LABEL_HEIGHT, _DIGIT = 26, 9
_GAP = 2

_PAIR_WIDTH = 1200  # pixels of the pictures side by side
_BACKGROUND = (226, 230, 236)
_QUALITY = 85

_GRID = 5  # rays along each side of a place
_VISIBLE = 0.25  # the share of them that has to arrive
_IN_FRONT = 0.05  # metres: what covers a place by less than this is the thing itself

# The picture of a question, which is drawn at this width in pixels and is 4 to 3.
_LOOK_WIDTH, _LOOK_SHAPE = 1200, 4 / 3
_LOOK_LEAST = 2.5  # metres that it shows at least, up and down
_AROUND = 1.0, 2.0  # metres that it shows around the place at least and at most
_CUT = 0.3  # metres in front of the place where it starts when something else is in the way
_FREE = 0.9  # the share of the place that has to be free, or what is in front is cut away

_EDGE_ON = 0.1  # a side that shows less than this share of the broadest one says little


@dataclass(frozen=True)
class Mark:
    """One place of an entry on a picture."""

    entry: Entry
    at: tuple[float, float]  # in the picture's pixels
    is_hidden: bool
    area: float = 0  # how large the place looks here, in square metres


@dataclass
class Label:
    """Where the number of a mark stands, in CSS pixels from the picture's upper left corner."""

    mark: Mark
    at: tuple[float, float]  # the place
    x: float  # the middle of the number
    y: float
    width: float = field(init=False)

    def __post_init__(self) -> None:
        self.width = max(_LABEL_HEIGHT, 12 + _DIGIT * len(self.text))

    @property
    def text(self) -> str:
        number = str(self.mark.entry.number)
        return f"({number})" if self.mark.is_hidden else number

    @property
    def is_moved(self) -> bool:
        return (self.x, self.y) != self.at

    def covers(self, other: "Label") -> bool:
        beside = abs(self.x - other.x) >= (self.width + other.width) / 2 + _GAP
        return not (beside or abs(self.y - other.y) >= _LABEL_HEIGHT + _GAP)


# --- which number is on which picture


def find_marks(views: Sequence[View], parts: PartsList, surface: Surface) -> dict[str, list[Mark]]:
    """For each view the places whose number it carries.

    A place gets its number in the close views that show it. Only when there is none, the views
    of the whole building carry it.

    A place that no view shows, because something is in front of it, is marked as hidden in the
    views from the side that it faces.
    """
    solid = Solid(surface)
    result: dict[str, list[Mark]] = {view.name: [] for view in views}
    nowhere = []
    for entry in parts.entries:
        for place in entry.places:
            around = [view for view in views if view.box.grown(1e-6).holds(place.middle[None])[0]]
            if not around:
                nowhere.append(f"{entry.number} {entry.name}")
                continue
            broad = max(_shown_area(side, place) for side in Side)
            around = [
                view for view in around if _shown_area(view.side, place) >= _EDGE_ON * broad
            ] or around
            showing = _closest(view for view in around if _is_visible(view, place, solid))
            is_hidden = not showing
            if is_hidden:
                side = _faces(place, surface, {view.side for view in around}, views)
                showing = _closest(view for view in around if view.side is side)
            for view in showing:
                x, y = view.pixels(place.middle)
                result[view.name].append(
                    Mark(entry, (float(x), float(y)), is_hidden, _shown_area(view.side, place))
                )
    if nowhere:
        raise LidarTo3dError(
            "No view shows the place of these entries. Add a [[view]] to building.toml: "
            + ", ".join(dict.fromkeys(nowhere))
        )
    return result


def _closest(views: Iterable[View]) -> list[View]:
    """The close ones, or all of them if there is none."""
    found = list(views)
    return [view for view in found if view.region is not None] or found


def _shown_area(side: Side, place: Box) -> float:
    """How large a place looks from this side, in square metres."""
    return float((np.abs(side.right) @ place.size) * (np.abs(side.up) @ place.size))


def _is_visible(view: View, place: Box, solid: Solid) -> bool:
    """Whether enough of a place can be seen from the view's near side."""
    return _free_share(view, place, solid) >= _VISIBLE


def _free_share(view: View, place: Box, solid: Solid) -> float:
    """How much of a place nothing covers, from the view's near side."""
    outwards, corners = view.side.outwards, np.array([place.lower, place.upper])
    steps = (np.arange(_GRID) + 0.5) / _GRID
    lower, size = corners[0], place.size
    across, up = np.abs(view.side.right), np.abs(view.side.up)
    grid = np.array([across * a + up * b for a in steps for b in steps])
    near_side = (np.array([view.box.lower, view.box.upper]) @ outwards).max()
    depth = near_side - (corners @ outwards).max()
    if depth <= _IN_FRONT:
        return 1.0
    starts = (lower + grid * size) * (across + up) + outwards * near_side
    length, _ = solid.first_hit(starts, -outwards)
    return float(np.mean(length >= depth - _IN_FRONT))


def _faces(place: Box, surface: Surface, sides: Iterable[Side], views: Sequence[View]) -> Side:
    """The side from which a hidden place would be seen if nothing were in front of it."""
    sides = sorted(sides)
    middles = surface.corners.mean(axis=1)
    here = place.grown(_IN_FRONT).holds(middles)
    facing = surface.normals[here] * surface.areas[here][:, None]
    scores = [float(np.maximum(facing @ side.outwards, 0).sum()) for side in sides]
    if max(scores) > 0:
        return sides[int(np.argmax(scores))]
    # The scan has nothing there. A flat thing faces along its thinnest side, away from the middle.
    middle = np.mean([view.box.middle for view in views], axis=0)
    away = (place.middle - middle) / place.size
    return max(sides, key=lambda side: float(away @ side.outwards))


# --- the pictures of the questions


@dataclass(frozen=True)
class Look:
    """The picture that shows what a question is about."""

    view: View
    places: list[Box]  # those of the entry that are in the picture
    is_cut: bool  # whether it starts close to the place, because something is in front


def choose_look(entry: Entry, whole: Box, solid: Solid) -> Look:
    """The side and the place that show an entry best. `whole` is what there is to see."""
    best: tuple[float, View, bool] | None = None
    for place in entry.places:
        broad = max(_shown_area(side, place) for side in Side)
        for side in Side:
            if entry.question_side not in (None, side):
                continue
            far = _look_at(entry, side, place, whole, is_cut=False)
            near = _look_at(entry, side, place, whole, is_cut=True)
            free = _free_share(far, place, solid)
            # What is seen from outside comes first. What is seen from close by decides the rest.
            score = free + _free_share(near, place, solid) / 4
            score *= _shown_area(side, place) / broad
            is_cut = free < _FREE
            if best is None or score > best[0] + 1e-6:
                best = score, near if is_cut else far, is_cut
    assert best is not None  # an entry has a place
    _, view, is_cut = best
    if entry.question_box is not None:
        view = replace(view, box=entry.question_box)
        view = replace(view, scale=_LOOK_WIDTH / view.metres[0])
        out = view.side.outwards
        is_cut = bool(
            max(view.box.lower @ out, view.box.upper @ out)
            < max(whole.lower @ out, whole.upper @ out)
        )
    places = [
        place
        for place in entry.places
        if view.box.holds(place.middle[None])[0] and _is_visible(view, place, solid)
    ]
    return Look(view, places, is_cut)


def _look_at(entry: Entry, side: Side, place: Box, whole: Box, is_cut: bool) -> View:
    """The place in the middle, with its surroundings, and everything behind it."""
    across, up = np.abs(side.right), np.abs(side.up)
    width, height = across @ place.size, up @ place.size
    around = 2 * np.clip(max(width, height), *_AROUND)
    height = float(max(height + around, (width + around) / _LOOK_SHAPE, _LOOK_LEAST))
    width = height * _LOOK_SHAPE
    reach = across * width / 2 + up * height / 2
    lower, upper = place.middle - reach, place.middle + reach
    # Along the view: from the nearest there is, or from just before the place, to the farthest.
    axis = int(np.argmax(np.abs(side.outwards)))
    ends = [min(whole.lower[axis], place.lower[axis]), max(whole.upper[axis], place.upper[axis])]
    if is_cut and side.outwards[axis] > 0:
        ends[1] = place.upper[axis] + _CUT
    elif is_cut:
        ends[0] = place.lower[axis] - _CUT
    lower[axis], upper[axis] = ends
    box = Box.of([*lower, *upper])
    return View(f"question-{entry.number}", side, box, _LOOK_WIDTH / width)


# --- where the numbers stand


def shown_size(view: View) -> tuple[int, int]:
    """The width and height of a picture with numbers, in CSS pixels."""
    width, height = view.size
    scale = min(_WIDEST / width, _HIGHEST / height)
    return round(width * scale), round(height * scale)


def arrange(view: View, marks: Sequence[Mark]) -> list[Label]:
    """Put each number on its place, or beside it where it would cover another one.

    Small things come first: the number of a wall is right anywhere on it, and that of a
    bolt is not.
    """
    width, height = shown_size(view)
    scale = width / view.size[0]
    placed: list[Label] = []
    for mark in sorted(marks, key=lambda m: (m.area, m.at)):
        at = mark.at[0] * scale, mark.at[1] * scale
        label = Label(mark, at, *at)
        for x, y in _around(at, max(width, height)):
            label.x = min(max(x, label.width / 2), width - label.width / 2)
            label.y = min(max(y, _LABEL_HEIGHT / 2), height - _LABEL_HEIGHT / 2)
            if not any(label.covers(other) for other in placed):
                break
        else:
            raise LidarTo3dError(
                f"The view '{view.name}' has no room for all its numbers. Divide it into "
                "several close ones in building.toml."
            )
        placed.append(label)
    return placed


def _around(at: tuple[float, float], farthest: float) -> Iterable[tuple[float, float]]:
    """Places farther and farther away."""
    yield at
    for distance in np.arange(16, farthest, 8):
        turns = np.arange(24) / 24 * 2 * np.pi
        yield from zip(
            at[0] + distance * np.cos(turns), at[1] + distance * np.sin(turns), strict=True
        )


# --- the page


def write(building: Building, blueprint: Blueprint, out: Path) -> Path:
    """Write the page in place of an earlier one, and return its address."""
    parts = PartsList.read(building.parts)
    report = Report.read(out / "checks.json")
    checked = {entry.number for entry in report.entries}
    if checked != {entry.number for entry in parts.entries}:
        raise LidarTo3dError(f"The parts list has changed since the last check. Run: {CHECK_IT}")
    marks = find_marks(building.views, parts, blueprint.surface)
    corners = [corner for view in building.views for corner in (view.box.lower, view.box.upper)]
    whole, solid = Box.around(np.array(corners)), Solid(blueprint.surface)
    looks = {e.number: choose_look(e, whole, solid) for e in parts.entries if e.question}
    blueprint.draw_views([*building.views, *(look.view for look in looks.values())])
    pictures = Pictures(out)
    with replacing(out / NAME) as folder:
        (folder / "pictures").mkdir()
        for view in building.views:
            _save(blueprint.view(view), folder / _view_picture(view), 2 * shown_size(view)[0])
        for number, look in looks.items():
            _save(blueprint.view(look.view), folder / _look_picture(number), _LOOK_WIDTH)
        for camera in building.cameras:
            for of in ("scan", "rebuild"):
                for is_grey in (False, True):
                    source = pictures.path(of, camera.name, is_grey)
                    if not source.is_file():
                        raise LidarTo3dError(f"{source} does not exist. Make it with: {CHECK_IT}")
                    _save(source, folder / _camera_picture(camera.name, of, is_grey), _PAIR_WIDTH)
        with explained(f"{folder / 'index.html'} could not be written"):
            (folder / "index.html").write_text(_html(building, parts, report, marks, looks))
        check_limits(folder)
    return out / NAME / "index.html"


def check_limits(folder: Path) -> None:
    """Refuse a page that could not be published."""
    sizes = {file: file.stat().st_size for file in folder.rglob("*") if file.is_file()}
    advice = "Take away views or cameras in building.toml, or make them smaller."
    if len(sizes) > MOST_FILES:
        raise LidarTo3dError(
            f"The page would have {len(sizes)} files, and {MOST_FILES} is the most. {advice}"
        )
    largest = max(sizes, key=lambda file: sizes[file])
    if sizes[largest] > LARGEST_FILE:
        raise LidarTo3dError(
            f"{largest.name} of the page would have {_mebibytes(sizes[largest])}, and "
            f"{_mebibytes(LARGEST_FILE)} is the most for one file. {advice}"
        )
    whole = sum(sizes.values())
    if whole > LARGEST_PAGE:
        raise LidarTo3dError(
            f"The page would have {_mebibytes(whole)} in all, and {_mebibytes(LARGEST_PAGE)} is "
            f"the most. {advice}"
        )


def _mebibytes(size: int) -> str:
    return f"{size / 2**20:.1f} MiB".replace(".0 ", " ")


def _save(source: Path, target: Path, width: int) -> None:
    """A picture as JPEG, not wider than this, on a plain background."""
    with explained(f"{source} could not be read"), Image.open(source) as opened:
        picture = opened.convert("RGBA")
    if picture.width > width:
        height = max(1, round(picture.height * width / picture.width))
        picture = picture.resize((width, height), Image.Resampling.LANCZOS)
    flat = Image.new("RGBA", picture.size, _BACKGROUND)
    flat.alpha_composite(picture)
    with explained(f"{target} could not be written"):
        flat.convert("RGB").save(target, "JPEG", quality=_QUALITY)


def _view_picture(view: View) -> str:
    return f"pictures/view-{view.name}.jpg"


def _look_picture(number: int) -> str:
    return f"pictures/question-{number}.jpg"


def _camera_picture(camera: str, of: str, is_grey: bool) -> str:
    return f"pictures/camera-{camera}-{of}-{'grey' if is_grey else 'colour'}.jpg"


def _title(name: str) -> str:
    return name.replace("-", " ").capitalize()


def _html(
    building: Building,
    parts: PartsList,
    report: Report,
    marks: dict[str, list[Mark]],
    looks: dict[int, Look],
) -> str:
    title = escape(building.title)
    if parts.reviewed is None:
        review = (
            "The parts list has not been reviewed yet. Please look for what is missing or wrong."
        )
    else:
        review = f"The parts list was reviewed on {parts.reviewed}."
    left_open = "Nothing in the checks is left open."
    if report.open:
        left_open = f"Failures in the checks without a reason: {report.open}."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}: review</title>
<style>{_STYLE}</style>
</head>
<body>
<header>
<h1>{title}</h1>
<p>{review} {left_open}</p>
<nav>
{'<a href="#questions">Please decide</a>' if looks else ""}
<a href="#numbers">Pictures with numbers</a>
<a href="#list">Parts list</a>
<a href="#pairs">Scan and rebuild</a>
<a href="#checks">Checks</a>
</nav>
{_region_links(building.views)}
</header>
<main>
{_questions(parts, looks)}<section id="numbers">
<h2>Pictures with numbers</h2>
<p>The scan from each side. Tap a number to see its entry in the list.
<span class="narrow">The pictures scroll sideways.</span></p>
{_LEGEND}
{_all_numbered(building.views, marks)}
</section>
<section id="list">
<h2>Parts list</h2>
{_list(building.views, parts, report, marks)}
</section>
<section id="pairs">
<h2>Scan and rebuild</h2>
<p>From the same cameras, in colour and as plain grey shapes.</p>
{"".join(_pair(camera.name, camera.size) for camera in building.cameras)}
</section>
<section id="checks">
<h2>Checks</h2>
{_checks(parts, report)}
</section>
</main>
<footer>
<p>{_credit(building)}</p>
</footer>
</body>
</html>
"""


def _credit(building: Building) -> str:
    credit = building.credit
    *others, last = map(escape, credit.makers)
    makers = f"{', '.join(others)} and {last}" if others else last
    address = escape(credit.address)
    return (
        f"The scan, {escape(building.scan)}, is by {makers}, "
        f'<a href="{address}">{address}</a>, licence {escape(credit.licence)}. '
        f"The scan was changed: {escape(credit.changes)}"
    )


_LEGEND = """<ul class="legend">
<li><span class="number seen">1</span> the scan shows it</li>
<li><span class="number partly-seen">1</span> partly seen</li>
<li><span class="number invented">1</span> invented</li>
<li><span class="number left-out">1</span> left out</li>
<li><span class="number seen hidden">(1)</span> hidden behind something here</li>
</ul>
"""


def _kind(entry: Entry) -> str:
    """How an entry looks, as a class of the style."""
    return entry.seen.replace(" ", "-") if entry.is_built else "left-out"


def _questions(parts: PartsList, looks: dict[int, Look]) -> str:
    """What the user has to decide, before everything else."""
    if not looks:
        return ""
    cards = []
    for number, look in looks.items():
        entry = parts.find(number)
        assert entry is not None
        cards.append(_card(entry, look))
    return f"""<section id="questions">
<h2>Please decide</h2>
<p>Each question ends with a recommendation. The thing is in the frame.</p>
<div class="cards">
{"".join(cards)}</div>
</section>
"""


def _card(entry: Entry, look: Look) -> str:
    view = look.view
    width, height = view.size
    frames = []
    for place in look.places or entry.places[:1]:
        x, y = np.sort(view.pixels(np.array([place.lower, place.upper])), axis=0).T
        # Wide enough that the line does not cover the thing.
        edge = np.array([-0.008, 0.008]) * width
        x, y = np.clip(x + edge, 0, width), np.clip(y + edge, 0, height)
        size = f'x="{x[0]:.1f}" y="{y[0]:.1f}" width="{np.ptp(x):.1f}" height="{np.ptp(y):.1f}"'
        # A dark line around a light one is seen on every ground.
        frames.append(f'<rect class="dark" {size}/><rect {size}/>')
    seen_from = f"Seen from {'above' if view.side is Side.TOP else f'the {view.side}'}"
    if look.is_cut:
        seen_from += ", without what is in front of it"
    if entry.count > 1:
        seen_from += f". There are {entry.count} of them"
    now = "Build" if entry.is_built else '<strong class="tag left-out">Left out</strong>'
    name = escape(entry.name)
    return f"""<article class="card" id="question-{entry.number}">
<div class="look">
<img src="{_look_picture(entry.number)}" width="{width}" height="{height}" alt="The scan: {name}">
<svg viewBox="0 0 {width} {height}" aria-hidden="true">{"".join(frames)}</svg>
</div>
<p class="from">{seen_from}.</p>
<h3><a href="#entry-{entry.number}">{entry.number}</a> {name}</h3>
<p>{escape(entry.question)}</p>
<p>On the list now: {now}</p>
</article>
"""


def _regions(views: Sequence[View]) -> list[Region]:
    """Those with a close picture."""
    return [region for region in Region if any(view.region is region for view in views)]


def _region_links(views: Sequence[View]) -> str:
    links = "\n".join(f'<a href="#region-{r}">{r.shown}</a>' for r in _regions(views))
    return (
        f'<nav aria-label="Close pictures">\n<span>Close pictures:</span>\n{links}\n</nav>'
        if links
        else ""
    )


def _all_numbered(views: Sequence[View], marks: dict[str, list[Mark]]) -> str:
    """The views of the whole building, then the close ones of each region."""

    def pictures(region: Region | None) -> str:
        found = [view for view in views if view.region is region]
        return "".join(_numbered(view, arrange(view, marks[view.name])) for view in found)

    if not _regions(views):
        return pictures(None)
    result = (
        '<h3 id="whole-sides">Whole sides</h3>\n'
        "<p>They carry only the numbers that no closer picture below shows.</p>\n" + pictures(None)
    )
    for region in _regions(views):
        result += f'<h3 id="region-{region}">{region.shown}</h3>\n{pictures(region)}'
    return result


def _numbered(view: View, labels: Sequence[Label]) -> str:
    width, height = shown_size(view)
    lines, numbers = [], []
    for label in labels:
        x, y = label.at
        if label.is_moved:
            lines.append(
                f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{label.x:.1f}" y2="{label.y:.1f}"/>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3"/>'
            )
        entry = label.mark.entry
        name = escape(entry.name) + (", hidden here" if label.mark.is_hidden else "")
        numbers.append(
            f'<a class="number {_kind(entry)}{" hidden" if label.mark.is_hidden else ""}" '
            f'href="#entry-{entry.number}" title="{name}" aria-label="{entry.number}: {name}" '
            f'style="left:{label.x / width:.3%};top:{label.y / height:.3%};'
            f'width:{label.width:g}px">{label.text}</a>'
        )
    title = _title(view.name)
    return f"""<figure id="view-{view.name}">
<figcaption>{title}</figcaption>
<div class="frame" tabindex="0" role="group" aria-label="{title}, with numbers">
<div class="picture" style="width:{width}px;height:{height}px">
<img src="{_view_picture(view)}" width="{width}" height="{height}" alt="The scan: {title}">
<svg viewBox="0 0 {width} {height}" aria-hidden="true">{"".join(lines)}</svg>
{chr(10).join(numbers)}
</div>
</div>
</figure>
"""


def _list(
    views: Sequence[View], parts: PartsList, report: Report, marks: dict[str, list[Mark]]
) -> str:
    states = {result.number: result.state for result in report.entries}
    rows = []
    for entry in parts.entries:
        where = []
        for view in views:
            found = [mark for mark in marks[view.name] if mark.entry is entry]
            if found:
                hidden = " (hidden)" if all(mark.is_hidden for mark in found) else ""
                where.append(f'<a href="#view-{view.name}">{_title(view.name)}</a>{hidden}')
        action = "Build" if entry.is_built else '<strong class="tag left-out">Left out</strong>'
        seen = escape(entry.seen.capitalize())
        if entry.seen is not Seen.SEEN:
            seen = f'<strong class="tag {entry.seen.replace(" ", "-")}">{seen}</strong>'
        cells = [
            ("Name", escape(entry.name) if entry.is_built else f"<s>{escape(entry.name)}</s>"),
            ("Region", entry.region.shown),
            ("Count", str(entry.count)),
            ("Action", action),
            ("In the scan", seen),
            ("Check", _state(states[entry.number]) if entry.is_built else "-"),
            ("Note", " ".join(filter(None, [escape(entry.note), _asked(entry)])) or "-"),
            ("Pictures", ", ".join(where)),
        ]
        rows.append(
            f'<tr id="entry-{entry.number}" class="{_kind(entry)}">'
            f'<th scope="row">{entry.number}</th>'
            + "".join(f'<td data-label="{label}">{value}</td>' for label, value in cells)
            + "</tr>"
        )
    columns = [
        "No.",
        "Name",
        "Region",
        "Count",
        "Action",
        "In the scan",
        "Check",
        "Note",
        "Pictures",
    ]
    return _table(columns, rows)


def _asked(entry: Entry) -> str:
    return f'<a href="#question-{entry.number}">Please decide</a>' if entry.question else ""


def _table(columns: Sequence[str], rows: Sequence[str]) -> str:
    head = "".join(f'<th scope="col">{column}</th>' for column in columns)
    body = "\n".join(rows)
    return f"<table>\n<thead><tr>{head}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table>"


def _row(columns: Sequence[str], values: Sequence[str]) -> str:
    """A row whose first cell names it."""
    cells = zip(columns[1:], values[1:], strict=True)
    return (
        f'<tr><th scope="row">{values[0]}</th>'
        + "".join(f'<td data-label="{column}">{value}</td>' for column, value in cells)
        + "</tr>"
    )


def _pair(camera: str, size: tuple[int, int]) -> str:
    title = _title(camera)
    rows = []
    for is_grey, look in ((False, "in colour"), (True, "in grey")):
        pictures = "".join(
            f'<figure><img src="{_camera_picture(camera, of, is_grey)}" loading="lazy" '
            f'width="{size[0]}" height="{size[1]}" '
            f'alt="{title}, {name}, {look}"><figcaption>{name}</figcaption></figure>'
            for of, name in (("scan", "Scan"), ("rebuild", "Rebuild"))
        )
        rows.append(f'<div class="pair">{pictures}</div>')
    return f"<h3>{title}</h3>\n{chr(10).join(rows)}\n"


def _state(state: State) -> str:
    shown = "OK" if state is State.OK else state.capitalize()
    return f'<span class="state {state.replace(" ", "-")}">{shown}</span>'


def _because(reason: str | None) -> str:
    """For a failure: why it may stay, or that nobody has said so yet."""
    return escape(reason) if reason else '<strong class="open">Open: no reason yet</strong>'


def _checks(parts: PartsList, report: Report) -> str:
    return "\n".join(
        [
            _distances(report),
            _failed_entries(parts, report),
            _thin(parts, report),
            _not_needed(report),
        ]
    )


def _distances(report: Report) -> str:
    columns = ["Region", "Result", "Median distance", "Within 2 cm", "Points", "Reason"]
    rows = []
    for region in report.regions:
        median = "-" if region.median is None else f"{region.median * 100:.1f} cm"
        near = "-" if region.near is None else f"{region.near:.0%}"
        reason = _because(region.reason) if region.state is State.FAILED else "-"
        name = Region(region.region).shown
        rows.append(
            _row(columns, [name, _state(region.state), median, near, f"{region.points:,}", reason])
        )
    rough = ""
    if any(region.state is State.ROUGH for region in report.regions):
        rough = " A rough region shows its rough shapes. It is measured and not judged."
    return f"""<h3>Distance to the scan</h3>
<p>From each point of the scan to the nearest surface of the rebuild. A region passes with a median
of at most 1 cm and at least 85% of its points within {NEAR * 100:g} cm.{rough}</p>
{_table(columns, rows)}"""


def _failed_entries(parts: PartsList, report: Report) -> str:
    counts = {state: sum(e.state is state for e in report.entries) for state in State}
    text = (
        f"<h3>Parts list</h3>\n<p>Right: {counts[State.OK]}. Failed: {counts[State.FAILED]}. "
        f"Not built yet: {counts[State.NOT_BUILT]}. Left out: {counts[State.LEFT_OUT]}.</p>"
    )
    columns = ["Entry", "What is wrong", "Reason"]
    rows = []
    for entry in report.entries:
        if entry.state is State.FAILED:
            problems = "<br>".join(map(escape, entry.problems))
            rows.append(
                _row(columns, [_entry_link(parts, entry.number), problems, _because(entry.reason)])
            )
    for stray in report.strays:
        problem = f"The list has no entry {stray.entry}."
        rows.append(_row(columns, [escape(stray.part), problem, _because(None)]))
    return f"{text}\n{_table(columns, rows)}" if rows else text


def _entry_link(parts: PartsList, number: int) -> str:
    entry = parts.find(number)
    name = f" {escape(entry.name)}" if entry else ""
    return f'<a href="#entry-{number}">{number}{name}</a>'


def _thin(parts: PartsList, report: Report) -> str:
    def rows(state: State, columns: Sequence[str]) -> list[str]:
        result = []
        for thin in report.thin:
            if thin.state is state:
                result.append(
                    _row(columns, _thin_cells(parts, thin.surface, thin.reason)[: len(columns)])
                )
        return result

    columns = ["Entry", "Faces", "Squares off", "Where", "Reason"]
    failed, right = rows(State.FAILED, columns), rows(State.OK, columns[:-1])
    small, rough = rows(State.SMALL, columns[:-1]), rows(State.ROUGH, columns[:-1])
    text = f"""<h3>Thinly scanned surfaces</h3>
<p>Squares of 20 cm with 20 to 99 points, measured in the direction in which the surface faces. A
surface fails when more than half of its squares are more than 3 cm off. Right: {len(right)}.
Failed: {len(failed)}.</p>
"""
    if failed:
        text += _table(columns, failed)
    for title, found in (
        (f"Small ones of fewer than {JUDGED} squares, not judged", small),
        ("Right", right),
        ("On rough shapes, not judged", rough),
    ):
        if found:
            text += (
                f"\n<details><summary>{title}: {len(found)}</summary>\n"
                f"{_table(columns[:-1], found)}\n</details>"
            )
    return text


def _thin_cells(parts: PartsList, thin: ThinSurface, reason: str | None) -> list[str]:
    name = f"{Region(thin.region).shown}, rough"
    if thin.entry is not None:
        name = _entry_link(parts, thin.entry)
    where = ", ".join(f"{axis} {low:g} to {high:g} m" for axis, (low, high) in thin.reach.items())
    off = f"{thin.off} of {thin.squares}"
    return [name, thin.facing.capitalize(), off, where, _because(reason)]


def _not_needed(report: Report) -> str:
    if not report.not_needed:
        return ""
    items = "".join(
        f"<li>{escape(', '.join(str(part) for part in reason.subject if part is not None))}: "
        f"{escape(reason.why)}</li>"
        for reason in report.not_needed
    )
    return f"<h3>Reasons that can be removed</h3>\n<p>Nothing fails there.</p>\n<ul>{items}</ul>"


_STYLE = """
:root { color-scheme: light dark; --back: #fff; --text: #1d2430; --soft: #596273;
  --line: #d5dae2; --panel: #f3f5f8; --link: #1756b8; --bad: #a3211b; --mark: #fff3c4; }
@media (prefers-color-scheme: dark) { :root { --back: #14181f; --text: #e6e9ef; --soft: #a4adbb;
  --line: #363e4b; --panel: #1d232d; --link: #8ab8ff; --bad: #ff9a92; --mark: #4a4018; } }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; -webkit-text-size-adjust: 100%; }
body { margin: 0 auto; max-width: 1180px; padding: 24px 16px; background: var(--back);
  color: var(--text); font: 16px/1.5 system-ui, sans-serif; overflow-wrap: break-word; }
h1 { margin: 0; font-size: 1.75rem; line-height: 1.2; }
h2 { margin: 48px 0 8px; font-size: 1.375rem; }
h3 { margin: 32px 0 8px; font-size: 1.0625rem; }
p { max-width: 75ch; margin: 8px 0; }
a { color: var(--link); }
a:focus-visible, .frame:focus-visible, summary:focus-visible {
  outline: 3px solid var(--link); outline-offset: 2px; }
nav { display: flex; flex-wrap: wrap; gap: 4px 20px; }
nav a, nav span { padding: 8px 0; }
figure { margin: 0; }
#numbers figure { margin: 24px 0; }
#numbers figcaption { font-weight: 600; margin-bottom: 6px; }
.frame { overflow-x: auto; border: 1px solid var(--line); background: #e2e6ec; }
.picture { position: relative; margin: 0 auto; }
.picture img { display: block; }
.picture svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.picture line { stroke: #1d2430; stroke-width: 1.5; }
.picture circle { fill: #1d2430; stroke: #fff; }
/* The numbers lie on pictures, which are the same in light and dark. */
.number { display: inline-block; height: 26px; min-width: 26px; padding: 0 3px; text-align: center;
  font: 700 14px/22px system-ui, sans-serif; color: #fff; background: #1a4f9c;
  border: 2px solid #fff; border-radius: 13px; text-decoration: none; }
.picture .number { position: absolute; transform: translate(-50%, -50%); padding: 0; }
.picture .number:hover { background: #000; color: #fff; z-index: 1; }
.number.partly-seen { background: #fff; color: #1a4f9c; border: 2px solid #1a4f9c; }
.number.invented { background: #fff; color: #7a2c86; border: 2px dashed #7a2c86;
  border-radius: 4px; }
.number.left-out { background: #454c58; border-radius: 4px; }
.number.hidden { opacity: .8; font-style: italic; }
.legend { display: flex; flex-wrap: wrap; gap: 8px 20px; margin: 12px 0; padding: 0;
  list-style: none; }
table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: .9375rem; }
th, td { padding: 8px 10px 8px 0; text-align: left; vertical-align: top;
  border-bottom: 1px solid var(--line); }
thead th { color: var(--soft); font-weight: 600; font-size: .8125rem; }
tr[id] { scroll-margin-top: 12px; }
tr:target { background: var(--mark); }
.tag { display: inline-block; padding: 0 6px; border: 2px solid currentColor; font-size: .8125rem;
  white-space: nowrap; }
.tag.invented { border-style: dashed; }
.tag.left-out { background: var(--text); color: var(--back); border-color: var(--text); }
.state.failed, .open { color: var(--bad); font-weight: 700; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 32px 24px; margin-top: 16px; }
.card h3 { margin: 4px 0; }
.card p { margin: 4px 0; }
.card .from { color: var(--soft); font-size: .875rem; }
.look { position: relative; border: 1px solid var(--line); }
.look img { display: block; width: 100%; height: auto; }
.look svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.look rect { fill: none; stroke: #ffe14d; stroke-width: 2; vector-effect: non-scaling-stroke; }
.look rect.dark { stroke: #14181f; stroke-width: 5; }
.narrow { display: none; }
.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
.pair img { display: block; width: 100%; height: auto; border: 1px solid var(--line); }
.pair figcaption { color: var(--soft); font-size: .875rem; }
summary { padding: 8px 0; cursor: pointer; }
footer { margin-top: 48px; padding-top: 12px; border-top: 1px solid var(--line);
  color: var(--soft); font-size: .875rem; }
@media (max-width: 760px) {
  .narrow { display: inline; }
  .pair, .cards { grid-template-columns: 1fr; }
  table, tbody, tr, th[scope=row], td { display: block; }
  thead { display: none; }
  tr { padding: 10px 0; border-bottom: 1px solid var(--line); }
  th, td { padding: 1px 0; border: 0; }
  th[scope=row] { font-size: 1.0625rem; }
  td::before { content: attr(data-label) ": "; color: var(--soft); }
}
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
"""
