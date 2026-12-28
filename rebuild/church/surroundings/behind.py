"""What stands in the ground: both stairs, the kerb and the rim of the bank, the square of concrete
on it, and the round kerb on the right.

Entries 180, 183 to 185 and 188 of the parts list. Runs in Blender only.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material, stone
from rebuild.church.kit import ground as GROUND
from rebuild.church.kit.bodies import along
from rebuild.church.kit.objects import made
from rebuild.church.surroundings import levels, plan
from rebuild.church.surroundings.levels import Ground
from rebuild.church.surroundings.lying import Level, body, corners, sheet, show
from rebuild.for_blender.site import Site
from rebuild.volumes import Shape

_SOFT = 0.015
_KERB_WIDE = 0.12  # not seen
_RIM_WIDE = 0.12
# A step: its face, and how it goes back below it, in metres.
_FACE, _BACK, _DOWN = 0.045, 0.09, 0.125
_EDGE = 0.010
_BAND = 0.12  # what is left of the stairs behind the last lip
_LIGHT, _FADES = 0.10, 0.012  # how wide the light edges of a tread are, and how fast they end
_RING_WIDE = 0.10  # the round kerb. Its top is seen only up to 8 cm from its face
_EARTH = 0.03  # how far the earth in it lies below its top


def build(site: Site, ground: Ground) -> None:
    for name, sides, treads, seen in (
        ("Left stairs", plan.STAIRS_LEFT, levels.TREADS_LEFT, "seen"),
        ("Right stairs", plan.STAIRS_RIGHT, levels.TREADS_RIGHT, "partly seen"),
    ):
        x0, x1 = sides
        ends = np.array([0, _LIGHT, _LIGHT + _FADES])
        places = np.sort(np.concatenate([np.linspace(x0, x1, 13), x0 + ends[1:], x1 - ends[1:]]))

        def section(
            x: float, sides: plan.Pair = sides, treads: levels.Treads = treads
        ) -> Sequence[plan.Pair]:
            return _section(treads, (x - sides[0]) / (sides[1] - sides[0]))

        stairs = made(along("Stairs", places.tolist(), section), Material.CEMENT)
        # Along its lip and at its ends each tread has kept its light skin.
        is_inside = np.minimum(places - x0, x1 - places) > _LIGHT + _FADES / 2
        inner = np.outer(is_inside, _is_inner(len(treads))).ravel()
        show(stairs, **{stone.TRODDEN: 0.15 + 0.65 * inner, stone.BLUISH: 0.75 * inner})
        entry = 184 if sides is plan.STAIRS_LEFT else 185
        site.add(stairs, f"{name} behind the church", entry=entry, seen=seen)

    def below(places: np.ndarray) -> np.ndarray:
        return ground.yard(places) - 0.15

    back = plan.beside(plan.KERB, _KERB_WIDE)
    kerb = body("Kerb", [*plan.KERB[::-1], *back], ground.kerb, below, soft=_SOFT)
    _add(site, kerb, "Kerb at the foot of the bank", 183, 0.45, ground.yard)
    start, end = plan.STAIRS_LEFT[1] - 0.01, plan.STAIRS_RIGHT[0] + 0.01
    front, behind = plan.RIM - _RIM_WIDE / 2 + 0.01, plan.RIM + _RIM_WIDE / 2 + 0.01
    outline = [(start, front), (end, front), (end, behind), (start, behind)]

    def top(places: np.ndarray) -> np.ndarray:
        return levels.rim(places[:, 0])

    rim = body("Rim", outline, top, lambda places: top(places) - 0.40, soft=_SOFT)
    _add(site, rim, "Rim of the bank", 183, 0.4, ground.bank)

    x0, y0, x1, y1 = levels.SQUARE
    square = body(
        "Square",
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
        lambda places: np.full(len(places), levels.SQUARE_TOP),
        lambda places: np.full(len(places), levels.SQUARE_TOP - 0.40),
        soft=_SOFT,
    )
    _add(site, square, "Square of concrete on the bank", 188, 0.45, ground.bank)
    _round_kerb(site, ground)


def _add(site: Site, shape: Shape, name: str, entry: int, worn: float, foot: Level) -> Any:
    """A body of cement that stands in the ground, with dirt that comes up its sides."""
    thing = made(shape, Material.CEMENT)
    places = corners(thing)
    growth = 0.05 + 0.25 * (places[:, 2] < foot(places[:, :2]))
    show(thing, **{stone.TRODDEN: worn, stone.GROWTH: growth})
    return site.add(thing, name, entry=entry, seen="seen")


def _section(treads: levels.Treads, share: float) -> Sequence[plan.Pair]:
    """The stairs in y and z, at a share of their width from the left."""
    line: list[plan.Pair] = []
    for number, (lip, left, right) in enumerate(treads):
        high = left + share * (right - left)
        if number:
            line.append((lip + _BACK, line[-1][1]))
        else:
            line.append((lip + _BACK, high - 0.45))
        line += [
            (lip + _BACK, high - _DOWN), (lip, high - _FACE), (lip, high - _EDGE),
            (lip + 0.3 * _EDGE, high - 0.3 * _EDGE), (lip + _EDGE, high),
            (lip + _LIGHT, high), (lip + _LIGHT + _FADES, high),
        ]  # fmt: skip
    end, high = treads[-1][0] + _BAND, line[-1][1]
    return [*line, (end, high), (end, high - 0.40)]


def _is_inner(count: int) -> np.ndarray:
    """Which places of such a section lie on the grey inner part of a tread. The first place of a
    step is the back end of the tread below it, and its last one begins its own."""
    result = np.tile([1.0, 0, 0, 0, 0, 0, 0, 1], count)
    result[[0, -1]] = 0  # there is none below the first, and the last is only a band
    return np.append(result, [0, 0])


def _round_kerb(site: Site, ground: Ground) -> None:
    def top(places: np.ndarray) -> np.ndarray:
        there, high, slopes = levels.RING_TOP
        return high + (places - there) @ np.array(slopes)

    ring = body(
        "Ring",
        plan.ring(),
        top,
        lambda places: ground.yard(places) - 0.12,
        soft=_SOFT,
        holes=[plan.ring(_RING_WIDE)],
    )
    kerb = _add(site, ring, "Round kerb where a tree stood", 180, 0.85, ground.yard)
    earth = sheet(
        "Earth",
        plan.ring(_RING_WIDE - 0.02),
        lambda places: top(places) - _EARTH,
        Material.EARTH,
        0.125,
    )
    show(earth, **{GROUND.BROWN: 0.6, GROUND.LITTER: 0.5})
    site.add(earth, "Earth in the round kerb", seen="invented", parent=kerb)
