"""What is in the bell chambers: beams, bells with yokes and clappers, boards. Runs in Blender only.

Entries 64 to 70, 72, 216, 218 and 219 of the parts list. The measures count along x, y and z of the
church. All wood is old and has no paint.
"""

from collections.abc import Callable, Sequence
from typing import Any

import numpy as np

from rebuild.church import kit
from rebuild.church.kit import paint
from rebuild.church.kit.objects import joined, made, together
from rebuild.church.kit.relief import Pair
from rebuild.church.towers.measures import Bell, Bells, Board, Box, Measures, Yoke
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.volumes import Shape, box

_AROUND = 48  # corners of a bell's ring
_WORN = 0.007  # metres: the radius of the edges of sawn wood
_THIN = 0.003  # and of a thin board
_ROD, _HANGER = 0.011, 0.010  # half as thick as the irons of a yoke, and as what carries bowls
_WIRE = 0.006  # the same of what a clapper hangs on
_YOKE, _BEAM, _BOARD = 0.35, 0.2, 0.55  # how light the wood is, from 0 to 1

type Place = tuple[float, float, float]


def build(site: Site, tower: Measures) -> None:
    name, bells = tower.name, tower.bells
    for where, bell, yoke, entry in (
        ("front", bells.front, bells.yokes[0], 64),
        ("rear", bells.rear, bells.yokes[1], 65),
    ):
        what = f"{where} bell of the {name} tower"
        thing = made(_turned("Bell", bell), kit.Material.BRONZE)
        site.add(thing, what.capitalize(), entry=entry, seen=bell.seen)
        bar, head = _yoke(yoke)
        site.add(bar, f"Yoke of the {what}", entry=67, seen=yoke.seen[0])
        site.add(head, f"Head on the yoke of the {what}", entry=68, seen=yoke.seen[1])

    clapper = _round("Clapper", bells.clapper.foot, bells.clapper.way, bells.clapper.profile)
    if bells.rod:
        clapper = joined("Clapper", [clapper, tube("Rod", bells.rod, _WIRE, 8)])
    thing = made(clapper, kit.Material.BARE_METAL)
    site.add(thing, f"Clapper of the {name} tower's front bell", entry=66, seen="partly seen")

    for number, boxes in enumerate(bells.beams, 1):
        thing = _wood(_boxes("Beam", boxes), _BEAM)
        site.add(thing, f"Beam {number} of the {name} tower", entry=69, seen="partly seen")
    for number, boards in enumerate(bells.boards, 1):
        thing = _wood(joined("Board", [_board(board) for board in boards]), _BOARD, _THIN)
        site.add(thing, f"Board {number} of the {name} tower", entry=72, seen="partly seen")
    for number, post in enumerate(bells.posts, 1):
        thing = _wood(box("Post", post), _BEAM)
        site.add(thing, f"Post {number} of the {name} tower", entry=218, seen="partly seen")
    for number, (x, y, tops, high) in enumerate(bells.across, 1):
        thing = _wood(_sloping(x, y, tops, high), _BEAM)
        site.add(thing, f"Cross beam {number} of the {name} tower", entry=216, seen="partly seen")
    _bowls(site, name, bells)


def _bowls(site: Site, name: str, bells: Bells) -> None:
    """One alone under a board, and two of them, one in the other, on a bent iron."""
    if not bells.bowls:
        return
    single, nested = bells.bowls
    thing = made(joined("Bowl", [_turned("Bowl", bowl) for bowl in single]), kit.Material.BRONZE)
    site.add(thing, f"Bowl-shaped bell of the {name} tower", entry=70, seen="partly seen")
    x, y, _ = nested[0].rim
    top = max(z for _, _, z in bells.hanger)
    low = nested[-1].rim[2] + nested[-1].inside[-1][1] - 0.02
    bolt = tube("Bolt", [(x, y, low), (x, y, top)], _HANGER, 8)
    irons = joined("Hanger", [tube("Hanger", bells.hanger, _HANGER, 8), bolt])
    bowls = joined("Bowls", [_turned("Bowl", bowl) for bowl in nested])
    thing = together(made(bowls, kit.Material.BRONZE), made(irons, kit.Material.BARE_METAL))
    site.add(thing, f"Two small bells of the {name} tower", entry=219, seen="partly seen")


def _wood(shape: Shape, tone: float, soft: float = _WORN) -> Any:
    thing = made(shape, kit.Material.PAINTED_WOOD, soft=soft)
    paint.bare(thing, tone=tone)
    return thing


def _boxes(name: str, boxes: Sequence[Box]) -> Shape:
    return joined(name, [box(name, one) for one in boxes])


def _turned(name: str, bell: Bell) -> Shape:
    """Its outside and its inside as one body. Both end at the axis, one above the other."""
    along = (*bell.lean, 1.0)
    return _round(name, bell.rim, along, [*reversed(bell.outside), *bell.inside], along_z=True)


def _round(
    name: str, foot: Place, way: Place, profile: Sequence[Pair], along_z: bool = False
) -> Shape:
    """Rings square to a line. The profile is radius and how far along the line, or how far up."""
    line = np.array(way, float)
    axis = line / np.linalg.norm(line)
    side = np.cross(axis, (0.0, 1.0, 0.0))
    side /= np.linalg.norm(side)
    angles = np.linspace(0, 2 * np.pi, _AROUND if along_z else _AROUND // 2, endpoint=False)
    ring = np.outer(np.cos(angles), side) + np.outer(np.sin(angles), np.cross(axis, side))
    step = line if along_z else axis
    return lofted(name, [np.array(foot) + step * at + radius * ring for radius, at in profile])


def _yoke(yoke: Yoke) -> tuple[Any, Any]:
    middle = sum(x for x, _ in yoke.bar) / len(yoke.bar)
    faces = [lambda x, z, at=at: at[0] + at[1] * (x - middle) for at in yoke.bar_at]
    bar = _wood(_sawn("Bar", yoke.bar, faces), _YOKE)
    *ends, leans = yoke.head_at
    foot = min(z for _, z in yoke.head)
    faces = [lambda x, z, at=at: at + leans * (z - foot) for at in ends]
    head = _wood(_sawn("Head", yoke.head, faces), _YOKE)
    irons = joined("Irons", [tube("Iron", path, _ROD, 8) for path in yoke.irons])
    return bar, together(head, made(irons, kit.Material.BARE_METAL))


def _sawn(name: str, outline: Sequence[Pair], faces: Sequence[Callable[..., Any]]) -> Shape:
    """A thick board with an outline in x and z. Its front and its back say where they lie there."""
    x, z = np.array(outline).T
    return lofted(name, [np.stack([x, y(x, z) + 0 * x, z], axis=1) for y in faces])


def _board(board: Board) -> Shape:
    y, z = np.array(board.under).T
    section = np.concatenate([np.stack([y, z]), np.stack([y, z + board.thick])[:, ::-1]], axis=1)
    middle = sum(board.ends) / 2
    rings = []
    for x in board.ends:
        ring = np.insert(section.T, 0, x, axis=1)
        ring[:, 2] -= board.falls * (x - middle)
        rings.append(ring)
    return lofted("Board", rings)


def _sloping(x: Pair, y: Pair, tops: Pair, high: float) -> Shape:
    """A beam along x whose ends lie at different heights."""
    section = [(y[0], -high), (y[1], -high), (y[1], 0.0), (y[0], 0.0)]
    rings = [[(at, b, top + up) for b, up in section] for at, top in zip(x, tops, strict=True)]
    return lofted("Beam", [np.array(ring) for ring in rings])
