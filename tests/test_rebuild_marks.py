"""Outlines on the mesh of a wall: where their edge lies, what they leave alone, and the parts."""

import shutil
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import pytest
import rebuild_scene as scene
from PIL import Image

from lidar_to_3d.blender import run_script
from rebuild import assembly, checks, drawings
from rebuild.box import Box
from rebuild.building import Building
from rebuild.drawings import Light, Shot
from rebuild.outlines import Mark, Outline
from rebuild.parts import PartsList, Region, Seen
from rebuild.surface import closest
from rebuild.views import Side, View
from rebuild.volumes import Volumes

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]

REPAIR = (
    (0.7, 0.8), (1.6, 0.62), (2.9, 0.9), (3.1, 1.7),
    (2.2, 1.45), (1.9, 2.3), (1.2, 2.2), (0.8, 1.5),
)  # fmt: skip
HOLE = ((1.3, 1.0), (1.7, 1.0), (1.6, 1.5))
LINE = ((3.3, 0.5), (3.45, 1.2), (3.3, 1.9), (3.5, 2.6))

# What every script below begins with. A wall faces to the right, 4 m along y and 3 m high.
BEGIN = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
import bpy
import numpy as np
from rebuild.for_blender import marks
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen
from rebuild.views import Side

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
REPAIR, HOLE, LINE = {REPAIR!r}, {HOLE!r}, {LINE!r}


def plain(name):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    return result


def grid(name, shape, y=(0, 4), z=(0, 3), steps=1, smooth=False):
    '''A sheet whose x is a function of y and z.'''
    ys, zs = np.meshgrid(np.linspace(*y, steps + 1), np.linspace(*z, steps + 1), indexing="ij")
    xs = np.broadcast_to(shape(ys, zs), ys.shape)
    vertices = np.column_stack([xs.ravel(), ys.ravel(), zs.ravel()])
    n = steps + 1
    faces = [(i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1)
             for i in range(steps) for j in range(steps)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices.tolist(), [], faces)
    if smooth:
        mesh.shade_smooth()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def uneven(y, z):
    '''It leans by 5 cm for each metre and goes in and out by 3 cm.'''
    return 0.05 * z + 0.015 * np.sin(4 * y) * np.cos(3 * z + 1)


def outline(points=REPAIR, number=1, kind=Mark.REPAIR, seen=Seen.SEEN, entry=7, **more):
    return Outline(number, kind, entry, seen, tuple(points), **more)


def wall(*outlines):
    return Wall("right", Side.RIGHT, outlines)


def corners(thing):
    '''Where the three corners of each triangle are, and what is stored there.'''
    bpy.context.view_layer.update()
    mesh = thing.data
    mesh.calc_loop_triangles()
    loops = np.array([triangle.loops for triangle in mesh.loop_triangles], int).ravel()
    order = np.array([loop.vertex_index for loop in mesh.loops], int)[loops]
    places = np.array([thing.matrix_world @ v.co for v in mesh.vertices]).reshape(-1, 3)[order]
    result = {{"places": places.reshape(-1, 3, 3)}}
    for name in ("repair", "repair_tone", "repair_edge"):
        if name in mesh.attributes:
            values = np.empty(len(mesh.loops), np.float32)
            mesh.attributes[name].data.foreach_get("value", values)
            result[name] = values[loops].reshape(-1, 3)
    return result


def keep(case, **things):
    np.savez(f"{{out}}/{{case}}.npz", **{{
        f"{{name}}-{{key}}": values
        for name, thing in things.items() for key, values in corners(thing).items()
    }})
"""


def in_blender(folder: Path, script: str) -> None:
    path = folder / "script.py"
    path.write_text(BEGIN + script)
    run_script(path, str(folder))


@dataclass(frozen=True)
class Kept:
    """One object: n triangles with their corners, and the values at them."""

    places: np.ndarray
    repair: np.ndarray
    tone: np.ndarray


def kept(path: Path) -> dict[str, Kept]:
    with np.load(path) as arrays:
        names = {key.split("-")[0] for key in arrays}
        nothing = np.zeros((0, 3))
        return {
            name: Kept(
                arrays[f"{name}-places"].astype(float),
                arrays.get(f"{name}-repair", nothing),
                arrays.get(f"{name}-repair_tone", nothing),
            )
            for name in names
        }


SLABS = (("squares", 40, 30), ("flat strips", 1, 30), ("upright strips", 40, 1), ("one", 1, 1))

SHAPES = (
    f"SLABS = {SLABS!r}"
    + """
hole = outline(holes=(HOLE,), tone=0.3, edge=0.8)
for case, shape, steps, smooth in (("flat", lambda y, z: 0 * y + 1, 1, False),
                                   ("uneven", uneven, 60, True)):
    before = grid("before", shape, steps=steps, smooth=smooth)
    thing = grid("wall", shape, steps=steps, smooth=smooth)
    (piece,) = marks.put([thing], wall(hole))
    keep(case, before=before, wall=thing, piece=piece.thing)

# A band of 3 cm at the foot of the wall, and one outline over both.
upper = grid("upper", lambda y, z: 0 * y, z=(1.2, 3))
band = grid("band", lambda y, z: 0 * y + 0.03, z=(0, 1.2))
band.location.y = 0.5  # its own origin is somewhere else
band.data.transform(__import__("mathutils").Matrix.Translation((0, -0.5, 0)))
(piece,) = marks.put([upper, band], wall(outline()))
keep("ledge", upper=upper, band=band, piece=piece.thing)

# A box has five sides that face elsewhere.
from rebuild.for_blender.site import mesh_object
from rebuild.volumes import box
body = mesh_object(box("body", (0, 0, 0, 1, 4, 3)))
(piece,) = marks.put([body], wall(outline()))
keep("box", body=body, piece=piece.thing)

# The same closed slab, whose front consists of one face, of long strips either way, or of squares.
def slab(name, across, up):
    ys, zs = np.linspace(0, 4, across + 1).tolist(), np.linspace(0, 3, up + 1).tolist()
    rim = [(y, 0) for y in ys[:-1]] + [(4, z) for z in zs[:-1]]
    rim += [(y, 3) for y in ys[:0:-1]] + [(0, z) for z in zs[:0:-1]]
    vertices = [(1, y, z) for y in ys for z in zs] + [(0.8, y, z) for y, z in rim]
    n, front = up + 1, (across + 1) * (up + 1)
    faces = [(i * n + j, i * n + n + j, i * n + n + j + 1, i * n + j + 1)
             for i in range(across) for j in range(up)]
    ahead = [vertices.index((1, y, z)) for y, z in rim]
    k = len(rim)
    faces += [(front + i, front + (i + 1) % k, ahead[(i + 1) % k], ahead[i]) for i in range(k)]
    faces.append(tuple(front + i for i in range(k - 1, -1, -1)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


for case, across, up in SLABS:
    thing = slab("wall", across, up)
    (piece,) = marks.put([thing], wall(hole))
    keep(case, wall=thing, piece=piece.thing)

# A crack on the uneven wall.
thing = grid("wall", uneven, steps=60, smooth=True)
(piece,) = marks.put([thing], wall(outline((), kind=Mark.CRACK, line=LINE, width=0.004)))
keep("crack", wall=thing, piece=piece.thing)
"""
)


@pytest.fixture(scope="module")
def shapes(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("shapes")
    in_blender(folder, SHAPES)
    return folder


def joined(*things: Kept) -> Kept:
    return Kept(
        *(np.concatenate(list(values)) for values in zip(*map(vars_of, things), strict=True))
    )


def vars_of(thing: Kept) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return thing.places, thing.repair, thing.tone


def edge_of(thing: Kept) -> np.ndarray:
    """Where the stored value is 0.10, as y and z: the ends of a short line in each triangle."""
    ends = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        one, two = thing.repair[:, i] - 0.1, thing.repair[:, j] - 0.1
        crossed = (one > 0) != (two > 0)
        share = (one / np.where(one == two, 1, one - two))[crossed, None]
        a, b = thing.places[crossed, i, 1:], thing.places[crossed, j, 1:]
        ends.append(a + share * (b - a))
    return np.concatenate(ends)


@cache
def recorded(has_hole: bool = True) -> Outline:
    return Outline(1, Mark.REPAIR, 7, Seen.SEEN, REPAIR, (HOLE,) if has_hole else ())


def along(outline: Outline) -> np.ndarray:
    """Places on the outline, every centimetre or closer."""
    share = np.linspace(0, 1, 250)[:, None]
    loops = [np.array(loop) for loop in (outline.points, *outline.holes)]
    return np.concatenate(
        [a + share * (b - a) for p in loops for a, b in zip(p, np.roll(p, -1, 0), strict=True)]
    )


def assert_on_the_line(thing: Kept, outline: Outline) -> None:
    edge = edge_of(thing)
    assert np.abs(outline.inside(edge)).max() < 0.01
    # And nowhere is a piece of the outline without an edge near it.
    for places in np.array_split(along(outline), 40):
        away = np.linalg.norm(places[:, None] - edge[None], axis=2).min(axis=1)
        assert away.max() < 0.015  # the ends of the short lines are up to 1 cm apart


def area(places: np.ndarray) -> float:
    a, b, c = np.moveaxis(places, 1, 0)
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)


# --- where it lies


@pytest.mark.parametrize("case", ["flat", "uneven"])
def test_the_edge_is_where_it_was_measured(shapes: Path, case: str) -> None:
    things = kept(shapes / f"{case}.npz")

    assert_on_the_line(joined(things["wall"], things["piece"]), recorded())


@pytest.mark.parametrize("case", ["flat", "uneven"])
def test_the_shape_of_the_wall_stays(shapes: Path, case: str) -> None:
    things = kept(shapes / f"{case}.npz")
    before, after = things["before"].places, joined(things["wall"], things["piece"]).places

    # Every corner that there was is still there, bit for bit.
    old, new = (set(map(tuple, places.reshape(-1, 3))) for places in (before, after))
    assert old <= new
    assert len(new) > 2 * len(old)
    # Every new one lies on the surface that there was, and nothing is missing or there twice.
    added = np.array(sorted(new - old))[::7]
    distance = np.full(len(added), np.inf)
    for triangle in before:
        near = np.abs(added - triangle.mean(axis=0)).max(axis=1) < np.ptp(triangle, axis=0).max()
        if near.any():
            corners = np.broadcast_to(triangle, (near.sum(), 3, 3))
            distance[near] = np.minimum(distance[near], closest(corners, added[near])[1])
    assert distance.max() < 2e-6
    assert area(after) == pytest.approx(area(before), rel=1e-6)


def test_the_piece_is_what_lies_inside(shapes: Path) -> None:
    things = kept(shapes / "uneven.npz")

    assert (recorded().inside(things["piece"].places.mean(axis=1)[:, 1:]) > 0).all()
    assert (recorded().inside(things["wall"].places.mean(axis=1)[:, 1:]) <= 0).all()


def test_the_stored_values(shapes: Path) -> None:
    """How far inside, and 10 cm more, but never below 0. Beside them the outline's own numbers."""
    things = kept(shapes / "flat.npz")
    both = joined(things["wall"], things["piece"])
    places = both.places.reshape(-1, 3)[:, 1:]

    expected = np.maximum(recorded().inside(places) + 0.1, 0)

    np.testing.assert_allclose(both.repair.ravel(), expected, atol=1e-6)
    assert both.repair.min() == 0
    is_near = both.repair.ravel() > 0
    np.testing.assert_allclose(both.tone.ravel()[is_near], 0.3)


def test_it_is_fine_only_near_the_outline(shapes: Path) -> None:
    things = kept(shapes / "flat.npz")
    both = joined(things["wall"], things["piece"])
    sides = np.linalg.norm(both.places - np.roll(both.places, 1, axis=1), axis=2).max(axis=1)
    is_crossed = (both.repair > 0.1).any(axis=1) & (both.repair < 0.1).any(axis=1)

    assert sides[is_crossed].max() <= 0.02 + 1e-6
    assert sides.max() > 0.2
    assert len(both.places) < 20_000


def smallest_angles(places: np.ndarray) -> np.ndarray:
    """Of each triangle, in degrees."""
    ahead = np.roll(places, -1, axis=1) - places
    back = np.roll(places, 1, axis=1) - places
    cosine = (
        (ahead * back).sum(axis=2) / np.linalg.norm(ahead, axis=2) / np.linalg.norm(back, axis=2)
    )
    return np.degrees(np.arccos(np.clip(cosine, -1, 1))).min(axis=1)


@pytest.mark.parametrize("case", [name for name, _, _ in SLABS])
def test_the_faces_before_hardly_matter(shapes: Path, case: str) -> None:
    """A long, narrow face does not become thousands of splinters."""
    squares, own = (kept(shapes / f"{name}.npz") for name in ("squares", case))
    expected = len(squares["wall"].places) + len(squares["piece"].places)
    both = joined(own["wall"], own["piece"])

    assert len(both.places) < 1.5 * expected
    # Where the mark is, nearly all are well shaped.
    is_near = (both.repair > 0.05).any(axis=1)
    assert (smallest_angles(both.places[is_near]) < 10).mean() < 0.02


@pytest.mark.parametrize("case", [name for name, _, _ in SLABS])
def test_a_solid_stays_closed(shapes: Path, case: str) -> None:
    things = kept(shapes / f"{case}.npz")
    both = joined(things["wall"], things["piece"])

    _, numbers = np.unique(both.places.reshape(-1, 3), axis=0, return_inverse=True)
    corners = numbers.reshape(-1, 3)
    sides = np.stack([corners, np.roll(corners, -1, axis=1)], axis=2).reshape(-1, 2)
    there, back = (set(map(tuple, ends.tolist())) for ends in (sides, sides[:, ::-1]))
    assert len(there) == len(sides)  # none twice in one direction
    assert there == back  # and each with a neighbour that runs the other way
    a, b, c = np.moveaxis(both.places, 1, 0)
    assert (np.cross(a, b) * c).sum() / 6 == pytest.approx(4 * 3 * 0.2, rel=1e-6)
    assert_on_the_line(both, recorded())
    sizes = np.linalg.norm(both.places - np.roll(both.places, 1, axis=1), axis=2).max(axis=1)
    is_crossed = (both.repair > 0.1).any(axis=1) & (both.repair < 0.1).any(axis=1)
    assert sizes[is_crossed].max() <= 0.02 + 1e-6


def test_across_a_ledge(shapes: Path) -> None:
    things = kept(shapes / "ledge.npz")
    outline = recorded(has_hole=False)
    piece = things["piece"]
    assert set(np.unique(piece.places[:, :, 0].round(6))) == {0, 0.03}  # one part, two depths

    ends = []
    for name, x, low, high in (("upper", 0, 1.2, 3), ("band", 0.03, 0, 1.2)):
        here = np.abs(piece.places[:, :, 0] - x).max(axis=1) < 1e-6
        own = Kept(piece.places[here], piece.repair[here], piece.tone[here])
        edge = edge_of(joined(things[name], own))
        assert np.abs(outline.inside(edge)).max() < 0.01
        assert edge[:, 1].min() >= low - 1e-6
        assert edge[:, 1].max() <= high + 1e-6
        ends.append(np.unique(edge[np.abs(edge[:, 1] - 1.2) < 1e-6, 0].round(3)))

    # At the ledge both show the edge at the same two places.
    assert [len(places) for places in ends] == [2, 2]
    np.testing.assert_allclose(ends[0], ends[1], atol=0.005)


def test_what_faces_elsewhere_is_left_alone(shapes: Path) -> None:
    things = kept(shapes / "box.npz")
    a, b, c = np.moveaxis(things["body"].places, 1, 0)
    normals = np.cross(b - a, c - a)
    faces_right = normals[:, 0] > 0.9 * np.linalg.norm(normals, axis=1)

    assert (things["piece"].places[:, :, 0] == 1).all()
    assert things["body"].repair[faces_right].max() > 0.09
    assert things["body"].repair[~faces_right].max() == 0


def test_a_crack_follows_the_wall(shapes: Path) -> None:
    strip = kept(shapes / "crack.npz")["piece"].places
    x, y, z = strip.reshape(-1, 3).T
    line = Outline(1, Mark.CRACK, 7, Seen.SEEN, line=LINE, width=0.004)

    in_front = x - (0.05 * z + 0.015 * np.sin(4 * y) * np.cos(3 * z + 1))
    assert in_front.min() > 0 and in_front.max() < 0.0015
    depth = line.inside(np.column_stack([y, z]))
    assert depth == pytest.approx(0, abs=0.0004)
    assert [y.min(), z.min(), y.max(), z.max()] == pytest.approx([3.3, 0.5, 3.5, 2.6], abs=0.003)
    a, b, c = np.moveaxis(strip, 1, 0)
    assert (np.cross(b - a, c - a)[:, 0] > 0).all()
    assert area(strip) == pytest.approx(2.17 * 0.004, rel=0.05)


# --- how it looks

PICTURES = """
def coloured(name):
    '''Red, and grey where the mesh says that there is a repair.'''
    result = plain(name)
    tree = result.node_tree
    tree.nodes.clear()
    value = tree.nodes.new("ShaderNodeAttribute")
    value.attribute_name = "repair"
    is_inside = tree.nodes.new("ShaderNodeMath")
    is_inside.operation = "GREATER_THAN"
    is_inside.inputs[1].default_value = 0.1
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.5, 0.05, 0.03, 1)
    mix.inputs[7].default_value = (0.2, 0.2, 0.2, 1)
    shine = tree.nodes.new("ShaderNodeEmission")
    end = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(value.outputs["Fac"], is_inside.inputs[0])
    tree.links.new(is_inside.outputs[0], mix.inputs[0])
    tree.links.new(mix.outputs[2], shine.inputs["Color"])
    tree.links.new(shine.outputs[0], end.inputs["Surface"])
    return result


def save(name, *materials, shape=uneven, marked=True):
    for thing in list(bpy.data.objects):
        bpy.data.objects.remove(thing)
    thing = grid("wall", shape, steps=60, smooth=True)
    for material in materials:
        thing.data.materials.append(material)
    if marked is not None:
        marks.put([thing], wall(outline()) if marked else wall())
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{name}.blend")


save("whole", plain("one colour"), marked=None)
save("cut", plain("one colour"))
save("bare", coloured("coloured"), marked=None)
save("marked", coloured("coloured 2"))
"""


@pytest.fixture(scope="module")
def pictures(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("pictures")
    in_blender(folder, PICTURES)
    view = View("wall", Side.RIGHT, Box.of([-0.5, 0, 0, 0.5, 4, 3]), 210)
    for name, light in (
        ("whole", Light.SOFT), ("cut", Light.SOFT), ("bare", Light.NONE), ("marked", Light.NONE),
    ):  # fmt: skip
        drawings.render(folder / f"{name}.blend", [Shot(view, light, folder / f"{name}.png")])
    return folder


def pixels(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB")).astype(int)


def test_the_border_of_a_mark_is_not_seen(pictures: Path) -> None:
    whole, cut = pixels(pictures / "whole.png"), pixels(pictures / "cut.png")
    view = View("wall", Side.RIGHT, Box.of([-0.5, 0, 0, 0.5, 4, 3]), 210)
    down, across = np.mgrid[: view.size[1], : view.size[0]] + 0.5
    places = view.places(np.stack([across, down], axis=-1).reshape(-1, 2))
    away = np.abs(recorded(has_hole=False).inside(places)).reshape(down.shape)

    difference = np.abs(whole - cut).max(axis=2)

    # Both have the grain of the light. It is no stronger on the border than elsewhere.
    border, elsewhere = difference[away < 0.01], difference[away > 0.05]
    assert border.mean() <= elsewhere.mean() + 0.3
    assert border.max() <= max(8, elsewhere.max())


def test_a_wall_without_outlines_shows_no_repair(pictures: Path) -> None:
    bare, marked = pixels(pictures / "bare.png"), pixels(pictures / "marked.png")

    assert np.ptp(bare.reshape(-1, 3), axis=0).max() <= 2  # one red all over
    grey = np.ptp(marked, axis=2) < 10
    assert grey.mean() == pytest.approx(recorded_area() / 12, abs=0.005)


def recorded_area() -> float:
    x, y = np.array(REPAIR).T
    return abs(float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) / 2))


# --- the parts

NAVE = """
from rebuild.for_blender import marks
from rebuild.for_blender.site import mesh_object
from rebuild.volumes import box


def build(site):
    walls = mesh_object(box("walls", (-3, 0.4, 0, 3, 7.5, 3.9)))
    site.add(walls, "Side walls", entry=7, seen="seen")
    for piece in marks.put([walls], site.outlines("right")):
        site.add(piece.thing, piece.name, entry=piece.entry, seen=piece.seen)
"""

OUTLINES = """side = "right"
[[outline]]
number = 1
kind = "repair"
entry = 12
place = 1
seen = "invented"
points = [[1, 0.5], [2, 0.5], [2, 1], [1, 1]]
[[outline]]
number = 2
kind = "faded"
entry = 12
place = 1
seen = "invented"
points = [[2.2, 0.5], [3, 0.5], [3, 1], [2.2, 1]]
[[outline]]
number = 3
kind = "crack"
entry = 12
place = 2
seen = "partly seen"
line = [[5, 0.5], [5, 1.5]]
width = 0.004
[[outline]]
number = 4
kind = "stain"
entry = 12
seen = "seen"
points = [[6, 0.5], [6.5, 0.5], [6.5, 1]]
"""

ENTRY = """
[[part]]
number = 12
name = "Marks on the right wall"
region = "nave"
action = "build"
seen = "seen"
places = [[2.95, 1, 0.5, 3.05, 3, 1], [2.95, 4.95, 0.5, 3.05, 5.05, 1.5]]
"""


@pytest.fixture(scope="module")
def church(tmp_path_factory: pytest.TempPathFactory) -> tuple[Building, assembly.Church]:
    folder = tmp_path_factory.mktemp("house")
    shutil.copytree(scene.FOLDER, folder / "house")
    house = folder / "house"
    (house / "regions" / "nave.py").write_text(NAVE)
    (house / "outlines" / "right.toml").write_text(OUTLINES)
    with (house / "parts.toml").open("a") as file:
        file.write(ENTRY)
    building = Building.read(house)
    return building, assembly.build(building, folder / "out", twice=True)


def test_each_place_is_a_part_with_its_own_mark(church) -> None:
    _, built = church
    parts = {part.name: part for part in built.parts if part.region == Region.NAVE}

    assert set(parts) == {
        "Nave", "Side walls", "Repair 1 of right", "Crack 3 of right", "Stain 4 of right",
    }  # fmt: skip
    assert (parts["Side walls"].entry, parts["Side walls"].seen) == (7, "seen")
    marks = [(p.entry, p.seen) for name, p in parts.items() if " of right" in name]
    assert marks == [(12, "invented"), (12, "partly seen"), (12, "seen")]


def test_two_outlines_of_one_place_count_as_one_thing(church) -> None:
    building, built = church
    report = checks.examine(
        PartsList.read(building.parts), Volumes.read(building.volumes), [], built, []
    )

    (found,) = [entry for entry in report.entries if entry.number == 12]
    # The crack is thinner than its box. The stain names no place, so the list has none for it.
    assert not [problem for problem in found.problems if "Repair 1" in problem]
    assert [p for p in found.problems if p.startswith("too many")] == [
        "too many: 'Stain 4 of right' has no place on the list, which has 2"
    ]


def test_the_direction_of_a_stain_is_on_the_mesh(tmp_path: Path) -> None:
    """1 where the nearest stain runs across, and 0 where it runs down or there is none."""
    script = """
from rebuild.outlines import Runs
low, high = [(1, 0.5), (3, 0.5), (3, 1), (1, 1)], [(1, 2), (3, 2), (3, 2.5), (1, 2.5)]
thing = grid("wall", lambda y, z: 0 * y)
pieces = marks.put([thing], wall(
    outline(low, 1, Mark.STAIN), outline(high, 2, Mark.STAIN, runs=Runs.ACROSS)))
for one, expected in zip((pieces[0].thing, pieces[1].thing), (0, 1), strict=True):
    values = one.data.attributes["stain_across"].data
    assert {value.value for value in values} == {expected}
mesh = thing.data
for loop, value in zip(mesh.loops, mesh.attributes["stain_across"].data, strict=True):
    x, y, z = mesh.vertices[loop.vertex_index].co
    if abs(z - 1.5) > 0.01:
        is_near = 0.95 < y < 3.05 and 1.95 < z < 2.55
        assert value.value == 1 if is_near else value.value == 0 or z > 1.5, (y, z)
plain = grid("other", lambda y, z: 0 * y)
marks.put([plain], wall(outline()))
assert "stain_across" not in plain.data.attributes
assert "repair_across" not in plain.data.attributes
"""
    in_blender(tmp_path, script)


def test_a_thing_that_cannot_get_marks(tmp_path: Path) -> None:
    script = """
from rebuild.for_blender.site import RefusedError
thing = grid("wall", uneven)
thing.modifiers.new("thick", "SOLIDIFY")
try:
    marks.put([thing], wall(outline()))
except RefusedError as error:
    open(f"{out}/refused.txt", "w").write(str(error))
"""
    in_blender(tmp_path, script)

    assert "'wall' has the modifier 'thick'" in (tmp_path / "refused.txt").read_text()


def test_what_a_wall_carried_before_is_kept(tmp_path: Path) -> None:
    """Values that a script stored on the wall itself, and its materials."""
    script = """
thing = grid("wall", lambda y, z: 0 * y)
thing.data.materials.append(plain("first"))
thing.data.materials.append(plain("second"))
thing.data.polygons[0].material_index = 1
height = thing.data.attributes.new("height", "FLOAT", "POINT")
for vertex, value in zip(thing.data.vertices, height.data):
    value.value = vertex.co.z
number = thing.data.attributes.new("number", "INT", "FACE")
number.data[0].value = 5
(piece,) = marks.put([thing], wall(outline()))
for one in (thing, piece.thing):
    mesh = one.data
    assert [m.name for m in mesh.materials] == ["first", "second"]
    assert {face.material_index for face in mesh.polygons} == {1}
    for loop, value in zip(mesh.loops, mesh.attributes["height"].data, strict=True):
        assert abs(value.value - mesh.vertices[loop.vertex_index].co.z) < 1e-6
    assert {value.value for value in mesh.attributes["number"].data} == {5}
"""
    in_blender(tmp_path, script)
