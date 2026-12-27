"""The builders of the kit: to measure, closed, facing outwards, and refusing what cannot be."""

import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import rebuild_scene as scene
from in_blender import look_at
from PIL import Image

from rebuild import drawings
from rebuild.__main__ import main
from rebuild.box import Box
from rebuild.drawings import Light, Shot
from rebuild.views import Side, View

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]

# What every test begins with. A test's own lines set `result`.
KIT = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    import bmesh
    import numpy as np
    from mathutils import Vector
    from rebuild.church import kit
    from rebuild.church.kit import builders
    from rebuild.church.kit.builders import Bar, Frame, Leaf, Panel, Plate, Spot, Strip
    from rebuild.views import Side

    def measured(thing):
        '''Its box in the world, and what is wrong with its faces.'''
        bpy.context.view_layer.update()
        mesh = bmesh.new()
        mesh.from_mesh(thing.data)
        mesh.transform(thing.matrix_world)
        places = np.array([v.co[:] for v in mesh.verts])
        faults = []
        if not all(e.is_manifold and e.is_contiguous for e in mesh.edges):
            faults.append("not closed")
        if min(f.calc_area() for f in mesh.faces) < 1e-12:
            faults.append("a face without an area")
        if not thing.data.materials or None in list(thing.data.materials):
            faults.append("no material")
        # Each body for itself, so that a large one does not hide a small one inside out.
        left = set(mesh.verts)
        while left:
            body, edge = set(), [next(iter(left))]
            while edge:
                corner = edge.pop()
                if corner not in body:
                    body.add(corner)
                    edge += [e.other_vert(corner) for e in corner.link_edges]
            left -= body
            volume = 0.0
            # From a corner of the body, because a thin bar is lost in the rounding from afar.
            near = next(iter(body)).co.copy()
            for face in {{f for v in body for f in v.link_faces}}:
                a, *others = [v.co - near for v in face.verts]
                volume += sum(a.dot(b.cross(c)) for b, c in zip(others, others[1:])) / 6
            if volume <= 0:
                faults.append("facing inwards")
        mesh.free()
        return {{
            "box": [*places.min(axis=0).tolist(), *places.max(axis=0).tolist()],
            "faults": sorted(set(faults)),
            "materials": [material.name for material in thing.data.materials],
        }}

    def seen_from(side, *place):
        '''The object that is seen at a place, and how far in front of it, from this side.'''
        bpy.context.view_layer.update()
        outwards = Vector(side.outwards)
        layers = bpy.context.evaluated_depsgraph_get()
        found, where, _, _, thing, _ = bpy.context.scene.ray_cast(
            layers, Vector(place) + 50 * outwards, -outwards
        )
        return [thing.name, (where - Vector(place)).dot(outwards)] if found else None

    result = {{}}
%s
    return result
"""

type Kit = Callable[[str], dict]


@pytest.fixture
def kit(tmp_path: Path) -> Kit:
    """Runs a few lines in Blender with the kit at hand, and gives back their `result`."""

    def run(lines: str) -> dict:
        body = "\n".join(f"    {line}" for line in lines.strip("\n").splitlines())
        return look_at(tmp_path, KIT.replace("%s", body), tmp_path)

    return run


def together(parts: dict[str, dict]) -> np.ndarray:
    """The box around all parts, after a look at the faces and the material of each."""
    for name, part in parts.items():
        assert part["faults"] == [], name
        assert part["materials"], name
    boxes = np.array([part["box"] for part in parts.values()])
    return np.concatenate([boxes[:, :3].min(axis=0), boxes[:, 3:].max(axis=0)])


def close(expected: float | list[float]) -> Any:
    return pytest.approx(expected, abs=0.01)


# --- windows

WINDOW = """
frame = Frame(side=0.195, top=0.26, proud=0.02)
bars = [Bar((0, 0), (0, 2), 0.13), Bar((-0.4, 1.0), (0.4, 1.4), 0.02, out=0.004)]
made = builders.window(
    Spot(Side.{side}, (2.0, 7.0, 1.0)), 1.21, 2.21, 0.35, frame,
    leaves_at=0.215, border=0.05, bars=bars, boards_to=0.6,
)
result["parts"] = {{name: measured(getattr(made, name)) for name in ("frame", "leaves", "panes")}}
result["names"] = {{name: getattr(made, name).name for name in ("frame", "leaves", "panes")}}
right = Side.{side}.right
at = lambda across, up: seen_from(Side.{side}, *(np.array((2.0, 7.0, 1.0)) + across * right), up)
"""


def test_a_window_to_measure(kit: Kit) -> None:
    seen = kit(
        WINDOW.format(side="FRONT")
        + """
at = lambda x, z: seen_from(Side.FRONT, 2.0 + x, 7.0, 1.0 + z)
result["seen"] = [at(-0.5, 1.0), at(0, 1.0), at(0.3, 0.3), at(-0.2, 1.1), at(0.25, 1.8), at(0.7, 1)]
"""
    )

    assert seen["parts"]["frame"]["materials"] == ["white plaster"]
    # 2 cm stand out of the wall, and the rest goes into it.
    assert together(seen["parts"]) == close([2 - 0.605, 6.98, 1.0, 2 + 0.605, 7.33, 3.21])
    names = seen["names"]
    frame, post, boards, slanting, pane, beside = seen["seen"]
    assert frame == [names["frame"], close(0.02)]
    assert post == [names["leaves"], close(-0.215)]
    assert boards[0] == slanting[0] == names["leaves"]
    assert pane[0] == names["panes"] and pane[1] < -0.215
    assert beside is None


@pytest.mark.parametrize(
    ("side", "box"),
    [
        ("BACK", [1.395, 6.67, 1.0, 2.605, 7.02, 3.21]),
        ("RIGHT", [1.67, 6.395, 1.0, 2.02, 7.605, 3.21]),
        ("LEFT", [1.98, 6.395, 1.0, 2.33, 7.605, 3.21]),
    ],
)
def test_a_window_in_each_wall(kit: Kit, side: str, box: list[float]) -> None:
    lines = WINDOW.format(side=side).replace("at = ", "_ = ")

    assert together(kit(lines)["parts"]) == close(box)


def test_an_arched_window(kit: Kit) -> None:
    seen = kit(
        """
made = builders.window(
    Spot(Side.FRONT, (0, 0, 0)), 1.68, 3.0, 0.3, Frame(side=0.2, proud=0.023, is_arched=True),
    leaves_at=0.2, border=0.04, bars=[Bar((-0.7, 2.1), (0.7, 2.1), 0.1)], coloured_from=2.1,
)
result["parts"] = {name: measured(getattr(made, name)) for name in ("frame", "leaves", "panes")}
result["frame"], result["panes"] = made.frame.name, made.panes.name
at = lambda x, z: seen_from(Side.FRONT, x, 0, z)
result["seen"] = [at(0, 2.9), at(0.0, 2.5), at(0.0, 1.0), at(0.55, 2.65), at(0.8, 2.9)]
"""
    )

    assert together(seen["parts"]) == close([-0.84, -0.023, 0, 0.84, 0.277, 3.0])
    crown, fan, below, shoulder, corner = seen["seen"]
    assert crown[0] == shoulder[0] == seen["frame"]
    assert fan[0] == below[0] == seen["panes"]
    assert corner is None  # above the arch is the wall
    assert seen["parts"]["panes"]["materials"] == ["clear glass", "coloured glass"]


def test_a_round_window(kit: Kit) -> None:
    seen = kit(
        """
bars = builders.chords(0.51, spacing=0.36, angle=45, width=0.02)
made = builders.round_window(
    Spot(Side.RIGHT, (10.8, 17.77, 4.9)), 1.43, 0.3, ring=0.205, proud=0.045,
    leaf_at=0.08, bars=bars, bar_material=kit.Material.BARE_METAL,
)
result["parts"] = {name: measured(getattr(made, name)) for name in ("ring", "leaf", "panes")}
result["ring"], result["leaf"] = made.ring.name, made.leaf.name
at = lambda y, z: seen_from(Side.RIGHT, 10.8, y, z)
result["seen"] = [at(17.77 + 0.6, 4.9), at(17.77 + 0.6, 5.5)]
result["bars"] = len(bars)
plain = builders.round_window(Spot(Side.FRONT, (0, 0, 9)), 0.88, 0.3, leaf_at=0.2, border=0.03)
result["plain"] = {name: measured(getattr(plain, name)) for name in ("leaf", "panes")}
result["has_ring"] = plain.ring is not None
"""
    )

    size = [10.545, 17.055, 4.185, 10.845, 18.485, 5.615]
    assert together(seen["parts"]) == close(size)
    assert seen["parts"]["ring"]["materials"] == ["white plaster"]
    ring, corner = seen["seen"]
    assert ring == [seen["ring"], close(0.045)]
    assert corner is None  # it is round
    assert seen["bars"] >= 4
    assert seen["parts"]["leaf"]["materials"] == ["bare metal"]
    # Without a ring it fills a hole in the wall.
    box = together(seen["plain"])
    assert [box[0], box[2], box[3], box[5]] == close([-0.44, 8.56, 0.44, 9.44])
    assert box[1] == close(0.2)
    assert not seen["has_ring"]


# Three by three panes. Where the middle of each is, from the left to the right and from the top.
ROUND = """
bars = [Bar((x, -0.5), (x, 0.5), 0.03) for x in (-0.15, 0.15)]
bars += [Bar((-0.5, z), (0.5, z), 0.03) for z in (-0.15, 0.15)]


def glazed(x, **more):
    return builders.round_window(
        Spot(Side.FRONT, (x, 0, 0)), 0.9, 0.3, leaf_at=0.2, border=0.03, bars=bars, **more
    ).panes


def of_each(panes):
    '''Which glass and which tone each pane has, by the place of its largest face.'''
    kinds = [material.name for material in panes.data.materials]
    tones = panes.data.attributes.get("pane")
    if tones is None:
        return kinds, None
    fronts = [f for f in panes.data.polygons if f.normal.y < -0.999]
    found = []
    for z in (0.26, 0.0, -0.26):
        for x in (-0.26, 0.0, 0.26):
            near = min(fronts, key=lambda f: (f.center.x - x) ** 2 + (f.center.z - z) ** 2)
            found.append([kinds[near.material_index], round(tones.data[near.index].value, 3)])
    return kinds, found
"""


def test_one_light_pane_of_a_round_window(kit: Kit, tmp_path: Path) -> None:
    seen = kit(
        ROUND
        + """
def look(place):
    if max(map(abs, place)) < 0.1:
        return kit.Material.LIGHT_GLASS, 0.5
    return kit.Material.CLEAR_GLASS, -0.25


panes = glazed(0.0, look=look)
result["panes"], result["looks"] = measured(panes), of_each(panes)
bpy.ops.wm.save_as_mainfile(filepath=f"{path}/round.blend")
"""
    )

    assert seen["panes"]["faults"] == []
    kinds, looks = seen["looks"]
    assert sorted(kinds) == ["clear glass", "light glass"]
    others = ["clear glass", -0.25]
    assert looks == [*[others] * 4, ["light glass", 0.5], *[others] * 4]
    view = View("round", Side.FRONT, Box.of([-0.45, -0.1, -0.45, 0.45, 0.5, 0.45]), 200)
    shown = tmp_path / "round.png"
    drawings.render(tmp_path / "round.blend", [Shot(view, Light.OVERCAST, shown)])
    with Image.open(shown) as picture:
        grey = np.asarray(picture.convert("L"), float)
    # Around the middle of each pane, within the ring.
    at = [round((0.45 + x) * 200) for x in (-0.24, 0.0, 0.24)]
    light = np.array([[np.median(grey[z - 8 : z + 9, x - 8 : x + 9]) for x in at] for z in at])
    rest = np.delete(light.ravel(), 4)
    assert light[1, 1] > rest.max() + 30


def test_a_round_window_without_a_word_about_its_panes(kit: Kit) -> None:
    seen = kit(
        ROUND
        + """
plain, told = glazed(0.0), glazed(0.0, look=lambda place: (kit.Material.CLEAR_GLASS, 0.0))
result["plain"], result["told"] = measured(plain), measured(told)
result["looks"] = of_each(plain)
"""
    )

    # One sheet of one glass, as large as that of the single panes.
    assert seen["looks"] == [["clear glass"], None]
    assert seen["plain"]["faults"] == seen["told"]["faults"] == []
    assert seen["plain"]["box"] == close(seen["told"]["box"])


def test_a_flat_face_with_soft_edges_is_shaded_flat(kit: Kit) -> None:
    seen = kit(
        """
made = builders.window(
    Spot(Side.FRONT, (0, 0, 0)), 1.68, 3.0, 0.3, Frame(side=0.2, proud=0.023, is_arched=True),
    leaves_at=0.2, border=0.04,
)
mesh = made.frame.data
normals = np.array([n.vector[:] for n in mesh.corner_normals])
bent, counted = 0.0, 0
for face in mesh.polygons:
    if face.area > 0.002 and abs(face.normal.y) > 0.999:
        there = (normals[list(face.loop_indices)] @ np.array(face.normal[:])).min()
        bent = max(bent, float(np.degrees(np.arccos(there.clip(-1, 1)))))
        counted += 1
result["bent"], result["counted"] = bent, counted
"""
    )

    assert seen["counted"] > 0
    # Its small round edges must not bend the light on it.
    assert seen["bent"] < 1.0


def test_things_of_several_materials_can_be_one(kit: Kit) -> None:
    seen = kit(
        """
from rebuild.church.kit.objects import made, together
from rebuild.volumes import box

wood = made(box("Wood", (0, 0, 0, 1, 1, 1)), kit.Material.PAINTED_WOOD)
iron = made(box("Iron", (1, 0, 0, 3, 1, 1)), kit.Material.BARE_METAL)
result["one"] = measured(together(wood, iron))
result["left"] = [thing.name for thing in bpy.data.objects]
"""
    )

    assert seen["one"]["faults"] == []
    assert seen["one"]["box"] == close([0, 0, 0, 3, 1, 1])
    assert seen["one"]["materials"] == ["painted wood", "bare metal"]
    assert seen["left"] == ["Wood"]


# --- balcony


def test_a_balcony_to_measure(kit: Kit) -> None:
    seen = kit(
        """
made = builders.balcony(
    Spot(Side.RIGHT, (10.865, 17.765, 6.66)), width=1.6, out=0.23, height=1.2,
    slab=((0.05, 0.0), (0.09, 0.1), (0.0, 0.18), (0.02, 0.2)), shoulder=0.08, bow=1.1,
    rail_width=1.28, rail_out=0.25, bars=13, bulge=((0.0, 1.0), (0.06, 0.45), (-0.05, 0.2)),
)
result["parts"] = {name: measured(getattr(made, name)) for name in ("slab", "spout", "railing")}
"""
    )
    parts = seen["parts"]

    together(parts)
    assert parts["slab"]["materials"] == ["white plaster"]
    assert parts["slab"]["box"] == close([10.865, 16.965, 6.66, 11.095, 18.565, 6.86])
    railing = parts["railing"]["box"]
    assert [railing[1], railing[4], railing[5]] == close([17.125, 18.405, 7.86])
    # The bars bulge out in front of the handrail.
    assert railing[3] == close(10.865 + 0.25 + 0.06)
    assert parts["railing"]["materials"] == ["painted metal"]
    spout = parts["spout"]["box"]
    assert (spout[1] + spout[4]) / 2 == close(17.765)
    assert spout[3] > 11.07


def test_a_handrail_can_be_heavier(kit: Kit) -> None:
    seen = kit(
        """
def rail(**more):
    '''In the middle between both bars: its front and back edge, its foot and its top.'''
    railing = builders.balcony(
        Spot(Side.FRONT, (0, 0, 0)), width=1.6, out=0.23, height=1.2,
        slab=((0.05, 0.0), (0.0, 0.2)), shoulder=0.08, bow=1.1, rail_width=1.28, rail_out=0.25,
        bars=2, bulge=((-0.03, 1.0), (-0.03, 0.2)), **more,
    ).railing
    places = [v.co for v in railing.data.vertices if abs(v.co.x) < 0.01 and v.co.z > 1.1]
    _, y, z = zip(*places, strict=True)
    return [min(y), max(y), min(z), max(z)], measured(railing)["faults"]

result["rails"] = [rail(), rail(handrail=(0.056, 0.028))]
"""
    )
    (usual, _), (heavy, faults) = seen["rails"]

    assert usual == close([-0.25, -0.21, 1.188, 1.2])
    # It grows towards the wall and down. Its front edge and its top stay.
    assert heavy == close([-0.25, -0.194, 1.172, 1.2])
    assert faults == []


def test_the_caller_says_how_worn_a_railing_is_and_how_dark_a_pane(kit: Kit) -> None:
    seen = kit(
        """
railed = builders.balcony(
    Spot(Side.FRONT, (0, 0, 0)), width=1.6, out=0.23, height=1.2, slab=((0.05, 0.0), (0.0, 0.2)),
    shoulder=0.08, bow=1.1, rail_width=1.28, rail_out=0.25, bars=3, bulge=((0.0, 1.0), (0.0, 0.2)),
    railing_material=kit.Material.RUSTY_METAL, spout_material=kit.Material.PAINTED_METAL,
)
glazed = builders.window(
    Spot(Side.FRONT, (3, 0, 0)), 1.2, 2, 0.3, Frame(side=0.2), leaves_at=0.2, border=0.05,
    glass=kit.Material.DARK_GLASS,
)
things = railed.railing, railed.spout, glazed.panes
result["materials"] = [measured(thing)["materials"] for thing in things]
"""
    )

    assert seen["materials"] == [["rusty metal"], ["painted metal"], ["dark glass"]]


def test_no_two_panes_of_a_window_with_a_seed_look_alike(kit: Kit) -> None:
    seen = kit(
        """
def glazed(seed):
    '''The box and the faults of the panes, and which glass and which tone each of them has.'''
    panes = builders.window(
        Spot(Side.FRONT, (0, 0, 0)), 1.2, 2.2, 0.3, Frame(side=0.2), leaves_at=0.2, border=0.05,
        bars=[Bar((0, 0), (0, 2.2), 0.1), Bar((-1, 1.5), (1, 1.5), 0.1)], coloured_from=1.5,
        seed=seed,
    ).panes
    kinds = [material.name for material in panes.data.materials]
    tones = panes.data.attributes.get("pane")
    if tones is None:
        return measured(panes), None
    of_faces = zip(panes.data.polygons, tones.data, strict=True)
    looks = {(kinds[face.material_index], tone.value) for face, tone in of_faces if tone.value}
    return measured(panes), sorted(looks)

result["windows"] = [glazed(seed) for seed in (7, 7, 8, None)]
"""
    )
    windows, looks = zip(*seen["windows"], strict=True)

    # Two of clear glass, and above the bar two of coloured glass, whose tones differ less.
    assert [kind for kind, _ in looks[0]] == ["clear glass"] * 2 + ["coloured glass"] * 2
    assert len({tone for _, tone in looks[0]}) == 4
    assert all(abs(tone) <= 0.4 for _, tone in looks[0][2:])
    assert looks[0] == looks[1] != looks[2]
    # Without a seed the panes are one sheet of each glass, and just as large.
    assert looks[3] is None
    for window in windows:
        assert window["faults"] == []
        assert window["box"] == close(windows[3]["box"])


# --- doors


def test_a_door_to_measure(kit: Kit) -> None:
    seen = kit(
        """
leaf = Leaf(panels=[Panel((0.1, 0.2), (0.5, 1.7), sunk=0.012, joints=1)])
made = builders.door(
    Spot(Side.RIGHT, (10.865, 27.0, 1.3)), 1.7, 3.9, 0.3,
    Frame(side=0.2, proud=0.03, is_arched=True), leaves_at=0.2, leaf=leaf, leaves_to=2.95,
    fan=[Bar((0.0, 3.05), (0.35, 3.65), 0.03)],
)
result["parts"] = {name: measured(getattr(made, name)) for name in ("frame", "fan", "panes")}
result["leaves"] = [measured(leaf) for leaf in made.leaves]
result["names"] = [made.frame.name, made.panes.name, *(leaf.name for leaf in made.leaves)]
at = lambda y, z: seen_from(Side.RIGHT, 10.865, y, z)
result["seen"] = [at(26.25, 2.0), at(26.9, 4.7), at(26.7, 2.0), at(27.3, 2.0)]
"""
    )
    first, second = seen["leaves"]

    size = [10.595, 26.15, 1.3, 10.895, 27.85, 5.2]
    assert together(seen["parts"] | {"first": first, "second": second}) == close(size)
    assert [thing for thing, _ in seen["seen"]] == seen["names"]
    # Two leaves alike, which meet in the middle and end below the fan.
    assert [first["box"][1], first["box"][4]] == close([26.35, 27.0])
    assert [second["box"][1], second["box"][4]] == close([27.0, 27.65])
    assert [first["box"][5], second["box"][5]] == close([4.25, 4.25])


def test_a_door_with_an_arch_of_its_own_and_blocks_at_its_foot(kit: Kit) -> None:
    seen = kit(
        """
block = Plate(((0.6, 0), (0.85, 0), (0.85, 0.7), (0.6, 0.7)), out=0.045)
made = builders.door(
    Spot(Side.FRONT, (0, 0, 0)), 1.7, 3.9, 0.3,
    Frame(side=0.2, proud=0.01, is_arched=True, arch_from=2.9, arch_out=0.03, blocks=[block]),
    leaves_at=0.2, leaves_to=2.95,
    leaf=Leaf(panels=[Panel((0.1, 0.2), (0.5, 1.7), sunk=0.01, edge=0.08)]),
)
result["parts"] = {name: measured(getattr(made, name)) for name in ("frame", "fan", "panes")}
result["leaves"] = [measured(leaf) for leaf in made.leaves]
at = lambda x, z: seen_from(Side.FRONT, x, 0, z)[1]
result["frame"] = [at(0.75, 2), at(0, 3.8), at(-0.75, 0.3), at(0.62, 0.3)]
# On the leaf, in the groove around its panel, and in the panel.
result["leaf"] = [at(0.6, 1), at(0.5, 1), at(0.35, 1)]
"""
    )
    first, second = seen["leaves"]

    together(seen["parts"] | {"first": first, "second": second})
    assert seen["frame"] == pytest.approx([0.01, 0.04, 0.01, 0.055], abs=1e-3)
    # The groove is deeper than the panel.
    assert seen["leaf"] == pytest.approx([-0.2, -0.216, -0.21], abs=1e-3)


def test_what_one_door_shows_is_put_on_its_leaves(kit: Kit) -> None:
    seen = kit(
        """
from rebuild.for_blender import marks
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen

def a_door(y):
    return builders.door(
        Spot(Side.RIGHT, (10.865, y, 1.3)), 1.7, 3.9, 0.3, Frame(side=0.2), leaves_at=0.2,
        leaf=Leaf(panels=[Panel((0.1, 0.2), (0.5, 1.7))]), leaves_to=2.95,
    )

worn, other = a_door(27.0), a_door(30.0)
square = ((26.4, 1.4), (26.7, 1.4), (26.7, 1.8), (26.4, 1.8))
peeled = Outline(1, Mark.FADED, 97, Seen.SEEN, square)
pieces = marks.put(worn.leaves, Wall("right", Side.RIGHT, (peeled,)), 0.01)
result["pieces"] = [measured(piece.thing) for piece in pieces]
result["leaf"] = measured(other.leaves[0])
result["marked"] = [
    "faded" in leaf.data.attributes
    and max(value.value for value in leaf.data.attributes["faded"].data) > 0
    for leaf in (*worn.leaves, *other.leaves)
]
"""
    )

    (piece,) = seen["pieces"]
    assert [piece["box"][i] for i in (1, 2, 4, 5)] == close([26.4, 1.4, 26.7, 1.8])
    assert piece["materials"] == seen["leaf"]["materials"] == ["painted wood"]
    # The leaf keeps the edge of the hole, and neither its mirror nor another door has a mark.
    assert seen["marked"] == [True, False, False, False]


def test_a_single_leaf_with_a_diamond(kit: Kit) -> None:
    """As the front needs it, whose main door has a frame of its own."""
    seen = kit(
        """
diamond = ((0.6, 1.0), (0.2, 1.9), (0.6, 2.8), (1.0, 1.9))
leaf = Leaf(
    panels=[Panel((0.15, 0.8), (1.05, 3.0), sunk=0.015, strips=[Strip(diamond, 0.03, 0.012)])],
    strips=[Strip(((1.18, 0), (1.18, 3.7)), 0.03, 0.01, is_closed=False)],
)
spot = Spot(Side.FRONT, (0, 0.25, 1.15))
left = builders.leaf(spot, 1.2, 3.7, 0.05, leaf)
right = builders.leaf(spot, 1.2, 3.7, 0.05, leaf, is_right=True)
result["parts"] = {"left": measured(left), "right": measured(right)}
at = lambda x, z: seen_from(Side.FRONT, x, 0.25, z)[1]
# In the panel, on the strip of the diamond, and beside the panel: left, then right.
result["seen"] = [
    [at(s * 0.6, 3.05), at(s * 1.0, 3.05), at(s * 0.1, 3.05)] for s in (-1, 1)
]
"""
    )
    left, right = seen["parts"]["left"], seen["parts"]["right"]

    together(seen["parts"])
    # The left leaf hangs at its left edge and ends in the middle. The right one is its mirror.
    assert left["box"] == close([-1.2, 0.24, 1.15, 0, 0.3, 4.85])
    assert right["box"] == close([0, 0.24, 1.15, 1.2, 0.3, 4.85])
    for panel, strip, beside in seen["seen"]:
        assert beside == pytest.approx(0, abs=0.003)
        assert panel == pytest.approx(-0.015, abs=0.003)
        assert strip == pytest.approx(-0.003, abs=0.003)


# --- mouldings


def test_a_moulding_meets_in_one_mitre(kit: Kit) -> None:
    seen = kit(
        """
profile = ((0, 0), (0.1, 0.02), (0.12, 0.1), (0.3, 0.2), (0.3, 0.3), (0, 0.32))
path = ((0, 0, 11), (4, 0, 11), (4, 3, 11))
thing = builders.moulding(profile, path, kit.Material.CEMENT)
result["parts"] = {"moulding": measured(thing)}
result["corners"] = [(thing.matrix_world @ v.co)[:] for v in thing.data.vertices]
places = [Vector(p) for p in result["corners"]]
result["volume"] = sum(
    places[t.vertices[0]].dot(places[t.vertices[1]].cross(places[t.vertices[2]])) / 6
    for t in (thing.data.calc_loop_triangles() or thing.data.loop_triangles)
)
"""
    )

    # It runs against the clock as seen from above, so it stands out to the front and the right.
    assert together(seen["parts"]) == close([0, -0.3, 11, 4.3, 3, 11.32])
    x, y, _ = np.array(seen["corners"]).T
    # Whatever is no end of a run lies where both meet: on the plane that halves the corner.
    between = (np.abs(x) > 1e-4) & (np.abs(y - 3) > 1e-4)
    assert between.sum() >= 6
    assert np.allclose(x[between] - 4, -y[between], atol=1e-4)
    # Neither a gap nor something twice: the section, and how far its middle line runs.
    outline = np.array([(0, 0), (0.1, 0.02), (0.12, 0.1), (0.3, 0.2), (0.3, 0.3), (0, 0.32)])
    out, up = outline.T
    twice = out * np.roll(up, -1) - np.roll(out, -1) * up
    area = twice.sum() / 2
    middle = ((out + np.roll(out, -1)) * twice).sum() / (6 * area)
    assert seen["volume"] == pytest.approx(area * (7 + 2 * middle), rel=1e-3)


# A cornice whose upright edge stands out by 30 cm, from 20 to 30 cm above its foot.
CORNICE = """
profile = ((0, 0), (0.1, 0.02), (0.12, 0.1), (0.3, 0.2), (0.3, 0.3), (0, 0.32))
path = ((0, 0, 11), (4, 0, 11), (4, 3, 11))


def cornice(**more):
    return builders.moulding(profile, path, kit.Material.WHITE_PLASTER, **more)


def out(x, heights):
    '''How far it stands out there.'''
    return [seen_from(Side.FRONT, x, 0, 11 + up)[1] for up in heights]
"""


def test_a_crumbled_edge_is_broken_at_one_place_alone(kit: Kit) -> None:
    seen = kit(
        CORNICE
        + """
thing = cornice(broken=[builders.Broken(at=1.5, length=0.3, depth=0.03)])
result["parts"] = {"moulding": measured(thing)}
heights = np.linspace(0.205, 0.295, 10)
result["there"] = [out(x, heights) for x in np.arange(1.36, 1.65, 0.01)]
result["beside"] = [out(x, heights) for x in (1.0, 1.34, 1.66, 2.0)]
result["below"] = [out(x, [0.05, 0.12, 0.15]) for x in (1.0, 1.5, 2.0)]
"""
    )

    assert seen["parts"]["moulding"]["faults"] == []
    there = np.array(seen["there"])
    assert there.min() == pytest.approx(0.27, abs=0.003)
    assert there.max() <= 0.3 + 1e-5
    assert np.median(there) < 0.285
    assert np.ptp(np.diff(there, axis=0)) > 0.002  # it broke off and was not cut
    assert np.allclose(seen["beside"], 0.3, atol=1e-5)
    assert np.allclose(seen["below"][1], seen["below"][0], atol=1e-5)
    assert np.allclose(seen["below"][2], seen["below"][0], atol=1e-5)
    # What the lime covered has another colour.
    assert seen["parts"]["moulding"]["materials"] == ["white plaster", "cement"]


def test_a_crumbled_edge_can_lose_its_upper_layer_alone(kit: Kit) -> None:
    seen = kit(
        CORNICE
        + """
broken = builders.Broken(at=1.5, length=0.3, depth=0.05, high=0.02)
result["parts"] = {"moulding": measured(cornice(broken=[broken]))}
result["layer"] = [out(x, [0.295, 0.298]) for x in np.arange(1.42, 1.59, 0.02)]
result["below"] = [out(x, np.linspace(0.205, 0.279, 8)) for x in np.arange(1.36, 1.65, 0.02)]
"""
    )

    assert seen["parts"]["moulding"]["faults"] == []
    assert np.max(seen["layer"]) < 0.295
    assert np.allclose(seen["below"], 0.3, atol=1e-5)


def test_an_edge_without_crumbled_places_is_whole(kit: Kit) -> None:
    seen = kit(
        CORNICE
        + """
for name, thing in (("without", cornice()), ("with none", cornice(broken=[]))):
    result[name] = {
        "corners": [v.co[:] for v in thing.data.vertices],
        "faces": [p.vertices[:] for p in thing.data.polygons],
        "materials": [material.name for material in thing.data.materials],
    }
"""
    )

    assert seen["with none"] == seen["without"]
    assert len(seen["without"]["corners"]) == 18


@pytest.mark.parametrize(
    ("place", "message"),
    [
        ("at=1.5, length=0.3, depth=0.31", "0.31 m deep.*0.3 m"),
        ("at=3.95, length=0.3, depth=0.03", "3.95 m.*bend"),
        ("at=6.95, length=0.3, depth=0.03", "6.95 m.*end"),
    ],
)
def test_an_impossible_crumbled_place_is_named(kit: Kit, place: str, message: str) -> None:
    seen = kit(
        CORNICE
        + f"""
from rebuild.for_blender.site import RefusedError
try:
    cornice(broken=[builders.Broken({place})])
except RefusedError as error:
    result["message"] = str(error)
result["left"] = [thing.name for thing in bpy.data.objects]
"""
    )

    assert re.search(message, seen.get("message", ""))
    assert seen["left"] == []


# --- roofs


def test_a_tiled_roof_to_measure(kit: Kit) -> None:
    seen = kit(
        """
right = ((3, 0, 10), (3, 4, 10), (0, 4, 11.6), (0, 0, 11.6))
left = ((-3, 4, 10), (-3, 0, 10), (0, 0, 11.6), (0, 4, 11.6))
made = builders.tiled_roof([right, left], ridge=((0, 0, 11.6), (0, 4, 11.6)))
names = {"right": made.slopes[0], "left": made.slopes[1], "ridge": made.ridge,
         "mortar": made.mortar}
result["parts"] = {name: measured(thing) for name, thing in names.items()}
heights = [seen_from(Side.TOP, x, y, 0) for x in np.arange(0.5, 2.9, 0.07)
           for y in np.arange(0.2, 3.9, 0.031)]
places = [(x, y) for x in np.arange(0.5, 2.9, 0.07) for y in np.arange(0.2, 3.9, 0.031)]
result["off"] = [
    (z - (11.6 - x * 1.6 / 3)) * 3 / 3.4 for (x, _), (_, z) in zip(places, heights)
]
hip = ((3, 0, 10), (3, 4, 10), (0, 2, 11.6))
result["hip"] = measured(builders.tiled_roof([hip]).slopes[0])
"""
    )
    parts = seen["parts"]

    together(parts | {"hip": seen["hip"]})
    # Tiles are waves, so they go up and down around the roof's plane, but not away from it.
    off = np.array(seen["off"])
    assert abs(off.mean()) < 0.01
    assert 0.01 < off.std() < 0.04
    assert np.abs(off).max() < 0.06
    right, left = parts["right"]["box"], parts["left"]["box"]
    assert [right[1], right[3], right[4]] == close([0, 3, 4])
    assert [left[0], left[1], left[4]] == close([-3, 0, 4])
    # They meet below the ridge, and neither runs into the other.
    assert [right[0], left[3]] == pytest.approx([0, 0], abs=1e-3)
    hip = seen["hip"]["box"]
    assert [hip[1], hip[3], hip[4]] == close([0, 3, 4])
    ridge = parts["ridge"]["box"]
    assert [ridge[1], ridge[4]] == close([0, 4])
    assert ridge[0] == close(-ridge[3])
    assert 11.6 < ridge[5] < 11.75
    assert parts["mortar"]["materials"] == ["cement"]


# --- what cannot be built

START = "spot = Spot(Side.FRONT, (0, 0, 0))\nframe = Frame(side=0.2, top=0.2, proud=0.02)\n"


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("window(spot, 0.35, 2, 0.3, frame, leaves_at=0.2, border=0.05)", "0.35 m wide.*0.4 m"),
        ("window(spot, 1.2, 0.2, 0.3, frame, leaves_at=0.2, border=0.05)", "0.2 m high.*0.2 m"),
        ("window(spot, 1.2, 2, 0.1, frame, leaves_at=0.2, border=0.05)", "0.1 m deep.*0.22"),
        ("window(spot, 1.2, 2, 0.3, frame, leaves_at=0.2, border=0.5)", "border.*0.5 m"),
        ("round_window(spot, 0.4, 0.3, ring=0.2, leaf_at=0.1)", "0.4 m across.*ring"),
        (
            "balcony(spot, width=1, out=0.2, height=1, slab=((0, 0), (0, 0.2)), shoulder=0.1,"
            " bow=1.2, rail_width=0.9, rail_out=0.2, bars=9, bulge=((0, 0.9), (0, 0.2)))",
            "bow.*1.2 m wide.*slab.*1 m",
        ),
        (
            "door(spot, 0.4, 3, 0.3, frame, leaves_at=0.2, leaf=Leaf(), leaves_to=2.5)",
            "0.4 m wide.*0.4 m",
        ),
        ("leaf(spot, 0.3, 2, 0.05, Leaf(panels=[Panel((0.1, 0.1), (0.4, 1))]))", "0.3 m wide"),
        ("moulding(((0, 0), (0.1, 0)), ((0, 0, 0), (1, 0, 0)), 'cement')", "at least 3 points"),
        ("tiled_roof([((0, 0, 1), (0.1, 0, 1), (0.1, 2, 2), (0, 2, 2))])", "0.1 m wide.*tile"),
    ],
)
def test_an_impossible_size_is_named(kit: Kit, line: str, message: str) -> None:
    seen = kit(
        START
        + f"""
from lidar_to_3d import LidarTo3dError
from rebuild.for_blender.site import RefusedError
try:
    builders.{line}
except (RefusedError, LidarTo3dError) as error:
    result["message"] = str(error)
result["left"] = [thing.name for thing in bpy.data.objects]
"""
    )

    assert "message" in seen
    assert re.search(message, seen["message"]), seen["message"]
    assert seen["left"] == []


# --- what is shared


def test_a_region_hands_over_a_thing_with_all_its_details(kit: Kit) -> None:
    seen = kit(
        """
from rebuild.for_blender.site import Site
from rebuild.parts import Region

site = Site(Region.NAVE, None, {})
spot = Spot(Side.FRONT, (0, 0, 0))
door = builders.door(
    spot, 1.7, 3.9, 0.3, Frame(side=0.2, is_arched=True), leaves_at=0.2, leaf=Leaf(), leaves_to=2.95
)
details = {"panes": "invented", "leaf 2": "partly seen"}
builders.hand_over(site, door.frame, "Door", entry=13, seen="seen", details=details)
single = builders.leaf(Spot(Side.FRONT, (5, 0, 0)), 1.2, 3.7, 0.05, Leaf())
builders.hand_over(site, single, "Single leaf", entry=14, seen="seen")
result["marks"] = {thing.name: site.mark(thing) for thing in site.parts}
result["left"] = [thing.name for thing in bpy.data.objects if thing not in [site.top, *site.parts]]
result["parts"] = [measured(thing) for thing in site.parts]
try:
    other = builders.leaf(spot, 1.2, 3.7, 0.05, Leaf())
    builders.hand_over(site, other, "Other", entry=14, seen="seen", details={"pane": "invented"})
except Exception as error:
    result["message"] = str(error)
"""
    )

    assert seen["marks"] == {
        "Door": [13, "seen", "Door"],
        "Door, fan": [13, "seen", "Door"],
        "Door, leaf 1": [13, "seen", "Door"],
        "Door, leaf 2": [13, "partly seen", "Door"],
        "Door, panes": [13, "invented", "Door"],
        "Single leaf": [14, "seen", "Single leaf"],
    }
    assert seen["left"] == []
    # Everything is still in its place.
    size = [-0.85, -0.02, 0, 5, 0.28, 3.9]
    assert together({str(i): part for i, part in enumerate(seen["parts"])}) == close(size)
    assert re.search("'Other'.*no 'pane'", seen["message"])


RED_WALL = """
from rebuild.church import kit
from rebuild.for_blender.site import mesh_object
from rebuild.volumes import box


def build(site):
    wall = mesh_object(box("wall", {box}))
    wall.data.materials.append(kit.material(kit.Material.RED_PLASTER))
    site.add(wall, "{name}", entry={entry}, seen="seen")
"""


def test_two_regions_share_one_material(tmp_path: Path) -> None:
    house, out = tmp_path / "house", tmp_path / "out"
    shutil.copytree(scene.FOLDER, house)
    for region, name, entry, box in (
        ("front", "Front wall", 6, (-3, 0, 0, 3, 0.4, 6)),
        ("nave", "Side walls", 7, (-3, 0.4, 0, 3, 7.5, 3.9)),
    ):
        script = RED_WALL.format(name=name, entry=entry, box=box)
        (house / "regions" / f"{region}.py").write_text(script, encoding="utf-8")

    assert main(["build", "--building", str(house), "--out", str(out)]) == 0

    church = json.loads((out / "church.json").read_text(encoding="utf-8"))
    used = {part["name"]: part["materials"] for part in church["parts"] if part["materials"]}
    assert used == {"Front wall": ["red plaster"], "Side walls": ["red plaster"]}
    assert list(church["materials"]) == ["red plaster"]


# One slab of a metre for each mark, one after the other along y, and the last one without any.
CEMENT = """
from rebuild.church.kit import cracks, stone
from rebuild.church.kit.objects import made
from rebuild.outlines import Mark, Outline, Wall
from rebuild.parts import Seen
from rebuild.volumes import box

square = ((0.3, 0.3), (0.7, 0.3), (0.7, 0.7), (0.3, 0.7))
each = {
    "dirt": (Mark.STAIN, 0.0), "growth": (Mark.STAIN, 0.75), "lime": (Mark.STAIN, 1.0),
    "broken": (Mark.FADED, 0.5), "repair": (Mark.REPAIR, 0.0), "crack": (Mark.CRACK, 0.5),
    "nothing": None,
}
for i, (name, what) in enumerate(each.items()):
    slab = made(box(name, (0, 2 * i, 0, 1, 2 * i + 1, 1)), kit.Material.CEMENT)
    if what is None:
        continue
    kind, tone = what
    if kind is Mark.CRACK:
        line = ((2 * i + 0.5, 0.2), (2 * i + 0.5, 0.8))
        mark = Outline(1, kind, 5, Seen.SEEN, line=line, width=0.04)
    else:
        points = tuple((2 * i + y, z) for y, z in square)
        mark = Outline(1, kind, 5, Seen.SEEN, points, tone=tone, edge=0.4)
    cracks.put([slab], Wall(name, Side.RIGHT, (mark,)), 0.01, stone.crack())
bpy.ops.wm.save_as_mainfile(filepath=f"{path}/slabs.blend")
result["names"] = list(each)
"""


def test_cement_shows_every_mark_it_knows_and_none_without_outlines(
    kit: Kit, tmp_path: Path
) -> None:
    against = {}
    for i, name in enumerate(kit(CEMENT)["names"]):
        view = View(name, Side.RIGHT, Box.of([0.5, 2 * i, 0, 1.5, 2 * i + 1, 1]), 100)
        shown = tmp_path / f"{name}.png"
        drawings.render(tmp_path / "slabs.blend", [Shot(view, Light.OVERCAST, shown)])
        with Image.open(shown) as picture:
            colours = np.asarray(picture.convert("RGB"), float)
        middle = colours[40:60, 49:51] if name == "crack" else colours[36:64, 36:64]
        beside = np.concatenate([colours[10:90, 5:20], colours[10:90, 80:95]], axis=1)
        against[name] = np.median(middle, axis=(0, 1)) / np.median(beside, axis=(0, 1))

    assert against["nothing"] == pytest.approx(1, abs=0.04)
    assert against["dirt"].max() < 0.75
    assert against["lime"].min() > 1.05
    # Both are yellower than the cement, and the growth is greener than what lies below the skin.
    growth, broken = against["growth"], against["broken"]
    assert growth[1] > 1.2 * growth[2] and broken[1] > 1.1 * broken[2]
    assert growth[1] / growth[0] > 1.03 * broken[1] / broken[0]
    assert against["repair"].max() < 0.93
    assert against["crack"].max() < 0.85  # it is closed in places, so not dark all along


def test_two_callers_share_one_material(kit: Kit) -> None:
    seen = kit(
        """
frame = Frame(side=0.2, proud=0.02)
for x in (0, 3):
    builders.window(
        Spot(Side.FRONT, (x, 0, 0)), 1.2, 2, 0.3, frame, leaves_at=0.2, border=0.05
    )
result["materials"] = [material.name for material in bpy.data.materials]
"""
    )

    names = seen["materials"]
    assert len(names) == len(set(names))
    assert {"painted wood", "clear glass"} <= set(names)
    assert not [name for name in names if name[-4:-3] == "."]  # Blender's number for a second one


def test_every_material_and_every_builder_has_a_sample(kit: Kit) -> None:
    """Builds the samples and looks at what they use, so that no list can be out of date."""
    seen = kit(
        """
from pathlib import Path
from rebuild import assembly, outlines, samples
from rebuild.building import Building
from rebuild.for_blender.site import Stage
from rebuild.parts import PartsList

building = Building.read(Path(assembly.__file__).with_name("church"))
walls = outlines.read_all(building.outlines, PartsList.read(building.parts))
called = set()


def noted(name, make):
    def run(*args, **more):
        called.add(name)
        return make(*args, **more)
    return run


names = [make.__name__ for make in builders.BUILDERS]
for name in names:
    setattr(builders, name, noted(name, getattr(builders, name)))
used = set()
for sample in samples.read(building):
    stage = Stage(sample.name, walls)
    sample.build(stage)
    for thing in stage.gather():
        used |= {slot.material.name for slot in thing.material_slots}
result["builders"] = [name for name in names if name not in called]
result["materials"] = [str(name) for name in kit.Material if str(name) not in used]
result["there are"] = names
"""
    )

    # The README describes the same ones.
    text = (ROOT / "rebuild" / "README.md").read_text(encoding="utf-8")
    table = text.partition("| Builder |")[2].partition("\n\n")[0]
    assert re.findall(r"^\| `(\w+)`", table, re.MULTILINE) == seen["there are"]
    assert seen["builders"] == [], "these builders have no sample"
    assert seen["materials"] == [], "these materials have no sample"


def test_the_example_in_the_readme_is_a_region(tmp_path: Path) -> None:
    text = (ROOT / "rebuild" / "README.md").read_text(encoding="utf-8")
    example = re.search(r"\n### Builders\n.*?```python\n(.*?)```", text, re.DOTALL)
    assert example is not None
    house, out = tmp_path / "house", tmp_path / "out"
    shutil.copytree(scene.FOLDER, house)
    (house / "regions" / "nave.py").write_text(example[1], encoding="utf-8")

    assert main(["build", "--building", str(house), "--out", str(out)]) == 0

    parts = json.loads((out / "church.json").read_text(encoding="utf-8"))["parts"]
    nave = [part for part in parts if part["region"] == "nave" and part["entry"] is not None]
    things = {part["thing"]: part["entry"] for part in nave}
    assert things == {"Right wall": 7} | {f"Window {number}": 4 for number in range(1, 6)}
    # The leaves and the panes come along with their frames.
    assert len(nave) == 1 + 5 * 3
