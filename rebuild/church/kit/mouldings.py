"""Cornices and other mouldings along a wall, also with a crumbled edge. Runs in Blender only."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rebuild.church.kit import Material
from rebuild.church.kit.objects import finish, made
from rebuild.for_blender.site import RefusedError, mesh_object
from rebuild.shapes import lofted, swept

type Pair = tuple[float, float]
type Place = tuple[float, float, float]

_PIECE = 0.015  # metres: about how long and how high a face of a broken place is
_LUMP = 0.05  # and from one lump to the next


@dataclass(frozen=True)
class Broken:
    """A place where the edge of a cornice has crumbled away.

    `at` is its middle along the path, in metres from the start. At most `depth` of the edge is
    gone there: all that stands out so far, or only what lies less than `high` below its top.
    """

    at: float
    length: float
    depth: float
    high: float | None = None

    @property
    def ends(self) -> Pair:
        return self.at - self.length / 2, self.at + self.length / 2


def moulding(
    profile: Sequence[Pair],
    path: Sequence[Place],
    material: str,
    is_closed: bool = False,
    broken: Sequence[Broken] = (),
    core: str = Material.CEMENT,
    seed: int = 0,
) -> Any:
    """A profile along a level path, in one piece with a mitre at each corner.

    Each point of the profile is how far it stands out from the path, and how high it is above it.
    The path runs around the building against the clock as seen from above. At the `broken` places
    the edge has crumbled away, and one sees the `core`. `seed` changes how it broke.
    """
    if not broken:
        return made(swept("Moulding", profile, path, is_closed=is_closed), material)
    outline = crumbling(profile, broken)
    shape = swept("Moulding", outline, path, is_closed=is_closed)
    corners = shape.vertices.reshape(len(path), len(outline), 3)
    points = np.array(path, float)
    if is_closed:
        corners, points = (
            np.concatenate([corners, corners[:1]]),
            np.concatenate([points, points[:1]]),
        )
    runs = np.diff(points, axis=0)
    lengths = np.linalg.norm(runs, axis=1)
    starts = np.concatenate([[0.0], np.cumsum(lengths)])
    for place in broken:
        if place.ends[0] < 0 or place.ends[1] > starts[-1]:
            raise RefusedError(
                f"the broken place at {place.at:g} m reaches beyond an end of its cornice, which "
                f"is {starts[-1]:g} m long"
            )

    sections, bare = [], []
    for i, way in enumerate(runs / lengths[:, None]):
        outwards = np.array([way[1], -way[0], 0.0])
        # How far along the path each corner lies at both ends of this run, which have mitres.
        first, last = (starts[i] + (corners[k] - points[i]) @ way for k in (i, i + 1))
        here = [place for place in broken if starts[i] <= place.at < starts[i + 1]]
        for place in here:
            if place.ends[0] < first.max() or place.ends[1] > last.min():
                raise RefusedError(
                    f"the broken place at {place.at:g} m reaches around a bend of its cornice. "
                    "Give one place on each side of the bend"
                )
        sections.append(corners[i])
        bare.append(np.zeros(len(outline), bool))
        for at in stations(here):
            gone = crumbled(outline, at, here, seed)
            square = corners[i] + (at - first)[:, None] * way
            sections.append(square - gone[:, None] * outwards)
            bare.append(bared(outline, gone))
    if not is_closed:
        sections.append(corners[-1])
        bare.append(np.zeros(len(outline), bool))
    thing = mesh_object(lofted("Moulding", sections, is_closed))
    paint_the_core(thing, bare)
    finish(thing, material, core)
    return thing


def crumbling(profile: Sequence[Pair], broken: Sequence[Broken]) -> list[Pair]:
    """The same outline with more corners, where something of it breaks off."""
    corners = [(float(out), float(up)) for out, up in profile]
    for place in broken:
        most = max(out for out, _ in corners)
        if place.depth <= 0 or place.length <= 0:
            raise RefusedError(
                f"a broken place {place.depth:g} m deep and {place.length:g} m long is none"
            )
        if place.depth >= most:
            raise RefusedError(
                f"a broken place {place.depth:g} m deep is deeper than its edge, which stands out "
                f"by {most:g} m"
            )
        least = most - place.depth
        corners = _cut(corners, 0, least, -np.inf)
        lowest = _lowest(np.array(corners), place)
        corners = _finer(_cut(corners, 1, lowest, least), least, lowest)
    return corners


def stations(broken: Sequence[Broken]) -> list[float]:
    """Where a cornice needs a section, so that these places break off unevenly."""
    counts = [max(2, int(np.ceil(place.length / _PIECE))) + 1 for place in broken]
    places = [np.linspace(*b.ends, count) for b, count in zip(broken, counts, strict=True)]
    return sorted({round(float(at), 4) for some in places for at in some})


def crumbled(
    outline: Sequence[Pair], along: float, broken: Sequence[Broken], seed: int = 0
) -> np.ndarray:
    """How far each corner of a section falls back there, because of what has broken off.

    `outline` comes from `crumbling`, and `along` is the place of the section on the path.
    """
    corners = np.array(outline, float)
    out, up = corners.T
    result = np.zeros(len(out))
    for number, place in enumerate(broken):
        # How much of the depth is gone: rough along the edge, and a little from face to face.
        rng = np.random.default_rng((seed, number, round(place.at * 1000) % 100_000))
        places = np.array(stations([place]))
        # It ends as a shell does, and has lumps with small ones on them.
        slope = min(place.length / 2, max(1.2 * place.depth, _LUMP / 2))
        inside = np.clip(np.minimum(places - places[0], places[-1] - places) / slope, 0, 1)
        lumps = rng.uniform(0.35, 1.0, int(place.length / _LUMP) + 3)
        rough = np.interp(
            places, places[0] + _LUMP * (np.arange(len(lumps)) - rng.uniform()), lumps
        )
        rough = np.sqrt(1 - (1 - inside) ** 2) * (rough + rng.uniform(-0.12, 0.0, len(places)))
        rough = rough[:, None] / rough.max() * rng.uniform(0.86, 0.98, (len(places), len(out)))
        share = [float(np.interp(along, places, row, 0, 0)) for row in rough.T]
        # What stands out furthest falls back by all of it, and nothing changes its order.
        least = out.max() - place.depth
        moves = np.clip((out - least) / place.depth, 0, 1) * (up > _lowest(corners, place) + 1e-6)
        result = np.maximum(result, moves * share * place.depth)
    return result


def bared(outline: Sequence[Pair], gone: np.ndarray) -> np.ndarray:
    """Which sides of a section are broken, from each corner to the next one.

    `gone` is what `crumbled` says of its corners. What is left of the top keeps its surface.
    """
    out = np.array(outline, float)[:, 0]
    beyond = out > out.max() - gone.max() + 1e-4
    return beyond & np.roll(beyond, -1) & (np.maximum(gone, np.roll(gone, -1)) > 1e-4)


def paint_the_core(thing: Any, bare: Sequence[np.ndarray]) -> None:
    """Its second material where it is broken. The faces are as `lofted` makes them.

    `bare` is what `bared` says of each section.
    """
    broken = np.array(bare)
    broken |= np.roll(broken, -1, axis=0)
    for face, is_broken in zip(thing.data.polygons, broken.ravel().tolist(), strict=False):
        face.material_index = int(is_broken)


def _lowest(corners: np.ndarray, place: Broken) -> float:
    """Down to which height it breaks off."""
    if place.high is None:
        return -np.inf
    out, up = corners.T
    return float(up[out > out.max() - place.depth].max()) - place.high


def _cut(corners: list[Pair], axis: int, value: float, least: float) -> list[Pair]:
    """With one more corner wherever a side crosses a value, among what stands out so far."""
    result = []
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        result.append(a)
        if min(a[0], b[0]) >= least - 1e-6 and (a[axis] - value) * (b[axis] - value) < -1e-10:
            share = (value - a[axis]) / (b[axis] - a[axis])
            result.append((a[0] + share * (b[0] - a[0]), a[1] + share * (b[1] - a[1])))
    return result


def _finer(corners: list[Pair], least: float, lowest: float) -> list[Pair]:
    """With short sides where it stands out so far and lies so high."""
    result = []
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        count = 1
        if min(a[0], b[0]) >= least - 1e-6 and min(a[1], b[1]) >= lowest - 1e-6:
            count = max(1, int(np.ceil(np.hypot(b[0] - a[0], b[1] - a[1]) / _PIECE - 1e-6)))
        shares = np.arange(count) / count
        result += [
            (float(a[0] + s * (b[0] - a[0])), float(a[1] + s * (b[1] - a[1]))) for s in shares
        ]
    return result
