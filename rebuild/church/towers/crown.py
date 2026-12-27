"""What stands on the bell chambers, up to the rods. Runs in Blender only.

Entries 56 to 63 and 221 of the parts list. gables.py has the line and the outline of the gabled
cornices, and irons.py the lightning conductors.
"""

from collections.abc import Callable, Sequence
from typing import Any

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.kit.bodies import At, floor
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.wear import hollows, soil, uneven
from rebuild.church.towers import gables
from rebuild.church.towers.measures import DrumEdge, Eight, Measures, Plank, Rod
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape

_SHEET = 0.07  # how thick a roof is
_FADES = 0.05  # metres behind the lips on which the roof comes down to them
_TROUGH = 0.18  # the roof is round so far to both sides of a valley
_FILL = 0.2  # the most mortar that lies where two slopes meet. More would be inside the drum
_ABOVE = 0.15  # so far do the ridges rise at most above the tips, on their way to the drum
_SOFT = 0.012  # the radius of the corners of the eight-sided parts
_FLAT = 0.03  # a narrow strip beside each corner keeps its round shading from the flat side
_SAWN = 0.005  # the edges of a board
_HOLLOW = 0.12  # how thick the drum's wall is. Its foot is open, above the ceiling of the room
_DEEP = 0.75  # how far up that is
_AROUND, _UP = 48, 24  # pieces of a ball
_LEVEL = 0.36  # up to here above its lowest place a gabled cornice is level, and there dirt lies
_SLOPES = 0.2  # how much of that there is where it slopes
_DRIPS = 0.9  # how dark the line below its lip is
_BROWN = 0.012, 0.02  # the brown line of a spire: how far below and above its end it gets less
_SEED = 56
_POLE = 0.004  # the radius of the hole in its mesh at the top and at the foot


def build(site: Site, tower: Measures) -> None:
    name = tower.name
    thing = made(gables.cornice(tower), kit.Material.WHITE_PLASTER)
    _weather(thing, name, 56, 0.6, _on_the_level)
    _drip(thing, name, gables.below_the_lip(tower, len(thing.data.vertices)))
    site.add(thing, f"Gabled cornice of the {name} tower", entry=56, seen="seen")
    thing = made(_roof(tower), kit.Material.WHITE_PLASTER)
    _weather(thing, name, 57, 0.4, all_over=0.09)
    site.add(thing, f"Roof of the {name} tower", entry=57, seen="partly seen")

    if tower.plank:
        # It has the colour of the roof, so it was painted with it.
        thing = made(_plank(tower.plank), kit.Material.WHITE_PLASTER)
        shown = f"Board on the roof of the {name} tower"
        site.add(thing, shown, entry=221, seen="partly seen")

    rings = _rings(tower, tower.drum)
    foot, half = tower.drum.rings[0]
    inside = [
        ring_around(tower, np.full(8, half - _HOLLOW), np.full(8, z)) for z in (foot, foot + _DEEP)
    ]
    thing = made(lofted("Drum", [*reversed(rings), *inside]), kit.Material.BLUE_PLASTER)
    site.add(thing, f"Drum of the {name} tower", entry=58, seen="seen")
    thing = made(_drum_edge(tower, tower.drum_edge), kit.Material.WHITE_PLASTER)
    _weather(thing, name, 59, 0.6, all_over=0.08)
    site.add(thing, f"Cornice of the {name} drum", entry=59, seen="seen")
    thing = made(lofted("Foot", _rings(tower, tower.foot)), kit.Material.WHITE_PLASTER)
    _weather(thing, name, 60, 0.5, all_over=0.06)
    site.add(thing, f"Foot of the {name} spire", entry=60, seen="seen")
    thing = made(lofted("Spire", _rings(tower, tower.spire)), kit.Material.CREAM_PLASTER)
    _brown_foot(thing, tower)
    site.add(thing, f"{name.capitalize()} spire", entry=61, seen="seen")

    ball = tower.ball
    angles = np.radians(np.linspace(-90, 90, _UP + 1)[1:-1])
    profile = [(ball.radius * np.cos(a), ball.radius * np.sin(a)) for a in angles]
    ends = [(_POLE, -ball.radius), *profile, (_POLE, ball.radius)]
    thing = made(_turned("Ball", ball.middle, ends), kit.Material.BLUE_PLASTER)
    site.add(thing, f"Ball on the {name} spire", entry=62, seen="seen")
    thing = made(_rod(tower.rod), kit.Material.BARE_METAL)
    site.add(thing, f"Rod on the {name} spire", entry=63, seen="seen")


def _weather(
    thing: Any,
    tower: str,
    number: int,
    hollow: float,
    share: Callable[[np.ndarray], np.ndarray] = np.ones_like,
    all_over: float | np.ndarray = 0.0,
) -> None:
    """Dirt in the hollows of a body, and a thin film over all of it, from 0 to 1.

    `share` says how much of that counts at a height.
    """
    up = np.array([(thing.matrix_world @ corner.co).z for corner in thing.data.vertices])
    amount = np.maximum(hollow * hollows(thing), all_over) * share(up)
    soil(thing, amount * (0.15 + 0.85 * uneven(thing, (_SEED, tower == "left", number))))


def _on_the_level(up: np.ndarray) -> np.ndarray:
    """How much dirt lies on a gabled cornice at a height: little where it slopes."""
    return np.where(up < up.min() + _LEVEL, 1.0, _SLOPES)


def _drip(thing: Any, tower: str, below: np.ndarray) -> None:
    """The dark line that water left on the lower side of the lip of a gabled cornice."""
    up = np.array([(thing.matrix_world @ corner.co).z for corner in thing.data.vertices])
    varies = uneven(thing, (_SEED, tower == "left", 1))
    soil(thing, _DRIPS * below * _on_the_level(up) * (0.75 + 0.25 * varies))


def _brown_foot(thing: Any, tower: Measures) -> None:
    """The brown line along the lower edge of a spire. Each of its sides has its own."""
    places = np.array([(thing.matrix_world @ corner.co)[:] for corner in thing.data.vertices])
    rings = len(tower.spire.rings)
    each = len(places) // rings // len(tower.brown)
    # At a corner `ring_around` has the last places of one side and the first ones of the next.
    share, end = np.tile(np.roll(np.repeat(tower.brown, each, axis=0), -2, axis=0), (rings, 1)).T
    below, above = _BROWN
    soil(thing, np.interp(places[:, 2] - end, (-below, above), (1, 0)) * share)


def ring_around(tower: Measures, away: np.ndarray, up: np.ndarray) -> np.ndarray:
    """An eight-sided outline around the leaning axis with soft corners, one row for each place.

    `away` says how far each side is from the axis, from the right one on against the clock, and
    `up` how high. A corner lies half as high as both of its sides.
    """
    angles = np.radians(np.arange(0, 360, 45))
    out = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    along = np.stack([-np.sin(angles), np.cos(angles)], axis=1)
    after, along_after = np.roll(out, -1, axis=0), np.roll(along, -1, axis=0)
    # The corner after each side is where it meets the next one, half a quarter turn further.
    on = (np.roll(away, -1) - away * np.cos(np.pi / 4)) / np.sin(np.pi / 4)
    corners = away[:, None] * out + on[:, None] * along
    half = float(away.mean())
    soft, flat = min(_SOFT, 0.2 * half), min(_FLAT, 0.08 * half)
    run = soft * np.tan(np.pi / 8)
    inwards = -(out + after) / np.linalg.norm(out + after, axis=1)[:, None]
    places = [
        corners - along * (run + flat),
        corners - along * run,
        corners + inwards * soft * (1 / np.cos(np.pi / 8) - 1),
        corners + along_after * run,
        corners + along_after * (run + flat),
    ]
    heights = np.repeat((up + np.roll(up, -1)) / 2, len(places))
    shared = tower.shared
    middle = np.array(shared.axis) + np.outer(heights - volumes.AXIS_AT, shared.axis_lean)
    return np.column_stack([np.stack(places, axis=1).reshape(-1, 2) + middle, heights])


def _rings(tower: Measures, part: Eight) -> list[np.ndarray]:
    sides, result = np.array(part.sides) / 1000, []
    out, up = np.array(part.edge or [(0, 0)] * 8).T / 1000
    none, all_of_it = part.edge_from
    for z, half in part.rings:
        share = np.clip((z - none) / (all_of_it - none), 0, 1) if part.edge else 0.0
        away = half + sides * (1 - share) + out * share
        result.append(ring_around(tower, away, z + up * share))
    return result


def _drum_edge(tower: Measures, edge: DrumEdge) -> Shape:
    """Its cornice, from inside the drum on. On top it is nearly level up to the spire's foot."""
    half, foot, lips = (np.array(row) for row in (edge.half, edge.foot, edge.lip))
    outlines = np.array([gables.ended(np.array(edge.outline) / 1000, lip / 1000) for lip in lips])
    rings = []
    for number in range(outlines.shape[1]):
        out, up = outlines[:, number].T
        rings.append(ring_around(tower, half + out, foot + up))
    lip, top = outlines[:, -1, 0], foot + lips / 1000
    inner = tower.foot.rings[0][1]
    for away, up in (
        (half + lip - 0.008, top + 0.002),
        (np.full(8, inner + 0.14), top),
        (np.full(8, inner + 0.05), top + 0.015),
        (np.full(8, inner + 0.015), top + 0.045),
        (np.full(8, inner - 0.02), top + 0.10),
        (np.full(8, inner - _HOLLOW), top + 0.10),
    ):
        rings.append(ring_around(tower, away, up))
    return lofted("Cornice", rings, is_closed=False)


def _roof(tower: Measures) -> Shape:
    """Two crossing gables behind the lips of the cornices."""
    edge = gables.border(tower)
    outline = [tuple(place[:2]) for side in edge for place in edge[side][:-1]]
    top = roof_top(tower)
    # Its bends: along the ridges, where the gables begin, and in the valleys.
    at = {side: [edge[side][i] for i in gables.bends(tower, side)] for side in edge}
    front, right = at[Side.FRONT], at[Side.RIGHT]
    back, left = at[Side.BACK][::-1], at[Side.LEFT][::-1]
    lines = [
        [tuple(run[i][:2]) for run, i in ((one, a), (one, b), (other, b), (other, a))]
        for one, other in ((front, back), (left, right))
        for a, b in ((0, 1), (1, 2))
    ]
    middle = ((front[1][0] + back[1][0]) / 2, (left[1][1] + right[1][1]) / 2)
    inner = [(front[0][0], left[0][1]), (front[2][0], right[0][1]),
             (back[2][0], right[2][1]), (back[0][0], left[2][1])]  # fmt: skip
    lines += [[a, middle, b] for a, b in zip(inner, [*inner[1:], inner[0]], strict=True)]
    body = floor("Roof", outline, top, 0.0, lines=lines)
    x, y, z = body.vertices.T
    return Shape("Roof", np.stack([x, y, np.where(z == 0, top(x, y) - _SHEET, z)], 1), body.faces)


def roof_top(tower: Measures) -> At:
    """How high the roof is at places of x and y.

    Between the lips of two opposite cornices it would be straight. The scan shows by how much it
    lies above that.
    """
    edge = gables.border(tower)
    front, back = edge[Side.FRONT], edge[Side.BACK][::-1]  # both from the left to the right
    right, left = edge[Side.RIGHT], edge[Side.LEFT][::-1]  # both from the front to the back
    highest = max(float(run[:, 2].max()) for run in edge.values())

    def share(at: np.ndarray, start: np.ndarray, end: np.ndarray) -> np.ndarray:
        return np.clip((at - start) / (end - start), 0, 1)

    def height(at: np.ndarray, places: np.ndarray, heights: np.ndarray) -> np.ndarray:
        """As high as the lip, but where that bends upwards the roof is filled to a round trough."""
        sharp = np.interp(at, places, heights)
        around = [np.interp(at + off, places, heights) for off in np.linspace(-_TROUGH, _TROUGH, 9)]
        return np.maximum(sharp, np.mean(around, axis=0))

    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        y0, y1 = (np.interp(x, run[:, 0], run[:, 1]) for run in (front, back))
        x0, x1 = (np.interp(y, run[:, 1], run[:, 0]) for run in (left, right))
        across, along = share(y, y0, y1), share(x, x0, x1)
        deep, wide = np.minimum(y - y0, y1 - y), np.minimum(x - x0, x1 - x)
        behind = np.clip(np.minimum(deep, wide) / _FADES, 0, 1)
        corners = (front[0, 2] * (1 - along) + front[-1, 2] * along) * (1 - across) + (
            back[0, 2] * (1 - along) + back[-1, 2] * along
        ) * across

        def gables_of(
            way: Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray],
        ) -> tuple[np.ndarray, np.ndarray]:
            front_z, back_z = (way(x, run[:, 0], run[:, 2]) for run in (front, back))
            left_z, right_z = (way(y, run[:, 1], run[:, 2]) for run in (left, right))
            one = front_z * (1 - across) + back_z * across
            return one, left_z * (1 - along) + right_z * along

        # At each lip it is as high as that one, also where the lip beside it is higher.
        one, other = gables_of(np.interp)
        near = np.divide(wide, deep + wide, out=np.full_like(wide, 0.5), where=deep + wide > 0)
        lips = one * near + other * (1 - near)
        one, other = gables_of(height)
        # Where both of them rise, the corner between them is filled with mortar.
        both = np.clip(np.minimum(one, other) - corners, 0, _FILL)
        filled = np.maximum(one, other) + both + tower.roof.at(x, y)
        filled = np.minimum(filled, highest + _ABOVE)
        return lips * (1 - behind) + filled * behind

    return top


def _plank(plank: Plank) -> Shape:
    start, end = np.array(plank.ends)
    way = (end - start) / np.linalg.norm(end - start)
    right = np.cross(way, (0, 0, 1))
    right = right / np.linalg.norm(right) - (0, 0, plank.falls)
    right -= way * (right @ way)
    right /= np.linalg.norm(right)
    up = np.cross(right, way)
    half, thick = plank.wide / 2, plank.thick
    outline = [
        (-half, -_SAWN), (-half + _SAWN, 0), (half - _SAWN, 0), (half, -_SAWN),
        (half, _SAWN - thick), (half - _SAWN, -thick), (_SAWN - half, -thick),
        (-half, _SAWN - thick),
    ]  # fmt: skip
    section = np.array([a * right + b * up for a, b in outline])
    return lofted("Board", [start + section, end + section])


def _turned(name: str, middle: Sequence[float], profile: Sequence[tuple[float, float]]) -> Shape:
    """Something round around an upright axis, from its foot up: radius and height."""
    angles = 2 * np.pi * np.arange(_AROUND) / _AROUND
    round_ = np.stack([np.cos(angles), np.sin(angles), np.zeros(_AROUND)], axis=1)
    return lofted(name, [np.array(middle) + radius * round_ + (0, 0, up) for radius, up in profile])


def _rod(rod: Rod) -> Shape:
    pieces = zip((rod.lower, rod.upper), rod.radius, strict=True)
    return joined("Rod", [tube("Rod", way, radius) for way, radius in pieces])
