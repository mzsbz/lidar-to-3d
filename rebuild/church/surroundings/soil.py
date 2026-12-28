"""The paving, the lawns, the bank, the path above it, and the side at the edge.

Entries 162, 163, 165 to 169, 181, 182, 187 and 234 of the parts list. Runs in Blender only.
"""

from collections.abc import Callable, Sequence
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit import Material, paving
from rebuild.church.kit.bodies import inset
from rebuild.church.kit.objects import finish, together
from rebuild.church.surroundings import plan
from rebuild.church.surroundings.levels import Ground
from rebuild.church.surroundings.lying import Level, apart, sheet
from rebuild.church.volumes import EDGE
from rebuild.for_blender.nodes import Nodes, srgb
from rebuild.for_blender.site import Site, mesh_object
from rebuild.outlines import Mark, Outline
from rebuild.volumes import Shape

_LIGHT = (167, 168, 169)  # stones that are laid one by one
_STRIP = 163
# Where the forecourt becomes the ground beside the church, and that the ground behind it.
_FRONT, _BACK = -1.35, 48.2
SIDE = 0.40  # how deep the side goes
# How high soil lies over the paving that runs in below it, by how far its line is away.
_LIP = ((0.0, 0.05, 0.14, 0.32, 0.60), (-0.022, 0.006, 0.014, 0.010, 0.0))


def build(site: Site, ground: Ground) -> None:
    _paving(site, ground)
    for number, (side, line) in enumerate((("left", plan.LAWN_LEFT), ("right", plan.LAWN_RIGHT))):
        level = _over_the_paving(ground.yard, line)
        lawn = sheet("Lawn", line, level, Material.GRASS, lines=_rows(line))
        site.add(lawn, f"Lawn {number + 1}, {side}", entry=181, seen="seen")
    for name, line, seen in (
        ("between the stairs", plan.BANK, "seen"), ("on the left", plan.BED_LEFT, "seen"),
        ("on the right", plan.BED_RIGHT, "partly seen"),
    ):  # fmt: skip
        level = ground.bank if line is plan.BANK else _over_the_paving(ground.bank, line)
        rows = [] if line is plan.BANK else _rows(line)
        bank = sheet("Bank", line, level, Material.GRASS, 0.125, _beside_the_stairs, rows)
        site.add(bank, f"Bank {name}", entry=182, seen=seen)
    upper = sheet("Path", plan.UPPER_PATH, ground.upper, Material.EARTH, 0.125, _before)
    site.add(upper, "Path above the bank", entry=187, seen="seen")
    _side(site, ground)


def _paving(site: Site, ground: Ground) -> None:
    marks = site.outlines("ground").outlines
    light = [mark for mark in marks if mark.entry in _LIGHT and mark.kind is Mark.REPAIR]
    laid = paving.lay(
        "Paving", plan.PAVING, ground.yard, [paving.inlay(mark) for mark in light], plan.HOLES
    )
    for thing in (laid.ground, *laid.inlays):
        _end_at_the_edge(thing, ground)
    rest = laid.ground
    strip = [mark for mark in marks if mark.entry == _STRIP]
    parts: list[tuple[int, str, str, Callable[[np.ndarray], np.ndarray]]] = [
        (_STRIP, "Light strip across the way", "partly seen", lambda at: _any(strip, at)),
        (162, "Paving before the church", "seen", lambda at: _across(at, 12.8, _FRONT, 0) < 0),
        (166, "Paving behind the church", "seen", lambda at: _across(at, 9.8, _BACK, 45) > 0),
        (165, "Paving left of the church", "seen", lambda at: at[:, 0] < 0),
    ]
    for entry, name, seen, is_part in parts:
        site.add(apart(rest, name, is_part), name, entry=entry, seen=seen)
    site.add(rest, "Paving right of the church", entry=165, seen="seen")
    flowers: dict[int, list[Any]] = {}
    for mark, stones in zip(light, laid.inlays, strict=True):
        if mark.entry == 167:
            # The single stones have no place of their own. They lie beside the fifth flower.
            flowers.setdefault(mark.place or 5, []).append(stones)
        else:
            what = "platform" if mark.entry == 168 else "paths and rear wing"
            name = f"Light border {mark.number} along the {what}"
            site.add(stones, name, entry=mark.entry, seen=mark.seen)
    for number, petals in sorted(flowers.items()):
        site.add(together(*petals), f"Flower {number} in the paving", entry=167, seen="seen")


def _end_at_the_edge(thing: Any, ground: Ground) -> None:
    """The rows of stones around a flower run on a little beyond it."""
    places = np.empty(3 * len(thing.data.vertices), np.float32)
    thing.data.vertices.foreach_get("co", places)
    places = places.reshape(-1, 3)
    outside = plan.is_outside(places[:, :2])
    nearest, along, _ = plan.to_edge(places[outside, :2])
    places[outside] = np.column_stack([nearest, ground.edge(along)])
    thing.data.vertices.foreach_set("co", places.ravel())


def _across(middles: np.ndarray, wide: float, line: float, under: float) -> np.ndarray:
    """How far each place is behind a line across. Under the church, which hides it, the line lies
    further in, so that the paving there goes with that before or behind the church."""
    x, y, _ = middles.T
    return y - np.where(np.abs(x) < wide, under, line)


def _rows(line: Sequence[plan.Pair]) -> list[list[plan.Pair]]:
    """More corners where the soil comes up out of the joints, so that its edge is no zigzag."""
    return [inset(line, away) for away in _LIP[0][1:3]]


def _before(places: np.ndarray) -> np.ndarray:
    """The front border of the upper path, which one sees over the last step."""
    return (places[:, 1] < 55.3) & _is_off_the_edge(places)


def _beside_the_stairs(places: np.ndarray) -> np.ndarray:
    """The border that one sees below the lips of the steps, and that at the upper path."""
    x, y = places.T
    sides = (*plan.STAIRS_LEFT, *plan.STAIRS_RIGHT)
    is_beside = np.min([np.abs(x - side) for side in sides], axis=0) < 0.03
    return ((y > 51.6) & is_beside | (y > plan.RIM - 0.01)) & _is_off_the_edge(places)


def _is_off_the_edge(places: np.ndarray) -> np.ndarray:
    """There the side of the ground goes down already."""
    return plan.to_edge(places)[2] > 0.005


def _any(marks: Sequence[Outline], middles: np.ndarray) -> np.ndarray:
    return np.any([mark.inside(middles[:, :2]) > 0 for mark in marks], axis=0)


def _over_the_paving(level: Level, line: Sequence[plan.Pair]) -> Level:
    """Soil that comes up out of the joints at its line, and hides the paving behind it."""
    # Not along the edge of the ground, where it is cut off, nor beside the stairs and at the rim.
    _, _, inside = plan.to_edge(np.array(line, float))
    border = [
        (x, y)
        for (x, y), away in zip(line, inside, strict=True)
        if away > 0.005 and abs(x) > 13.065 and y < plan.RIM - 0.01
    ]

    def result(places: np.ndarray) -> np.ndarray:
        calm = np.clip(plan.to_edge(places)[2] / 0.3, 0, 1)
        return level(places) + calm * np.interp(plan.away(places, border), *_LIP)

    return result


def _side(site: Site, ground: Ground) -> None:
    material = bpy.data.materials.new("Side of the ground")
    Nodes(material).finish(srgb(150, 146, 141), roughness=0.9)
    ring, along = plan.RING_OF_EDGE, plan.ALONG_EDGE
    top = ground.edge(along[:-1])
    first = [int(np.linalg.norm(ring - corner, axis=1).argmin()) for corner in np.array(EDGE)]
    names = ("in front", "on the right", "at the slant behind right", "behind", "on the left")
    for number, name in enumerate(names):
        last = first[number + 1] if number + 1 < len(first) else len(ring)
        rows = np.arange(first[number], last + 1) % len(ring)
        count = len(rows)
        vertices = np.concatenate(
            [np.column_stack([ring[rows], top[rows] - down]) for down in (SIDE, 0.0)]
        )
        faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
        thing = mesh_object(Shape("Side", vertices, faces))
        finish(thing)
        thing.data.materials.append(material)
        site.add(thing, f"Side of the ground {name}", entry=234, seen="invented")
