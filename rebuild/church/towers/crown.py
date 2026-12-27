"""What stands on the bell chambers: roofs, drums and spires. Runs in Blender only.

Entries 57, 58, 60 and 61 of the parts list. The cornices, balls and rods are not built yet.
"""

from collections.abc import Sequence

import numpy as np

from rebuild.church import kit, volumes
from rebuild.church.kit.bodies import floor
from rebuild.church.kit.objects import made
from rebuild.church.kit.relief import Pair
from rebuild.church.towers.measures import Eight, Measures, Roof
from rebuild.church.towers.walls import turned
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted
from rebuild.views import Side
from rebuild.volumes import Shape

_SHEET = 0.07  # how thick a roof is
_SOFT = 0.012  # the radius of the corners of the eight-sided parts
_FLAT = 0.03  # a narrow strip beside each corner keeps its round shading from the flat side
_HOLLOW = 0.12  # how thick the drum's wall is. Its foot is open, above the ceiling of the room
_DEEP = 0.75  # how far up that is


def build(site: Site, tower: Measures) -> None:
    name = tower.name
    thing = made(_roof(tower.roof), kit.Material.WHITE_PLASTER)
    site.add(thing, f"Roof of the {name} tower", entry=57, seen="partly seen")

    drum = list(tower.drum.rings)
    foot, half = drum[0]
    inside = [(foot, half - _HOLLOW), (foot + _DEEP, half - _HOLLOW)]
    thing = made(_eight(tower, tower.drum, [*reversed(drum), *inside]), kit.Material.BLUE_PLASTER)
    site.add(thing, f"Drum of the {name} tower", entry=58, seen="seen")
    thing = made(_eight(tower, tower.foot, tower.foot.rings), kit.Material.WHITE_PLASTER)
    site.add(thing, f"Foot of the {name} spire", entry=60, seen="seen")
    thing = made(_eight(tower, tower.spire, tower.spire.rings), kit.Material.CREAM_PLASTER)
    site.add(thing, f"{name.capitalize()} spire", entry=61, seen="seen")


def _eight(tower: Measures, part: Eight, rings: Sequence[Pair]) -> Shape:
    """A body around the leaning axis, through eight-sided outlines, given as z and half width."""
    angles = np.radians(np.arange(0, 360, 45))
    out = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    along = np.stack([-np.sin(angles), np.cos(angles)], axis=1)
    after, along_after = np.roll(out, -1, axis=0), np.roll(along, -1, axis=0)
    shared, result = tower.shared, []
    for z, half in rings:
        middle = np.array(shared.axis) + np.array(shared.axis_lean) * (z - volumes.AXIS_AT)
        away = half + np.array(part.sides) / 1000
        # The corner after each side is where it meets the next one, half a quarter turn further.
        on = (np.roll(away, -1) - away * np.cos(np.pi / 4)) / np.sin(np.pi / 4)
        corners = away[:, None] * out + on[:, None] * along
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
        ring = np.stack(places, axis=1).reshape(-1, 2) + middle
        result.append(np.insert(ring, 2, z, axis=1))
    return lofted("Eight", result)


def _roof(roof: Roof) -> Shape:
    """Two crossing gables. The scan shows how far above their lines it lies."""
    lips = {side: np.array(places) for side, places in roof.lips.items()}
    edge = {side: turned(side, p[:, 0], p[:, 1], p[:, 2]) for side, p in lips.items()}
    front, back = edge[Side.FRONT], edge[Side.BACK][::-1]  # both from the left to the right
    right, left = edge[Side.RIGHT], edge[Side.LEFT][::-1]  # both from the front to the back
    x0, x1 = left[:, 0].mean(), right[:, 0].mean()
    y0, y1 = front[:, 1].mean(), back[:, 1].mean()

    def between(share: np.ndarray, *heights: np.ndarray) -> np.ndarray:
        share = np.clip(share, 0, 1)
        return heights[0] * (1 - share) + heights[1] * share

    def top(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        along = [np.interp(x, run[:, 0], run[:, 2]) for run in (front, back)]
        across = [np.interp(y, run[:, 1], run[:, 2]) for run in (left, right)]
        gables = between((y - y0) / (y1 - y0), *along), between((x - x0) / (x1 - x0), *across)
        return np.maximum(*gables) + np.maximum(roof.by.at(x, y), -0.02)

    outline = [
        tuple(place[:2]) for run in (front, right, back[::-1], left[::-1]) for place in run[:-1]
    ]
    # Its bends: along the ridges, where the gables begin, and in the valleys.
    lines = [
        [tuple(run[i][:2]) for run, i in ((one, a), (one, b), (other, b), (other, a))]
        for one, other in ((front, back), (left, right))
        for a, b in ((1, 2), (2, 3))
    ]
    middle = ((front[2, 0] + back[2, 0]) / 2, (left[2, 1] + right[2, 1]) / 2)
    inner = [(front[1, 0], left[1, 1]), (front[3, 0], right[1, 1]),
             (back[3, 0], right[3, 1]), (back[1, 0], left[3, 1])]  # fmt: skip
    lines += [[a, middle, b] for a, b in zip(inner, [*inner[1:], inner[0]], strict=True)]
    body = floor("Roof", outline, top, 0.0, lines=lines)
    x, y, z = body.vertices.T
    return Shape("Roof", np.stack([x, y, np.where(z == 0, top(x, y) - _SHEET, z)], 1), body.faces)
