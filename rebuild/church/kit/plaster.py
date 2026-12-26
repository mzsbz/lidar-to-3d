"""Painted plaster: its many tones, its wear, its grey repairs, and lines scored into it.

Runs in Blender only. A wall gets its marks from the scan as outlines, with `marks.put`. What the
two numbers of an outline mean here:

| Mark | `tone` 0 | about a half | 1 | `edge` 0 | 1 |
| --- | --- | --- | --- | --- | --- |
| repair | dark mortar | grey | light grey | sunk a little, broken edge | thin, feathered |
| faded | paint that was kept | an older, paler coat | a dusty film | scaled off, rough | worn |
| stain | dirt | thin cement that ran or was smeared | white lime | sharp | soft |

Everything smaller is invented here: grain, brush marks, small lumps and the way an edge frays. All
patterns come from the place in the world, so they run on from one part to the next.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils import Vector  # pyright: ignore[reportMissingImports]
from mathutils.bvhtree import BVHTree  # pyright: ignore[reportMissingImports]

from rebuild.for_blender import attributes
from rebuild.for_blender.marks import EDGE
from rebuild.for_blender.nodes import Colour, Nodes, srgb
from rebuild.outlines import Mark
from rebuild.views import Side


@dataclass(frozen=True)
class Paint:
    """The colours of one painted wall."""

    main: Colour
    second: Colour  # what most of the wall drifts to
    kept: Colour  # deep, where neither sun nor rain reached it
    older: Colour  # an older coat that shows through
    film: Colour  # washed out, under a dusty film


# Decided from places in the sun without glare. The scan's light is blue: white paint in the sun has
# 0.74 times as much red as blue in it, and grey mortar 1.1 times low on the wall and 0.7 times
# where the wall is in the shade. The mortar was taken for a neutral, slightly warm grey, and the
# paint beside it was read against it.
RED = Paint(
    main=srgb(186, 131, 102),
    second=srgb(170, 122, 107),
    kept=srgb(146, 91, 76),
    older=srgb(183, 138, 109),
    film=srgb(176, 149, 140),
)
_MORTAR = srgb(125, 119, 115), srgb(157, 151, 143), srgb(177, 172, 165)  # dark, usual, light
_DIRT, _SLURRY, _LIME = srgb(74, 58, 50), srgb(166, 150, 140), srgb(222, 215, 203)


class _Patterns:
    """The nodes of one material, and what all patterns here are made of."""

    def __init__(self, material: Any) -> None:
        self.n = n = Nodes(material)
        self.x, self.y, self.z = n.split(n.position)

    def clouds(
        self,
        scale: float,
        seed: float,
        detail: float,
        roughness: float,
        stretch: tuple[float, float, float] = (1, 1, 1),
        lift: float = 0.0,
        warp: float = 0.0,
        place: Any = None,
    ) -> Any:
        """Clouds about 1 / `scale` metres large, around 0. Two thirds lie between -1 and 1.

        `stretch` makes them smaller along x, y and z, and `lift` shows those that are so much
        higher up. `place` stands for both.
        """
        n = self.n
        if place is None:
            z = n.add(self.z, lift) if lift else self.z
            place = n.vector(
                *(self.times(a, s) for a, s in zip((self.x, self.y, z), stretch, strict=True))
            )
        values = {"Vector": place, "W": seed, "Scale": scale, "Detail": detail}
        values |= {"Roughness": roughness, "Distortion": warp}
        noise = n.node("ShaderNodeTexNoise", values, noise_dimensions="4D")
        # The more octaves, the closer Blender's noise stays to its middle.
        octaves = roughness ** np.arange(detail + 1)
        spread = 0.125 * float(np.sqrt((octaves**2).sum()) / octaves.sum())
        return n.math("MULTIPLY_ADD", noise, 1 / spread, -0.5 / spread)

    def times(self, value: Any, factor: Any) -> Any:
        return self.n.multiply(value, factor)

    def total(self, *values: Any) -> Any:
        result = values[0]
        for value in values[1:]:
            result = self.n.add(result, value)
        return result

    def between(self, share: Any, low: float, high: float) -> Any:
        return self.n.math("MULTIPLY_ADD", share, high - low, low)

    def scale(self, colour: Any, by: Any) -> Any:
        """Lighter or darker, without another hue."""
        return self.n.mix(1.0, colour, self.n.vector(by, by, by), "MULTIPLY")


class _Plaster(_Patterns):
    """One plaster, step by step from the paint to what lies on it."""

    def __init__(self, material: Any) -> None:
        super().__init__(material)
        n = self.n
        self.patch = self.clouds(2.3, 2, 9, 0.62)  # decimetres, down to centimetres
        self.bays = self.clouds(8, 6, 6, 0.6, warp=0.5)  # how an edge wanders
        self.mottle = self.clouds(22, 3, 7, 0.68)  # centimetres
        self.grain = self.clouds(190, 4, 3, 0.6)  # millimetres
        self.brush = self.clouds(1, 5, 7, 0.62, (9, 9, 0.9))  # washed downwards
        self.hair = self.clouds(1, 15, 4, 0.6, (95, 95, 5))  # the hairs of the brush
        self.trowel = self.clouds(1, 14, 6, 0.6, (9, 9, 6), warp=1.2)
        self.fray = n.add(self.bays, self.times(self.mottle, 0.45))

    def depth(self, kind: Mark) -> Any:
        """How far inside a mark, in metres. Outside it is below 0, down to -0.1."""
        return self.n.subtract(self.n.attribute(kind), EDGE)

    def inside(
        self,
        kind: Mark,
        wander: tuple[float, float],
        soft: tuple[float, float],
        inwards: float = 0.0,
    ) -> Any:
        """Where a mark is, 0 to 1. Both pairs are in metres, for a sharp and for a soft edge."""
        n = self.n
        edge = n.attribute(f"{kind}_edge")
        depth = n.subtract(self.depth(kind), inwards)
        away = n.add(depth, self.times(self.fray, self.between(edge, *wander)))
        width = self.between(edge, *soft)
        found = n.step(away, self.times(width, -1), width)
        return self.times(found, n.step(depth, -0.098, -0.07))  # nothing far away from every mark

    # --- colours

    def paint(self, paint: Paint) -> Any:
        n = self.n
        drift = self.total(self.clouds(0.5, 1, 3, 0.5), self.times(self.patch, 0.8))  # metres
        colour = n.mix(n.step(drift, -0.5, 1.8), paint.main, paint.second)
        older = self.total(self.clouds(1.3, 7, 8, 0.6), self.times(self.brush, 0.7))
        colour = n.mix(self.times(n.step(older, 0.2, 2.2), 0.6), colour, paint.older)
        spots = self.total(self.clouds(5, 8, 8, 0.68, warp=0.6), self.times(self.patch, 0.5))
        return n.mix(self.times(n.step(spots, 0.2, 2.4), 0.6), colour, paint.second)

    def faded(self, colour: Any, paint: Paint) -> Any:
        """Paint that was kept, or lost, where the scan shows it. A little film is everywhere."""
        n = self.n
        tone = n.attribute(f"{Mark.FADED}_tone")
        share = self.inside(Mark.FADED, (0.025, 0.045), (0.03, 0.06))
        kept = n.mix(n.step(self.patch, -1.2, 1.2), paint.kept, paint.second)
        marked = n.mix(n.step(tone, 0.0, 0.4), kept, paint.second)
        marked = n.mix(n.step(tone, 0.4, 0.6), marked, paint.older)
        is_film = n.step(tone, 0.6, 0.85)
        cover = self.between(n.step(self.fray, -1.6, 0.6), 0.35, 0.9)
        colour = n.mix(self.times(self.times(share, cover), n.subtract(1, is_film)), colour, marked)
        # A film is a soft veil, torn in places, and it hangs together downwards.
        film = self.times(share, is_film)
        veil = self.total(
            self.clouds(1, 10, 8, 0.62, (2.2, 2.2, 1.3), warp=0.3), self.times(self.brush, 0.45)
        )
        torn = self.total(
            self.clouds(1, 18, 9, 0.7, (6, 6, 3), warp=0.4),
            self.times(self.brush, 0.7),
            self.times(self.mottle, 0.25),
        )
        veil = self.times(n.step(n.add(veil, self.times(film, 2.2)), -0.6, 2.2), 0.8)
        torn = self.times(n.step(n.add(torn, self.times(film, 2.0)), 0.6, 2.5), 0.5)
        return n.mix(torn, n.mix(veil, colour, paint.film), paint.film)

    def stained(self, colour: Any) -> Any:
        """Dirt, and thin cement that ran down."""
        n = self.n
        tone = n.attribute(f"{Mark.STAIN}_tone")
        share = self.inside(Mark.STAIN, (0.003, 0.010), (0.003, 0.018))
        cover = n.step(self.total(self.brush, self.times(self.mottle, 0.6)), -1.6, 1.6, 0.1, 0.8)
        cover = self.times(cover, n.step(tone, 0.8, 0.7))
        cover = self.times(cover, n.step(tone, 0.0, 0.4, 0.6, 1.0))
        dried = n.mix(n.step(tone, 0.0, 0.5), _DIRT, _SLURRY)
        return n.mix(self.times(share, cover), colour, dried)

    def limed(self, colour: Any) -> tuple[Any, Any]:
        """White lime lies on top of everything. Also where it is."""
        n = self.n
        away = self.total(self.depth(Mark.STAIN), self.times(self.mottle, 0.0012))
        share = self.times(n.step(away, -0.001, 0.006), n.step(n.attribute("stain_tone"), 0.7, 0.8))
        thin = n.step(self.total(self.times(self.grain, 0.5), self.brush), -1.8, 0.6, 0.35, 0.95)
        lime = self.scale(_LIME, n.step(self.clouds(34, 36, 3, 0.55), -1.6, 1, 0.5, 1.0))
        return n.mix(self.times(share, thin), colour, lime), share

    def repaired(self, colour: Any, share: Any, paint: Paint) -> Any:
        n = self.n
        edge = n.attribute(f"{Mark.REPAIR}_edge")
        # Cement was smeared around it, and washed off again.
        depth = self.depth(Mark.REPAIR)
        smear = self.total(
            self.times(depth, 22), self.times(self.fray, 0.55), self.times(self.brush, 0.3)
        )
        smear = self.times(n.step(smear, -1.0, 0.9), n.step(depth, -0.098, -0.06))
        colour = n.mix(self.times(smear, 0.6), colour, _SLURRY)
        # Each batch dried in clouds, and was pulled flat with a trowel.
        tone = self.total(
            n.attribute(f"{Mark.REPAIR}_tone"),
            self.times(self.clouds(2.6, 11, 8, 0.6, warp=0.5), 0.10),
            self.times(self.trowel, 0.045),
            self.times(self.mottle, 0.03),
        )
        dark, usual, light = _MORTAR
        mortar = n.mix(n.step(tone, 0, 0.5), dark, usual)
        mortar = n.mix(n.step(tone, 0.5, 1), mortar, light)
        hue = self.clouds(1.7, 12, 7, 0.65)
        mortar = n.mix(self.times(n.step(hue, 0.2, 1.8), 0.3), mortar, srgb(165, 151, 129))
        mortar = n.mix(self.times(n.step(hue, -0.2, -1.8), 0.35), mortar, srgb(151, 143, 142))
        # Traces of the paint around it.
        washed = self.total(self.clouds(4.5, 13, 9, 0.7, warp=0.5), self.times(self.brush, 0.5))
        mortar = n.mix(self.times(n.step(washed, 0.7, 2.4), 0.45), mortar, paint.film)
        thin = n.step(self.total(edge, self.times(self.fray, -0.12)), 0.5, 1.1, 1.0, 0.45)
        return n.mix(self.times(share, thin), colour, mortar)

    # --- shape, in metres

    def relief(self, lift: float = 0.0) -> Any:
        """What the float left in the wall. With `lift`, that much higher up."""
        n = self.n
        height = self.times(self.clouds(1.9, 20, 2, 0.45, lift=lift), 0.0008)
        # It is smooth in most places, and crumpled in some.
        where = n.step(self.clouds(1.6, 26, 5, 0.6), -0.2, 1.6)
        crumpled = self.clouds(9, 27, 5, 0.58, (1, 1, 1.5), lift, 0.6)
        height = n.add(height, self.times(crumpled, self.between(where, 0.0002, 0.0008)))
        # In a few places one coat laps over another. It is too soft to be taken for a crack.
        coat = self.clouds(2.2, 21, 4, 0.5, (1, 1, 1.7), lift, 0.5)
        broken = self.times(n.step(self.clouds(6, 31, 3, 0.5), 0.3, 1.5), where)
        height = n.add(height, self.times(n.step(coat, -0.3, 0.4), self.times(broken, 0.0045)))
        lumps = n.step(self.clouds(38, 23, 2, 0.5, lift=lift), 1.3, 2.6)
        return n.add(height, self.times(lumps, self.between(where, 0.0003, 0.0024)))

    def trowelled(self, lift: float = 0.0) -> Any:
        """The surface of a repair: lumps, and the edges that the trowel leaves."""
        n = self.n
        pulled = n.step(self.clouds(5, 28, 4, 0.55, (1, 1.4, 1.4), lift, 0.5), 0.2, 0.9)
        rough = self.clouds(13, 29, 4, 0.55, lift=lift)
        return n.add(self.times(pulled, 0.0016), self.times(rough, 0.0007))

    def skin(self, lift: float = 0.0) -> Any:
        """Above 0 the skin has held, and below 0 it has come off."""
        return self.n.add(self.clouds(4.2, 24, 5, 0.56, (1, 1.3, 0.9), lift, 0.4), 0.2)

    def scaled(self, lift: float = 0.0) -> Any:
        """Where the skin has come off: a worn edge, and rough ground with slanting ridges."""
        n = self.n
        z = n.add(self.z, lift) if lift else self.z
        slanting = n.vector(
            self.x, self.times(n.add(self.y, z), 0.7), self.times(n.subtract(z, self.y), 0.95)
        )
        ridges = self.clouds(10, 25, 3, 0.6, warp=0.25, place=slanting)
        ridges = self.times(ridges, n.step(self.clouds(3.7, 37, 3, 0.5), -1.2, 1.0, 0.35, 1.25))
        held = n.step(self.skin(lift), -0.45, 0.45)
        return n.add(
            self.times(held, 0.0035), self.times(ridges, self.between(held, 0.0030, 0.0016))
        )

    def shaped(self, repair: Any, lime: Any) -> tuple[Any, Any, Any]:
        """The height, how much a place looks up (above 0) or down, and where the skin is off."""
        n = self.n
        edge = n.attribute(f"{Mark.FADED}_edge")
        rough = self.inside(Mark.FADED, (0.03, 0.03), (0.05, 0.05), inwards=0.045)
        rough = self.times(rough, n.step(edge, 0.3, 0.1))
        flat = n.subtract(1, self.times(repair, 0.9))
        step = 0.003
        heights = []
        for lift in (0.0, step):
            wall = n.add(self.relief(lift), self.times(self.scaled(lift), rough))
            heights.append(n.add(self.times(wall, flat), self.times(self.trowelled(lift), repair)))
        slope = n.math("DIVIDE", n.subtract(heights[0], heights[1]), step)
        off = self.times(rough, n.step(self.skin(), 0.3, -0.7))
        sunk = self.times(repair, n.step(n.attribute(f"{Mark.REPAIR}_edge"), 0.0, 0.5, -0.0025, 0))
        depth = n.smaller(n.larger(self.depth(Mark.STAIN), 0), 0.02)
        height = self.total(
            heights[0],
            sunk,
            self.times(self.times(depth, 0.35), lime),
            self.times(self.mottle, 0.00018),
            self.times(self.grain, 0.00006),
        )
        return height, slope, off


def make(paint: Paint) -> Any:
    """A material for walls that were painted in these colours."""
    material = bpy.data.materials.new("Plaster")
    s = _Plaster(material)
    n = s.n
    repair = s.inside(Mark.REPAIR, (0.0055, 0.010), (0.0015, 0.014))
    colour, lime = s.limed((0, 0, 0))
    height, slope, off = s.shaped(repair, lime)
    colour = s.faded(s.paint(paint), paint)
    colour = n.mix(s.times(off, 0.55), colour, srgb(158, 122, 111))  # the ground below the skin
    colour = s.stained(colour)
    colour = s.repaired(colour, repair, paint)
    # Dust lies on what looks up, and dirt stays below what looks down.
    colour = s.scale(colour, n.add(1, n.smaller(n.larger(s.times(slope, 0.9), -0.42), 0.24)))
    # The broken edge of a sunken repair is dark in places.
    rim = n.math("ABSOLUTE", n.add(s.depth(Mark.REPAIR), s.times(s.fray, 0.0055)))
    rim = n.step(rim, s.between(n.step(s.trowel, -1, 1.5), 0.002, 0.007), 0.0)
    sharp = n.step(n.attribute(f"{Mark.REPAIR}_edge"), 0.45, 0.1)
    rim = s.times(rim, s.times(sharp, n.step(s.clouds(6, 16, 4, 0.6), -0.6, 0.8)))
    colour = s.scale(colour, n.subtract(1, s.times(rim, 0.5)))
    # Along it lie chips of old lime.
    chips = n.step(n.math("ABSOLUTE", s.depth(Mark.REPAIR)), 0.014, 0.004)
    chips = s.times(s.times(chips, sharp), n.step(s.clouds(42, 19, 2, 0.5), 1.9, 2.3))
    colour = n.mix(s.times(chips, 0.7), colour, _LIME)
    fine = s.total(s.times(s.mottle, 0.035), s.times(s.grain, 0.03), s.times(s.hair, 0.01))
    colour = s.scale(colour, n.add(1, fine))
    # Small dark holes, and grains of sand.
    specks = s.clouds(75, 17, 1, 0.4)
    colour = s.scale(colour, n.step(specks, 2.5, 3.1, 1.0, 0.6))
    colour, _ = s.limed(colour)
    n.finish(
        colour,
        roughness=0.92,
        normal=n.bump(height, 1.0),
        Specular_IOR_Level=0.2,
    )
    return material


# --- lines scored into the fresh plaster, to look like blocks of stone


@dataclass(frozen=True)
class Scored:
    """One line, as seen from the side of the wall."""

    # Across and up, in metres of the building, and how clear the line still is there, 0 to 1.
    points: tuple[tuple[float, float, float], ...]


_HALF = 0.014  # half the width of the strip that carries a line, which is about 7 mm wide itself
_PIECE = 0.05  # the longest piece of a strip
_IN_FRONT = 0.0008  # of the wall


def score(walls: Sequence[Any], side: Side, lines: Sequence[Scored], name: str) -> Any:
    """The lines as one thing, just in front of the walls, which keep their shape.

    It darkens whatever is behind it, paint or mortar, and is clear beside the line. Where there is
    no wall, there is no line.
    """
    bpy.context.view_layer.update()
    trees = [_tree(wall) for wall in walls]
    places: list[np.ndarray] = []
    faces: list[np.ndarray] = []
    values: dict[str, list[np.ndarray]] = {"across": [], "clear": [], "upright": []}
    count = 0
    for line in lines:
        given = np.array(line.points, dtype=float)
        length = np.concatenate([[0], np.linalg.norm(np.diff(given[:, :2], axis=0), axis=1)])
        length = np.cumsum(length)
        along = np.linspace(0, length[-1], max(2, int(np.ceil(length[-1] / _PIECE)) + 1))
        middle = np.stack([np.interp(along, length, given[:, i]) for i in range(3)], axis=1)
        is_upright = bool(abs(np.ptp(given[:, 1])) > abs(np.ptp(given[:, 0])))
        # From below to above a level line, and from the left to the right of an upright one.
        across = np.array([1.0, 0.0] if is_upright else [0.0, 1.0]) * _HALF
        front = _IN_FRONT + 0.0003 * is_upright
        rows = []
        for sign in (-1, 1):
            rim = middle[:, :2] + sign * across
            rows.append([_on_the_wall(trees, side, point, front) for point in rim])
            values["across"].append(np.full(len(middle), float(sign)))
            values["clear"].append(middle[:, 2])
            values["upright"].append(np.full(len(middle), float(is_upright)))
        strip = np.array(rows).reshape(-1, 3)
        here = np.arange(len(middle) - 1)
        corners = np.stack([here, here + 1, here + 1 + len(middle), here + len(middle)], axis=1)
        a, b, _, d = np.moveaxis(strip[corners], 1, 0)
        if np.nansum(np.cross(b - a, d - a) @ side.outwards) < 0:
            corners = corners[:, ::-1]
        # Nothing where the wall ends, and nothing in the air where one part stands before another.
        depth = np.ptp(strip[corners] @ side.outwards, axis=1)
        faces.append(corners[depth < 2 * _HALF] + count)
        places.append(np.nan_to_num(strip))
        count += len(strip)
    mesh = bpy.data.meshes.new(name)
    used, corners = np.unique(np.concatenate(faces), return_inverse=True)
    mesh.from_pydata(np.concatenate(places)[used].tolist(), [], corners.reshape(-1, 4).tolist())
    for key, found in values.items():
        attributes.write(mesh, key, "FLOAT", "POINT", np.concatenate(found)[used])
    mesh.materials.append(_scored())
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def _tree(wall: Any) -> Any:
    corners = [(wall.matrix_world @ v.co)[:] for v in wall.data.vertices]
    return BVHTree.FromPolygons(corners, [p.vertices[:] for p in wall.data.polygons])


def _on_the_wall(trees: Sequence[Any], side: Side, point: np.ndarray, front: float) -> np.ndarray:
    """The place in front of the wall that is seen there. Not a number: there is no wall."""
    start = side.deep(point) + 1000 * side.outwards
    hits = [tree.ray_cast(Vector(start), Vector(-side.outwards))[0] for tree in trees]
    depths = [np.array(hit) @ side.outwards for hit in hits if hit]
    if not depths:
        return np.full(3, np.nan)
    return side.deep(point) + (max(depths) + front) * side.outwards


def _scored() -> Any:
    """Dirt in a line, dust on its lower lip, and nothing beside it."""
    result = bpy.data.materials.get("Scored line")
    if result is not None:
        return result
    result = bpy.data.materials.new("Scored line")
    s = _Patterns(result)
    n = s.n
    clear = n.attribute("clear")
    fray = s.clouds(110, 31, 3, 0.6)
    across = s.total(
        n.attribute("across"), s.times(s.clouds(14, 30, 4, 0.55), 0.07), s.times(fray, 0.06)
    )
    left = s.total(s.times(s.clouds(5, 32, 6, 0.62), 0.2), s.times(fray, 0.06), clear)
    left = n.step(left, 0.0, 0.95)
    width = n.step(s.clouds(20, 33, 4, 0.6), -1.5, 1.5, 0.16, 0.36)
    dark = s.times(n.step(n.math("ABSOLUTE", across), width, 0.04), left)
    dark = s.times(dark, n.step(clear, 0.0, 1.0, 0.1, 0.9))
    tint = n.mix(dark, (1, 1, 1), srgb(160, 142, 136))
    lip = n.step(n.math("ABSOLUTE", n.add(across, 0.36)), 0.2, 0.04)
    lip = s.times(s.times(lip, s.times(left, clear)), n.step(s.clouds(26, 34, 4, 0.7), -1.4, 1.2))
    lip = s.times(lip, n.step(n.attribute("upright"), 0, 1, 0.7, 0.3))
    through = n.node("ShaderNodeBsdfTransparent", {"Color": tint})
    dust = n.node("ShaderNodeBsdfDiffuse", {"Color": srgb(212, 186, 170)})
    n.node_output(n.node("ShaderNodeMixShader", {0: lip, 1: through, 2: dust}))
    return result


def crack() -> Any:
    """For the lines of `marks.put`: dark, and closed in places."""
    result = bpy.data.materials.get("Crack in plaster")
    if result is not None:
        return result
    result = bpy.data.materials.new("Crack in plaster")
    s = _Patterns(result)
    n = s.n
    left = n.step(s.clouds(35, 40, 5, 0.7), -1.0, 0.6, 0.15, 0.95)
    through = n.node("ShaderNodeBsdfTransparent", {"Color": (1, 1, 1)})
    dark = n.node("ShaderNodeBsdfDiffuse", {"Color": srgb(78, 58, 52)})
    n.node_output(n.node("ShaderNodeMixShader", {0: left, 1: through, 2: dark}))
    return result
