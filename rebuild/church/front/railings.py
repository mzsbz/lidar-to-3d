"""The two railings beside the steps to the door. Runs in Blender only.

Entries 8 and 9 of the parts list. Each railing is one bent tube: it rises from a foot plate on the
front of the platform along its edge, turns at the landing, and goes on to the wall. Below it hangs
a frame of thinner tubes with a mesh of bars, and in front of it, over the steps, a handrail on two
brackets. The two are of one kind, but each has its own measures here.

Measured: the way of every tube, both foot plates with their bolts, and that the bars cross every
3 cm. The last comes from the points that went through the mesh of the front panels: they lie in
rows on the wall behind it. In the side panels there are only points in the plane of the mesh.

Invented: that the side panels have the same mesh, how thick the bars are, how far the foot plates
reach back below the posts, the mortar at the feet of the other posts, of which one shows a trace,
the shape of the bolts, and the lower ties of the side panels but for one.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.front.bodies import along
from rebuild.church.kit import paint
from rebuild.church.kit.objects import joined, made
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.volumes import Shape

type Pair = tuple[float, float]
type Place = tuple[float, float, float]

_MATERIAL = kit.Material.PAINTED_METAL
# Radii of the tubes: of the bent one, of the frames below it, and of the handrail. Then the irons
# of the brackets and the bars of the mesh, of which the scan only says that they are thin.
_TUBE, _FRAME, _HAND, _BRACKET, _BAR = 0.0168, 0.0107, 0.0150, 0.0060, 0.0020
_MESH = 0.030  # from one bar to the next
_PROUD = 0.0055  # how far the upright bars lie in front of the middle of their frame
_BEND = 0.09  # the radius of the bent tube
_BOLT = 0.009


@dataclass(frozen=True)
class _Panel:
    """A plane along the edge of the platform or towards the wall.

    Places in it are given by the way along it and the height. The rest says where it lies across:
    1 m up at `zero`, how much that changes along it and upwards, and how much it is twisted.
    """

    is_front: bool
    zero: float
    across: float
    turned: float
    leans: float
    twisted: float

    def at(self, place: Pair, out: float = 0.0) -> Place:
        way, z = place
        by = way - self.zero
        across = self.across + self.turned * by + (self.leans + self.twisted * by) * (z - 1) + out
        return (way, across, z) if self.is_front else (across, way, z)


@dataclass(frozen=True)
class _Grid:
    """A frame of thinner tubes: its corners from the outer foot on, up, over and down again.

    `post` is the foot and the head of the tube in its middle. `ties` hold it to the bent tube.
    """

    corners: tuple[Pair, Pair, Pair, Pair]
    post: tuple[Pair, Pair]
    ties: tuple[tuple[Pair, Pair], ...]


@dataclass(frozen=True)
class _Railing:
    name: str
    front: _Panel
    side: _Panel
    foot: Pair  # of the bent tube on its plate, along the front
    rise: tuple[Pair, ...]  # from its first bend to where it turns to the wall
    first: float  # the radius of the first bend
    turn: Place  # the corner of that turn
    back: tuple[Pair, ...]  # from there to the wall and down
    posts: tuple[tuple[Pair, Pair], tuple[Pair, Pair]]  # on both sides of the turn
    grids: tuple[_Grid, _Grid]
    hand: tuple[Place, ...]  # the way of the handrail
    bends: tuple[float, ...]  # the radius at each of its corners
    brackets: tuple[Pair, Pair]  # x and the height at the post
    plate: tuple[float, float, float]  # left, right and foot of the foot plate
    face: tuple[Pair, Pair]  # y of its face, at two heights
    bolts: tuple[Pair, Pair]  # x and z


_RAILINGS = (
    _Railing(
        name="left",
        front=_Panel(True, -4.5, -1.334, 0.0, -0.024, 0.0),
        side=_Panel(False, -1.26, -3.0796, -0.0039, 0.008, -0.0178),
        foot=(-4.573, 0.900),
        rise=((-4.566, 1.332), (-3.200, 1.911)),
        first=0.08,
        turn=(-3.072, -1.356, 1.956),
        back=((-0.270, 1.993), (-0.1135, 1.997), (-0.1095, 1.800), (-0.0885, 0.950)),
        posts=(((-3.147, 0.93), (-3.141, 1.930)), ((-1.251, 0.95), (-1.279, 1.955))),
        grids=(
            _Grid(
                ((-4.455, 0.987), (-4.455, 1.261), (-3.258, 1.782), (-3.262, 0.973)),
                ((-3.871, 0.980), (-3.872, 1.515)),
                (
                    ((-4.571, 0.998), (-4.455, 0.998)), ((-4.488, 1.362), (-4.453, 1.268)),
                    ((-3.290, 1.873), (-3.259, 1.788)), ((-3.262, 1.008), (-3.146, 1.008)),
                ),
            ),
            _Grid(
                ((-1.146, 0.959), (-1.164, 1.849), (-0.2385, 1.879), (-0.2105, 0.994)),
                ((-0.701, 0.975), (-0.690, 1.864)),
                (
                    ((-1.252, 0.985), (-1.147, 0.985)), ((-1.160, 1.849), (-1.147, 1.963)),
                    ((-0.2385, 1.879), (-0.234, 1.994)), ((-0.211, 1.012), (-0.090, 1.012)),
                ),
            ),
        ),
        hand=(
            (-4.696, -1.479, 1.102), (-4.672, -1.479, 1.158), (-3.075, -1.4935, 1.829),
            (-3.004, -1.494, 1.826), (-2.977, -1.494, 1.766),
        ),
        bends=(0.10, 0.08, 0.045),
        brackets=((-4.568, 1.121), (-3.142, 1.728)),
        plate=(-4.634, -4.514, 0.784),
        face=((0.784, -1.3605), (0.895, -1.3665)),
        bolts=((-4.604, 0.812), (-4.548, 0.812)),
    ),
    _Railing(
        name="right",
        front=_Panel(True, 3.1, -1.3487, -0.0055, 0.004, -0.022),
        side=_Panel(False, -1.26, 3.0285, -0.0143, 0.010, 0.0252),
        foot=(4.515, 0.852),
        rise=((4.519, 1.288), (3.200, 1.860)),
        first=0.12,
        turn=(3.038, -1.349, 1.926),
        back=((-0.270, 1.954), (-0.102, 1.957), (-0.0995, 1.800), (-0.091, 0.950)),
        posts=(((3.094, 0.93), (3.098, 1.902)), ((-1.2545, 0.95), (-1.267, 1.924))),
        grids=(
            _Grid(
                ((4.405, 0.935), (4.412, 1.213), (3.209, 1.741), (3.212, 0.942)),
                ((3.797, 0.938), (3.803, 1.480)),
                (
                    ((4.516, 0.944), (4.406, 0.947)), ((4.442, 1.321), (4.412, 1.220)),
                    ((3.246, 1.840), (3.212, 1.747)), ((3.212, 0.952), (3.095, 0.952)),
                ),
            ),
            _Grid(
                ((-1.1505, 0.936), (-1.159, 1.817), (-0.2245, 1.816), (-0.2005, 0.951)),
                ((-0.673, 0.943), (-0.675, 1.816)),
                (
                    ((-1.255, 0.960), (-1.151, 0.960)), ((-1.156, 1.817), (-1.142, 1.934)),
                    ((-0.2245, 1.816), (-0.237, 1.955)), ((-0.201, 0.973), (-0.092, 0.973)),
                ),
            ),
        ),
        hand=(
            (4.659, -1.4985, 1.040), (4.625, -1.498, 1.101), (3.066, -1.479, 1.822),
            (2.994, -1.478, 1.818), (2.951, -1.478, 1.762),
        ),
        bends=(0.10, 0.07, 0.045),
        brackets=((4.518, 1.060), (3.097, 1.722)),
        plate=(4.463, 4.585, 0.736),
        face=((0.736, -1.392), (0.835, -1.3995)),
        bolts=((4.493, 0.765), (4.555, 0.762)),
    ),
)  # fmt: skip


def build(site: Site) -> None:
    for it in _RAILINGS:
        shapes = [*_tubes(it), *_handrail(it), _plate(it)]
        railing = made(joined("Railing", shapes), _MATERIAL)
        site.add(railing, f"Railing on the {it.name} of the steps", entry=8, seen="seen")
        bolts = made(joined("Bolts", _bolts(it)), kit.Material.BARE_METAL)
        site.add(bolts, f"Bolts of the {it.name} railing", parent=railing)
        feet = made(joined("Feet", _mortar(it)), kit.Material.CEMENT)
        site.add(feet, f"Mortar at the {it.name} railing", parent=railing, seen="invented")
        mesh = made(joined("Mesh", _mesh(it)), _MATERIAL)
        mesh.data.set_sharp_from_angle(angle=np.radians(70))  # six sides look round, ends flat
        site.add(mesh, f"Mesh of the {it.name} railing", entry=9, seen="partly seen")
        paint.freshen(railing, mesh)


def _tubes(it: _Railing) -> list[Shape]:
    """The bent tube, the two posts that carry its turn, and the frames below it."""
    lie, back = it.front.at, it.side.at
    way = [
        lie((it.foot[0], _on_plate(it))), *map(lie, it.rise), it.turn, *map(back, it.back[:-1]),
        _into_ground(back(it.back[-2]), back(it.back[-1])),
    ]  # fmt: skip
    shapes = [_tube("Bent tube", way, _TUBE, [it.first, 0, _BEND, 0, _BEND, 0])]
    for panel, (foot, head) in zip((it.front, it.side), it.posts, strict=True):
        end = _into_ground(panel.at(head), panel.at(foot))
        shapes.append(_tube("Post", [panel.at(head), end], _TUBE))
    for panel, grid in zip((it.front, it.side), it.grids, strict=True):
        shapes.append(_tube("Frame", [*map(panel.at, grid.corners)], _FRAME, [0.02, 0.02]))
        # The tube below them is as long as the frame is wide, so that both posts stand on it.
        low, high = grid.corners[0][0], grid.corners[3][0]
        more = _FRAME * np.sign(high - low)
        ends = (low - more, grid.corners[0][1]), (high + more, grid.corners[3][1])
        shapes.append(_tube("Foot of the frame", [*map(panel.at, ends)], _FRAME))
        shapes += [
            _tube("Tie", [panel.at(start), panel.at(end)], _FRAME)
            for start, end in (grid.post, *grid.ties)
        ]
    return shapes


def _handrail(it: _Railing) -> list[Shape]:
    """It ends free on both sides. Each bracket comes out of a post and bends up to it."""
    shapes = [_tube("Handrail", it.hand, _HAND, list(it.bends))]
    (x0, y0, z0), (x1, y1, z1) = it.hand[1], it.hand[2]
    for x, z in it.brackets:
        share = (x - x0) / (x1 - x0)
        head = (x, y0 + share * (y1 - y0) + 0.004, z0 + share * (z1 - z0))
        way = [it.front.at((x, z)), (x, head[1] + 0.018, z), head]
        shapes.append(_tube("Bracket", way, _BRACKET, [0.02]))
    return shapes


def _mesh(it: _Railing) -> list[Shape]:
    """Upright bars in both panels, and level ones that lie behind them and touch them."""
    bars = []
    shares = np.linspace(0, 1, 201)
    # The upright bars are on the side of the steps.
    ways = (it.front, it.grids[0], -1), (it.side, it.grids[1], -np.sign(it.side.across))
    for panel, grid, side in ways:
        proud, behind = side * _PROUD, side * (_PROUD - 2 * _BAR)
        (low, _), (_, first), (_, last), (high, _) = grid.corners
        count = round(abs(high - low) / _MESH)
        for share in np.arange(1, count) / count:
            ends = _foot(grid, share), first + share * (last - first)
            bars.append([panel.at(_within(grid, share, z), proud) for z in ends])
        rows = int((max(first, last) - _foot(grid, 0.5)) / _MESH)
        for up in _MESH * np.arange(1, rows + 1):
            # From where it leaves the slope of the frame. The feet of both panels are level.
            heights = np.array([_foot(grid, share) + up for share in shares])
            under = np.flatnonzero(heights < first + shares * (last - first))
            if len(under) < 8:
                continue
            ends = [_within(grid, at / 200, float(heights[at])) for at in (under[0], under[-1])]
            bars.append([panel.at(end, behind) for end in ends])
    return [tube("Bar", way, _BAR, 6) for way in bars]


def _within(grid: _Grid, share: float, z: float) -> Pair:
    """The place at that height, by its share of the way between the two sides of a frame."""
    (low, foot), (left, first), (right, last), (high, end) = grid.corners
    start = low + (z - foot) / (first - foot) * (left - low)
    stop = high + (z - end) / (last - end) * (right - high)
    return float(start + share * (stop - start)), float(z)


def _foot(grid: _Grid, share: float) -> float:
    """How high the lower tube of a frame lies on the way from one side to the other."""
    return grid.corners[0][1] + share * (grid.corners[3][1] - grid.corners[0][1])


def _plate(it: _Railing) -> Shape:
    """An angle iron over the edge of the platform."""
    left, right, foot = it.plate
    (z0, y0), (z1, y1) = it.face
    top = _on_plate(it)
    ground = top - 0.009

    def outline(x: float) -> list[Pair]:
        in_by = max(0.0, 0.002 - min(x - left, right - x))
        face = [
            (y0 + (z - z0) / (z1 - z0) * (y1 - y0) + in_by, z) for z in (foot + in_by, top - 0.006)
        ]
        front = face[1][0]
        return [
            *face, (front + 0.002, top - 0.002), (front + 0.006, top - in_by), (-1.27, top - in_by),
            (-1.27, ground - 0.02), (front + 0.03, ground - 0.02), (front + 0.03, foot + in_by),
        ]  # fmt: skip

    return along("Foot plate", [left, left + 0.002, right - 0.002, right], outline)


def _bolts(it: _Railing) -> list[Shape]:
    (z0, y0), (z1, y1) = it.face
    shapes = []
    for x, z in it.bolts:
        y = y0 + (z - z0) / (z1 - z0) * (y1 - y0)
        shapes.append(tube("Bolt", [(x, y + 0.004, z), (x, y - 0.007, z)], _BOLT, 6))
    return shapes


def _mortar(it: _Railing) -> list[Shape]:
    """A low ring of it around each post that stands on the platform without a plate."""
    turn = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    around = np.column_stack([np.cos(turn), np.sin(turn)])
    feet = [
        it.front.at(it.posts[0][0]), it.side.at(it.posts[1][0]), it.side.at(it.back[-1]),
    ]  # fmt: skip
    shapes = []
    for number, (x, y, _) in enumerate(feet):
        wide = 1 + 0.12 * np.sin(turn * 2 + number) + 0.06 * np.sin(turn * 5 + 2 * number)
        ground = _ground(x, y)
        rings = []
        for radius, up in ((0.036, -0.006), (0.033, 0.003), (0.027, 0.009), (0.0165, 0.013)):
            uneven = wide if radius > _TUBE else 1.0
            at = (x, y) + around * np.reshape(radius * uneven * np.ones(len(turn)), (-1, 1))
            if (
                number == 0
            ):  # it stands at the very edge of the platform, and so its mortar ends there
                at[:, 1] = np.maximum(at[:, 1], y - _TUBE - 0.002)
            rings.append(np.column_stack([at, np.full(len(turn), ground + up)]))
        shapes.append(lofted("Mortar", rings))
    return shapes


def _on_plate(it: _Railing) -> float:
    return _ground(it.foot[0], -1.30) + 0.009


def _ground(x: float, y: float) -> float:
    return volumes.platform_top(x, max(y, -1.28))


def _into_ground(above: Place, foot: Place) -> Place:
    """The end of a post in the platform, 3 cm below its top."""
    a, b = np.array(above), np.array(foot)
    end = _ground(*foot[:2]) - 0.03
    x, y, z = (a + (b - a) * (end - a[2]) / (b[2] - a[2])).tolist()
    return x, y, z


def _tube(
    name: str,
    corners: Sequence[Place],
    radius: float,
    bends: Sequence[float] = (),
) -> Shape:
    """A tube that is bent at its corners. `bends` has the radius of each, or 0 for a plain one."""
    points = np.array(corners, float)
    way: list[Any] = [points[0]]
    radii = bends or [0.0] * (len(points) - 2)
    for before, corner, after, bend in zip(points, points[1:], points[2:], radii, strict=False):
        back, on = before - corner, after - corner
        back, on = back / np.linalg.norm(back), on / np.linalg.norm(on)
        half = np.arccos(np.clip(back @ on, -1, 1)) / 2  # between both, not how far it turns
        if not bend or half > np.radians(89):
            way.append(corner)
            continue
        middle = corner + (back + on) / np.linalg.norm(back + on) * bend / np.sin(half)
        start, end = (corner + bend / np.tan(half) * side - middle for side in (back, on))
        turn = np.pi - 2 * half
        for share in np.linspace(0, 1, int(np.ceil(np.degrees(turn) / 10)) + 1):
            weights = np.sin((1 - share) * turn), np.sin(share * turn)
            way.append(middle + (weights[0] * start + weights[1] * end) / np.sin(turn))
    way.append(points[-1])
    return tube(name, [tuple(place) for place in np.array(way).tolist()], radius)
