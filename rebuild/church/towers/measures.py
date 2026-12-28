"""What the scripts have to know about one tower. NumPy alone.

left.py and right.py have the numbers.

All places on a side count as one sees that side from outside: to the right, up, and into the wall.
So x is x on the front, y on the right side, and less than zero on the back and on the left side
of what lies there at the right.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

from rebuild.church import volumes
from rebuild.church.kit import Material
from rebuild.church.kit.faces import Face
from rebuild.views import Side

type Pair = tuple[float, float]
type Place = tuple[float, float, float]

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
    dirt: Pair = (0.45, 0.0)  # in its hollows, and on its lowest 2 cm. 0 is clean, 1 is full
    # Lines that water left on what looks down: from which height above the lower edge to which one,
    # and how much dirt lies there.
    drips: Sequence[tuple[float, float, float]] = ()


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
    dirt: float = 0.9  # how much of it lies on the sill: 0 is clean, 1 is full


@dataclass(frozen=True)
class Room:
    """What is inside of the bell chamber: a square room under a vault with four curved sides."""

    walls: tuple[float, float, float, float]  # x0, y0, x1, y1
    floor: float
    springs: tuple[float, float, float, float]  # where the vault begins on each side, by `ROUND`
    top: float
    dirt: float  # how brown its walls and its vault are: 0 is clean, 1 is full of dirt


class Groove(NamedTuple):
    """A joint between two stones, in millimetres, and how much darker it is than they are."""

    number: int  # counted from the lower end of the lowest stone, which is 0
    wide: float
    dark: float
    rises: float  # so much over 40 cm, from this side towards the next one


@dataclass(frozen=True)
class Stones:
    """The painted stones of the corner between a side and the next one.

    The lowest one is short, and then every other one. What is given as a pair is so at the lowest
    joint and at the highest.
    """

    joints: Sequence[float]  # from the lower end of the lowest stone to the upper end of the last
    short: tuple[Pair, Pair]  # how long they are on this side and on the next one
    long: tuple[Pair, Pair]
    grooves: Sequence[Groove] = ()  # those that the points show. The others are too faint for them

    def reach(self, number: int) -> Pair:
        """How long one of them is on this side and on the next one."""
        lowest, highest = self.joints[1], self.joints[-2]
        middle = (self.joints[number] + self.joints[number + 1]) / 2
        share = (middle - lowest) / (highest - lowest)
        here, there = self.long if number % 2 else self.short
        return here[0] + (here[1] - here[0]) * share, there[0] + (there[1] - there[0]) * share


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
    clapper: Weight  # of the front bell
    rod: Sequence[tuple[float, float, float]]  # a thin one on which that hangs, if it is not whole
    beams: Sequence[Sequence[Box]]  # each with the blocks below its ends
    boards: Sequence[Sequence[Board]]  # each with what lies below it
    posts: Sequence[Box] = ()
    across: Sequence[tuple[Pair, Pair, Pair, float]] = ()  # beams along x: x, y, tops, height
    bowls: Sequence[Sequence[Bell]] = ()  # bowl-shaped bells. Some hang inside each other
    hanger: Sequence[tuple[float, float, float]] = ()  # a bent iron that carries the first of them


@dataclass(frozen=True)
class Gables:
    """The cornices with a tip over each side. All of them have one outline.

    It is counted in millimetres from the wall, and square to a line that runs near the lower edge
    of its lip. That goes level from the corners to the valleys and slopes up to the tip.
    """

    outline: tuple[Sequence[Pair], Sequence[Pair]]  # below the lip and its quarter round, and they
    corners: tuple[float, float, float, float]  # how high the line is there, from the front left
    lines: Mapping[Side, tuple[Pair, Pair, Pair]]  # to the right and up: valley, tip, valley
    # To the right, and in millimetres: how much further out it is there, how much further out and
    # up the upper part is on top of that, and how far above the line the lip ends.
    strays: Mapping[Side, Sequence[tuple[float, int, int, int, int]]]


@dataclass(frozen=True)
class Eight:
    """An eight-sided part around the leaning axis.

    Its sides are not alike. They count against the clock from the right one, in millimetres.
    """

    rings: Sequence[Pair]  # z, and half its width there
    sides: tuple[int, ...]  # how much further out each side is
    # The same and how much higher, where the part has a moulded edge.
    edge: tuple[Pair, ...] = ()
    edge_from: Pair = (0.0, 0.0)  # z at which nothing of that counts, and from where on all of it


@dataclass(frozen=True)
class DrumEdge:
    """The cornice of a drum. Each of its eight sides has its own place, from the right one on."""

    outline: Sequence[Pair]  # in millimetres: out from the drum, and up from its lower edge
    half: tuple[float, ...]  # half the width of the drum there
    foot: tuple[float, ...]  # z of its lower edge
    lip: tuple[int, ...]  # how far above that its upper edge is, in millimetres


@dataclass(frozen=True)
class Ball:
    middle: Place
    radius: float


@dataclass(frozen=True)
class Rod:
    """The rod on a ball, along its points. A thinner piece stands in the lower one."""

    lower: Sequence[Place]
    upper: Sequence[Place]
    radius: Pair


@dataclass(frozen=True)
class Vane:
    """A weather vane on a rod. Both are cut to one drawing, which vanes.py has."""

    way: float  # degrees against the clock from x, as seen from above: where it points
    foot: float  # z where the heights of that drawing begin
    collars: Sequence[float]  # z of the rings on the rod


@dataclass(frozen=True)
class Iron:
    """A bar in a wall of a tower. Its places are to the right, up, and out from that wall."""

    side: Side
    way: Sequence[Place]
    holds: Place | None = None  # where the conductor lies in its eye
    seen: str = "seen"


@dataclass(frozen=True)
class Conductor:
    """A lightning conductor, from the rod down to the corner beside the nave.

    On the spire and on the drum it follows one of their eight sides: how far along that, how high
    and how far from the axis. Below it hangs in front of the back wall: to the right, up, and out.
    """

    side: int  # its number from the right one on, against the clock
    spire: Sequence[Place]
    drum: Sequence[Place]  # from the edge of its cornice to the roof
    chamber: Sequence[Place]  # from the edge of the gabled cornice down
    shaft: Sequence[Place]
    clamps: Sequence[Iron]
    added: Sequence[float]  # heights on the spire and the drum for clamps that no point shows
    joint: Sequence[Place] = ()  # the end of a second wire beside it, by the back wall
    knots: Sequence[float] = ()  # heights on the shaft at which a thin wire is wound around it


@dataclass(frozen=True)
class Ledge:
    """An edge of plaster that stands out of a wall. Its outer corner is at the lower right."""

    side: Side
    left: float
    right: float
    foot: float
    top: float
    out: float


@dataclass(frozen=True)
class Patch:
    """An uneven patch of plaster on a wall, with an outline that is not straight."""

    side: Side
    across: Sequence[float]
    up: Sequence[float]
    out: Sequence[Sequence[float]]  # how far it stands out there, in millimetres, by height
    begins: Sequence[Pair]  # its left edge: up, and to the right
    ends: Sequence[Pair]
    foot: Sequence[Pair]  # its lower edge: to the right, and up
    top: float


@dataclass(frozen=True)
class Plank:
    """A straight board that lies across a trough of the roof."""

    ends: tuple[Place, Place]  # the middle of its upper side there, the higher one first
    wide: float
    thick: float
    falls: float  # how much lower it lies 1 m to the right, as one looks down along it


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
    gables: Gables
    roof: Face  # how far it lies above the lines between the lips, at places of x and y
    drum: Eight
    drum_edge: DrumEdge
    foot: Eight  # of the spire
    spire: Eight
    # The brown line along the lower edge of the spire: how brown it is on each of the eight sides,
    # from 0 to 1, and z of where it ends there.
    brown: Sequence[Pair]
    ball: Ball
    rod: Rod
    vane: Vane
    conductor: Conductor
    irons: Sequence[Iron]
    ledges: Sequence[Ledge]
    plank: Plank | None = None  # on the roof
    patches: Sequence[Patch] = ()
    cord: Sequence[Place] = ()  # out of the left opening: to the right, up, and out from the wall
