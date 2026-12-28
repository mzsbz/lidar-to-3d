"""What runs along a wall and is uneven all the way: cornices, low walls, covers. NumPy alone.

Its section was measured at some places, each with the same corners. The numbers of a run are in
millimetres, and only the places along it in metres. *Out* is the distance from the middle of the
church: along x on both long sides, along y at the back.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from lidar_to_3d import LidarTo3dError
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

type Point = tuple[float, float]

_CLEAR = 0.01  # metres between a mitre and the section beside it
_APART = 0.002  # and between two sections where both give way to it
_HIDDEN = 200  # millimetres behind its lip a low wall is solid
_SINKS = 0.013  # metres by which the top of a pier ends below that of the wall, at its inner end


@dataclass(frozen=True)
class Run:
    """The section of something that runs along a wall, and how its corners move.

    `pieces` are its outline at one place, out and up, from the lower edge to the lip. Each piece
    begins with a corner, and the last one is the last corner. `rows` are the places where these
    corners were measured: how far along, then out and up of each corner. Between two corners that
    moved apart a piece is stretched, and between two places the corners go straight.
    """

    pieces: Sequence[Sequence[Point]]
    rows: Sequence[Sequence[float]]

    def __len__(self) -> int:
        """How many points its outline has."""
        return sum(len(piece) for piece in self.pieces)

    def __post_init__(self) -> None:
        for row in self.rows:
            if len(row) != 1 + 2 * len(self.pieces):
                raise LidarTo3dError(
                    f"a run has {len(self.pieces)} pieces, but a row of {len(row)} numbers"
                )

    @property
    def shares(self) -> list[np.ndarray]:
        """Where the points of each piece lie on the way to the next corner, from 0 to 1."""
        result = []
        for piece, following in pairwise(self.pieces):
            way = np.array([*piece, following[0]], float)
            lengths = np.append(0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1)))
            result.append(lengths[:-1] / lengths[-1])
        return result

    def part(self, first: int, last: int) -> "Run":
        """Only what lies between two of its corners, so that two bodies can share one table."""
        pieces = [*self.pieces[first:last], self.pieces[last][:1]]
        return Run(pieces, [[row[0], *row[1 + 2 * first : 3 + 2 * last]] for row in self.rows])

    def corners(self, at: Sequence[float]) -> np.ndarray:
        """Out and up of each corner at places along the wall, in metres."""
        rows = np.array(self.rows, float)
        columns = [np.interp(at, rows[:, 0], column) for column in rows[:, 1:].T]
        return np.stack(columns, axis=1).reshape(len(at), -1, 2) / 1000

    def sections(
        self, at: Sequence[float], shares: Sequence[np.ndarray] | None = None
    ) -> np.ndarray:
        """The outline at places along the wall, in metres: places x points x out and up.

        `shares` are where the points of each piece have to lie, by default its own.
        """
        corners = self.corners(at)
        points = []
        for i, share in enumerate(self.shares if shares is None else shares):
            piece = np.array([*self.pieces[i], self.pieces[i + 1][0]], float) / 1000
            own = np.append(self.shares[i], 1)
            shape = np.stack([np.interp(share, own, column) for column in piece.T], axis=1)
            first, last = corners[:, i] - piece[0], corners[:, i + 1] - piece[-1]
            t = share[None, :, None]
            points.append(shape + first[:, None] * (1 - t) + last[:, None] * t)
        return np.concatenate([*points, corners[:, -1:]], axis=1)


@dataclass(frozen=True)
class Edge:
    """A run on one side of the church, and how its body goes on where the ground does not see it.

    `top` leads on from its last corner, and `foot` back to its first one. Both are how far
    inwards and up each point is, counted from that corner. A top that is uneven too is a `Run`
    itself, whose numbers are counted like that.
    """

    side: Side
    run: Run
    top: Sequence[Point] | Run = ()
    foot: Sequence[Point] = ()

    def sections(self, at: Sequence[float], shares: Sequence[np.ndarray]) -> np.ndarray:
        run = self.run.sections(at, shares)
        parts = [run]
        for points, corner in ((self.top, run[:, -1:]), (self.foot, run[:, :1])):
            if isinstance(points, Run):
                parts.append(corner + points.sections(at) * (-1, 1))
            elif points:
                parts.append(corner + np.array(points, float) * (-0.001, 0.001))
        return np.concatenate(parts, axis=1)

    @property
    def way(self) -> np.ndarray:
        """Along the wall, to the right or to the back."""
        return np.abs(self.side.right)

    def bent(self, along: np.ndarray, shares: Sequence[np.ndarray]) -> np.ndarray:
        """Rings in the church whose points do not all lie at one place along the wall."""
        count = along.shape[1]
        points = np.arange(along.size)
        sections = self.sections(along.ravel().tolist(), shares)[points, points % count]
        ring = sections.reshape(-1, count, 2)
        out, up = ring[..., :1], ring[..., 1:]
        return along[..., None] * self.way + out * self.side.outwards + up * self.side.up

    def rings(self, at: Sequence[float], sections: np.ndarray) -> np.ndarray:
        """The same points in the church."""
        out, up = sections[..., :1], sections[..., 1:]
        along = np.array(at, float)[:, None, None]
        return along * self.way + out * self.side.outwards + up * self.side.up


def places(
    run: Run, start: float, end: float, every: float = 0.5, also: Sequence[float] = ()
) -> list[float]:
    """Those of a run's table between two ends, with more where they are far apart. `also` has other
    places that something needs, such as those in the table of its top."""
    low, high = sorted((start, end))
    wanted = {*(row[0] for row in run.rows), *also}
    own = [low, *sorted(place for place in wanted if low < place < high), high]
    result = [low]
    for a, b in pairwise(own):
        result += np.linspace(a, b, max(1, round((b - a) / every)) + 1)[1:].tolist()
    return result if start < end else result[::-1]


def bodies(name: str, edges: Sequence[Edge], at: Sequence[Sequence[float]]) -> list[Shape]:
    """A body for each side, with a mitre where one side follows the other.

    `at` are for each side the places of its sections, on the way around the church. A place beyond
    a mitre is left out. A mitre slants, so a section near to it gives way: its points stop just
    before the mitre, and each has the height that the run has where it stops.
    """
    if len({(len(e.run.pieces), len(e.top), len(e.foot)) for e in edges}) > 1:
        raise LidarTo3dError(f"the sides of the shape '{name}' do not have as many corners")
    shares = shares_of(edges)
    mitres = []
    for (a, before), (b, after) in pairwise(zip(edges, at, strict=True)):
        first, second = a.sections(before[-1:], shares)[0], b.sections(after[:1], shares)[0]
        out = first[:, :1] * a.side.outwards + second[:, :1] * b.side.outwards
        mitres.append(out + (first[:, 1:] + second[:, 1:]) / 2 * a.side.up)
    result = []
    for i, (edge, wanted) in enumerate(zip(edges, at, strict=True)):
        before, after = mitres[i - 1 : i] if i else [], mitres[i : i + 1]
        sense = 1 if wanted[-1] > wanted[0] else -1
        places = sense * np.array(wanted, float)
        starts, ends = ([sense * ring @ edge.way for ring in rings] for rings in (before, after))
        for ring in starts:
            places = places[places > ring.min() + _CLEAR]
        for ring in ends:
            places = places[places < ring.max() - _CLEAR]
        # Each section keeps its own small distance, so that those that give way do not touch.
        order = np.arange(len(places))[:, None]
        along = np.repeat(places[:, None], len(edge.sections([0.0], shares)[0]), axis=1)
        for ring in starts:
            along = np.maximum(along, ring + _APART * (order + 1))
        for ring in ends:
            along = np.minimum(along, ring - _APART * (len(places) - order))
        stops = np.stack([*starts, *along, *ends])
        if (stops[1:] <= stops[:-1]).any():
            raise LidarTo3dError(f"a side of the shape '{name}' is too short for its mitres")
        result.append(lofted(name, [*before, *edge.bent(sense * along, shares), *after]))
    return result


def turned(
    shape: Shape, count: int, side: Side, corner: float, wall: float, depth: float
) -> tuple[Shape, Shape]:
    """A body from `bodies` whose last end is a mitre, and what leads from there into the wall.

    So a moulding ends that does not run up to anything. `count` is how many points its outline
    has, and `corner` where along the wall it turns, at the face of the wall. That face and the end
    inside of it are `wall` and `depth`, as far out from the middle of the church as the runs.
    """
    way = np.abs(side.right)
    rings = np.array(shape.vertices, float).reshape(-1, count, 3)
    before, last = rings[-2], rings[-1]
    sense = np.sign(((last - before) @ way).sum())
    # Each point goes on, or back, on its own line until it is as far beyond the corner as it
    # stands out of the wall.
    beyond, step = (points @ (sense * way - side.outwards) for points in (last, last - before))
    share = (sense * corner - wall - beyond) / step
    end = last + share[:, None] * (last - before)
    inside = end + (depth - end @ side.outwards)[:, None] * side.outwards
    first = Shape(shape.name, np.concatenate([*rings[:-1], end]), shape.faces)
    return first, lofted(shape.name, [end, inside])


def starts(edges: Sequence[Edge]) -> list[int]:
    """Which point of the outline of such bodies each corner is, then the first one of their top and
    of their foot, and how many points there are."""
    lengths = [len(each) for each in shares_of(edges)]
    corners = np.cumsum([0, *lengths]).tolist()
    top = corners[-1] + 1
    foot = top + len(edges[0].top)
    return [*corners, top, foot, foot + len(edges[0].foot)]


def pier(name: str, edge: Edge, start: float, end: float, proud: float, deep: float = 100) -> Shape:
    """A piece that stands out of a low wall, from one place to the other, in metres.

    It goes from the last point of the wall's `foot` to its lip. Its sides wear the same moulding.
    `proud` is how far it stands out, and `deep` how far it goes into the wall, in millimetres.
    """
    (section,) = edge.sections([(start + end) / 2], edge.run.shares)
    count = len(section) - len(edge.top) - len(edge.foot)
    wall = section[0, 0]
    points = [section[-1], *section[:count]]
    points.append(points[-1] + (0, 0.003))  # over the top of the wall
    rings = []
    for out, up in points:
        over = max(0.0, out - wall)
        inner, outer = wall - deep / 1000, out + proud / 1000
        ring = [(start - over, inner), (start - over, outer), (end + over, outer)]
        ring.append((end + over, inner))
        at, flat = [place for place, _ in ring], [(o, up) for _, o in ring]
        rings.append(edge.rings(at, np.array(flat)[:, None])[:, 0])
    if edge.top:
        # Its top falls inwards, so that it ends in that of the wall and not over it.
        lip = section[count - 1]
        behind, below = (lip - section[count : count + len(edge.top)]).T
        there = np.interp(lip[0] - wall + deep / 1000, behind, below)
        rings[-1][[0, 3], 2] -= max(0.0, there) + _SINKS
    return lofted(name, rings)


def pier_behind(
    name: str, edge: Edge, start: float, end: float, inwards: Sequence[float], down: Sequence[float]
) -> Shape:
    """The inner side of such a pier, which stands out of the wall towards the roof.

    `inwards` is how far behind the lip it stands at its top and at its foot, and `down` how far
    below the lip these are, all in millimetres. Its top hides below the inner lip of the wall.
    """
    ((out, up),) = edge.run.corners([(start + end) / 2])[:, -1]
    rings = []
    for behind, below in zip(inwards, down, strict=True):
        ring = [(start, _HIDDEN), (start, behind), (end, behind), (end, _HIDDEN)]
        points = np.array([(out - inner / 1000, up - below / 1000) for _, inner in ring])
        rings.append(edge.rings([place for place, _ in ring], points[:, None])[:, 0])
    return lofted(name, rings)


def block(
    name: str,
    plan: tuple[float, float, float, float],
    levels: Sequence[Point],
    hollow: Point | None = None,
) -> Shape:
    """A pillar over x0, y0, x1, y1. `levels` are how much wider it is on each side, and how high,
    in millimetres, from its foot to its top.

    One that stands where two low walls meet, at the back of a roof, has a `hollow` corner: from
    this place on, towards the middle of the church and the front, it is cut out. Then it is not
    wider on the side towards the middle, where the wall at the back goes on.
    """
    x0, y0, x1, y1 = plan
    rings = []
    for out, up in np.array(levels, float) / 1000:
        front, back, before, beyond = y0 - out, y1 + out, x0 - out, x1 + out
        if hollow is None:
            corners = [(before, front), (beyond, front), (beyond, back), (before, back)]
        else:
            x, y = hollow
            if x > 0:
                corners = [(x, front), (beyond, front), (beyond, back), (x0, back), (x0, y), (x, y)]
            else:
                corners = [(before, front), (x, front), (x, y), (x1, y), (x1, back), (before, back)]
        rings.append(np.array([(*corner, up) for corner in corners]))
    return lofted(name, rings)


def shares_of(edges: Sequence[Edge]) -> list[np.ndarray]:
    """Where the outlines of such bodies have their points, for each piece of their runs."""
    return [_together(each) for each in zip(*(e.run.shares for e in edges), strict=True)]


def _together(shares: Sequence[np.ndarray]) -> np.ndarray:
    """The places of all, so that several outlines get equally many points and keep their own."""
    every = np.unique(np.concatenate(shares))
    return every[np.append(True, np.diff(every) > 1e-6)]
