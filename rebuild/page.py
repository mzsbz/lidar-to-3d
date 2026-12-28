"""Writes the page on which the user reviews a rebuild."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from hashlib import sha256
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image

from lidar_to_3d import LidarTo3dError, explained
from rebuild.blueprint import Blueprint, replacing
from rebuild.box import Box
from rebuild.building import Building
from rebuild.changes import Change, What, compare, digest, fingerprint
from rebuild.checks import (
    CHECK_IT,
    JUDGED_FROM,
    NEAR,
    Pictures,
    RegionResult,
    Report,
    State,
    ThingResult,
    falls_short,
)
from rebuild.parts import Entry, PartsList, Region, Seen
from rebuild.rooms import HOLE_FROM, RAYS
from rebuild.surface import Solid, Surface
from rebuild.thin import JUDGED, ThinSurface
from rebuild.views import Side, View

NAME = "page"

# What can be published as an artifact.
MOST_FILES = 256
LARGEST_FILE, LARGEST_PAGE = 32 * 2**20, 64 * 2**20  # bytes

_FOLDER = Path(__file__).parent


@dataclass(frozen=True)
class Layout:
    """How large a picture with numbers is shown, and how large its numbers are, in CSS pixels."""

    widest: int
    highest: int
    label_height: int
    digit: int
    padding: int
    reach: float = np.inf  # how far a number may stand from its place; beyond it is a dot


# The numbers are arranged for both, so that they cover each other in neither. `LARGE` scrolls
# inside its frame. `SMALL` is the least size of a whole picture, which fits a phone; page.css
# never shows one smaller.
LARGE = Layout(1100, 1200, label_height=26, digit=9, padding=12)
SMALL = Layout(360, 420, label_height=18, digit=7, padding=8, reach=40)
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

    layout: Layout
    mark: Mark
    at: tuple[float, float]  # the place
    x: float  # the middle of the number
    y: float
    is_dot: bool = False
    width: float = field(init=False)

    def __post_init__(self) -> None:
        layout = self.layout
        self.width = max(layout.label_height, layout.padding + layout.digit * len(self.text))

    @property
    def text(self) -> str:
        number = str(self.mark.entry.number)
        return f"({number})" if self.mark.is_hidden else number

    @property
    def is_moved(self) -> bool:
        return (self.x, self.y) != self.at

    def covers(self, other: "Label") -> bool:
        beside = abs(self.x - other.x) >= (self.width + other.width) / 2 + _GAP
        return not (beside or abs(self.y - other.y) >= self.layout.label_height + _GAP)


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


def shown_size(view: View, layout: Layout) -> tuple[int, int]:
    """The width and height of a picture with numbers, in CSS pixels."""
    width, height = view.size
    scale = min(layout.widest / width, layout.highest / height)
    return round(width * scale), round(height * scale)


def arrange(view: View, marks: Sequence[Mark], layout: Layout) -> list[Label]:
    """Put each number on its place, or beside it where it would cover another one.

    Every entry gets one number before any gets a second. Small things come first: the number of
    a wall is right anywhere on it, and that of a bolt is not.
    """
    width, height = shown_size(view, layout)
    scale, half = width / view.size[0], layout.label_height / 2
    placed: list[Label] = []
    ats = [(mark.at[0] * scale, mark.at[1] * scale) for mark in marks]
    result = [Label(layout, mark, at, *at) for mark, at in zip(marks, ats, strict=True)]
    first, later, known = [], [], set()
    for label in sorted(result, key=lambda label: (label.mark.area, label.at)):
        number = label.mark.entry.number
        (later if number in known else first).append(label)
        known.add(number)
    for label in first + later:
        for x, y in _around(label.at, min(max(width, height), layout.reach), layout.label_height):
            label.x = min(max(x, label.width / 2), width - label.width / 2)
            label.y = min(max(y, half), height - half)
            far = np.hypot(label.x - label.at[0], label.y - label.at[1])
            if far <= layout.reach and not any(label.covers(other) for other in placed):
                placed.append(label)
                break
        else:
            if layout.reach < np.inf:
                label.x, label.y = label.at
                label.is_dot = True
                continue
            raise LidarTo3dError(
                f"The view '{view.name}' has no room for all its numbers. Divide it into "
                "several close ones in building.toml."
            )
    return result


def _around(
    at: tuple[float, float], farthest: float, label_height: float
) -> Iterable[tuple[float, float]]:
    """Places farther and farther away."""
    yield at
    for distance in np.arange(label_height * 0.6, farthest, label_height * 0.3):
        turns = np.arange(24) / 24 * 2 * np.pi
        yield from zip(
            at[0] + distance * np.cos(turns), at[1] + distance * np.sin(turns), strict=True
        )


# --- the page


@dataclass(frozen=True)
class _Since:
    """The parts list that the user answered earlier, and what changed since."""

    version: str
    parts: PartsList
    changes: list[Change]

    def find(self, number: int) -> Change | None:
        return next((change for change in self.changes if change.number == number), None)

    def in_region(self, region: Region) -> list[int]:
        """The entries that changed in a region, came to it or left it."""
        return sorted(
            change.number
            for change in self.changes
            if region in (entry.region for entry in (change.before, change.now) if entry)
        )


def _to_show(change: Change) -> Entry:
    """The entry, with the side and box that were chosen for the picture of its old question."""
    entry, before = change.entry, change.before
    if before is None or entry.question_side or entry.question_box:
        return entry
    return replace(entry, question_side=before.question_side, question_box=before.question_box)


def _version(path: Path) -> str:
    """Of a parts list, as the answers name it."""
    with explained(f"{path} could not be read"):
        return sha256(path.read_bytes()).hexdigest()[:8]


def write(building: Building, blueprint: Blueprint, out: Path, since: Path | None = None) -> Path:
    """Write the page in place of an earlier one, and return its address.

    `since` is the parts list that the user answered earlier. With it the page begins with what
    changed, and knows which of the old answers still count.
    """
    parts = PartsList.read(building.parts)
    version = _version(building.parts)
    earlier = None
    if since is not None:
        before = PartsList.read(since)
        earlier = _Since(_version(since), before, compare(before, parts))
    report = Report.read(out / "checks.json")
    checked = {entry.number for entry in report.entries}
    if checked != {entry.number for entry in parts.entries}:
        raise LidarTo3dError(f"The parts list has changed since the last check. Run: {CHECK_IT}")
    marks = find_marks(building.views, parts, blueprint.surface)
    corners = [corner for view in building.views for corner in (view.box.lower, view.box.upper)]
    whole, solid = Box.around(np.array(corners)), Solid(blueprint.surface)
    looks = {e.number: choose_look(e, whole, solid) for e in parts.entries if e.question}
    changes = earlier.changes if earlier else []
    changed = {change.number: choose_look(_to_show(change), whole, solid) for change in changes}
    pictured = {_question_picture(number): look for number, look in looks.items()}
    pictured |= {_change_picture(number): look for number, look in changed.items()}
    drawn = {file: replace(look.view, name=Path(file).stem) for file, look in pictured.items()}
    blueprint.draw_views([*building.views, *drawn.values()])
    pictures = Pictures(out)
    with replacing(out / NAME) as folder:
        (folder / "pictures").mkdir()
        for view in building.views:
            if marks[view.name] or view.region is not None:
                width, _ = shown_size(view, LARGE)
                _save(blueprint.view(view), folder / _view_picture(view), 2 * width)
        for file, view in drawn.items():
            _save(blueprint.view(view), folder / file, _LOOK_WIDTH)
        for camera in building.cameras:
            for of in ("scan", "rebuild"):
                for is_grey in (False, True):
                    source = pictures.path(of, camera.name, is_grey)
                    if not source.is_file():
                        raise LidarTo3dError(f"{source} does not exist. Make it with: {CHECK_IT}")
                    _save(source, folder / _camera_picture(camera.name, of, is_grey), _PAIR_WIDTH)
        with explained(f"{folder / 'index.html'} could not be written"):
            (folder / "index.html").write_text(
                _html(building, parts, version, report, marks, looks, earlier, changed)
            )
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


def _question_picture(number: int) -> str:
    return f"pictures/question-{number}.jpg"


def _change_picture(number: int) -> str:
    return f"pictures/change-{number}.jpg"


def _camera_picture(camera: str, of: str, is_grey: bool) -> str:
    return f"pictures/camera-{camera}-{of}-{'grey' if is_grey else 'colour'}.jpg"


def _title(name: str) -> str:
    return name.replace("-", " ").capitalize()


def _html(
    building: Building,
    parts: PartsList,
    version: str,
    report: Report,
    marks: dict[str, list[Mark]],
    looks: dict[int, Look],
    since: _Since | None,
    changed: dict[int, Look],
) -> str:
    title = escape(building.title)
    if parts.reviewed is None and since:
        review = "Since your answers the parts list has changed. Please look at the changes."
    elif parts.reviewed is None:
        review = (
            "The parts list has not been reviewed yet. Please look for what is missing or wrong."
        )
    else:
        review = f"The parts list was reviewed on {parts.reviewed}."
    regions = {
        region: found
        for region in Region
        if (found := _pictures(region, building.views, marks))
        or any(entry.region is region for entry in parts.entries)
    }
    steps = {"changes": "Changes"} if since else {}
    steps |= {"decide": "Decide"} if looks else {}
    steps |= {region.value: region.shown for region in regions}
    steps |= {"compare": "Compare", "checks": "Checks", "summary": "Summary"}
    shown = [_region(region, found, parts, since) for region, found in regions.items()]
    links = "\n".join(f'<a href="#{step}">{name}</a>' for step, name in steps.items())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}: review</title>
<meta name="claude:search" content="{escape(_about(building, looks, since))}">
<style>
{_read("page.css")}</style>
<script>document.documentElement.classList.add("js");</script>
</head>
<body data-title="{title}" data-list="{version}"{f' data-since="{since.version}"' if since else ""}>
<header>
<h1>{title}</h1>
<p class="intro">{review}</p>
<nav aria-label="Steps">
{links}
</nav>
</header>
<main>
{_changes(since, changed)}{_questions(parts, looks, since)}{"".join(shown)}
<section id="list">
<h2>Parts list</h2>
{_list(parts, report, regions, since)}
</section>
<section class="step" id="compare" data-name="Compare">
<h2>Compare</h2>
<p class="intro">Scan and rebuild from the same cameras, in colour and as plain grey shapes.</p>
{"".join(_pair(camera.name, camera.size) for camera in building.cameras)}
</section>
<section class="step" id="checks" data-name="Checks">
<h2>Checks</h2>
{_checks(parts, report)}
</section>
<section class="step" id="summary" data-name="Summary">
<h2>Summary</h2>
<p>{review}</p>
</section>
</main>
<footer>
<p>{_credit(building)}</p>
</footer>
<script>
{_read("page.js")}</script>
</body>
</html>
"""


def _read(name: str) -> str:
    """The style or the script, which lie beside this file."""
    return (_FOLDER / name).read_text()


def _about(building: Building, looks: dict[int, Look], since: _Since | None) -> str:
    asks = f"asks {len(looks)} open questions, " if looks else ""
    if since:
        asks += f"shows {len(since.changes)} changes since an earlier list, asks for approval, "
    return (
        f"Review page of the 3D rebuild of {building.title} from a laser scan. It {asks}shows "
        "the scan with a number for every part, and compares scan and rebuild. The reader's "
        "answers are kept for each question, part and region."
    )


@dataclass(frozen=True)
class _Picture:
    """A picture with numbers in the step of a region."""

    view: View
    id: str
    title: str
    marks: list[Mark]


def _pictures(
    region: Region, views: Sequence[View], marks: dict[str, list[Mark]]
) -> list[_Picture]:
    """The close ones, then each whole side that numbers something of the region."""
    result = [
        _Picture(view, f"view-{view.name}", _title(view.name), marks[view.name])
        for view in views
        if view.region is region
    ]
    for view in views:
        found = [mark for mark in marks[view.name] if mark.entry.region is region]
        if view.region is None and found:
            title = f"{_title(view.name)}, the whole building"
            result.append(_Picture(view, f"whole-{region}-{view.name}", title, found))
    return result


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


_LEGEND = """<details class="legend"><summary>What the numbers mean</summary>
<ul>
<li><span class="number seen">1</span> the scan shows it</li>
<li><span class="number partly-seen">1</span> partly seen</li>
<li><span class="number invented">1</span> invented</li>
<li><span class="number left-out">1</span> left out</li>
<li><span class="number seen hidden">(1)</span> hidden behind something here</li>
</ul>
</details>
"""


def _kind(entry: Entry) -> str:
    """How an entry looks, as a class of the style."""
    return entry.seen.replace(" ", "-") if entry.is_built else "left-out"


def _changes(since: _Since | None, looks: dict[int, Look]) -> str:
    """What the user sees first when they know an earlier list."""
    if since is None:
        return ""
    cards = "".join(_changed_card(change, looks[change.number]) for change in since.changes)
    return f"""<section class="step" id="changes" data-name="Changes">
<h2>What has changed</h2>
<p class="intro">Since the list that you answered. The thing is in the frame.</p>
{cards or "<p>Nothing has changed.</p>"}</section>
"""


def _changed_card(change: Change, look: Look) -> str:
    entry, number = change.entry, change.number
    name = escape(entry.name)
    is_gone = change.what is What.GONE
    heading = str(number) if is_gone else f'<a href="#entry-{number}">{number}</a>'
    version = "gone" if is_gone else fingerprint(entry)
    return f"""<article class="card item" id="change-{number}" data-number="{number}"
data-name="{name}" data-version="{version}" data-change="{change.what}">
{_framed(look, entry, _change_picture(number))}
<div class="words">
<p class="from"><strong class="tag what">{change.what.capitalize()}</strong> {_seen_from(look)}.</p>
<h3>{heading} {name}</h3>
{_difference(change)}
</div>
</article>
"""


def _difference(change: Change) -> str:
    """What the list said before and says now, as far as it differs."""
    before, now = change.before, change.now
    if change.is_only_places:
        return "<p>Only the measured place or size was corrected. The list says the same.</p>"
    if before is None or now is None:
        entry = change.entry
        said = [_action(entry), escape(entry.seen.capitalize()), _count(entry), _note(entry)]
        when = "The list said" if now is None else "The list says"
        return _said(when, said)
    old, new = [], []
    for of in (_name, _part, _action, _clearness, _count, _note):
        if of(before) != of(now):
            old.append(of(before))
            if of is not _name:  # it is in the heading
                new.append(of(now))
    text = _said("Before", old)
    if new:
        text += "\n" + _said("Now", new)
    if before.places != now.places and before.count == now.count:
        text += "\n<p>Its place or size was corrected too.</p>"
    return text


def _said(when: str, said: Iterable[str]) -> str:
    return f'<p class="difference"><b>{when}:</b> {" · ".join(filter(None, said))}</p>'


def _name(entry: Entry) -> str:
    return f"“{escape(entry.name)}”"


def _part(entry: Entry) -> str:
    return entry.region.shown


def _action(entry: Entry) -> str:
    return "Build" if entry.is_built else "Left out"


def _clearness(entry: Entry) -> str:
    return escape(entry.seen.capitalize())


def _count(entry: Entry) -> str:
    return f"{entry.count} of them" if entry.count > 1 else ""


def _note(entry: Entry) -> str:
    return escape(entry.note) or "No note"


def _questions(parts: PartsList, looks: dict[int, Look], since: _Since | None) -> str:
    """What the user has to decide, before everything else."""
    if not looks:
        return ""
    cards = []
    for number, look in looks.items():
        entry = parts.find(number)
        assert entry is not None
        cards.append(_card(entry, look, since))
    return f"""<section class="step" id="decide" data-name="Decide">
<h2>Please decide</h2>
<p class="intro">Each question ends with a recommendation. The thing is in the frame.</p>
{"".join(cards)}</section>
"""


def _framed(look: Look, entry: Entry, picture: str) -> str:
    """The picture of a card, with a frame around each place."""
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
    return f"""<div class="look" style="--w:{width};--h:{height}">
<img src="{picture}" loading="lazy" width="{width}" height="{height}"
alt="The scan: {escape(entry.name)}">
<svg viewBox="0 0 {width} {height}" aria-hidden="true">{"".join(frames)}</svg>
</div>"""


def _seen_from(look: Look) -> str:
    side = look.view.side
    text = f"Seen from {'above' if side is Side.TOP else f'the {side}'}"
    return text + ", without what is in front of it" if look.is_cut else text


def _card(entry: Entry, look: Look, since: _Since | None) -> str:
    seen_from = _seen_from(look)
    if entry.count > 1:
        seen_from += f". There are {entry.count} of them"
    now = "Build" if entry.is_built else '<strong class="tag left-out">Left out</strong>'
    name = escape(entry.name)
    before = since.parts.find(entry.number) if since else None
    version = ""
    if since:
        version = f' data-version="{digest([entry.question])}"'
        if before and before.question and before.question != entry.question:
            version += ' data-change="changed"'
    return f"""<article class="card item" id="question-{entry.number}"
data-number="{entry.number}" data-name="{name}"{version}>
{_framed(look, entry, _question_picture(entry.number))}
<div class="words">
<p class="from">{seen_from}.</p>
<h3><a href="#entry-{entry.number}">{entry.number}</a> {name}</h3>
<p class="question">{escape(entry.question)}</p>
<p class="now">On the list now: {now}</p>
</div>
</article>
"""


def _region(
    region: Region, pictures: Sequence[_Picture], parts: PartsList, since: _Since | None
) -> str:
    version = ""
    if since:
        inside = [entry for entry in parts.entries if entry.region is region]
        version = f' data-version="{fingerprint(*inside)}"'
        if numbers := since.in_region(region):
            version += f' data-changed="{" ".join(map(str, numbers))}"'
    return f"""<section class="step" id="{region}"
data-name="{region.shown}" data-region="{region}"{version}>
<h2>{region.shown}</h2>
{_LEGEND}<div class="gallery">
{"".join(map(_numbered, pictures))}</div>
</section>
"""


def _numbered(picture: _Picture) -> str:
    view = picture.view
    width, height = shown_size(view, LARGE)
    small_width, small_height = shown_size(view, SMALL)
    large, small = (arrange(view, picture.marks, layout) for layout in (LARGE, SMALL))
    numbers = []
    for label, tiny in zip(large, small, strict=True):
        entry, is_hidden = label.mark.entry, label.mark.is_hidden
        name = escape(entry.name) + (", hidden here" if is_hidden else "")
        numbers.append(
            f'<a class="number {_kind(entry)}{" hidden" if is_hidden else ""}'
            f'{" dot" if tiny.is_dot else ""}" '
            f'href="#entry-{entry.number}" title="{name}" aria-label="{entry.number}: {name}" '
            f'style="--x:{label.x / width:.3%};--y:{label.y / height:.3%};--w:{label.width:g}px;'
            f"--sx:{tiny.x / small_width:.3%};--sy:{tiny.y / small_height:.3%};"
            f'--sw:{tiny.width:g}px">{label.text}</a>'
        )
    title = picture.title
    return f"""<figure class="item" id="{picture.id}">
<figcaption>{title}</figcaption>
<div class="frame" tabindex="0" role="group" aria-label="{title}, with numbers">
<div class="picture" style="--w:{width};--h:{height}">
<img src="{_view_picture(view)}" loading="lazy" width="{width}" height="{height}"
alt="The scan: {title}">
<svg class="large" viewBox="0 0 {width} {height}" aria-hidden="true">{_lines(large)}</svg>
<svg class="small" viewBox="0 0 {small_width} {small_height}"
aria-hidden="true">{_lines(small)}</svg>
{chr(10).join(numbers)}
</div>
</div>
</figure>
"""


def _lines(labels: Iterable[Label]) -> str:
    """From each number that had to move to its place."""
    return "".join(
        f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{label.x:.1f}" y2="{label.y:.1f}"/>'
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{label.layout.label_height / 9:.1f}"/>'
        for label in labels
        if label.is_moved
        for x, y in [label.at]
    )


def _list(
    parts: PartsList,
    report: Report,
    regions: dict[Region, list[_Picture]],
    since: _Since | None,
) -> str:
    states = {result.number: result.state for result in report.entries}
    rows = []
    for entry in parts.entries:
        where = []
        for picture in (picture for found in regions.values() for picture in found):
            found = [mark for mark in picture.marks if mark.entry is entry]
            if found:
                hidden = " (hidden)" if all(mark.is_hidden for mark in found) else ""
                where.append(f'<a href="#{picture.id}">{picture.title}</a>{hidden}')
        action = "Build" if entry.is_built else '<strong class="tag left-out">Left out</strong>'
        seen = escape(entry.seen.capitalize())
        if entry.seen is not Seen.SEEN:
            seen = f'<strong class="tag {entry.seen.replace(" ", "-")}">{seen}</strong>'
        change = since.find(entry.number) if since else None
        see = f'<a href="#change-{entry.number}">See what changed</a>' if change else ""
        said = [escape(entry.note), _asked(entry), see]
        version = f' data-version="{fingerprint(entry)}"' if since else ""
        if change:
            version += f' data-change="{change.what}"'
        cells = [
            ("Name", escape(entry.name) if entry.is_built else f"<s>{escape(entry.name)}</s>"),
            ("Region", entry.region.shown),
            ("Count", str(entry.count)),
            ("Action", action),
            ("In the scan", seen),
            ("Check", _state(states[entry.number]) if entry.is_built else "-"),
            ("Note", " ".join(filter(None, said)) or "-"),
            ("Pictures", ", ".join(where)),
        ]
        rows.append(
            f'<tr id="entry-{entry.number}" class="{_kind(entry)}"{version}>'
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
    for is_grey, look in ((False, "colour"), (True, "grey")):
        pictures = "".join(
            f'<figure><img src="{_camera_picture(camera, of, is_grey)}" loading="lazy" '
            f'width="{size[0]}" height="{size[1]}" '
            f'alt="{title}, {name}, in {look}"><figcaption>{name}</figcaption></figure>'
            for of, name in (("scan", "Scan"), ("rebuild", "Rebuild"))
        )
        rows.append(f'<div class="pair" data-look="{look}">{pictures}</div>')
    return (
        f'<article class="item" id="camera-{camera}">\n<h3>{title}</h3>\n'
        f"{chr(10).join(rows)}\n</article>\n"
    )


def _state(state: State) -> str:
    shown = "OK" if state is State.OK else state.capitalize()
    return f'<span class="state {state.replace(" ", "-")}">{shown}</span>'


def _because(reason: str | None) -> str:
    """For a failure: why it may stay, or that nobody has said so yet."""
    return escape(reason) if reason else '<strong class="open">Open: no reason yet</strong>'


def _because_of(result: RegionResult | ThingResult) -> str:
    """The same for a distance, whose reason can say how far it reaches."""
    because = _because(result.reason)
    if result.reason is None or result.reaches is None:
        return because
    reach = f"{result.reaches * 100:g} cm"
    if falls_short(result):
        return (
            f'<strong class="open">Open: the reason reaches only to {reach}</strong><br>{because}'
        )
    return f"{because} (reaches to {reach})"


def _checks(parts: PartsList, report: Report) -> str:
    return "\n".join(
        [
            _short(report),
            _distances(report),
            _things(parts, report),
            _failed_entries(parts, report),
            _thin(parts, report),
            _rooms(report),
            _not_needed(report),
        ]
    )


def _short(report: Report) -> str:
    """What matters, before the tables."""
    left_open = "Nothing in the checks is left open."
    if report.open:
        left_open = f"Failures in the checks without a reason: {report.open}."
    regions = "".join(
        f"<li>{Region(region.region).shown}: "
        f"{'OK' if region.state is State.OK else escape(region.state)}"
        + ("" if region.median is None else f", median {region.median * 100:.1f} cm")
        + "</li>"
        for region in report.regions
    )
    return f'<p class="result">{left_open}</p>\n<ul class="result">{regions}</ul>'


def _distances(report: Report) -> str:
    columns = ["Region", "Result", "Median distance", "Within 2 cm", "Points", "Reason"]
    rows = []
    for region in report.regions:
        median = "-" if region.median is None else f"{region.median * 100:.1f} cm"
        near = "-" if region.near is None else f"{region.near:.0%}"
        reason = _because_of(region) if region.state is State.FAILED else "-"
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
{_folded("Every region", _table(columns, rows))}"""


def _things(parts: PartsList, report: Report) -> str:
    columns = ["Entry", "Thing", "Result", "Median distance", "Within 2 cm", "Points", "Reason"]

    def table(things: Sequence[ThingResult], shown: Sequence[str]) -> str:
        rows = []
        for thing in things:
            cells = [
                _entry_link(parts, thing.entry),
                escape(thing.thing),
                _state(thing.state),
                "-" if thing.median is None else f"{thing.median * 100:.2f} cm",
                "-" if thing.near is None else f"{thing.near:.0%}",
                f"{thing.points:,}",
                _because_of(thing),
            ]
            rows.append(_row(shown, cells[: len(shown)]))
        return _table(shown, rows)

    failed = [thing for thing in report.things if thing.state is State.FAILED]
    right = [thing for thing in report.things if thing.state is State.OK]
    others = [thing for thing in report.things if thing not in failed and thing not in right]
    text = f"""<h3>Distance of each thing</h3>
<p>The same distance, over the points that are nearest to one thing. It passes with a median of at
most 1 cm. The share within {NEAR * 100:g} cm is shown and not judged. Right: {len(right)}.
Failed: {len(failed)}.</p>
"""
    if failed:
        text += _folded(f"Failed: {len(failed)}", table(failed, columns))
    for title, found in (
        ("Right", right),
        (f"Invented or with fewer than {JUDGED_FROM} points, not judged", others),
    ):
        if found:
            text += "\n" + _folded(f"{title}: {len(found)}", table(found, columns[:-1]))
    return text


def _folded(title: str, table: str) -> str:
    return f"<details><summary>{title}</summary>\n{table}\n</details>"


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
        text += _folded(f"Failed: {len(failed)}", _table(columns, failed))
    for title, found in (
        (f"Small ones of fewer than {JUDGED} squares, not judged", small),
        ("Right", right),
        ("On rough shapes, not judged", rough),
    ):
        if found:
            text += "\n" + _folded(f"{title}: {len(found)}", _table(columns[:-1], found))
    return text


def _thin_cells(parts: PartsList, thin: ThinSurface, reason: str | None) -> list[str]:
    name = f"{Region(thin.region).shown}, rough"
    if thin.entry is not None:
        name = _entry_link(parts, thin.entry)
    where = ", ".join(f"{axis} {low:g} to {high:g} m" for axis, (low, high) in thin.reach.items())
    off = f"{thin.off} of {thin.squares}"
    return [name, thin.facing.capitalize(), off, where, _because(reason)]


def _rooms(report: Report) -> str:
    if not report.rooms:
        return ""
    columns = ["Room", "Region", "Result", "Rays that leave", "Where, as x, y, z in metres"]
    rows = []
    for room in report.rooms:
        where = "<br>".join(", ".join(f"{value:.2f}" for value in hole) for hole in room.holes)
        cells = [_title(room.room), Region(room.region).shown, _state(room.state)]
        rows.append(_row(columns, [*cells, f"{room.rays:,}", where or "-"]))
    return f"""<h3>Closed rooms</h3>
<p>From places in each room {RAYS:,} rays go level or upwards. A room passes when fewer than
{HOLE_FROM} of them leave the building past all its parts.</p>
{_table(columns, rows)}"""


def _not_needed(report: Report) -> str:
    if not report.not_needed:
        return ""
    items = "".join(
        f"<li>{escape(', '.join(str(part) for part in reason.subject if part is not None))}: "
        f"{escape(reason.why)}</li>"
        for reason in report.not_needed
    )
    return f"<h3>Reasons that can be removed</h3>\n<p>Nothing fails there.</p>\n<ul>{items}</ul>"
