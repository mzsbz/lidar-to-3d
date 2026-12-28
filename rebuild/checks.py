"""Compares a rebuild with the parts list and with the scan."""

import json
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError, explained
from rebuild import drawings, rooms
from rebuild.assembly import FILE, Church
from rebuild.blueprint import Blueprint
from rebuild.box import Box
from rebuild.building import Building, Room
from rebuild.drawings import Light, Shot
from rebuild.parts import MEDIAN, Check, Entry, Facing, PartsList, Reason, Region, Seen
from rebuild.surface import Solid
from rebuild.thin import THIN, Squares, ThinSurface
from rebuild.volumes import Volumes

REPORT, REPORT_OF_ONE = "checks.json", "checks-{}.json"
CHECK_IT = "python -m rebuild check"

JUDGED_FROM = 100  # points of its own from which on a thing is judged
NEAR, SHARE = 0.02, 0.85  # at least this share of its points has to be this near
PLACE = 0.10  # metres by which a thing may be off along each axis
LENGTH = 0.10  # the share of a side's length by which it may differ, if that is more

# Distances are counted in steps of a tenth of a millimetre up to a metre.
_STEP, _STEPS = 0.0001, 10_000

_AXES = (("left", "right"), ("front", "back"), ("bottom", "top"))
_SIDES = ("width", "depth", "height")


class State(StrEnum):
    """What became of something in the checks."""

    OK = "ok"
    FAILED = "failed"
    SMALL = "small"  # a thin surface that is listed and not judged
    FEW = "few points"  # a thing that is listed and not judged
    INVENTED = "invented"  # the same
    ROUGH = "rough"  # in a region that shows its rough shapes
    NOT_BUILT = "not built yet"
    LEFT_OUT = "left out"


@dataclass(frozen=True)
class EntryResult:
    number: int
    state: State
    problems: list[str]
    reason: str | None = None


@dataclass(frozen=True)
class StrayPart:
    """A part whose number is not on the list."""

    part: str
    entry: int


@dataclass(frozen=True)
class RegionResult:
    region: Region
    state: State
    points: int
    median: float | None  # metres
    near: float | None  # the share of the points within 2 cm
    reason: str | None = None
    reaches: float | None = None  # metres: the largest median that the reason excuses


@dataclass(frozen=True)
class ThingResult:
    """The distance of one built thing of an entry, over the points that are nearest to it."""

    entry: int
    thing: str
    state: State
    points: int
    median: float | None  # metres
    near: float | None  # the share of the points within 2 cm. It is shown and not judged
    reason: str | None = None
    reaches: float | None = None  # as for a region


@dataclass(frozen=True)
class ThinResult:
    surface: ThinSurface
    state: State
    reason: str | None = None


@dataclass(frozen=True)
class RoomResult:
    """The light that falls into a closed room."""

    room: str
    region: Region
    state: State
    rays: int  # of those from within the room, how many leave the building
    holes: list[list[float]]  # places through which they do, the largest hole first


def falls_short(result: RegionResult | ThingResult) -> bool:
    """Whether the reason does not reach as far as the median, so that it excuses nothing."""
    if result.reaches is None:
        return False
    return result.median is None or result.median > result.reaches


@dataclass(frozen=True)
class Report:
    entries: list[EntryResult]
    strays: list[StrayPart]
    regions: list[RegionResult]
    thin: list[ThinResult]
    things: list[ThingResult]
    rooms: list[RoomResult]
    not_needed: list[Reason]
    outside: int  # points in no region's zone, and not in the place of a left-out thing
    only: Region | None = None  # the one region that was looked at. None: the whole building

    @property
    def open(self) -> int:
        """How many failures have no reason."""
        measured = [*self.regions, *self.things]
        results = [*self.entries, *self.thin, *measured]
        failed = [r for r in results if r.state is State.FAILED and r.reason is None]
        failed += [r for r in measured if r.state is State.FAILED and falls_short(r)]
        open_rooms = [room for room in self.rooms if room.state is State.FAILED]
        return len(failed) + len(self.strays) + len(open_rooms)

    def write(self, path: Path) -> None:
        with explained(f"{path} could not be written"):
            path.write_text(json.dumps(asdict(self), indent=1) + "\n")

    @classmethod
    def read(cls, path: Path) -> "Report":
        if not path.is_file():
            raise LidarTo3dError(f"{path} does not exist. Make it with: {CHECK_IT}")
        with explained(f"{path} could not be read"):
            saved: dict[str, Any] = json.loads(path.read_text())
        if not saved.keys() >= {"things", "rooms"}:
            raise LidarTo3dError(f"{path} is from an earlier version. Make it with: {CHECK_IT}")

        def made(kind: type, values: dict[str, Any]) -> Any:
            return kind(**values | {"state": State(values["state"])})

        return cls(
            entries=[made(EntryResult, row) for row in saved["entries"]],
            strays=[StrayPart(**row) for row in saved["strays"]],
            regions=[
                made(RegionResult, row | {"region": Region(row["region"])})
                for row in saved["regions"]
            ],
            thin=[
                made(ThinResult, row | {"surface": _thin_surface(row["surface"])})
                for row in saved["thin"]
            ],
            things=[made(ThingResult, row) for row in saved["things"]],
            rooms=[
                made(RoomResult, row | {"region": Region(row["region"])}) for row in saved["rooms"]
            ],
            not_needed=[Reason(**row) for row in saved["not_needed"]],
            outside=saved["outside"],
            only=Region(saved["only"]) if saved.get("only") else None,
        )


def _thin_surface(saved: dict[str, Any]) -> ThinSurface:
    words = {"region": Region(saved["region"]), "facing": Facing(saved["facing"])}
    return ThinSurface(**saved | words)


def examine(
    parts: PartsList,
    volumes: Volumes,
    reasons: Sequence[Reason],
    church: Church,
    cubes: Iterable[np.ndarray],
    only: Region | None = None,
    closed: Sequence[Room] = (),
) -> Report:
    """Run every check but the pictures. `cubes` are the scan's points, some at a time, and `closed`
    the rooms into which no light may fall.

    With `only` the report is about one region, and `cubes` need no points but those near it. The
    distance still goes to the whole church.
    """
    if only is not None:
        reasons = [reason for reason in reasons if _is_about(reason, only, parts)]
    squares = Squares(church)
    distances = {region: np.zeros(_STEPS + 1, np.int64) for region in Region}
    near = dict.fromkeys(Region, 0)
    things = _Things(parts, church)
    outside = 0
    for points in cubes:
        counts = np.ones(len(points), dtype=bool)
        for place in parts.left_out:
            counts &= ~place.holds(points)
        in_region = {
            region: counts & np.any([zone.holds(points) for zone in volumes.zones[region]], axis=0)
            for region in Region
        }
        in_any = np.any(list(in_region.values()), axis=0)
        outside += int(np.count_nonzero(counts & ~in_any))
        if not in_any.any():
            continue
        points = points[in_any]
        found = squares.solid.nearest(points)
        squares.add(points, found)
        steps = np.minimum(found[2] / _STEP, _STEPS).astype(np.int64)
        things.add(church.measured.part_of[found[1]], steps, found[2] <= NEAR)
        for region, inside in in_region.items():
            inside = inside[in_any]
            distances[region] += np.bincount(steps[inside], minlength=_STEPS + 1)
            near[region] += int(np.count_nonzero(found[2][inside] <= NEAR))

    why = {reason.subject: reason for reason in reasons}
    used = set()

    def find(*subject: Any) -> Reason | None:
        reason = why.get(subject)  # pyright: ignore[reportArgumentType]
        if reason is not None:
            used.add(subject)
        return reason

    def explain(*subject: Any) -> str | None:
        reason = find(*subject)
        return reason.why if reason else None

    entries, strays = _tick_off(parts, church, squares.most_points(), explain)
    regions = []
    for region in Region:
        state, median, share = _judge(region in church.rough, distances[region], near[region])
        reason = find(Check.DISTANCE, None, region, None) if state is State.FAILED else None
        points = int(distances[region].sum())
        regions.append(RegionResult(region, state, points, median, share, *_excuse(reason)))
    thin = []
    for surface in squares.surfaces():
        reason = None
        if surface.entry is None:
            state = State.ROUGH
        elif surface.is_small:
            state = State.SMALL
        elif surface.is_wrong:
            state = State.FAILED
            reason = explain(Check.THIN_SURFACE, surface.entry, None, surface.facing)
        else:
            state = State.OK
        thin.append(ThinResult(surface, state, reason))
    of_things = things.results(find)
    closed = [room for room in closed if only in (None, room.region)]
    of_rooms = _look_for_holes(closed, church)
    not_needed = [reason for subject, reason in why.items() if subject not in used]
    if only is not None:
        numbers = {entry.number for entry in parts.entries if entry.region is only}
        own = {part.name for part in church.parts if part.region == only}
        entries = [entry for entry in entries if entry.number in numbers]
        strays = [stray for stray in strays if stray.part in own]
        regions = [found for found in regions if found.region is only]
        thin = [found for found in thin if found.surface.region is only]
        of_things = [found for found in of_things if found.entry in numbers]
        outside = 0  # nobody read the points far from the region
    return Report(entries, strays, regions, thin, of_things, of_rooms, not_needed, outside, only)


def _look_for_holes(closed: Sequence[Room], church: Church) -> list[RoomResult]:
    """Nobody can give a reason for a hole, because the scan says nothing about it."""
    if not closed:
        return []
    solid, result = Solid(church.surface), []
    for room in closed:
        rays, holes = rooms.leaving(room, solid)
        state = State.FAILED if rays >= rooms.HOLE_FROM else State.OK
        if room.region in church.rough:
            state = State.ROUGH
        result.append(RoomResult(room.name, room.region, state, rays, holes))
    return result


def _is_about(reason: Reason, region: Region, parts: PartsList) -> bool:
    if reason.entry is None:
        return reason.region is region
    entry = parts.find(reason.entry)
    return entry is not None and entry.region is region


def _judge(
    is_rough: bool, distances: np.ndarray, near: int
) -> tuple[State, float | None, float | None]:
    """The state of a region, its median distance and the share of its points that are near."""
    median, share = _measured(distances, near)
    if median is None or share is None:
        # Nothing to compare a region with is no success.
        return State.ROUGH if is_rough else State.FAILED, None, None
    if is_rough:
        return State.ROUGH, median, share
    is_good = median <= MEDIAN and share >= SHARE
    return State.OK if is_good else State.FAILED, median, share


def _excuse(reason: Reason | None) -> tuple[str | None, float | None]:
    """What a result says about its reason: why, and how far it reaches."""
    return (reason.why, reason.reaches) if reason else (None, None)


def _measured(distances: np.ndarray, near: int) -> tuple[float | None, float | None]:
    """The median and the share of near points, from how many points there are at each step."""
    count = int(distances.sum())
    if not count:
        return None, None
    step = int(np.searchsorted(np.cumsum(distances), (count + 1) // 2))
    return (step + 0.5) * _STEP, near / count


class _Things:
    """Counts, for each built thing on the list, the points to which it is nearest.

    The points of a region are too many for a small thing to show among them. A left-out thing that
    was built and a number that the list does not know fail in the parts list already.
    """

    def __init__(self, parts: PartsList, church: Church) -> None:
        listed = {entry.number: entry for entry in parts.entries if entry.is_built}
        names = [
            (part.entry, part.thing)
            if part.entry is not None and part.entry in listed and part.thing is not None
            else None
            for part in church.parts
        ]
        self._names = sorted({name for name in names if name is not None})
        self._entries = [listed[number] for number, _ in self._names]
        rows = {name: i for i, name in enumerate(self._names)}
        # For each part the row of its thing, or -1.
        self._row = np.array([-1 if name is None else rows[name] for name in names])
        self._distances = np.zeros((len(self._names), _STEPS + 1), np.int64)
        self._near = np.zeros(len(self._names), np.int64)

    def add(self, part: np.ndarray, steps: np.ndarray, is_near: np.ndarray) -> None:
        """For each point the part that is nearest, how far away it is, and whether that is near."""
        row = self._row[part]
        is_listed = row >= 0
        np.add.at(self._distances, (row[is_listed], steps[is_listed]), 1)
        np.add.at(self._near, row[is_listed & is_near], 1)

    def results(self, find: Any) -> list[ThingResult]:
        result = []
        for i, ((number, thing), entry) in enumerate(zip(self._names, self._entries, strict=True)):
            points = int(self._distances[i].sum())
            median, share = _measured(self._distances[i], int(self._near[i]))
            reason = None
            if entry.seen is Seen.INVENTED:
                state = State.INVENTED
            elif median is None or points < JUDGED_FROM:
                state = State.FEW
            elif median <= MEDIAN:
                state = State.OK
            else:
                state = State.FAILED
                reason = find(Check.DISTANCE, number, None, None)
            result.append(
                ThingResult(number, thing, state, points, median, share, *_excuse(reason))
            )
        return result


# --- the parts list


def _tick_off(
    parts: PartsList, church: Church, most_points: dict[int, int], explain: Any
) -> tuple[list[EntryResult], list[StrayPart]]:
    things = _things(church)
    results = []
    for entry in parts.entries:
        found = things.pop(entry.number, {})
        if not entry.is_built:
            state = State.LEFT_OUT
            problems = [f"'{name}' was built, and the list leaves it out" for name in found]
        elif not found and entry.region in church.rough:
            state, problems = State.NOT_BUILT, []
        else:
            state = State.OK
            problems = _compare(entry, found)
            most = most_points.get(entry.number, 0)
            if found and entry.seen == "seen" and most < THIN:
                problems.append(
                    f"the list calls it 'seen', but the scan hardly shows it: no square of 20 cm "
                    f"has {THIN} points, and the best has {most}"
                )
        reason = None
        if problems:
            state = State.FAILED
            reason = explain(Check.PARTS_LIST, entry.number, None, None)
        results.append(EntryResult(entry.number, state, problems, reason))
    strays = [StrayPart(name, number) for number, found in things.items() for name in found]
    return results, strays


def _things(church: Church) -> dict[int, dict[str, Box | None]]:
    """For each number the things that carry it, and the box around each. None: it has no faces."""
    lower = np.full((len(church.parts), 3), np.inf)
    upper = -lower
    corners = church.surface.corners
    np.minimum.at(lower, church.part_of, corners.min(axis=1))
    np.maximum.at(upper, church.part_of, corners.max(axis=1))
    members: dict[tuple[int, str], list[int]] = {}
    for i, part in enumerate(church.parts):
        if part.entry is not None and part.thing is not None:
            members.setdefault((part.entry, part.thing), []).append(i)
    result: dict[int, dict[str, Box | None]] = {}
    for (entry, thing), numbers in members.items():
        ends = lower[numbers].min(axis=0), upper[numbers].max(axis=0)
        box = Box.of([*ends[0], *ends[1]]) if np.isfinite(ends).all() else None
        result.setdefault(entry, {})[thing] = box
    return result


def _compare(entry: Entry, things: dict[str, Box | None]) -> list[str]:
    """What is wrong with the things of an entry, given its places."""
    boxes = {name: box for name, box in things.items() if box is not None}
    names = list(boxes)
    apart = [[_apart(entry, place, boxes[name]) for name in names] for place in entry.places]
    match = _match(
        [[not problems for problems in row] for row in apart],
        [[float(np.linalg.norm(place.middle - boxes[n].middle)) for n in names]
         for place in entry.places],
    )  # fmt: skip
    result = []
    for i, place in enumerate(entry.places):
        x, y, z = place.middle
        where = f"at {x:.2f}, {y:.2f}, {z:.2f}"
        if entry.count > 1:
            where = f"for place {i + 1} of {entry.count}, {where}"
        if i not in match:
            result.append(f"missing: nothing was built {where}")
        elif apart[i][match[i]]:
            problems = ", ".join(apart[i][match[i]])
            result.append(f"misplaced: '{names[match[i]]}' {where}: {problems}")
    for j, name in enumerate(names):
        if j not in match.values():
            result.append(f"too many: '{name}' has no place on the list, which has {entry.count}")
    result += [f"'{name}' has no faces" for name, box in things.items() if box is None]
    return result


def _apart(entry: Entry, place: Box, thing: Box) -> list[str]:
    """How a thing differs from its place by more than is allowed."""
    allowed = entry.within or PLACE
    slack = 1e-6  # for a difference that is exactly as large as allowed
    result = []
    for off, (lower, upper) in zip(thing.middle - place.middle, _AXES, strict=True):
        if abs(off) > allowed + slack:
            result.append(f"{abs(off):.2f} m too far to the {upper if off > 0 else lower}")
    for side, is_now, should_be in zip(_SIDES, thing.size, place.size, strict=True):
        if abs(is_now - should_be) > max(allowed, LENGTH * should_be) + slack:
            result.append(f"its {side} is {is_now:.2f} m instead of {should_be:.2f} m")
    return result


def _match(fits: list[list[bool]], distance: list[list[float]]) -> dict[int, int]:
    """Which thing belongs to which place: as many as possible that fit, then the nearest."""
    owner: dict[int, int] = {}  # the place of each thing

    def give(place: int, tried: set[int]) -> bool:
        for thing in sorted(range(len(fits[place])), key=lambda t: distance[place][t]):
            if fits[place][thing] and thing not in tried:
                tried.add(thing)
                if thing not in owner or give(owner[thing], tried):
                    owner[thing] = place
                    return True
        return False

    for place in range(len(fits)):
        give(place, set())
    result = {place: thing for thing, place in owner.items()}
    pairs = [(d, place, thing) for place, row in enumerate(distance) for thing, d in enumerate(row)]
    for _, place, thing in sorted(pairs):
        if place not in result and thing not in result.values():
            result[place] = thing
    return result


# --- the pictures


@dataclass(frozen=True)
class Pictures:
    """The pictures of the scan and of the rebuild from the same fixed cameras."""

    out: Path

    def path(self, of: str, camera: str, is_grey: bool) -> Path:
        """`of` is `scan` or `rebuild`."""
        return self.out / "pictures" / of / f"{camera}-{'grey' if is_grey else 'colour'}.png"

    @property
    def record(self) -> Path:
        """What the scan's pictures were made from."""
        return self.out / "pictures" / "scan" / "made-from.json"

    def draw(self, building: Building, blueprint: Blueprint) -> int:
        """Draw them all, but the scan's only when they changed. Returns how many of those."""
        cameras = {camera.name: camera.record() for camera in building.cameras}
        made_from = {"blueprint": blueprint.read_stamp(), "cameras": cameras}
        before = json.loads(self.record.read_text()) if self.record.is_file() else {}
        if before.get("blueprint") != made_from["blueprint"]:
            before = {"cameras": {}}
        scan = []
        rebuild = []
        for camera in building.cameras:
            colour, grey = (self.path("scan", camera.name, is_grey) for is_grey in (False, True))
            is_there = colour.is_file() and grey.is_file()
            if before["cameras"].get(camera.name) != cameras[camera.name] or not is_there:
                scan += [Shot(camera, Light.NONE, colour), Shot(camera, Light.GREY, grey)]
            colour, grey = (self.path("rebuild", camera.name, is_grey) for is_grey in (False, True))
            rebuild += [Shot(camera, Light.SOFT, colour), Shot(camera, Light.GREY, grey)]
        if scan:
            self.record.unlink(missing_ok=True)
            drawings.render(blueprint.scan_file, scan)
        if rebuild:
            drawings.render(self.out / FILE, rebuild)
            with explained(f"{self.record} could not be written"):
                self.record.write_text(json.dumps(made_from, indent=1) + "\n")
        return len(scan)


def summary(report: Report, parts: PartsList) -> list[str]:
    """The report in lines for a terminal: failures first said in full, the rest as counts."""
    result = []
    if report.only is not None:
        result += [
            f"Only the region '{report.only}' was checked, and the check of the whole church "
            "decides. The two can count a few squares differently where regions meet."
        ]
    result.append("Regions, by the distance from the scan's points to the nearest surface:")
    for region in report.regions:
        measured = "no points of the scan"
        if region.median is not None and region.near is not None:
            measured = (
                f"median {region.median * 100:.1f} cm, {region.near:.0%} within 2 cm, "
                f"{region.points:,} points"
            )
        result.append(f"  {region.region}: {_said_of(region)}: {measured}")
    result.append("Things, by the same distance from the points that are nearest to each:")
    for state in (State.OK, State.FEW, State.INVENTED):
        count = sum(thing.state is state for thing in report.things)
        result.append(f"  {state}: {count}")
    for thing in report.things:
        if thing.state is State.FAILED and thing.median is not None and thing.near is not None:
            result.append(
                f"  {_named(parts, thing.entry)}, '{thing.thing}': "
                f"{_said_of(thing)}: median {thing.median * 100:.2f} cm, "
                f"{thing.near:.0%} within 2 cm, {thing.points:,} points"
            )
    result.append("Parts list:")
    for state in (State.OK, State.NOT_BUILT, State.LEFT_OUT):
        count = sum(entry.state is state for entry in report.entries)
        result.append(f"  {state}: {count}")
    for entry in report.entries:
        if entry.state is State.FAILED:
            result.append(f"  {_named(parts, entry.number)}: {_said(entry.state, entry.reason)}")
            result += [f"    {problem}" for problem in entry.problems]
    for stray in report.strays:
        result.append(f"  '{stray.part}': failed: the list has no entry {stray.entry}")
    result.append("Thinly scanned surfaces, the largest first:")
    for state in (State.OK, State.SMALL, State.ROUGH):
        count = sum(thin.state is state for thin in report.thin)
        result.append(f"  {state}: {count}")
    for thin in report.thin:
        found = thin.surface
        if thin.state is State.FAILED and found.entry is not None:
            where = ", ".join(f"{a} {low:g} to {high:g}" for a, (low, high) in found.reach.items())
            result.append(
                f"  {_named(parts, found.entry)}, facing {found.facing}: "
                f"{_said(thin.state, thin.reason)}: {found.off} of {found.squares} squares are "
                f"more than 3 cm off, {where}"
            )
    if report.rooms:
        result.append("Closed rooms, by the light that falls in past all parts:")
    for room in report.rooms:
        found = "closed"
        if room.rays:
            where = " and ".join(", ".join(f"{value:.2f}" for value in hole) for hole in room.holes)
            found = f"{room.rays:,} of {rooms.RAYS:,} rays leave through {where}"
            if room.rays < rooms.HOLE_FROM:
                found += ", too few for a hole"
        result.append(f"  {room.room}: {room.state}: {found}")
    for reason in report.not_needed:
        subject = ", ".join(str(part) for part in reason.subject if part is not None)
        result.append(f"The reason for '{subject}' can be removed: nothing fails there.")
    if report.outside:
        result.append(f"{report.outside:,} points are in no region's zone and were not used.")
    result.append(
        f"{report.open} failures have no reason." if report.open else "Nothing is left open."
    )
    return result


def _named(parts: PartsList, number: int) -> str:
    entry = parts.find(number)
    return f"{number} {entry.name}" if entry else str(number)


def _said(state: State, reason: str | None) -> str:
    return f"{state}, with the reason: {reason}" if reason else str(state)


def _said_of(result: RegionResult | ThingResult) -> str:
    """The same for a distance, whose reason can say how far it reaches."""
    if result.reason is None or result.reaches is None:
        return _said(result.state, result.reason)
    reach = f"{result.reaches * 100:g} cm"
    if falls_short(result):
        return f"{result.state}, and the reason reaches only to {reach}: {result.reason}"
    return f"{result.state}, with the reason, which reaches to {reach}: {result.reason}"
