"""What fills and crosses the lower walls of the rear wing: how its measures are written down.

Places are y and z as they are in the scan, in metres. How far something stands out is counted from
the face of the wall, in millimetres, and what lies behind it is negative. NumPy alone.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from rebuild.church.kit.faces import Face

type Pair = tuple[float, float]

GROOVE = 0.0025  # between a frame and the plaster around it


@dataclass(frozen=True)
class Plane:
    """How far out something is at the middle of its window, and how much more for each metre along
    and up."""

    out: float
    along: float = 0.0
    up: float = 0.0


@dataclass(frozen=True)
class Window:
    """One of the barred windows. Everything inside the frame leans and rises with it.

    `around` and `inside` are the corners of the frame and of what it leaves free: the near foot,
    the far foot, the far top, the near top. `joints` are where a board ends on another, at the same
    corners of the frame: how high, and how wide it gapes, in millimetres. `mullion` and `transom`
    are both edges and the face. `stop` is how far the frame reaches into the opening behind them,
    and its face.
    """

    name: str
    middle: Pair
    lean: float  # metres along for each metre up
    rise: float  # metres up for each metre along
    around: Sequence[Pair]
    inside: Sequence[Pair]
    face: Plane
    joints: Sequence[Pair]
    mullion: tuple[float, float, float]
    transom: tuple[float, float, float]
    stop: tuple[float, float]
    leaves: Plane
    glass: float  # how far behind the face of the leaves
    panes: Sequence[float]  # both edges of the two outer panes and the two inner ones between them
    rails: Sequence[float]  # the foot of the glass, the middles of the bars, the top of the glass
    behind: Pair  # what the transom hides: the top of the lower leaves, the foot of the upper ones
    uprights: Sequence[float]
    levels: Sequence[float]
    irons: float  # the middle of the grille
    seed: int
    # Something light behind the panes: along and up from and to, and how light it is, -1 to 1.
    light: tuple[float, float, float, float, float] | None = None


@dataclass(frozen=True)
class Clamp:
    """An iron with rounded edges, bent around a pipe, 14 mm high and 9 mm thick. The points on the
    third and the fourth pipes show it.

    `up` is how much higher it is, in millimetres, at the wall on the near side, beside the pipe,
    before it, beside it, and at the wall on the far side.
    `ears` is how far its two ends lie along the wall, and `loose` how far it stands off. Most are
    bare rust, and some have paint left."""

    z: float
    up: tuple[float, float, float, float, float]
    ears: Pair
    loose: float = 0.0
    is_painted: bool = False


@dataclass(frozen=True)
class Pipe:
    """A drain pipe. `way` are places of its middle: z, y, and how far out. `bend` is where it
    begins to turn into the wall. `swells` are thicker pieces: from where to where and by how much
    at both ends. `beads` are rings: where, and how thick."""

    radius: float
    foot: float
    bend: float
    way: Sequence[tuple[float, float, float]]
    swells: Sequence[tuple[float, float, float, float]]
    beads: Sequence[Pair]
    clamps: Sequence[Clamp]


@dataclass(frozen=True)
class End:
    """Where a pipe comes out of the raised strip: its middle, and how far from the middle of the
    church its rim and the strip around it are, in metres."""

    along: float
    up: float
    rim: float
    strip: float


@dataclass(frozen=True)
class Hole:
    """An opening in the raised strip: its corners, how far out the strip is, and how deep it is."""

    outline: Sequence[Pair]
    strip: float
    deep: float
    entry: int = field(default=140)


def around(it: Window, grown: float = 0.0) -> list[Pair]:
    """The outline of a frame, or of the hole for it."""
    (a, b), (c, d), (e, f), (g, h) = it.around
    return [
        (a - grown, b - grown), (c + grown, d - grown), (e + grown, f + grown),
        (g - grown, h + grown),
    ]  # fmt: skip


def inside(it: Window, grown: float = 0.0) -> list[Pair]:
    (a, b), (c, d), (e, f), (g, h) = it.inside
    return [
        (a - grown, b - grown), (c + grown, d - grown), (e + grown, f + grown),
        (g - grown, h + grown),
    ]  # fmt: skip


def leaning(it: Window, along: float, up: float) -> Pair:
    """A place of the straight drawing inside of the frame, as it leans and rises."""
    y, z = it.middle
    return along + it.lean * (up - z), up + it.rise * (along - y)


def out_of(face: Face, plane: Plane, middle: Pair, along, up):
    """How far from the middle of the church a plane before the wall is."""
    y, z = middle
    return face.at(along, up) + (plane.out + plane.along * (along - y) + plane.up * (up - z)) / 1000
