"""What the scripts have to know about one tower. NumPy alone.

left.py and right.py have the numbers.

All places on a side count as one sees that side from outside: to the right, up, and into the wall.
So x is x on the front, y on the right side, and less than zero on the back and on the left side
of what lies there at the right.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from rebuild.church import volumes
from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.views import Side

type Pair = tuple[float, float]

type Box = tuple[float, float, float, float, float, float]  # x0, y0, z0, x1, y1, z1

# Out from the frieze, where the mortar on the large cornice was measured.
MORTAR_AT = (0.30, 0.20, 0.10, 0.0, -0.10, -0.18, -0.24)
ROUND = (Side.FRONT, Side.RIGHT, Side.BACK, Side.LEFT)  # against the clock, as seen from above


@dataclass(frozen=True)
class Uneven:
    """Four walls: the plane of each, and how far each place lies behind it, in millimetres.

    A side without a table is hidden in the church and flat.
    """

    planes: volumes.Walls
    by: Mapping[Side, Face]


@dataclass(frozen=True)
class Moulding:
    """What runs around a tower. Out is counted from the wall below it, up from its own lower edge.

    A side without a profile has that of the front. All of them have equally many points.
    """

    profile: Mapping[Side, Sequence[Pair]]
    foot: Mapping[Side, Sequence[Pair]]  # x and z of its lower edge
    lip: Mapping[Side, Sequence[tuple[float, int, int]]]  # x, how much further out, and higher
    loose: Pair = (0.0, 0.0)  # from which out on the lip strays, and from which on by all of that
    # Where the thin white layer on top of the lip is gone: the middle of the place, and its length.
    bare: Mapping[Side, Sequence[Pair]] = field(default_factory=dict)


@dataclass(frozen=True)
class Mortar:
    """The mortar on top of the large cornice.

    `tops` say for places of a side how high it is there above the lower edge of the cornice, in
    millimetres, at each of the distances `MORTAR_AT`.
    """

    tops: Mapping[Side, Sequence[tuple[float, tuple[int, ...]]]]
    dust: Pair  # how much red dust of the tiles lies on it, beside the front wall and further out


@dataclass(frozen=True)
class Plinth:
    walls: Uneven
    foot: float  # below the platform
    tops: tuple[float, float, float, float]  # its corners, from the front left one on
    edge: Moulding  # the white one on top, up to the shaft


@dataclass(frozen=True)
class Panel:
    """A sunk panel with a half circle at its foot. A round window cuts through its upper edge."""

    left: tuple[Pair, Pair]  # x and z of its left edge, at the foot and at the top
    right: tuple[Pair, Pair]
    round_foot: tuple[float, float, float]  # x and z of the middle of the half circle, its radius
    window: tuple[float, float, float, float]  # the same, with half its width and half its height
    floor: Face  # how far it lies behind the plane of the shaft


@dataclass(frozen=True)
class Window:
    """The leaf in the hole of a round window, with three by three panes.

    Its middle is that of the hole, and its places count from there.
    """

    upright: tuple[Pair, Pair]  # x of its two upright bars, 40 cm below the middle and above it
    level: tuple[Pair, Pair]  # z of the two level ones, so far to the left and to the right
    leaf: float  # how far its face lies behind the plane of the wall
    # The glass of each pane and how light it is, from -1 to 1, from the upper left one on.
    panes: Sequence[tuple[Material, float]]
    turned: float = 0.0  # how much further behind it lies for each metre to the right
    seen: str = "seen"


@dataclass(frozen=True)
class Lump:
    """A drop of mortar on a panel: half its width and height, and how far its tip stands out."""

    middle: Pair
    half: Pair
    tip: Pair
    out: float


@dataclass(frozen=True)
class Field:
    """A blue field that goes around the corner between `side` and the next one."""

    side: Side
    start: float  # on that side
    stop: float  # on the next one


@dataclass(frozen=True)
class Shaft:
    by: Mapping[Side, Face]  # its planes are in the volumes
    tops: tuple[float, float, float, float]  # where the narrow moulding covers its end
    panels: Mapping[Side, Panel]
    windows: Mapping[Side, Window]
    string: Moulding  # the narrow one
    frieze: Mapping[Side, Face]  # the white wall over that moulding, behind the same planes
    fields: Sequence[Field]  # painted on the frieze
    lumps: Mapping[Side, Lump] = field(default_factory=dict)


@dataclass(frozen=True)
class Opening:
    """An arched opening. Its jambs lean."""

    sill: float
    left: Pair  # x at the sill and where the arch begins
    right: Pair
    spring: float  # where that is
    arch: Sequence[int]  # how far it is from the middle there, every 15 degrees from the right
    foot: Pair = (0.045, 0.045)  # the radius of its lower corners. No point shows the usual one


@dataclass(frozen=True)
class Room:
    """What is inside of the bell chamber: a square room under a vault with four curved sides."""

    walls: tuple[float, float, float, float]  # x0, y0, x1, y1
    floor: float
    springs: tuple[float, float, float, float]  # where the vault begins on each side, by `ROUND`
    top: float


@dataclass(frozen=True)
class Stones:
    """The painted stones of the corner between a side and the next one.

    The lowest one is short, and then every other one. What is given as a pair is so at the lowest
    joint and at the highest.
    """

    joints: Sequence[float]  # from the lower end of the lowest stone to the upper end of the last
    short: tuple[Pair, Pair]  # how long they are on this side and on the next one
    long: tuple[Pair, Pair]


@dataclass(frozen=True)
class Belfry:
    by: Mapping[Side, Face]
    foot: float  # inside the large cornice
    edge: Moulding  # the white one around its foot. Below it a blue face goes down
    stands_out: float  # how far that face lies in front of the walls
    string: Moulding  # the narrow one, below the gables
    corners: Mapping[Side, Stones]
    openings: Mapping[Side, Opening]
    room: Room
    nails: Mapping[Side, Sequence[Pair]]  # in the walls: to the right, and up


@dataclass(frozen=True)
class Bell:
    """A bell, as if turned on a lathe. Its profiles are radius and height above its rim."""

    rim: tuple[float, float, float]  # the middle of its mouth, in the church
    lean: Pair  # how far its axis goes along x and y for each metre up
    outside: Sequence[Pair]  # from the rim up to what it hangs on
    inside: Sequence[Pair]
    seen: str = "seen"


@dataclass(frozen=True)
class Yoke:
    """The wood a bell hangs from: a bar across the beams, and a head that stands on it."""

    bar: Sequence[Pair]  # its outline in x and z
    # Its front and its back: y in the middle, and how much further back it lies 1 m to the right.
    bar_at: tuple[Pair, Pair]
    head: Sequence[Pair]
    head_at: tuple[float, float, float]  # y of its front and its back, and how far it leans back
    irons: Sequence[Sequence[tuple[float, float, float]]]  # round bars along such places
    seen: tuple[str, str] = ("seen", "seen")  # of the bar and of the head


@dataclass(frozen=True)
class Board:
    """A board or a squared timber that lies across the beams."""

    ends: Pair  # x
    under: Sequence[Pair]  # y and z of its lower side, from the front to the back
    thick: float
    falls: float = 0.0  # how much lower it lies 1 m to the right


@dataclass(frozen=True)
class Weight:
    """Part of a clapper: a round piece of iron along a line."""

    foot: tuple[float, float, float]
    way: tuple[float, float, float]  # where it goes from there
    profile: Sequence[Pair]  # radius, and how far along that line


@dataclass(frozen=True)
class Bells:
    front: Bell
    rear: Bell
    yokes: tuple[Yoke, Yoke]  # of the front bell and of the rear one
    clapper: Sequence[Weight]  # of the front bell
    rods: Sequence[Sequence[tuple[float, float, float]]]  # thin ones, on which that hangs
    beams: Sequence[Sequence[Box]]  # each with the blocks below its ends
    boards: Sequence[Sequence[Board]]  # each with what lies below it
    posts: Sequence[Box] = ()
    across: Sequence[tuple[Pair, Pair, Pair, float]] = ()  # beams along x: x, y, tops, height
    bowls: Sequence[Sequence[Bell]] = ()  # bowl-shaped bells. Some hang inside each other
    hanger: Sequence[tuple[float, float, float]] = ()  # a bent iron that carries the first of them


@dataclass(frozen=True)
class Roof:
    """The lips of the four gabled cornices, and how the roof behind them lies between them."""

    lips: Mapping[Side, Sequence[tuple[float, float, float]]]  # x, how far into the wall, z
    by: Face  # how far it lies above that, at places of x and y of the church


@dataclass(frozen=True)
class Eight:
    """An eight-sided part around the leaning axis."""

    rings: Sequence[Pair]  # z, and half its width there
    sides: tuple[int, ...]  # how much further out each side is, in millimetres, from the right one


@dataclass(frozen=True)
class Measures:
    name: str
    shared: volumes.Tower
    plinth: Plinth
    shaft: Shaft
    cornice: Moulding
    mortar: Mortar
    belfry: Belfry
    bells: Bells
    roof: Roof
    drum: Eight
    foot: Eight  # of the spire
    spire: Eight
