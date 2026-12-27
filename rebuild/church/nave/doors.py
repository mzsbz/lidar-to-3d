"""The side doors of the nave: frames with a round arch, two leaves, a fan of glass, the bolt of the
front ones, the hasp of the left rear one, and the step below the left front one. Runs in Blender
only.

Entries 96 to 100 and 268 of the parts list. No jamb is upright, and no two leaves hang alike: each
stands a little askew, up to 4 cm, so each has its own measures in `left_openings.py` and
`right_openings.py`.

What lies behind the leaves is a guess: a dark sheet, so that nothing shines through between them.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.builders import Bar, Disc
from rebuild.church.kit.objects import joined, made
from rebuild.church.kit.relief import Layer, Pair, rectangle, relief
from rebuild.church.kit.windows import GLASS, HELD, WOOD, panes
from rebuild.church.nave.openings import (
    DOOR_AT,
    Block,
    Block3,
    Bolt,
    Door,
    Doorstep,
    Leaf,
    Way,
    around_door,
    at,
    inside_door,
    out_of,
)
from rebuild.church.nave.shaping import Out, Place, fine, move
from rebuild.for_blender.site import Site
from rebuild.shapes import lofted, tube
from rebuild.views import Side
from rebuild.volumes import Shape, box

_DEPTH = 0.32  # how far a frame reaches into the wall
_SOFT = 0.004
_CELL = 0.13  # its faces are small enough to say for each how much paint is left
_ARCH = -0.020  # where it lies in the flat drawing, before its own measures
_ROUND = 0.065  # the corner of a block in the opening
_EDGE = 0.005  # of a block
_BLOCK_BACK = 0.26  # behind the face of the leaves
_LEVEL = 0.1  # its faces are small enough for soft tones
_THICK = 0.045  # a leaf
_PANEL, _GROOVE = 0.0115, 0.0195  # how deep a panel lies behind its leaf, and the groove in it
_BORDER = 0.018  # around the glass of a fan
_SPOKE = 0.036
_STEP_BACK = 10.6  # a doorstep goes on so far below the leaves, from the middle of the church
_NOSE = 0.013  # the round upper edge of a doorstep
_LEVELLED = 0.45  # so high over a transom that rises, its fan is level again


def build(site: Site, side: Side, doors: Sequence[Door]) -> tuple[list[Any], list[Any], list[Any]]:
    """The frames, their foot blocks, and the leaves."""
    frames, feet, leaves = [], [], []
    for it in doors:
        place, name = Place(side, it.middle), f"{it.name} side door, {side}"
        frame, blocks = _frame(place, it)
        site.add(frame, f"Frame of the {name}", entry=96, seen="seen")
        for i, block in enumerate(blocks, 1):
            site.add(block, f"Foot block {i} of the {name}", parent=frame)
        frames.append(frame)
        feet += blocks
        pair = [_leaf(place, it, leaf) for leaf in it.leaves]
        site.add(pair[0], f"Leaves of the {name}", entry=97, seen="seen")
        site.add(pair[1], f"Second leaf of the {name}", parent=pair[0])
        leaves += pair
        site.add(_behind(place, it), f"Dark behind the {name}", seen="invented", parent=pair[0])
        _fan(site, place, it, name)
    return frames, feet, leaves


def _behind(place: Place, it: Door) -> Any:
    """So that nothing shines through between the leaves."""
    foot, top = min(leaf.foot for leaf in it.leaves), it.transom[0][0] + 0.02
    ends = [(at(line, z, DOOR_AT), z) for z, line in zip((foot, foot), it.inner, strict=True)]
    around = [*ends, *((at(line, top, DOOR_AT), top) for line in reversed(it.inner))]
    thing = panes([Layer(place.flat(around), _THICK + 0.012)], glass=Material.DARK_GLASS)
    place.stand(thing, _plane(it))
    return thing


def _plane(it: Door) -> Out:
    return lambda y, z: out_of(it.leaves_at, y, z, it.middle, DOOR_AT)


def _frame(place: Place, it: Door) -> tuple[Any, list[Any]]:
    around, inside = around_door(it), inside_door(it, foot=it.foot - 1)
    arch = [p for p in around if p[1] > min(it.joints) - 0.001]
    layers = [
        Layer(fine(place.flat(around)), 0.0),
        Layer(place.flat(arch), _ARCH),
        Layer(fine(place.flat(inside)), None),
    ]
    thing = made(relief("Frame", layers, _DEPTH), Material.WHITE_PLASTER, soft=_SOFT, cell=_CELL)
    turn = np.linspace(0, 180, len(it.before))

    def measured(corners: np.ndarray) -> np.ndarray:
        x, deep, z = corners.T
        angle = np.degrees(np.arctan2(z - it.arch[1], place.along(x) - it.arch[0])) % 360
        angle = np.where(angle > 270, 0, np.minimum(angle, 180))
        share = np.interp(angle, turn, np.array(it.before) / 1000) / -_ARCH
        return np.stack([x, np.where(deep < _ARCH / 4, deep * share, deep), z], axis=1)

    move(thing, measured)
    blocks = [made(_block(place, it, block), Material.WHITE_PLASTER) for block in it.blocks]
    for part in (thing, *blocks):
        place.stand(part, lambda y, z: out_of(it.face, y, z, it.middle, DOOR_AT))
    return thing, blocks


def _block(place: Place, it: Door, block: Block) -> Shape:
    """It stands before the foot of a jamb and reaches into the opening, where its corner is round.
    Before the jamb its top slants back."""
    is_left = (block.start + block.end) / 2 < it.middle
    sign = 1 if is_left else -1
    outer, free = (block.start, block.end) if is_left else (block.end, block.start)
    jamb = at(it.inner[0 if is_left else 1], block.top, DOOR_AT) - sign * 0.002
    round_from = block.top - _ROUND
    steps = np.radians(np.linspace(0, 90, 9))
    foot = it.foot if block.foot is None else block.foot
    count = int(np.ceil((round_from - foot) / _LEVEL))
    levels = [(float(z), free, block.out) for z in np.linspace(foot, round_from, count + 1)]
    levels += [
        (
            round_from + _ROUND * float(np.sin(a)),
            free - sign * _ROUND * (1 - float(np.cos(a))),
            block.out,
        )
        for a in steps[1:]
    ]
    levels.append((block.top + 0.003, jamb, block.out - 0.003))
    levels += [(block.top + up, jamb, out) for up, out in block.cap]
    levels.append((block.top + block.cap[-1][0] + 0.003, jamb, -0.004))
    rings = []
    for z, inner, out in levels:
        inner = min(sign * inner, sign * free) * sign
        corners = [
            (outer, _BLOCK_BACK), (outer, _EDGE - out), (outer + sign * _EDGE, -out),
            # Narrow strips beside the edges: these look round, and the face between them flat.
            (outer + 2 * sign * _EDGE, -out), ((outer + inner) / 2, -out),
            (inner - 2 * sign * _EDGE, -out), (inner - sign * _EDGE, -out),
            (inner, _EDGE - out), (inner, _BLOCK_BACK),
        ]  # fmt: skip
        rings.append(np.array([(place.x(y), deep, z) for y, deep in corners]))
    return lofted("Block", rings)


def _leaf(place: Place, it: Door, leaf: Leaf) -> Any:
    fields = [
        (leaf.hinge, leaf.foot, leaf.free, leaf.top, 0.0),
        (*leaf.panel, _PANEL),
        (*leaf.groove, _GROOVE),
    ]
    if leaf.board:
        high, proud = leaf.board
        fields.append((leaf.hinge, leaf.foot, leaf.free, high, -proud))
    layers = []
    for a, low, b, up, deep in fields:
        x0, x1 = sorted((place.x(a), place.x(b)))
        layers.append(Layer(fine(rectangle(x0, low, x1, up)), deep))
    shape = relief("Leaf", layers, _THICK)
    thing = made(shape, Material.PAINTED_WOOD)
    levels, hinge, free = np.array(leaf.askew).T
    plane = _plane(it)

    def out(y: np.ndarray, z: np.ndarray) -> np.ndarray:
        share = (y - leaf.hinge) / (leaf.free - leaf.hinge)
        near, far = np.interp(z, levels, hinge), np.interp(z, levels, free)
        return plane(y, z) + (near + share * (far - near)) / 1000

    place.stand(thing, out)
    return thing


def _fan(site: Site, place: Place, it: Door, name: str) -> None:
    """The transom, a board with a moulding below it, and the glass over it with its two bars."""
    steps = [(up, out / 1000) for up, out in it.transom]
    (board, out), (glass_from, _) = steps[-2], steps[-1]
    layers = [
        Layer(place.flat(inside_door(it, HELD, board)), -out),
        Layer(place.flat(inside_door(it, -_BORDER, glass_from)), None),
        *(
            Bar((place.x(a[0]), a[1]), (place.x(b[0]), b[1]), _SPOKE).layer(-out)
            for a, b in it.bars
        ),
        Disc((place.x(it.boss[0]), it.boss[1]), it.boss[2]).layer(-out),
    ]
    fan = made(relief("Fan", layers, WOOD - out), Material.PAINTED_WOOD)
    moulding = made(_moulding(place, it, steps[:-1]), Material.PAINTED_WOOD)
    sheet = Layer(place.flat(inside_door(it, 0.004, board)), GLASS - out)
    dark = panes([sheet], glass=Material.DARK_GLASS)
    foot = steps[0][0]

    def risen(corners: np.ndarray) -> np.ndarray:
        x, deep, z = corners.T
        share = np.clip(1 - (z - foot) / _LEVELLED, 0, 1)
        return np.stack([x, deep, z + it.rises * place.sense * x * share], axis=1)

    for part in (fan, moulding, dark):
        move(part, risen)
        place.stand(part, _plane(it))
    site.add(fan, f"Fan of the {name}", entry=98, seen="seen")
    site.add(moulding, f"Moulding below the fan of the {name}", parent=fan)
    site.add(dark, f"Panes of the {name}", seen="partly seen", parent=fan)


def _moulding(place: Place, it: Door, steps: Sequence[Pair]) -> Shape:
    """From jamb to jamb across the leaves."""
    z, out = np.array(steps).T
    # Its foot lies just over the leaves, and its back in the board.
    y = np.concatenate([[0.03], -out, [0.03]])
    z = np.concatenate([z[:1], z, z[-1:]])
    ends = sorted(place.x(at(line, float(z[0]), DOOR_AT)) for line in it.inner)
    ways = zip((-1, 1), ends, strict=True)
    rings = [np.column_stack([np.full(len(z), x + side * HELD), y, z]) for side, x in ways]
    return lofted("Moulding", rings)


def bolt(site: Site, side: Side, it: Door, own: Bolt) -> None:
    """A rod in its sleeves across both leaves, with a handle, and a padlock at its end."""
    shapes = [tube("Rod", own.rod, 0.0055, 10), tube("Handle", own.handle, 0.0045, 8)]
    along, _, up = np.array(own.rod).T
    order = np.argsort(along)
    for start, end, out in own.sleeves:
        low, high = np.interp((start, end), along[order], up[order]).tolist()
        shapes.append(tube("Sleeve", [(start, out, low), (end, out, high)], 0.0088, 12))
        # What holds it on the leaf.
        z = (low + high) / 2
        shapes.append(box("Foot", (start + 0.004, -0.02, z - 0.0045, end - 0.004, out, z + 0.0045)))
    shapes += [box("Plate or padlock", around) for around in own.boxes]
    shapes.append(tube("Shackle", own.shackle, 0.003, 8))
    name = f"Bolt with a padlock on the {it.name} side door, {side}"
    thing = _on_the_leaves(it, side, joined("Bolt", shapes), Material.BARE_METAL)
    site.add(thing, name, entry=99, seen="seen")
    if own.painted:
        plates = joined("Plates", [box("Plate", around) for around in own.painted])
        plates = _on_the_leaves(it, side, plates, Material.PAINTED_WOOD)
        site.add(plates, f"Plates of the bolt on the {it.name} side door, {side}", parent=thing)


def step(site: Site, side: Side, it: Door, own: Doorstep) -> Any:
    """The doorstep: a slab on a base, both of bare mortar."""
    place = Place(side, it.middle)

    def body(name: str, ways: Sequence[tuple[float, Sequence[Pair]]]) -> Shape:
        """Through what one sees from the side at some places along: how far out, and how high."""
        return lofted(name, [np.array([(place.x(y), -x, z) for x, z in way]) for y, way in ways])

    turn = np.radians(np.linspace(0, 90, 5))
    nose = np.stack([np.cos(turn) - 1, np.sin(turn) - 1], axis=1) * _NOSE
    slab = [
        (
            along,
            [
                (_STEP_BACK, own.under), (out - 0.004, own.under), (out, own.under + 0.006),
                *((out + x, top + z) for x, z in nose.tolist()), (_STEP_BACK, top),
            ],
        )
        for along, out, top in own.slab
    ]  # fmt: skip
    inside = own.under + 0.012  # it reaches into the slab
    base = [
        (
            along,
            [
                (_STEP_BACK, own.foot), (low, own.foot), (low, own.under - 0.07), (high, inside),
                (_STEP_BACK, inside),
            ],
        )
        for along, high, low in own.base
    ]  # fmt: skip
    start, end, out, top = own.joint
    foot = own.under
    joint = [
        (along, [(_STEP_BACK, foot), (out, foot), (out, top), (_STEP_BACK, top)])
        for along in (start, end)
    ]
    shape = joined("Step", [body("Slab", slab), body("Base", base), body("Joint", joint)])
    thing = made(shape, Material.RED_PLASTER, place.spot, cell=_CELL)
    site.add(thing, f"Step below the {it.name} side door, {side}", entry=268, seen="seen")
    return thing


def hasp(site: Site, side: Side, it: Door, plate: Sequence[Block3], staple: Way) -> None:
    """What is left of an iron lock: a plate with a strap on one leaf, and a staple on the other."""
    name = f"on the {it.name} side door, {side}"
    iron = joined("Hasp", [box("Plate", around) for around in plate])
    thing = _on_the_leaves(it, side, iron, Material.BARE_METAL)
    site.add(thing, f"Hasp {name}", entry=100, seen="partly seen")
    ring = _on_the_leaves(it, side, tube("Staple", staple, 0.0045, 10), Material.BARE_METAL)
    site.add(ring, f"Staple {name}", parent=thing)


def _on_the_leaves(it: Door, side: Side, shape: Shape, material: str) -> Any:
    """Its corners count along, before the plane of the leaves, and up."""
    place, plane = Place(side, it.middle), _plane(it)
    if place.sense > 0:  # it is turned over, and its faces have to look outwards again
        shape = Shape(shape.name, shape.vertices, [face[::-1] for face in shape.faces])
    thing = made(shape, material)

    def moved(corners: np.ndarray) -> np.ndarray:
        y, before, z = corners.T
        return np.stack([place.x(y), -before - plane(y, z), z], axis=1)

    move(thing, moved)
    thing.matrix_world = place.spot.matrix
    return thing
