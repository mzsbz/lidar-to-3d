"""Borders and flowers of light stones in a paving, laid one by one. With NumPy alone.

    nets = borders.nets([Inlay(petal), Inlay(border)], Course(), 0.06, seed, [outline])

Light stones follow the line of their border or flower, row by row from both of its sides, and so do
the first two rows of grey ones beside it. They are set out along the line, and then moved apart
until each has its share of the room. They end where the next stones of the plain begin, which
laying.py lays, so no stone of either is cut.

It happens on small squares, each of which belongs to the stone that is nearest to it. Where three
stones meet is a corner of all three.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cached_property
from itertools import pairwise

import numpy as np

from rebuild.church.kit.laying import Arrays, Course, Pair, plain

_KEPT = 1.55  # stones: so far from a border the plain begins at the nearest
_REACH = 3.0  # stones: so far from a border it begins at the farthest
_GROUPED = 4.2  # stones: inlays that are nearer to each other are laid together
_OVER = 0.25  # of a stone: how far the stones look over the outline of the paving
_CLOSE = 0.5  # of a stone: a border that ends so close to the outline reaches it
_ROUNDS = 5  # how often the stones move
_CRUMB = 0.25  # of a stone: what is smaller goes to its neighbours
# How much longer or thicker than the usual one a stone wants to be, as a share of one, and how far
# it is turned against its row, as an angle. All of them up to so much, or as much less.
_LONGER, _THICKER, _TURNED = 0.17, 0.11, 0.1
_COARSE, _FINE = 6, 10  # squares along a stone, to move it and to cut it
_NEAR = 4  # squares: corners that are nearer to each other become one
_BLOCK = 0.12  # metres: squares are looked at in blocks of this size
_LEVEL = 5_000_000  # pairs of a side and a place that is level with it, worked out at once
_PAIRS = 40_000  # the same for distances, so few that they stay close to the processor


@dataclass(frozen=True)
class Inlay:
    """An area of light stones. Of `worn` of them, 0 to 1, one sees no more that they are light."""

    outline: Sequence[Pair]
    tone: float = 0.5  # 0 dark and ochre to 1 pale
    worn: float = 0.0


@dataclass
class Net:
    """The stones of inlays that lie close to each other, and the grey ones around them."""

    places: np.ndarray  # n x 2: the corners of all stones
    stones: list[list[int]]  # against the clock
    inlay: list[int]  # which one each belongs to; -1 for the grey ones
    rim: list[tuple[int, int]]  # the sides beyond which the plain begins


def nets(
    inlays: Sequence[Inlay],
    course: Course,
    size: float,
    seed: int,
    loops: Sequence[Sequence[Pair]] = (),
) -> list[Net]:
    """Lay the stones of all inlays. Those that are close to each other share a net.

    `loops` are the outline of the paving and its holes, such as a building. A border at the foot
    of a wall ends a little behind the wall, and no grey stones follow there.
    """
    random = np.random.default_rng(seed)
    floor = _Line(loops) if loops else None
    result = []
    for group in _groups(inlays, _GROUPED * size):
        net = _Zone([inlays[i] for i in group], course, size, random, floor).net()
        net.inlay = [group[i] if i >= 0 else -1 for i in net.inlay]
        result.append(net)
    return result


def is_within(starts: np.ndarray, ends: np.ndarray, places: np.ndarray) -> np.ndarray:
    """Whether a line from each place to the right crosses the sides an odd number of times."""
    order = np.argsort(places[:, 1], kind="stable")
    x, y = places[order].T
    first, last = (
        np.searchsorted(y, some(starts[:, 1], ends[:, 1])) for some in (np.minimum, np.maximum)
    )
    crossed = np.zeros(len(places), int)
    # Every place that is level with a side, for some sides at once.
    count = last - first
    total = np.cumsum(count)
    ends_at = np.searchsorted(total, np.arange(_LEVEL, total[-1], _LEVEL))
    for sides in np.split(np.arange(len(starts)), ends_at):
        few = count[sides]
        side = np.repeat(sides, few)
        row = np.arange(len(side)) + np.repeat(first[sides] - np.cumsum(few) + few, few)
        (x0, y0), (x1, y1) = starts[side].T, ends[side].T
        is_right = x[row] < x0 + (y[row] - y0) / (y1 - y0) * (x1 - x0)
        crossed += np.bincount(row[is_right], minlength=len(places))
    result = np.empty(len(places), bool)
    result[order] = crossed % 2 == 1
    return result


def _groups(inlays: Sequence[Inlay], near: float) -> list[list[int]]:
    boxes = [np.array([np.min(i.outline, axis=0) - near, np.max(i.outline, axis=0) + near])
             for i in inlays]  # fmt: skip
    group = list(range(len(inlays)))
    for i, one in enumerate(boxes):
        for j, two in enumerate(boxes[:i]):
            if (one[0] < two[1]).all() and (two[0] < one[1]).all():
                old, new = max(group[i], group[j]), min(group[i], group[j])
                group = [new if g == old else g for g in group]
    return [[i for i, g in enumerate(group) if g == name] for name in sorted(set(group))]


class _Line:
    """Closed lines, and how places lie beside them."""

    def __init__(self, loops: Sequence[Sequence[Pair]]) -> None:
        starts = [np.array(loop, float) for loop in loops]
        self.start = np.concatenate(starts)
        self.end = np.concatenate([np.roll(loop, -1, axis=0) for loop in starts])
        side = self.end - self.start
        self.length = np.maximum(np.hypot(*side.T), 1e-12)
        self.way = side / self.length[:, None]
        self.begin = np.cumsum(self.length) - self.length
        self.turn = np.arctan2(side[:, 1], side[:, 0])

    def _gaps(self, places: np.ndarray, sides: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """How far the places are from the sides, and how far along each side that is."""
        x, y = np.moveaxis(places[..., None, :] - self.start[sides], -1, 0)
        way_x, way_y = np.moveaxis(self.way[sides], -1, 0)
        along = np.clip(x * way_x + y * way_y, 0, self.length[sides])
        return np.hypot(x - along * way_x, y - along * way_y), along

    def depth(self, places: np.ndarray) -> np.ndarray:
        """How far inside each place is, below 0 outside."""
        sides = np.arange(len(self.start))
        few = 1 + _PAIRS // len(sides)
        away = [self._gaps(places[i : i + few], sides)[0].min(axis=1)
                for i in range(0, len(places), few)]  # fmt: skip
        return np.concatenate(away) * np.where(is_within(self.start, self.end, places), 1, -1)

    def beside(
        self, places: np.ndarray, depth: np.ndarray, reach: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """For blocks of places, n x m x 2: how far inside each is, how far along the line, and
        which way the line runs there. The middle of a block has the given `depth`, and no place of
        it is farther than `reach` from the middle."""
        middle = places.mean(axis=1)
        away = self._gaps(middle, np.arange(len(self.start)))[0]
        count = (away <= np.abs(depth)[:, None] + 2 * reach).sum(axis=1).max(initial=1)
        tried = np.argsort(away, axis=1)[:, :count]
        found, along, turn = (np.empty(places.shape[:2]) for _ in range(3))
        few = 1 + _PAIRS // (places.shape[1] * count)
        for first in range(0, len(places), few):
            some = slice(first, first + few)
            sides = tried[some, None]
            gaps, at = self._gaps(places[some], sides)
            best = gaps.argmin(axis=2)[..., None]
            side = np.take_along_axis(np.broadcast_to(sides, gaps.shape), best, 2)[..., 0]
            found[some] = np.take_along_axis(gaps, best, 2)[..., 0]
            along[some] = np.take_along_axis(at, best, 2)[..., 0] + self.begin[side]
            turn[some] = self.turn[side]
        # A block that the line does not cross lies on one side of it.
        is_inside = np.broadcast_to(depth[:, None] > 0, found.shape).copy()
        is_crossed = np.abs(depth) <= reach
        some = places[is_crossed]
        is_inside[is_crossed] = is_within(self.start, self.end, some.reshape(-1, 2)).reshape(
            some.shape[:2]
        )
        return np.where(is_inside, found, -found), along, turn


@dataclass(frozen=True)
class _Stones:
    """Stones before they are cut: where each lies, in which inlay, and how it differs from the
    usual square. No mason finds two that are alike."""

    places: np.ndarray  # n x 2
    areas: np.ndarray  # the number of the inlay, -1 for the grey ones
    forms: np.ndarray  # n x 3: how much longer, how much thicker, in metres; how it is turned

    def some(self, rows: np.ndarray) -> "_Stones":
        return _Stones(self.places[rows], self.areas[rows], self.forms[rows])

    def joined(self, more: "_Stones") -> "_Stones":
        return _Stones(
            np.concatenate([self.places, more.places]),
            np.concatenate([self.areas, more.areas]),
            np.concatenate([self.forms, more.forms]),
        )


class _Zone:
    """The surroundings of some inlays."""

    def __init__(
        self,
        inlays: Sequence[Inlay],
        course: Course,
        size: float,
        random: np.random.Generator,
        floor: _Line | None,
    ) -> None:
        self.course, self.size, self.random, self.floor = course, size, random, floor
        self.lines = [_Line([inlay.outline]) for inlay in inlays]
        corners = np.concatenate([line.start for line in self.lines])
        self.lower = corners.min(axis=0) - 5 * size
        self.upper = corners.max(axis=0) + 5 * size

    def net(self) -> Net:
        coarse = _Squares(self, self.size / _COARSE)
        stones = self._moved(coarse, self._set_out(coarse))
        fine = _Squares(self, self.size / _FINE)
        stones, names = self._shared(fine, stones)
        names = fine.without_crumbs(names, _CRUMB * _FINE**2)
        # Of a splinter all corners would become one.
        is_thin = fine.widths(names, len(stones.areas)) < (_NEAR + 1) * fine.step
        names = fine.shared_out(names, is_thin[names] & (names >= 0))
        names, areas = fine.without_islands(names, stones.areas)
        net, cells = fine.traced(names, areas)
        for turn in range(_ROUNDS):
            lost = np.flatnonzero(_sizes(net) < _CRUMB / 2 * self.size**2).tolist()
            if not lost:
                break
            # Some of its corners became one, so its neighbours get its room.
            is_free = np.zeros(len(names), bool)
            for stone in lost:
                # Of a stone that touches itself only an end is lost.
                far = 1.5 * (turn + 1) if cells.count(cells[stone]) > 1 else _NEAR + 1
                rows = fine.around(net.places[net.stones[stone]], far * fine.step)
                is_free[rows[names[rows] == cells[stone]]] = True
            names = fine.shared_out(names, is_free)
            names, areas = fine.without_islands(names, areas)
            net, cells = fine.traced(names, areas)
        return net

    def _new(self, places: np.ndarray, areas: np.ndarray) -> _Stones:
        most = np.array([_LONGER * self.size, _THICKER * self.size, _TURNED])
        return _Stones(places, areas, self.random.uniform(-most, most, (len(places), 3)))

    def _set_out(self, squares: "_Squares") -> _Stones:
        """The first places of the stones: along the lines, in rows from both sides of them."""
        size = self.size
        rows = np.abs(squares.depth) / size
        row = np.floor(rows)
        is_middle = np.abs(rows - row - 0.5) < 0.5 * squares.step / size
        chosen = np.flatnonzero(is_middle & ((squares.area >= 0) | (row < 2)))
        order = chosen[np.lexsort((squares.way[chosen], row[chosen], squares.area[chosen]))]
        gaps = self.random.uniform(0.75, 1.12, len(order)) * size
        found: list[tuple[float, float]] = []
        areas: list[int] = []
        there: dict[tuple[int, int, int], list[int]] = {}
        last, before = (np.inf, np.inf), None
        least = (0.76 * size) ** 2
        for (x, y), area, at, gap in zip(
            squares.places[order].tolist(), squares.area[order].tolist(), row[order].tolist(),
            gaps.tolist(), strict=True,
        ):  # fmt: skip
            if (area, at) == before and (x - last[0]) ** 2 + (y - last[1]) ** 2 < gap**2:
                continue
            i, j = int(x // size), int(y // size)
            near = [n for a in (-1, 0, 1) for b in (-1, 0, 1)
                    for n in there.get((area, i + a, j + b), ())]  # fmt: skip
            if any((found[n][0] - x) ** 2 + (found[n][1] - y) ** 2 < least for n in near):
                continue
            there.setdefault((area, i, j), []).append(len(found))
            found.append((x, y))
            areas.append(area)
            last, before = (x, y), (area, at)
        return self._new(np.array(found), np.array(areas))

    def _shared(self, squares: "_Squares", stones: _Stones) -> tuple[_Stones, np.ndarray]:
        """The stones, and to which one each square belongs.

        Where none is near, such as between the second row and the plain, new ones are added.
        """
        far = 1.1 * self.size
        names, away = squares.nearest(stones)
        while (bare := np.flatnonzero(away > far)).size:
            block = np.floor(squares.places[bare] / far).astype(int)
            place = np.column_stack([block, squares.area[bare]])
            added: list[int] = []
            for one in bare[np.unique(place, axis=0, return_index=True)[1]].tolist():
                gap = np.hypot(*(squares.places[added] - squares.places[one]).T)
                if not (squares.area[added] == squares.area[one])[gap < 0.76 * self.size].any():
                    added.append(one)
            more = self._new(squares.places[added], squares.area[added])
            new, closer = squares.nearest(more)
            names = np.where(closer < away, new + len(stones.places), names)
            away = np.minimum(away, closer)
            stones = stones.joined(more)
        return stones, names

    def _moved(self, squares: "_Squares", stones: _Stones) -> _Stones:
        """Each stone goes to the middle of what is nearest to it, again and again (Lloyd).

        On the way every area gets as many stones as it has room for: the largest are shared by
        two, and what got too little is taken away.
        """
        usual = _COARSE**2
        for turn in range(_ROUNDS):
            stones, names = self._shared(squares, stones)
            count = np.bincount(names, minlength=len(stones.places))
            total = [np.bincount(names, squares.places[:, axis], len(count)) for axis in (0, 1)]
            middle = np.stack(total, axis=1) / np.maximum(count, 1)[:, None]
            places = np.where(count[:, None] > 0, middle, stones.places)
            stones = replace(stones, places=places)
            if turn in (1, 2):
                is_kept = count > 0.4 * usual
                room = np.bincount(stones.areas + 1, count)
                there = np.bincount(stones.areas[is_kept] + 1, minlength=len(room))
                missing = np.round(room / usual) - there
                order = np.lexsort((-count, stones.areas))
                rank = np.empty(len(order), int)
                rank[order] = np.arange(len(order))
                rank -= np.searchsorted(stones.areas[order], stones.areas)
                is_large = (rank < missing[stones.areas + 1]) & (count > 1.15 * usual)
                half = squares.halves(stones, names)[is_large]
                more = self._new(places[is_large] + half, stones.areas[is_large])
                places[is_large] -= half
                stones = stones.some(is_kept).joined(more)
        return stones


class _Squares:
    """The squares of a zone that get stones laid one by one, row by row from below."""

    def __init__(self, zone: _Zone, step: float) -> None:
        self.step, self.size, self.lower = step, zone.size, zone.lower
        size = zone.size
        # Large blocks first, so that only what lies near a line is looked at closely.
        wide = max(1, round(_BLOCK / step))
        count = np.ceil((zone.upper - zone.lower) / (step * wide)).astype(int)
        blocks = np.stack(np.meshgrid(*map(np.arange, count)), axis=-1).reshape(-1, 2)
        middles = zone.lower + (blocks + 0.5) * step * wide
        reach = step * wide / np.sqrt(2)
        far = _REACH * size
        depths = np.full((len(zone.lines), len(blocks)), -np.inf)
        for line, own in zip(zone.lines, depths, strict=True):
            is_near = np.all(
                (middles > line.start.min(axis=0) - far - reach)
                & (middles < line.start.max(axis=0) + far + reach), axis=1,
            )  # fmt: skip
            own[is_near] = line.depth(middles[is_near])
        is_used = (depths > -far - reach).any(axis=0)
        blocks, middles, depths = blocks[is_used], middles[is_used], depths[:, is_used]
        inside = np.full(len(blocks), np.inf)
        if zone.floor:
            inside = zone.floor.depth(middles)
            is_used = inside > -_OVER * size - reach
            blocks, depths, inside = blocks[is_used], depths[:, is_used], inside[is_used]
        own = np.stack(np.meshgrid(np.arange(wide), np.arange(wide)), axis=-1).reshape(-1, 2)
        cells = blocks[:, None] * wide + own
        places = self.lower + (cells + 0.5) * step
        depth = np.full(places.shape[:2], -np.inf)
        area, way, turn = (np.zeros(depth.shape) for _ in range(3))
        for number, (line, middle) in enumerate(zip(zone.lines, depths, strict=True)):
            rows = np.flatnonzero(middle > -far - reach)
            found = line.beside(places[rows], middle[rows], reach)
            is_better = found[0] > depth[rows]
            for known, new in zip((depth, way, turn, area), (*found, number), strict=True):
                known[rows] = np.where(is_better, new, known[rows])
        floor = np.full(depth.shape, np.inf)
        if zone.floor:
            rows = np.flatnonzero(inside < reach + size)
            floor[rows] = zone.floor.beside(places[rows], inside[rows], reach)[0]
        # What is left between a border and the wall behind it belongs to the border.
        is_light = (depth > 0) | ((depth > -_CLOSE * size) & (floor - depth < _CLOSE * size))
        # The stones of the plain that lie far enough away as a whole stay as they are.
        is_plain = ~is_light & (depth < -0.9 * size)
        beside = np.nonzero(is_plain & (depth > -far))
        across, along = zone.course.at(places[beside]).T
        *names, _, _, _, _, lean = plain(Arrays(), across, along, size)
        numbers = np.stack(names).astype(int)
        numbers -= numbers.min(axis=1, keepdims=True, initial=2**31)
        spans = tuple(numbers.max(axis=1, initial=0) + 1)
        _, stone = np.unique(np.ravel_multi_index(tuple(numbers), spans), return_inverse=True)
        nearest = np.full(len(stone), -np.inf)
        np.maximum.at(nearest, stone, depth[beside])
        is_plain[beside] = nearest[stone] < -_KEPT * size
        # Beside the line the stones look along it, and further away as those of the plain.
        share = np.clip((-depth[beside] / size - 1) / 1.2, 0, 1)
        heading = np.radians(zone.course.heading) - lean
        both = (1 - share) * np.exp(4j * turn[beside]) + share * np.exp(4j * heading)
        turn[beside] = np.angle(both) / 4
        own = np.nonzero(~is_plain & (floor > -_OVER * size))
        self.columns = int(count[0]) * wide + 1  # corners from side to side
        # The lower left corner of each, counted row by row. The squares are sorted by it.
        corner = (cells[own] * (1, self.columns)).sum(axis=1)
        order = np.argsort(corner)
        own = own[0][order], own[1][order]
        self.corner, self.places = corner[order], places[own]
        self.depth, self.way = depth[own], way[own]
        self.area = np.where(is_light, area, -1)[own].astype(int)
        self._turn = np.stack([np.cos(turn[own]), np.sin(turn[own])], axis=1).astype(np.float32)

    def halves(self, stones: _Stones, names: np.ndarray) -> np.ndarray:
        """From the middle of each stone to the middle of its half, along its longer side."""
        x, y = (self.places - stones.places[names]).T
        cos, sin = self._turn.T
        count = np.maximum(np.bincount(names, minlength=len(stones.places)), 1)
        result = []
        for away, way in ((x * cos + y * sin, (cos, sin)), (y * cos - x * sin, (-sin, cos))):
            wide = np.bincount(names, np.abs(away), len(count)) / count
            mean = np.stack([np.bincount(names, part, len(count)) / count for part in way], axis=1)
            result.append((wide, mean * wide[:, None]))
        (long, one), (deep, two) = result
        return np.where((long > deep)[:, None], one, two)

    def nearest(self, stones: _Stones) -> tuple[np.ndarray, np.ndarray]:
        """Which stone each square belongs to, and how far its middle is. Distances are such that
        stones become nearly square. Where none is near it is -1, and infinitely far."""
        sites, block = stones.places, 1.1 * self.size
        longer, thicker, turned = stones.forms.astype(np.float32).T
        own_cos, own_sin = np.cos(turned), np.sin(turned)
        # Sorted into blocks, so that only the stones of nine of them are tried.
        start = self.places.min(axis=0) - block
        count = ((self.places.max(axis=0) - start) // block).astype(int) + 2
        there = np.clip(((sites - start) // block).astype(int), 0, count - 1)
        there = there[:, 1] * count[0] + there[:, 0]
        order = np.argsort(there, kind="stable")
        held = np.bincount(there, minlength=count.prod())
        slot = np.arange(len(sites)) - np.repeat(np.cumsum(held) - held, held)
        table = np.full((count.prod(), held.max()), -1)
        table[there[order], slot] = order
        mine = ((self.places - start) // block).astype(int)
        mine = mine[:, 1] * count[0] + mine[:, 0]
        is_used = np.bincount(mine, minlength=count.prod()) > 0
        used, mine = np.flatnonzero(is_used), (np.cumsum(is_used) - 1)[mine]
        around = [dy * count[0] + dx for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        near = -np.sort(-np.concatenate([table[used + step] for step in around], axis=1), axis=1)
        many = np.maximum((near >= 0).sum(axis=1), 1)
        result, distance = np.full(len(mine), -1), np.full(len(mine), np.inf)
        rows = np.flatnonzero(near[mine, 0] >= 0)
        rows = rows[np.argsort(many[mine[rows]], kind="stable")]
        sites, given = sites.astype(np.float32), self.places.astype(np.float32)
        few = 6000  # at once, so that the numbers stay close to the processor
        for first in range(0, len(rows), few):
            some = rows[first : first + few]
            tried = near[mine[some], : many[mine[some[-1]]]]
            x, y = np.moveaxis(given[some][:, None] - sites[tried], 2, 0)
            cos, sin = self._turn[some].T[..., None]
            x, y = x * cos + y * sin, y * cos - x * sin
            cos, sin = own_cos[tried], own_sin[tried]
            along = np.abs(x * cos + y * sin) - longer[tried]
            off = np.abs(y * cos - x * sin) - thicker[tried]
            away = np.maximum(along, off) + 0.12 * np.minimum(along, off)
            away = np.where(stones.areas[tried] != self.area[some][:, None], away + 1000, away)
            away[tried < 0] = np.inf
            best = away.argmin(axis=1)
            result[some] = tried[np.arange(len(tried)), best]
            distance[some] = away[np.arange(len(tried)), best]
        return result, distance

    # --- from squares to corners

    @cached_property
    def beside(self) -> np.ndarray:
        """The squares to the right of each one, above, to the left and below, 4 x n. -1: none."""
        found = []
        for step in (1, self.columns, -1, -self.columns):
            at = np.minimum(np.searchsorted(self.corner, self.corner + step), len(self.corner) - 1)
            found.append(np.where(self.corner[at] == self.corner + step, at, -1))
        return np.stack(found)

    def around(self, places: np.ndarray, far: float) -> np.ndarray:
        """The squares in a box around some places, up to `far` beside them."""
        lower, upper = places.min(axis=0) - far, places.max(axis=0) + far
        low, high = np.floor((np.array([lower[1], upper[1]]) - self.lower[1]) / self.step)
        first, last = np.searchsorted(self.corner, np.array([low, high + 1]) * self.columns)
        x = self.places[first:last, 0]
        return first + np.flatnonzero((x > lower[0]) & (x < upper[0]))

    def without_crumbs(self, names: np.ndarray, least: float) -> np.ndarray:
        """The names without pieces of fewer squares than `least`. Their neighbours share them."""
        pairs = []
        for there in self.beside[:2]:
            one = np.flatnonzero(there >= 0)
            is_same = names[one] == names[there[one]]
            pairs.append(np.stack([one, there[one]])[:, is_same])
        one, two = np.concatenate(pairs, axis=1)
        # Each square points to an earlier one of its piece, until all point to the first.
        first = np.arange(len(names))
        while len(one):
            low, high = np.minimum(first[one], first[two]), np.maximum(first[one], first[two])
            np.minimum.at(first, high, low)
            while (first[first] != first).any():
                first = first[first]
            is_open = first[one] != first[two]
            one, two = one[is_open], two[is_open]
        return self.shared_out(names, np.bincount(first)[first] < least)

    def widths(self, names: np.ndarray, count: int) -> np.ndarray:
        """How wide each stone is where it is narrow, as if it were a rectangle."""
        rows = np.flatnonzero(names >= 0)
        size = np.maximum(np.bincount(names[rows], minlength=count), 1)
        x, y = (self.places[rows] - self.lower).T

        def mean(values: np.ndarray) -> np.ndarray:
            return np.bincount(names[rows], values, count) / size

        across, up = mean(x * x) - mean(x) ** 2, mean(y * y) - mean(y) ** 2
        both = mean(x * y) - mean(x) * mean(y)
        least = (across + up) / 2 - np.hypot((across - up) / 2, both)
        return np.sqrt(12 * np.maximum(least, 0)) + self.step

    def without_islands(
        self, names: np.ndarray, areas: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """The names and what area each lies in. A stone all around another one becomes two.

        Else the inner one would have no corner, because it touches no third stone.
        """
        beside = np.append(names, -1)[self.beside]
        is_line = beside != names
        here, there = np.broadcast_to(names, beside.shape)[is_line], beside[is_line]
        found, count = np.unique(here * (len(areas) + 1) + there + 1, return_counts=True)
        inner, outer = found // (len(areas) + 1), found % (len(areas) + 1) - 1
        _, first, count = np.unique(inner, return_index=True, return_counts=True)
        names, more = names.copy(), areas.tolist()
        for i in first[count == 1]:
            if inner[i] < 0 or outer[i] < 0:
                continue
            middle = self.places[names == inner[i]].mean(axis=0)
            rows = np.flatnonzero(names == outer[i])
            is_ahead = ((self.places[rows] - middle) * self._turn[rows[0]]).sum(axis=1) > 0
            names[rows[is_ahead]] = len(more)
            more.append(more[outer[i]])
        return names, np.array(more)

    def shared_out(self, names: np.ndarray, is_free: np.ndarray) -> np.ndarray:
        """The names after other stones have taken the free squares. The plain, which is -1, gets
        only what no stone lies beside."""
        before = names
        names = np.append(np.where(is_free, -2, names), -1)  # the last one stands for the plain
        for lowest in (0, -1):
            rows = np.flatnonzero(names == -2)
            while len(rows):
                there = names[self.beside[:, rows]]
                there = np.where(there == before[rows], -2, there).max(axis=0)
                is_found = there >= lowest
                if not is_found.any():
                    break
                names[rows[is_found]] = there[is_found]
                rows = rows[~is_found]
        return np.where(names[:-1] == -2, before, names[:-1])

    def traced(self, names: np.ndarray, areas: np.ndarray) -> tuple[Net, list[int]]:
        """The corners of the stones, and the name of each stone. Neighbours share their corners."""
        names = np.append(names, -1)
        here = names[:-1]
        right, above, left, below = self.beside
        # The lines between squares of two names: the corner where one starts, whether it runs to
        # the right (0) or up (1), and the names to the left and to the right of it.
        lines = []
        for start, way, one, two, counts in (
            (self.corner, 0, here, names[below], True),
            (self.corner, 1, names[left], here, True),
            (self.corner + self.columns, 0, names[above], here, above < 0),
            (self.corner + 1, 1, here, names[right], right < 0),
        ):
            rows = np.flatnonzero((one != two) & counts)
            lines.append(np.stack([start[rows], np.full(len(rows), way), one[rows], two[rows]]))
        start, way, one, two = np.concatenate(lines, axis=1)
        end = start + np.where(way == 0, 1, self.columns)
        corners, compact = np.unique(np.concatenate([start, end]), return_inverse=True)
        start, end = np.split(compact, 2)
        # At each corner for each way: where the line leads, and the names beside it.
        onward, lefts, rights = np.full((3, 4, len(corners)), -1)
        for table, there, back in ((onward, end, start), (lefts, one, two), (rights, two, one)):
            table[way, start] = there
            table[way + 2, end] = back
        code = ((onward >= 0) * np.array([1, 2, 4, 8])[:, None]).sum(axis=0)
        is_node = np.array([value.bit_count() > 2 for value in range(16)])
        nodes = np.flatnonzero(is_node[code]).tolist()
        paths = _paths(nodes, code.tolist(), onward.tolist(), lefts.tolist(), rights.tolist())
        cells = np.stack([corners % self.columns, corners // self.columns], axis=1)
        return _joined(paths, areas, (self.lower + cells * self.step).tolist(), self.step)


type _Path = tuple[list[int], int, int]  # its corners, and the names to its left and right


def _paths(
    nodes: list[int],
    code: list[int],
    onward: list[list[int]],
    lefts: list[list[int]],
    rights: list[list[int]],
) -> list[_Path]:
    """The lines from each corner where three stones meet to the next such corner."""
    follows = {
        (value, way): next((o for o in range(4) if value >> o & 1 and o != (way + 2) % 4), -1)
        for value in range(16) for way in range(4)
    }  # fmt: skip
    ends = set(nodes)
    done: set[tuple[int, int]] = set()
    paths = []
    for node in nodes:
        for way in range(4):
            if not code[node] >> way & 1 or (node, way) in done:
                continue
            at, going = onward[way][node], way
            path = [node, at]
            while at not in ends:
                going = follows[code[at], going]
                at = onward[going][at]
                path.append(at)
            done.add((at, (going + 2) % 4))
            paths.append((path, lefts[way][node], rights[way][node]))
    return paths


def _joined(
    paths: list[_Path], areas: np.ndarray, corners: list[list[float]], step: float
) -> tuple[Net, list[int]]:
    """Straight sides between the corners. Corners that nearly touch become one.

    With the stones it says which name each has."""
    top: dict[int, int] = {}

    def first(corner: int) -> int:
        while corner in top:
            corner = top[corner]
        return corner

    ends = np.array([(path[0], path[-1]) for path, _, _ in paths])
    there = np.array(corners)[ends]
    is_near = ((there[:, 0] - there[:, 1]) ** 2).sum(axis=1) < (_NEAR * step) ** 2
    is_near &= np.array([len(path) for path, _, _ in paths]) < 2 * _NEAR + 1
    for start, end in ends[is_near].tolist():
        one, two = first(start), first(end)
        if one != two:
            top[max(one, two)] = min(one, two)
    number: dict[int, int] = {}
    places: list[Pair] = []
    shared: dict[int, list[int]] = {}
    for corner in sorted({end for path, _, _ in paths for end in (path[0], path[-1])}):
        shared.setdefault(first(corner), []).append(corner)
    for name, some in shared.items():
        number[name] = len(places)
        x, y = zip(*(corners[corner] for corner in some), strict=True)
        places.append((sum(x) / len(x), sum(y) / len(y)))
    sides: dict[int, dict[int, list[list[int]]]] = {}
    rim = []
    for path, one, two in paths:
        start, end = number[first(path[0])], number[first(path[-1])]
        # Beside the plain as exact as the squares, and else as straight as a stone is broken.
        most = step * (1.05 if -1 in (one, two) else 1.5)
        between = [corners[corner] for corner in path[1:-1]]
        bends = _bends([places[start], *((x, y) for x, y in between), places[end]], most)
        if start == end and len(bends) < 2:
            continue
        line = [start, *range(len(places), len(places) + len(bends)), end]
        places += bends
        sides.setdefault(one, {}).setdefault(start, []).append(line)
        sides.setdefault(two, {}).setdefault(end, []).append(line[::-1])
        if -1 in (one, two):
            rim += list(pairwise(line))
    sides.pop(-1, None)
    stones, inlay, names = [], [], []
    for name, own in sorted(sides.items()):
        while own:
            at = min(own)
            loop: list[int] = []
            passed: dict[int, int] = {}
            while at in own:
                passed[at] = len(loop)
                line = own[at].pop()
                if not own[at]:
                    del own[at]
                loop += line[:-1]
                at = line[-1]
                if at in passed:
                    # A stone that touches itself is two.
                    cut = passed[at]
                    if len(loop) - cut > 2:
                        stones.append(loop[cut:])
                        inlay.append(int(areas[name]))
                        names.append(name)
                    loop = loop[:cut]
                    passed = {corner: i for corner, i in passed.items() if i < cut}
    return Net(np.array(places), stones, inlay, rim), names


def _sizes(net: Net) -> np.ndarray:
    """The area of each stone, below 0 where its corners go around with the clock."""
    count = np.array(list(map(len, net.stones)))
    first = np.cumsum(count) - count
    corners = np.concatenate(net.stones)
    following = np.append(corners[1:], 0)
    following[first + count - 1] = corners[first]
    (x0, y0), (x1, y1) = net.places[corners].T, net.places[following].T
    return np.add.reduceat(x0 * y1 - x1 * y0, first) / 2


def _bends(line: list[Pair], most: float) -> list[Pair]:
    """The places between its ends that a straight line would miss by more than `most`."""
    (x0, y0), (x1, y1) = line[0], line[-1]
    dx, dy = x1 - x0, y1 - y0
    length = (dx * dx + dy * dy) ** 0.5
    worst, where = most, 0
    for i in range(1, len(line) - 1):
        x, y = line[i][0] - x0, line[i][1] - y0
        away = abs(x * dy - y * dx) / length if length > 1e-9 else (x * x + y * y) ** 0.5
        if away > worst:
            worst, where = away, i
    if not where:
        return []
    return [*_bends(line[: where + 1], most), line[where], *_bends(line[where:], most)]
