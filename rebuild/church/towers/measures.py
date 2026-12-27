"""What the scripts have to know about one tower. NumPy alone.

left.py and right.py have the numbers.

All places on a side count as one sees that side from outside: to the right, up, and into the wall.
So x is x on the front, y on the right side, and less than zero on the back and on the left side
of what lies there at the right.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rebuild.church import volumes
from rebuild.church.kit.faces import Face
from rebuild.views import Side

type Pair = tuple[float, float]

ROUND = (Side.FRONT, Side.RIGHT, Side.BACK, Side.LEFT)  # against the clock, as seen from above


@dataclass(frozen=True)
class Uneven:
    """Four walls: the plane of each, and how far each place lies behind it, in millimetres.

    A side without a table is hidden in the church and flat.
    """

    planes: volumes.Walls
    by: Mapping[Side, Face]


@dataclass(frozen=True)
class Plinth:
    walls: Uneven
    foot: float  # below the platform
    tops: tuple[float, float, float, float]  # its corners, from the front left one on


@dataclass(frozen=True)
class Panel:
    """A sunk panel with a half circle at its foot. A round window cuts through its upper edge."""

    left: tuple[Pair, Pair]  # x and z of its left edge, at the foot and at the top
    right: tuple[Pair, Pair]
    round_foot: tuple[float, float, float]  # x and z of the middle of the half circle, its radius
    window: tuple[float, float, float, float]  # the same, with half its width and half its height
    floor: Face  # how far it lies behind the plane of the shaft


@dataclass(frozen=True)
class Shaft:
    by: Mapping[Side, Face]  # its planes are in the volumes
    tops: tuple[float, float, float, float]  # where the narrow moulding covers its end
    # The white wall over that moulding, behind the same planes. Towards the nave it is hidden.
    frieze: Mapping[Side, Face]
    panels: Mapping[Side, Panel]


@dataclass(frozen=True)
class Cornice:
    """The large cornice. Out is counted from the frieze, and up from its own lower edge."""

    profile: Sequence[Pair]
    foot: Mapping[Side, Sequence[Pair]]  # x and z of its lower edge
    lip: Mapping[Side, Sequence[tuple[float, int, int]]]  # x, how much further out, and higher


@dataclass(frozen=True)
class Opening:
    """An arched opening. Its jambs lean."""

    sill: float
    left: Pair  # x at the sill and where the arch begins
    right: Pair
    spring: float  # where that is
    arch: Sequence[int]  # how far it is from the middle there, every 15 degrees from the right


@dataclass(frozen=True)
class Room:
    """What is inside of the bell chamber: a square room under a vault with four curved sides."""

    walls: tuple[float, float, float, float]  # x0, y0, x1, y1
    floor: float
    springs: tuple[float, float, float, float]  # where the vault begins on each side, by `ROUND`
    top: float


@dataclass(frozen=True)
class Belfry:
    by: Mapping[Side, Face]
    foot: float  # inside the large cornice
    openings: Mapping[Side, Opening]
    room: Room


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
    cornice: Cornice
    belfry: Belfry
    roof: Roof
    drum: Eight
    foot: Eight  # of the spire
    spire: Eight
