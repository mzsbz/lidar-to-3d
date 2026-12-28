"""Uneven walls on any side of the church, and the paint of what runs along them. Blender only.

A `slab` of `kit/bodies.py` looks to the front. Here a wall is given as it stands: *along* is x or
y, *out* is how far from the middle of the church it is, and z is up.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

from rebuild.church.kit import stone
from rebuild.church.kit.bodies import slab, with_few_faces
from rebuild.church.kit.cuts import cut_out, without_twins
from rebuild.church.kit.faces import Face
from rebuild.church.kit.objects import finish, made
from rebuild.church.kit.relief import Pair
from rebuild.for_blender import attributes
from rebuild.for_blender.site import mesh_object
from rebuild.views import Side
from rebuild.volumes import Shape

_KNOT = 0.7  # metres along a wall in which its dirt becomes more or less


def wall(
    name: str,
    side: Side,
    face: Face,
    outline: Sequence[Pair],
    back: float,
    holes: Sequence[Sequence[Pair]] = (),
    soft: float | Sequence[float] = 0.0,
    cell: float = 0.1,
    lines: Sequence[Sequence[Pair]] = (),
) -> Shape:
    """An upright body on one side of the church.

    `face` says for places along and up how far out the wall is, and `back` where it ends inside.
    `outline` and `holes` are places along and up, against the clock where along goes to the right.
    The rest is as in `slab`, and `soft` may have one number for each corner of the outline.
    """
    sense = round(sum(side.right))  # seen from the left and the back, along goes to the left

    def turned(corners: Sequence[Pair]) -> list[Pair]:
        return [(sense * a, z) for a, z in corners][::sense]

    radii = np.broadcast_to(np.array(soft, float), len(outline))[::sense].tolist()
    shape = slab(
        name,
        turned(outline),
        lambda x, z: -face.at(sense * x, z),
        -back,
        [turned(hole) for hole in holes],
        cell,
        radii,
        [turned(line) for line in lines],
    )
    x, y, z = shape.vertices.T[..., None]
    return Shape(name, x * side.right - y * side.outwards + z * side.up, shape.faces)


def behind(shape: Shape, side: Side, face: Face, gap: float) -> Shape:
    """The same body, but it ends a little before the face of the wall on another side.

    So the end of one wall does not stand out of the next one where that is uneven.
    """
    places = np.array(shape.vertices, float)
    along, out = places @ np.abs(side.right), places @ side.outwards
    over = out - (face.at(along, places[:, 2]) - gap)
    return Shape(shape.name, places - np.maximum(over, 0)[:, None] * side.outwards, shape.faces)


def coated(
    shape: Shape,
    around: int,
    *coats: tuple[str, int],
    ends: str | None = None,
    above: str | None = None,
) -> Any:
    """An object of bodies from `kit/runs.py`, whose material changes along their outline.

    `around` is how many points that outline has. Each coat is a material and the point where it
    begins, the first one at 0. The ends have that one too, unless `ends` says another. What faces
    up can have a material of its own, `above`.
    """
    thing = mesh_object(shape)
    others = [ends or coats[0][0], *([above] if above else [])]
    kinds = list(dict.fromkeys([*(material for material, _ in coats), *others]))
    begins = np.array([start for _, start in coats])
    slots = [kinds.index(material) for material, _ in coats]
    for polygon in thing.data.polygons:
        points = {corner % around for corner in polygon.vertices}
        if above and polygon.normal.z > 0.5:
            polygon.material_index = kinds.index(above)
        elif len(points) == 2:
            first = around - 1 if points == {0, around - 1} else min(points)
            polygon.material_index = slots[int((begins <= first).sum()) - 1]
        else:
            polygon.material_index = kinds.index(ends or coats[0][0])
    finish(thing, *kinds)
    return thing


def bleached(thing: Any, share: float) -> None:
    """Take the paint of a thing away all over: 0 is none of it, and 1 leaves only a dusty film.

    Where some of it is left, and where dirt lies on it, comes from outlines.
    """
    values = np.full(len(thing.data.vertices), share, float)
    attributes.write(thing.data, "tint_dust", "FLOAT", "POINT", values)


def grown(
    thing: Any,
    shares: Sequence[float],
    axis: int,
    seed: int,
    differs: float = 0.3,
    along: Sequence[Pair] = ((0, 0),),
) -> None:
    """Store how much dirt and black growth lies on bodies from `kit/runs.py`, as in `differing`."""
    found = differing(thing, shares, axis, seed, differs, along)
    attributes.write(thing.data, stone.GROWTH, "FLOAT", "POINT", found)


def differing(
    thing: Any,
    shares: Sequence[float],
    axis: int,
    seed: int,
    differs: float,
    along: Sequence[Pair] = ((0, 0),),
) -> np.ndarray:
    """A share from 0 to 1 for each corner of such bodies.

    `shares` are those of the points of their outline. Along the wall, which is x or y by its
    `axis`, half a share goes up and down by `differs`, and none or all of it stays. `along` is
    by how much a half is more there, at some places of the wall.
    """
    places = np.array([corner.co[:] for corner in thing.data.vertices])[:, axis]
    usual = np.tile(shares, len(places) // len(shares))
    knots = np.arange(places.min(), places.max() + _KNOT, _KNOT)
    more = np.random.default_rng(seed).uniform(-1, 1, len(knots)) * differs
    more = np.interp(places, knots, more) + np.interp(places, *np.array(along, float).T)
    return np.clip(usual + 4 * more * usual * (1 - usual), 0, 1)


def upright(shape: Shape, side: Side, material: str, cuts: Sequence[Shape] = ()) -> Any:
    """An object of such a wall, without the bodies that are cut out of it, one after the other. Its
    back has few faces."""
    hidden = -side.outwards
    thing = made(shape, material)
    if cuts:
        without_twins(thing)
    for body in cuts:
        cut_out(thing, [body])
    return with_few_faces(thing, lambda face: face.normal.dot(hidden.tolist()) > 0.9999)
