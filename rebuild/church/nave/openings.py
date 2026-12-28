"""What a window, a balcony and a door of the nave is measured by. NumPy alone.

Every opening of the nave leans, and none has two edges that run alike. So each edge is a `Line` of
its own: where it is at a height of 8 m, or 3 m for a door, and how much it moves for each metre
upwards. What runs across is a line as well, from the middle of the opening on.

*Along* is y, *up* is z, and *out* is the distance from the middle of the church, all in metres.
*Left* is always the end near the towers, as one sees it on the right side of the church.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

type Pair = tuple[float, float]
type Line = tuple[float, float]
type Way = Sequence[tuple[float, float, float]]  # along, before a face, and up
# How far out a flat face lies in the middle of the opening, then how much that grows for each metre
# along and for each metre up.
type Plane = tuple[float, float, float]

WINDOW_AT = 8.0  # the height at which the lines of a window count
DOOR_AT = 3.0
# The heights above its foot at which every slab was measured, in metres.
SLAB = (0.0, 0.011, 0.022, 0.035, 0.050, 0.066, 0.082, 0.098, 0.112, 0.125, 0.138, 0.150, 0.163,
        0.176, 0.186)  # fmt: skip
_UNDER = 0.002  # the hole in the wall is so much smaller than the frame in it


@dataclass(frozen=True)
class Rail:
    """The handrail of a balcony, a bow over the face of the frame."""

    middle: float
    wide: float  # where it meets the frame
    out: float  # its outer edge before the frame
    top: float
    rises: float


@dataclass(frozen=True)
class Balcony:
    """A slab with a bow, and its railing."""

    middle: float
    wall: Line  # how far out the wall is behind the middle of the slab, and that for each metre
    foot: float
    rises: float  # along the wall
    wide: float
    out: float  # its lip before the wall
    bow: float  # how wide the bow is
    spout: float  # where it comes out
    insets: Sequence[int]  # how far it steps back behind its lip at each height, in millimetres
    shoulders: Sequence[int]  # how far it stands out beside the bow at the same heights
    rail: Rail
    rings: float  # the height of the band of rings
    bulge: Sequence[Pair]  # of a bar: before the handrail's outer edge, and above the slab's foot


@dataclass(frozen=True)
class Window:
    """A frame with two leaves of diagonal bars, and the balcony before it."""

    name: str
    middle: float
    foot: float  # of the frame, hidden by the slab
    outer: tuple[Line, Line]  # the edges of the frame at the wall, the left one and the right one
    inner: tuple[Line, Line]  # and at the opening
    top: Line
    head: Line  # the top of the opening
    face: Plane
    leaves: Plane
    stile: Pair  # where both leaves meet, from its left to its right edge
    cover: Pair  # the strip on it
    glass_to: float
    rail: Pair  # the foot and the top of the rail below the glass. Boards are below it
    # For each leaf where its bars meet: along at the left, in the middle and at the right, then the
    # heights from the top on, in the middle, at a side, in the middle and so on.
    lattices: Sequence[tuple[Sequence[float], Sequence[float]]]
    # Panes that are not dark: along, up, and their tone.
    light: Sequence[tuple[float, float, float]]
    seed: int  # of the tones of all others
    balcony: Balcony
    boarded: Sequence[Sequence[Pair]] = ()  # panes with a board instead of glass
    over: float = 0.0  # how far the top board of the frame ends beside its right jamb


@dataclass(frozen=True)
class Block:
    """What stands before the foot of a jamb."""

    start: float
    end: float
    top: float  # of its upright face
    out: float  # before the jamb
    # How its top goes back to the jamb: how high over that, and how far out it is there.
    cap: Sequence[Pair]
    foot: float | None = None  # if it does not reach down to the foot of the frame


@dataclass(frozen=True)
class Doorstep:
    """A slab with a round edge on a base of mortar. One block of the frame stands on the slab, and
    the other one beside it on the base."""

    foot: float  # below the ground
    under: float  # the foot of the slab
    slab: Sequence[tuple[float, float, float]]  # along, out, and its top there
    base: Sequence[tuple[float, float, float]]  # along, out just below the slab, and 7 cm lower
    joint: tuple[float, float, float, float]  # below the block: from, to, how far out, and its top


@dataclass(frozen=True)
class Leaf:
    """One leaf of a door."""

    hinge: float
    free: float
    foot: float
    top: float
    panel: tuple[float, float, float, float]  # from its left foot to its right top
    groove: tuple[float, float, float, float]  # the same of the groove between its two boards
    # How far it stands before the plane of the leaves, in millimetres: the height, and that at the
    # hinge and at the free edge.
    askew: Sequence[tuple[float, float, float]]
    # A board that is nailed over its foot: how high it reaches, and how far it stands out.
    board: Pair | None = None


@dataclass(frozen=True)
class Door:
    """A frame with a round arch, two leaves, and a fan of glass over them."""

    name: str
    middle: float
    foot: float  # below the ground
    outer: tuple[Line, Line]
    inner: tuple[Line, Line]
    face: Plane  # of the jambs
    joints: Pair  # the foot of the arch at the left and at the right
    arch: Pair  # the middle of its rounds
    # From the right over the top to the left, equally spaced: both radii in millimetres, and how
    # far the arch stands before the jambs.
    outside: Sequence[int]
    inside: Sequence[int]
    before: Sequence[int]
    blocks: Sequence[Block]
    leaves_at: Plane
    leaves: tuple[Leaf, Leaf]
    # The transom from its foot up: the height, and how far before the plane of the leaves it is, in
    # millimetres. The glass begins at the last height.
    transom: Sequence[tuple[float, int]]
    boss: tuple[float, float, float]  # the round block at the foot of the fan, and its radius
    bars: Sequence[tuple[Pair, Pair]]
    rises: float = 0.0  # the transom, for each metre along


type Sleeve = tuple[float, float, float]  # both its ends along, and how far out it is
type Block3 = tuple[float, float, float, float, float, float]


@dataclass(frozen=True)
class Bolt:
    """An iron rod across both leaves of a door, with a padlock at its end."""

    rod: Way
    handle: Way  # how its end is bent down
    sleeves: Sequence[Sleeve]  # in which it lies
    # The hasp, the plate of the staple and the padlock as boxes: along, before the leaves and up.
    boxes: Sequence[Block3]
    shackle: Way
    painted: Sequence[Block3] = ()  # plates with the paint of the leaves


@dataclass(frozen=True)
class Mouth:
    """The end of a pipe at the foot of a wall, half full of earth."""

    along: float
    up: float
    radius: float
    # How far behind the end of the pipe the earth begins, at some heights from below.
    earth: Sequence[Pair]
    proud: float = 0.0  # how far its end stands before the wall


@dataclass(frozen=True)
class Round:
    """The round window. Its ring is a little wider on one side."""

    outer: tuple[float, float, float]  # along, up and the radius
    inner: tuple[float, float, float]
    face: Plane  # of the ring, from the middle of the inner edge on
    proud: float
    bars_at: float  # how far they lie behind the face of the ring
    crossing: Pair
    spacing: float
    # How wide the bars are that fall and that rise towards the back of the church.
    bars: Pair


def at(line: Line, up: float, zero: float) -> float:
    """Where a line is at some height."""
    return line[0] + line[1] * (up - zero)


def out_of(
    plane: Plane, along: np.ndarray, up: np.ndarray, middle: float, zero: float
) -> np.ndarray:
    """How far out a flat face lies at some places."""
    return plane[0] + plane[1] * (along - middle) + plane[2] * (up - zero)


def around_window(it: Window, grown: float = 0.0) -> list[Pair]:
    """The outer edge of its frame, from the left foot over the right one to the top."""
    left, right, high, far = _four(it, it.outer, it.top, it.foot, grown)
    if not it.over:
        return [left, right, high, far]
    foot = it.head[0] + it.head[1] * (right[0] - it.middle) - grown  # the top board begins there
    side = at(it.outer[1], foot, WINDOW_AT) + grown
    return [left, right, (side, foot), (side + it.over, foot), (high[0] + it.over, high[1]), far]


def inside_window(it: Window, grown: float = 0.0, foot: float | None = None) -> list[Pair]:
    """What the frame leaves free."""
    return _four(it, it.inner, it.head, it.foot if foot is None else foot, grown)


def _four(
    it: Window, sides: tuple[Line, Line], across: Line, foot: float, grown: float
) -> list[Pair]:
    corners = []
    for side, line in zip((-1, 1), sides, strict=True):
        top = across[0]
        for _ in range(3):  # where both lines cross
            top = across[0] + across[1] * (at(line, top, WINDOW_AT) - it.middle)
        ends = [
            (at(line, z, WINDOW_AT) + side * grown, z + up) for z, up in ((foot, 0), (top, grown))
        ]
        corners.append(ends)
    (a, b), (c, d) = corners
    return [a, c, d, b]


def around_door(it: Door, grown: float = 0.0) -> list[Pair]:
    """The outer edge of its frame. The arch reaches a little over the jambs."""
    left, right = it.outer
    low_left, low_right = it.joints
    lows = {True: low_left, False: low_right}
    arch = [p for p in arch_of(it, it.outside, grown) if p[1] > lows[p[0] < it.middle] + 0.002]
    return [
        (at(left, it.foot, DOOR_AT) - grown, it.foot),
        (at(right, it.foot, DOOR_AT) + grown, it.foot),
        (at(right, low_right, DOOR_AT) + grown, low_right - grown),
        (arch[0][0], low_right - grown),
        *arch,
        (arch[-1][0], low_left - grown),
        (at(left, low_left, DOOR_AT) - grown, low_left - grown),
    ]


def inside_door(it: Door, grown: float = 0.0, foot: float | None = None) -> list[Pair]:
    """What the frame leaves free, without its blocks."""
    foot = it.foot if foot is None else foot
    left, right = it.inner
    arch = arch_of(it, it.inside, grown)
    if foot >= it.arch[1]:
        over = [place for place in arch if place[1] > foot + 0.002]
        half = len(arch) // 2
        ends = [
            float(np.interp(foot, [z for _, z in side], [y for y, _ in side]))
            for side in (arch[: half + 1], arch[: half - 1 : -1])
        ]
        return [(ends[1], foot), (ends[0], foot), *over]
    ends = [(at(left, foot, DOOR_AT) - grown, foot), (at(right, foot, DOOR_AT) + grown, foot)]
    low = min(it.joints)
    if foot >= low - 0.002:
        return [*ends, *arch]
    high = [(at(right, low, DOOR_AT) + grown, low), (at(left, low, DOOR_AT) - grown, low)]
    return [*ends, high[0], *arch, high[1]]


def arch_of(it: Door, radii: Sequence[int], grown: float = 0.0, count: int = 49) -> list[Pair]:
    """Smooth through the measured radii, against the clock."""
    (y, z), turn = it.arch, np.linspace(0, np.pi, count)
    known = np.linspace(0, np.pi, len(radii))
    # A few waves are enough for what a mason has drawn by hand.
    waves = np.stack([np.cos(k * known) for k in range(6)], axis=1)
    factors = np.linalg.lstsq(waves, np.array(radii) / 1000, rcond=None)[0]
    radius = np.stack([np.cos(k * turn) for k in range(6)], axis=1) @ factors + grown
    return [
        (float(a), float(b))
        for a, b in zip(y + radius * np.cos(turn), z + radius * np.sin(turn), strict=True)
    ]


def holes(windows: Sequence[Window], doors: Sequence[Door], ring: Round) -> list[list[Pair]]:
    """What they need in the wall. Each frame covers the edge of its hole, and where the wall stands
    out over a frame, one sees that edge."""
    y, z, inner = ring.inner
    radius = (inner + ring.outer[2]) / 2
    turn = np.linspace(0, 2 * np.pi, 49)[:-1]
    disc = [(float(y + radius * np.cos(a)), float(z + radius * np.sin(a))) for a in turn]
    return [
        *(around_window(it, -_UNDER) for it in windows),
        *(around_door(it, -_UNDER) for it in doors),
        disc,
    ]
