"""The paving, the lawns, the bank, the path above it, and the side at the edge.

Entries 162, 163, 165 to 169, 181, 182, 187 and 234 of the parts list. Runs in Blender only.
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np

from rebuild.church.kit import Material, cracks, paving
from rebuild.church.kit import ground as GROUND
from rebuild.church.kit.bodies import inset
from rebuild.church.kit.objects import finish
from rebuild.church.surroundings import cover, grass, levels, plan
from rebuild.church.surroundings.levels import Ground
from rebuild.church.surroundings.lying import Level, apart, corners, sheet, show
from rebuild.church.volumes import EDGE
from rebuild.for_blender.nodes import Nodes, srgb
from rebuild.for_blender.site import Site, mesh_object
from rebuild.outlines import Mark, Outline
from rebuild.volumes import Shape

_LIGHT = (167, 168, 169)  # stones that are laid one by one
_STRIP = 163
_PAVED = (162, _STRIP, 165, 166)
_CELL = 0.07  # metres: the size of the faces under a mark, two thirds of a stone
# Where the forecourt becomes the ground beside the church, and that the ground behind it.
_FRONT, _BACK = -1.35, 48.2
SIDE = 0.40  # how deep the side goes
# How high soil lies over the paving that runs in below it, by how far its line is away.
_LIP = ((0.0, 0.05, 0.14, 0.32, 0.60), (-0.022, 0.006, 0.014, 0.010, 0.0))
# Where no blade stands: on the square of concrete, and on the ends of the stairs.
_SQUARE = (
    levels.SQUARE[0] - 0.05, levels.SQUARE[1] - 0.05, levels.SQUARE[2] + 0.05,
    levels.SQUARE[3] + 0.05,
)  # fmt: skip
_STAIRS = [(x0 - 0.05, 54.5, x1 + 0.05, 55.45) for x0, x1 in (plan.STAIRS_LEFT, plan.STAIRS_RIGHT)]
# Joints that are filled or washed out, and earth over the stones: behind the right lawn it lies on
# them up to the bank, and at the left end of the scan.
_TINTS = (
    # Mortar in the joints beside the fourth flower, thick in one place and gone in the next.
    paving.Tint(15.75, -4.75, 0.35, 0.35, joint=0.9),
    paving.Tint(15.65, -5.4, 0.3, 0.4, joint=0.95),
    paving.Tint(16.2, -5.35, 0.22, 0.4, joint=0.15), paving.Tint(15.95, -6.0, 0.35, 0.3, joint=0.7),
    paving.Tint(15.45, -6.3, 0.3, 0.35, joint=0.4), paving.Tint(16.4, -6.6, 0.4, 0.45, joint=0.9),
    # The place before the church: earth on the left and before the steps, bare stones on the right.
    paving.Tint(-10.6, -3.0, 2.0, 0.9, light=-0.6, earth=0.32),
    paving.Tint(-7.6, -3.6, 1.5, 1.0, light=-0.4, earth=0.27),
    paving.Tint(-3.0, -6.4, 2.6, 1.1, light=-0.15, earth=0.25),
    paving.Tint(1.6, -7.0, 2.2, 1.3, light=-0.25, earth=0.28),
    paving.Tint(-0.5, -9.0, 5.0, 0.8, light=-0.8, earth=0.15),
    paving.Tint(-9.5, -6.8, 2.4, 1.6, light=0.3), paving.Tint(5.6, -4.6, 1.3, 1.8, light=-0.35),
    paving.Tint(8.2, -7.4, 1.8, 1.0, light=0.2), paving.Tint(11.8, -6.4, 1.9, 1.6, light=0.6),
    paving.Tint(12.4, -3.2, 1.4, 0.9, light=0.3, earth=0.2),
    paving.Tint(12.3, 45.8, 0.9, 1.2, joint=-0.7), paving.Tint(14.0, 5.5, 0.9, 2.6, joint=-0.7),
    paving.Tint(-13.6, 22.5, 1.4, 2.8, joint=-0.7),
    *(paving.Tint(-12.9 + 0.3 * i, 42.93 + 0.06 * i, 0.2, 0.16, joint=-0.7) for i in range(7)),
    paving.Tint(14.6, 44.8, 0.9, 0.8, earth=0.45), paving.Tint(16.3, 45.3, 1.2, 0.9, earth=0.62),
    paving.Tint(17.7, 45.3, 0.9, 1.1, earth=0.58), paving.Tint(15.3, 46.4, 1.2, 0.6, earth=0.6),
    paving.Tint(13.6, 46.4, 0.45, 1.3, earth=0.55), paving.Tint(13.9, 47.9, 0.5, 0.8, earth=0.5),
    paving.Tint(-15.3, 47.7, 0.5, 0.5, earth=0.55), paving.Tint(-15.1, 48.9, 0.5, 0.7, earth=0.3),
    paving.Tint(-14.9, 50.1, 0.7, 0.5, earth=0.45),
)  # fmt: skip


def build(site: Site, ground: Ground) -> None:
    _paving(site, ground)
    grown: list[tuple[str, Any, Sequence[plan.Pair], grass.Cover, Sequence[levels.Rectangle]]] = []
    for number, (side, line, spots) in enumerate(
        (("left", plan.LAWN_LEFT, cover.LAWN_LEFT), ("right", plan.LAWN_RIGHT, cover.LAWN_RIGHT))
    ):
        level = _over_the_paving(ground.yard, line)
        lawn = sheet("Lawn", line, level, Material.GRASS, lines=_rows(line))
        soil = _covered(lawn, spots, _border(line), 10 * number)
        site.add(lawn, f"Lawn {number + 1}, {side}", entry=181, seen="seen")
        grown.append((f"{side} lawn", lawn, line, soil, ()))
    for number, (name, line, spots, seen) in enumerate((
        ("between the stairs", plan.BANK, cover.BANK, "seen"),
        ("on the left", plan.BED_LEFT, cover.BED_LEFT, "seen"),
        ("on the right", plan.BED_RIGHT, cover.BED_RIGHT, "partly seen"),
    )):  # fmt: skip
        is_bank = line is plan.BANK
        level = ground.bank if is_bank else _over_the_paving(ground.bank, line)
        rows = [] if is_bank else _rows(line)
        bank = sheet("Bank", line, level, Material.GRASS, 0.125, _beside_the_stairs, rows)
        soil = _covered(bank, spots, [] if is_bank else _border(line), 20 + 10 * number)
        site.add(bank, f"Bank {name}", entry=182, seen=seen)
        grown.append((f"bank {name}", bank, line, soil, [_SQUARE] if is_bank else ()))
    line = plan.UPPER_PATH
    upper = sheet("Path", line, ground.upper, Material.GRASS, 0.125, _before)
    soil = _covered(upper, cover.UPPER_PATH, [], 50)
    site.add(upper, "Path above the bank", entry=187, seen="seen")
    grown.append(("path above the bank", upper, line, soil, _STAIRS))
    _side(site, ground)
    # After all of them, because each change between a thing and its parts costs an update.
    for number, (name, thing, line, soil, without) in enumerate(grown):
        blades = grass.on(thing, line, soil, 40 + number, without)
        site.add(blades, f"Grass on the {name}", seen="invented", parent=thing)


def _covered(
    thing: Any, spots: Sequence[cover.Spot], border: Sequence[plan.Pair], seed: int
) -> grass.Cover:
    """Store on a soil what lies on it, and return that for its blades."""

    def result(places: np.ndarray) -> np.ndarray:
        return cover.at(places, spots, border, seed)

    grown, green, brown, litter = result(corners(thing)[:, :2]).T
    show(
        thing,
        **{GROUND.GROWN: grown, GROUND.GREEN: green, GROUND.BROWN: brown, GROUND.LITTER: litter},
    )
    return result


def _paving(site: Site, ground: Ground) -> None:
    marks = site.outlines("ground")
    light = [m for m in marks.outlines if m.entry in _LIGHT and m.kind is Mark.REPAIR]
    laid = paving.lay(
        "Paving", plan.PAVING, ground.yard, [paving.inlay(mark) for mark in light], plan.HOLES
    )
    sheets = [laid.ground, *laid.inlays]
    for thing in sheets:
        _end_at_the_edge(thing, ground)
    paving.tint(sheets, [*_TINTS, *_earth_beside_the_lawns()])
    # The other marks of this file lie on the cement of the paths.
    own = [m for m in marks.outlines if m.entry in _PAVED and m not in light]
    pieces = cracks.put(sheets, replace(marks, outlines=tuple(own)), _CELL, GROUND.crack())
    rest = laid.ground
    parts: list[tuple[int, str, Callable[[np.ndarray], np.ndarray]]] = [
        (162, "Paving before the church", lambda at: _across(at, 12.8, _FRONT, 0) < 0),
        (166, "Paving behind the church", lambda at: _across(at, 9.8, _BACK, 45) > 0),
        (165, "Paving left of the church", lambda at: at[:, 0] < 0),
    ]
    before, behind, left = (
        site.add(apart(rest, name, is_part), name, entry=entry, seen="seen")
        for entry, name, is_part in parts
    )
    right = site.add(rest, "Paving right of the church", entry=165, seen="seen")
    for piece in pieces:
        if piece.entry == _STRIP:
            site.add(piece.thing, "Light strip across the way", entry=_STRIP, seen=piece.seen)
            continue
        beside = left if corners(piece.thing)[0, 0] < 0 else right
        parent = {162: before, 166: behind}.get(piece.entry, beside)
        site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen, parent=parent)
    for number, (thing, where, spots) in enumerate((
        (before, "before the church", grass.JOINTS_BEFORE),
        (left, "left of the church", grass.JOINTS_LEFT),
        (right, "right of the church", grass.JOINTS_RIGHT),
    )):  # fmt: skip
        blades = grass.in_joints(spots, ground.yard, 50 + number)
        site.add(blades, f"Grass in the joints {where}", seen="invented", parent=thing)
    flowers: dict[int, list[Any]] = {}
    for mark, stones in zip(light, laid.inlays, strict=True):
        if mark.entry == 167:
            # The single stones have no place of their own. They lie beside the fifth flower.
            flowers.setdefault(mark.place or 5, []).append(stones)
        else:
            what = "platform" if mark.entry == 168 else "paths and rear wing"
            name = f"Light border {mark.number} along the {what}"
            site.add(stones, name, entry=mark.entry, seen=mark.seen)
    # First all flowers and then their petals, because each change between them costs an update.
    names = {number: f"Flower {number} in the paving" for number in sorted(flowers)}
    for number, name in names.items():
        site.add(flowers[number][0], name, entry=167, seen="seen")
    for number, name in names.items():
        first, *others = flowers[number]
        for i, petal in enumerate(others, 2):
            site.add(petal, f"{name}, piece {i}", entry=167, seen="seen", parent=first)


def _earth_beside_the_lawns() -> list[paving.Tint]:
    """Where their kerbs are left out the earth lies on the stones, here more and there less."""
    random = np.random.default_rng(31)
    result = []
    for line in (plan.LAWN_LEFT, plan.LAWN_RIGHT, plan.BED_LEFT, plan.BED_RIGHT):
        border = _border(line)
        length = float(np.linalg.norm(np.diff(np.array(border), axis=0), axis=1).sum())
        for x, y in plan.at(border, np.arange(0.2, length, 0.5)):
            wide, deep = random.uniform(0.28, 0.62, 2)
            result.append(
                paving.Tint(float(x), float(y), wide, deep, earth=float(random.uniform(0.25, 0.8)))
            )
    return result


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
    border = _border(line)

    def result(places: np.ndarray) -> np.ndarray:
        calm = np.clip(plan.to_edge(places)[2] / 0.3, 0, 1)
        return level(places) + calm * np.interp(plan.away(places, border), *_LIP)

    return result


def _border(line: Sequence[plan.Pair]) -> list[plan.Pair]:
    """Where a soil meets the paving: not along the edge of the ground, where it is cut off, nor
    beside the stairs and at the rim."""
    _, _, inside = plan.to_edge(np.array(line, float))
    return [
        (x, y)
        for (x, y), away in zip(line, inside, strict=True)
        if away > 0.005 and abs(x) > 13.065 and y < plan.RIM - 0.01
    ]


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
