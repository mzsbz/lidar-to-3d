"""Puts the outlines of a wall on its mesh. Runs in Blender only.

The shape stays as it is. Near an outline the faces are cut into smaller ones, and their corners
get values that a material reads with the node Attribute. For each kind of mark, such as "repair":

- `repair`: how far inside the nearest outline, in metres, and 0.10 more; 0.10 is the edge, and 0
  is far outside. A mesh without the value gives 0 as well, so it shows no mark.
- `repair_tone` and `repair_edge`: the two numbers of that outline, from 0 to 1
- `stain_across`, for stains alone: 1 if that outline runs across, and 0 if it runs down

What lies inside becomes a part of its own. Its border shows no seam as long as the material takes
its patterns from the place in the world (the node Geometry, Position) and not from the object.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import bpy  # pyright: ignore[reportMissingImports]
import numpy as np
from mathutils import Vector  # pyright: ignore[reportMissingImports]
from mathutils.bvhtree import BVHTree  # pyright: ignore[reportMissingImports]

from rebuild import outlines
from rebuild.for_blender import attributes
from rebuild.for_blender.site import RefusedError
from rebuild.outlines import Mark, Outline, Runs, Wall
from rebuild.parts import Seen
from rebuild.views import Side

EDGE = 0.10  # the stored value on an outline
CELL = 0.02  # the longest side of a face on an outline
IN_FRONT = 0.0005  # how far a crack lies in front of the wall
FACING = 0.1  # the cosine of the angle up to which a face looks towards a side

_FINE = 0.015  # how far around an outline the faces are as small as on it
_STEP = 0.01  # the longest piece of a crack


@dataclass(frozen=True)
class Piece:
    """What lies inside the outlines of one place. A region still has to hand it over."""

    thing: Any
    name: str
    entry: int
    seen: Seen


@dataclass
class _Faces:
    """Triangles with everything that is known at their corners."""

    vertices: np.ndarray  # n x 3, as the mesh has them
    triangles: np.ndarray
    normals: np.ndarray  # for each corner of each triangle
    is_smooth: np.ndarray
    material: np.ndarray
    values: dict[str, tuple[str, np.ndarray]] = field(default_factory=dict)

    def some(self, rows: np.ndarray) -> "_Faces":
        values = {name: (kind, value[rows]) for name, (kind, value) in self.values.items()}
        return _Faces(
            self.vertices,
            self.triangles[rows],
            self.normals[rows],
            self.is_smooth[rows],
            self.material[rows],
            values,
        )


def put(
    things: Sequence[Any], wall: Wall, cell: float = CELL, line_material: Any = None
) -> list[Piece]:
    """Put the outlines on the things that make up a wall, and cut out what lies inside.

    `things` are meshes that are seen from the wall's side, such as the wall and the band at its
    foot: an outline that runs over both becomes one part. The faces that look elsewhere get
    nothing. An outline that lies on none of them is left out, and the check of the parts list says
    that its place is empty. Lines become dark strips, in `line_material` if one is given.
    """
    bpy.context.view_layer.update()
    for thing in things:
        for modifier in thing.modifiers:
            raise RefusedError(
                f"'{thing.name}' has the modifier '{modifier.name}'. Apply it before the outlines "
                "are put on the wall"
            )
    if not wall.outlines:
        return []
    side = wall.side
    areas = [outline for outline in wall.outlines if not outline.line]
    parts: dict[object, _Part] = {}
    for outline in wall.outlines:
        key = (outline.entry, outline.place) if outline.place else outline.number
        parts.setdefault(key, _Part()).outlines.append(outline)
    towards = things[0].matrix_world.inverted()
    trees = []
    for thing in things:
        world = np.array(thing.matrix_world)
        faces = _refined(_read(thing), world, areas, side, cell)
        places = _moved(faces.vertices, world)
        trees.append(_tree(places, faces, side))
        owner = _store(faces, places, areas, side)
        materials = list(thing.data.materials)
        for part in parts.values():
            inside = np.isin(owner, [i for i, a in enumerate(areas) if a in part.outlines])
            if inside.any():
                # In the space of the first thing, whose place the new part has.
                piece = faces.some(inside)
                if thing is not things[0]:
                    piece.vertices = _moved(piece.vertices, np.array(towards) @ world)
                part.pieces.append((piece, materials))
        if (owner >= 0).any():
            faces = faces.some(owner < 0)
        old = thing.data
        name = old.name
        thing.data = _mesh([(faces, materials)], name)
        if old.users == 0:
            bpy.data.meshes.remove(old)
        thing.data.name = name
    result = []
    for part in parts.values():
        for outline in part.outlines:
            if outline.line:
                strip = _strip(outline, side, trees, np.array(towards))
                if strip is not None:
                    part.pieces.append((strip, [line_material or _dark()]))
        if part.pieces:
            first = part.outlines[0]
            name = f"{first.kind.capitalize()} {first.number} of {wall.name}"
            thing = bpy.data.objects.new(name, _mesh(part.pieces, name))
            thing.matrix_world = things[0].matrix_world
            bpy.context.scene.collection.objects.link(thing)
            assert first.entry is not None
            result.append(Piece(thing, name, first.entry, first.seen))
    bpy.context.view_layer.update()
    return result


class _Part:
    """The outlines of one place, and the faces and materials that they get."""

    def __init__(self) -> None:
        self.outlines: list[Outline] = []
        self.pieces: list[tuple[_Faces, list[Any]]] = []


# --- meshes as arrays


def _read(thing: Any) -> _Faces:
    """The triangles that Blender itself draws, so that no shape changes."""
    mesh = thing.data
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    vertices = np.empty(3 * len(mesh.vertices), np.float32)
    mesh.vertices.foreach_get("co", vertices)
    triangles, loops = np.empty(3 * count, np.int32), np.empty(3 * count, np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles)
    mesh.loop_triangles.foreach_get("loops", loops)
    polygon = np.empty(count, np.int32)
    mesh.loop_triangles.foreach_get("polygon_index", polygon)
    normals = np.empty(3 * len(mesh.loops), np.float32)
    mesh.corner_normals.foreach_get("vector", normals)
    is_smooth = np.empty(len(mesh.polygons), bool)
    mesh.polygons.foreach_get("use_smooth", is_smooth)
    material = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", material)
    rows = {"POINT": triangles, "CORNER": loops, "FACE": np.repeat(polygon, 3)}
    values = {}
    for attribute in mesh.attributes:
        is_own = attribute.name not in ("position", "sharp_face", "material_index", "custom_normal")
        if attribute.is_internal or not is_own or attribute.domain not in rows:
            continue
        if attributes.is_text(attribute):
            raise RefusedError(f"'{thing.name}' stores texts as '{attribute.name}'")
        if attribute.name in list(Mark):
            raise RefusedError(f"'{thing.name}' has got outlines already. Give them all at once")
        found = attributes.read(attribute)[rows[attribute.domain]]
        values[attribute.name] = attribute.data_type, found.reshape(count, 3, -1)
    return _Faces(
        vertices.reshape(-1, 3).astype(np.float64),
        triangles.reshape(-1, 3),
        normals.reshape(-1, 3)[loops].reshape(-1, 3, 3),
        is_smooth[polygon],
        material[polygon],
        values,
    )


def _mesh(pieces: Sequence[tuple[_Faces, list[Any]]], name: str) -> Any:
    """One mesh of several pieces, each with its materials."""
    materials: list[Any] = []
    vertices, triangles, numbers = [], [], []
    count = 0
    for faces, own in pieces:
        used, corners = np.unique(faces.triangles, return_inverse=True)
        vertices.append(faces.vertices[used])
        triangles.append(corners.reshape(-1, 3) + count)
        count += len(used)
        places = []
        for material in own or [None]:
            if material not in materials:
                materials.append(material)
            places.append(materials.index(material))
        numbers.append(np.array(places)[np.minimum(faces.material, len(places) - 1)])
    faces = [faces for faces, _ in pieces]
    corners = np.concatenate(triangles).astype(np.int32)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(count)
    mesh.vertices.foreach_set("co", np.concatenate(vertices).astype(np.float32).ravel())
    mesh.loops.add(corners.size)
    mesh.loops.foreach_set("vertex_index", corners.ravel())
    mesh.polygons.add(len(corners))
    mesh.polygons.foreach_set("loop_start", np.arange(0, corners.size, 3, dtype=np.int32))
    for material in materials:
        if material is not None:
            mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", np.concatenate(numbers).astype(np.int32))
    is_smooth = np.concatenate([f.is_smooth for f in faces])
    mesh.polygons.foreach_set("use_smooth", is_smooth)
    mesh.update(calc_edges=True)
    kinds = {name: (kind, v.shape[2]) for f in faces for name, (kind, v) in f.values.items()}
    for key, (kind, width) in kinds.items():
        stored = [
            f.values[key][1] if key in f.values else np.zeros((len(f.triangles), 3, width))
            for f in faces
        ]
        whole = np.concatenate(stored)
        kind_of = np.int32 if kind in attributes.WHOLE else np.float32
        whole = whole.astype(bool if kind == "BOOLEAN" else kind_of)
        attributes.write(mesh, key, kind, "CORNER", whole)
    if is_smooth.any():
        # Those of the uncut wall. Its own ones would bend at the border, and show a seam.
        normals = np.concatenate([f.normals for f in faces]).reshape(-1, 3)
        mesh.normals_split_custom_set(normals.tolist())
    return mesh


def _moved(places: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    return places @ matrix[:3, :3].T + matrix[:3, 3]


# --- smaller faces


def _faces_side(places: np.ndarray, triangles: np.ndarray, side: Side) -> np.ndarray:
    a, b, c = np.moveaxis(places[triangles], 1, 0)
    normals = np.cross(b - a, c - a)
    return normals @ side.outwards > FACING * np.linalg.norm(normals, axis=1)


def _refined(
    faces: _Faces, world: np.ndarray, areas: Sequence[Outline], side: Side, cell: float
) -> _Faces:
    """The same surface, cut finely where an outline crosses a face that looks towards its side.

    Halving all sides of a long, narrow face would give thousands of long, narrow ones. So only its
    long sides are cut, those of the old face before the ones inside it, and after each round the
    sides inside an old face are laid anew where that gives better shapes (Delaunay).
    """
    vertices, triangles = faces.vertices, faces.triangles
    origin = np.arange(len(triangles))
    # What each corner consists of: the shares of the three corners of the triangle it came from.
    shares = np.broadcast_to(np.eye(3), (len(triangles), 3, 3)).copy()
    flat = _laid_flat(_moved(vertices, world)[triangles])
    while True:
        places = _moved(vertices, world)
        corners = places[triangles]
        length = np.linalg.norm(np.roll(corners, -1, axis=1) - corners, axis=2)
        rows = np.flatnonzero((length.max(axis=1) > cell) & _faces_side(places, triangles, side))
        rows = rows[_is_near(side.flat(corners[rows]), areas)]
        if not len(rows):
            break
        chosen = _chosen(length[rows], shares[rows], cell)
        # Side i goes from corner i to the next. Both triangles at a side cut it, so that no gap
        # opens between them.
        ends = np.sort(np.stack([triangles, np.roll(triangles, -1, axis=1)], axis=2), axis=2)
        names = ends[..., 0].astype(np.int64) * len(vertices) + ends[..., 1]
        cut = np.unique(names[rows][chosen])
        is_cut = np.isin(names, cut)
        middle = np.searchsorted(cut, names) + len(vertices)
        added = (vertices[cut // len(vertices)] + vertices[cut % len(vertices)]) / 2
        # As exact as the mesh will hold them, so that all parts get the same places.
        vertices = np.concatenate([vertices, added.astype(np.float32)])
        triangles, shares, origin = _split(triangles, shares, origin, is_cut, middle)
        _turn_sides(triangles, shares, origin, flat, len(vertices))
    dominant = shares.argmax(axis=2)
    values = {}
    for name, (kind, value) in faces.values.items():
        if kind in attributes.WHOLE:
            values[name] = kind, value[origin[:, None], dominant]
        else:
            values[name] = kind, np.einsum("nij,njk->nik", shares, value[origin])
    normals = np.einsum("nij,njk->nik", shares, faces.normals[origin])
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-12)
    return _Faces(
        vertices, triangles, normals, faces.is_smooth[origin], faces.material[origin], values
    )


def _chosen(length: np.ndarray, shares: np.ndarray, cell: float) -> np.ndarray:
    """Which sides of triangles to cut: the long ones on the rim of the old face, else inside."""
    is_long = length > np.maximum(cell, length.max(axis=1, keepdims=True) / 2)
    # On the rim, one of the old face's three corners has no share at either end.
    is_rim = ((shares == 0) & (np.roll(shares, -1, axis=1) == 0)).any(axis=2)
    on_rim = is_long & is_rim
    return np.where(on_rim.any(axis=1, keepdims=True), on_rim, is_long)


def _laid_flat(corners: np.ndarray) -> np.ndarray:
    """The three corners of each triangle in its own plane, as n x 3 x 2."""
    along, other = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    length = np.maximum(np.linalg.norm(along, axis=1), 1e-30)
    result = np.zeros((len(corners), 3, 2))
    result[:, 1, 0] = length
    result[:, 2, 0] = (along * other).sum(axis=1) / length
    result[:, 2, 1] = np.linalg.norm(np.cross(along, other), axis=1) / length
    return result


def _turn_sides(
    triangles: np.ndarray, shares: np.ndarray, origin: np.ndarray, flat: np.ndarray, count: int
) -> None:
    """Replace the side between two triangles of one old face by the other diagonal, in place,
    wherever the two angles opposite it are more than 180 degrees together."""
    rows = np.arange(len(triangles))
    while len(rows):
        corners = np.einsum("nij,njk->nik", shares[rows], flat[origin[rows]])
        # Side i goes from corner i to the next, and the third corner is opposite.
        one = corners - np.roll(corners, 1, axis=1)
        two = np.roll(corners, -1, axis=1) - np.roll(corners, 1, axis=1)
        area = np.abs(one[..., 0] * two[..., 1] - one[..., 1] * two[..., 0])
        cotangent = (one * two).sum(axis=2) / np.maximum(area, 1e-30)
        own = triangles[rows]
        ends = np.sort(np.stack([own, np.roll(own, -1, axis=1)], axis=2), axis=2)
        names = (ends[..., 0].astype(np.int64) * count + ends[..., 1]).ravel()
        order = np.lexsort((np.repeat(origin[rows], 3), names))
        first, second = order[:-1], order[1:]
        is_inside = names[first] == names[second]
        is_inside &= origin[rows[first // 3]] == origin[rows[second // 3]]
        first, second = first[is_inside], second[is_inside]
        badness = -(cotangent.ravel()[first] + cotangent.ravel()[second])
        is_bad = badness > 1e-9
        first, second, badness = first[is_bad], second[is_bad], badness[is_bad]
        # The worst first, and each triangle in one turn at most.
        worst = np.argsort(-badness, kind="stable")
        first, second = first[worst], second[worst]
        rank = np.arange(len(first))
        best = np.full(len(rows), len(first))
        np.minimum.at(best, first // 3, rank)
        np.minimum.at(best, second // 3, rank)
        is_free = (best[first // 3] == rank) & (best[second // 3] == rank)
        first, second = first[is_free], second[is_free]
        if not len(first):
            break
        here, there = rows[first // 3], rows[second // 3]
        i, j = first % 3, second % 3
        for values in (triangles, shares):
            a, b, c = (values[here, (i + step) % 3] for step in range(3))
            d = values[there, (j + 2) % 3]
            values[here] = np.stack([a, d, c], axis=1)
            values[there] = np.stack([d, b, c], axis=1)
        # Only where something was turned can another side have become bad.
        is_touched = np.zeros(len(flat), bool)
        is_touched[origin[here]] = True
        rows = rows[is_touched[origin[rows]]]


def _is_near(corners: np.ndarray, areas: Sequence[Outline]) -> np.ndarray:
    """Which triangles an outline can cross, or come close to."""
    centre = corners.mean(axis=1)
    radius = np.linalg.norm(corners - centre[:, None], axis=2).max(axis=1) + _FINE
    result = np.zeros(len(corners), bool)
    for outline in areas:
        lower, upper = outline.box
        # One bound after the other, because most triangles are off already by the first.
        rows = np.flatnonzero(~result)
        for axis in range(2):
            rows = rows[centre[rows, axis] > lower[axis] - radius[rows]]
            rows = rows[centre[rows, axis] < upper[axis] + radius[rows]]
        result[rows] = np.abs(outline.inside(centre[rows])) < radius[rows]
    return result


# For each number of sides that are cut, beginning with the first: the new triangles. 0 to 2 are the
# old corners, and 3 to 5 the middles of the sides after them.
_PATTERNS = {
    1: ((0, 3, 2), (3, 1, 2)),
    2: ((3, 1, 4), (0, 3, 4), (0, 4, 2)),
    3: ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5)),
}


def _split(
    triangles: np.ndarray,
    shares: np.ndarray,
    origin: np.ndarray,
    is_cut: np.ndarray,
    middle: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    count = is_cut.sum(axis=1)
    done = [(triangles[count == 0], shares[count == 0], origin[count == 0])]
    for number, pattern in _PATTERNS.items():
        rows = np.flatnonzero(count == number)
        # Turned so that the sides that are cut come first.
        turn = np.zeros(len(rows), int)
        if number == 1:
            turn = is_cut[rows].argmax(axis=1)
        elif number == 2:
            turn = ((~is_cut[rows]).argmax(axis=1) + 1) % 3
        order = (turn[:, None] + np.arange(3)) % 3
        each = rows[:, None]
        points = np.concatenate([triangles[each, order], middle[each, order]], axis=1)
        old = shares[each, order]
        parts = np.concatenate([old, (old + np.roll(old, -1, axis=1)) / 2], axis=1)
        for corners in pattern:
            done.append((points[:, corners], parts[:, corners], origin[rows]))
    return tuple(np.concatenate(some) for some in zip(*done, strict=True))  # pyright: ignore[reportReturnType]


# --- values


def _store(faces: _Faces, places: np.ndarray, areas: Sequence[Outline], side: Side) -> np.ndarray:
    """Store the values, and return for each triangle the area it lies in, or -1.

    Where several overlap it is the smallest. The material shows all of them.
    """
    is_facing = _faces_side(places, faces.triangles, side)
    used, corners = np.unique(faces.triangles[is_facing], return_inverse=True)
    points = side.flat(places[used])
    for kind in Mark:
        own = [outline for outline in areas if outline.kind is kind]
        if not own:
            continue
        depth, which = outlines.nearest(own, points, EDGE)
        is_near = which >= 0
        found = {
            str(kind): np.where(is_near, np.maximum(depth + EDGE, 0), 0),
            f"{kind}_tone": np.where(is_near, np.array([o.tone for o in own])[which], 0),
            f"{kind}_edge": np.where(is_near, np.array([o.edge for o in own])[which], 0),
        }
        if kind is Mark.STAIN:
            is_across = np.array([o.runs is Runs.ACROSS for o in own])
            found["stain_across"] = np.where(is_near, is_across[which], 0)
        for name, at_points in found.items():
            values = np.zeros((*faces.triangles.shape, 1))
            values[is_facing] = at_points[corners.reshape(-1, 3)][..., None]
            faces.values[name] = "FLOAT", values
    centre = side.flat(places[faces.triangles].mean(axis=1))
    owner = np.full(len(centre), -1)
    size = [float(np.prod(np.subtract(outline.box[1], outline.box[0]))) for outline in areas]
    for i in sorted(range(len(areas)), key=lambda i: -size[i]):
        lower, upper = areas[i].box
        is_inside = is_facing & ((centre > lower) & (centre < upper)).all(axis=1)
        rows = np.flatnonzero(is_inside)
        owner[rows[areas[i].inside(centre[rows]) > 0]] = i
    return owner


# --- lines


def _tree(places: np.ndarray, faces: _Faces, side: Side) -> Any:
    facing = faces.triangles[_faces_side(places, faces.triangles, side)]
    return BVHTree.FromPolygons(places.tolist(), facing.tolist(), all_triangles=True)


def seen_at(trees: Sequence[Any], side: Side, place: np.ndarray) -> float | None:
    """How far out the surface lies that is seen there from the side. None: there is none."""
    start, way = Vector(place + 1000 * side.outwards), Vector(-side.outwards)
    hits = [tree.ray_cast(start, way)[0] for tree in trees]
    return max((float(np.array(hit) @ side.outwards) for hit in hits if hit), default=None)


def _strip(outline: Outline, side: Side, trees: Sequence[Any], towards: np.ndarray):
    """A narrow strip along a line, just in front of whatever is seen there. None: nothing is."""
    line = np.array(outline.line)
    lengths = np.linalg.norm(np.diff(line, axis=0), axis=1)
    points = [line[:1]]
    for start, end, length in zip(line, line[1:], lengths, strict=False):
        count = max(1, int(np.ceil(length / _STEP)))
        points.append(start + np.arange(1, count + 1)[:, None] / count * (end - start))
    middle = np.concatenate(points)
    along = np.diff(middle, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-12)
    before, after = np.concatenate([along[:1], along]), np.concatenate([along, along[-1:]])
    across = np.stack([-(before + after)[:, 1], (before + after)[:, 0]], axis=1)
    across /= np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-12)
    # At a bend it is as wide as before and after it, but no spike.
    wide = (
        outline.width
        / 2
        / np.maximum((across[:, 0] * -after[:, 1] + across[:, 1] * after[:, 0]), 0.5)
    )
    rims = [side.deep(middle + sign * wide[:, None] * across) for sign in (1, -1)]
    count = len(middle)
    vertices = np.concatenate(rims)
    is_hit = np.zeros(2 * count, bool)
    for i, place in enumerate(vertices):
        depth = seen_at(trees, side, place)
        if depth is not None:
            is_hit[i] = True
            vertices[i] = place + (depth + IN_FRONT) * side.outwards
    here = np.arange(count - 1)
    corners = np.stack([here, here + 1, here + count, here + count + 1], axis=1)
    corners = corners[is_hit[corners].all(axis=1)]
    if not len(corners):
        return None
    triangles = np.concatenate([corners[:, [0, 2, 3]], corners[:, [0, 3, 1]]])
    normals = np.cross(*np.moveaxis(vertices[triangles][:, 1:] - vertices[triangles][:, :1], 1, 0))
    if (normals @ side.outwards).sum() < 0:
        triangles, normals = triangles[:, ::-1], -normals
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    return _Faces(
        _moved(vertices, towards),
        triangles,
        np.repeat(normals[:, None], 3, axis=1),
        np.zeros(len(triangles), bool),
        np.zeros(len(triangles), np.int32),
    )


def _dark() -> Any:
    """What one sees in a crack."""
    result = bpy.data.materials.get("Crack")
    if result is None:
        result = bpy.data.materials.new("Crack")
        result.use_nodes = True
        shader = result.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (0.02, 0.016, 0.013, 1)
        shader.inputs["Roughness"].default_value = 1
    return result
