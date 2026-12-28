"""Walls with an uneven face, on any side of the church."""

from collections import Counter
from pathlib import Path

import numpy as np
import pytest
from in_blender import look_at

from rebuild.church.kit.faces import Face
from rebuild.views import Side

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]
# How far from the middle, in millimetres: it leans outwards, and bulges towards higher places.
ROWS = [(9040, 9070, 9100), (9020, 9035, 9060), (9000, 9010, 9020)]
FACE = Face(-10.0, 0.0, (10.0, 3.0), ROWS)
OUTLINE = [(-8.0, 0.5), (7.0, 0.5), (7.5, 5.5), (-8.0, 6.0)]
HOLE = [(2.0, 2.0), (3.5, 2.0), (3.5, 4.0), (2.0, 4.0)]

LOOK = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit import Material
    from rebuild.church.kit.faces import Face
    from rebuild.church.kit.walls import upright, wall
    from rebuild.views import Side

    face = Face({FACE.left}, {FACE.foot}, {FACE.step}, {ROWS})
    side = Side.SIDE
    shape = wall("Wall", side, face, {OUTLINE}, 8.4, [{HOLE}], soft=(0, 0.02, 0.02, 0))
    thing = upright(shape, side, Material.RED_PLASTER)
    behind = [p for p in thing.data.polygons if p.normal.dot(side.outwards) < -0.999]
    return {{
        "corners": shape.vertices.tolist(),
        "faces": [list(map(int, face)) for face in shape.faces],
        "volume": float(shape.volume),
        "behind": len(behind),
        "in_all": len(thing.data.polygons),
    }}
"""


@pytest.mark.parametrize("side", ["LEFT", "RIGHT", "BACK", "FRONT"])
def test_a_wall_of_any_side_stands_where_the_church_has_it(side: str, tmp_path: Path) -> None:
    seen = look_at(tmp_path, LOOK.replace("SIDE", side), tmp_path)

    corners = np.array(seen["corners"])
    way, outwards = np.abs(Side[side].right), Side[side].outwards
    along, out, up = corners @ way, corners @ outwards, corners[:, 2]
    # As wide and as high as the outline, whichever way one looks at it.
    assert [along.min(), along.max(), up.min(), up.max()] == pytest.approx([-8, 7.5, 0.5, 6.0])
    # Its back is flat, and its face follows the table but for the round edges, whose radius grows
    # from the left to the right.
    face = out > 8.41
    assert out[~face] == pytest.approx(8.4)
    sharp = face & (along < 6.95) & (up > 0.53) & (up < 5.45)
    assert out[sharp] == pytest.approx(FACE.at(along[sharp], up[sharp]), abs=1e-6)
    drop = FACE.at(along[face], up[face]) - out[face]
    assert drop.min() > -1e-6
    assert drop.max() == pytest.approx(0.02, abs=1e-6)
    # Nothing in the hole.
    inside = (along > 2.001) & (along < 3.499) & (up > 2.001) & (up < 3.999)
    assert not inside.any()


@pytest.mark.parametrize("side", ["LEFT", "BACK"])
def test_a_wall_is_closed_and_looks_outwards(side: str, tmp_path: Path) -> None:
    seen = look_at(tmp_path, LOOK.replace("SIDE", side), tmp_path)

    edges = Counter()
    for face in seen["faces"]:
        edges.update(zip(face, [*face[1:], face[0]], strict=True))
    assert set(edges.values()) == {1}
    assert all((b, a) in edges for a, b in edges)
    # About as large as its outline without the hole, and 63 cm thick.
    assert seen["volume"] == pytest.approx((15.25 * 5.25 - 3.0) * 0.63, rel=0.02)
    # Nobody sees its back, so it has few faces.
    assert 0 < seen["behind"] < 40 < seen["in_all"]


HIDDEN = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from types import SimpleNamespace

    import bmesh
    import numpy as np
    from rebuild.church.kit import Material, bodies
    from rebuild.church.kit.objects import made
    from rebuild.volumes import Shape

    # A plate of squares of 10 cm, 2 cm thick, with two holes and a notch in its rim. The holes
    # touch at (7, 6), where each has corners of its own. The back is flat, or it has a bend and its
    # right part leans out.
    hole = [(i, j) for i in range(4, 7) for j in range(3, 6)]
    notch = [(8, 8), (8, 9)]
    gone = [*hole, (7, 6), *notch]
    squares = [(i, j) for i in range(20) for j in range(10) if (i, j) not in gone]
    known, faces = [], []

    def corner(square, i, j, back):
        bent = 0.004 * max(i - 12, 0) if BENT else 0.0
        place = (i / 10, 0.02 + bent if back else 0.0, j / 10)
        its_own = (i, j) == (7, 6) and square == (7, 5)
        if (place, its_own) not in known:
            known.append((place, its_own))
        return known.index((place, its_own))

    for i, j in squares:
        ring = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        square = i, j
        faces.append([corner(square, *p, False) for p in ring])
        faces.append([corner(square, *p, True) for p in reversed(ring)])
        around = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
        for k, beside in enumerate(around):
            if beside not in squares:
                p, q = ring[k], ring[(k + 1) % 4]
                side = [(*q, False), (*p, False), (*p, True), (*q, True)]
                faces.append([corner(square, *place) for place in side])
    triangles = [t for a, b, c, d in faces for t in ([a, b, c], [a, c, d])]
    shape = Shape("Plate", np.array([place for place, _ in known]), np.array(triangles))

    def seen(thing):
        form = bmesh.new()
        form.from_mesh(thing.data)
        behind = [face for face in form.faces if face.normal.y > 0.99]
        others = [face for face in form.faces if face.normal.y <= 0.99]
        found = {{
            "behind": len(behind),
            "area": sum(face.calc_area() for face in behind),
            "others": sorted(sorted(map(list, (v.co for v in face.verts))) for face in others),
            "closed": all(edge.is_contiguous for edge in form.edges),
            "loose": sum(not corner.link_faces for corner in form.verts),
            "volume": form.calc_volume(),
            "materials": sorted({{face.material_index for face in form.faces}}),
        }}
        form.free()
        return found

    # Blender takes long to join many faces, so count those that it gets.
    joined = []

    def join(form, **more):
        joined.append(sum(face.normal.y > 0.99 for face in form.faces))
        return bmesh.ops.dissolve_limit(form, **more)

    ops = SimpleNamespace(delete=bmesh.ops.delete, dissolve_limit=join)
    bodies.bmesh = SimpleNamespace(new=bmesh.new, ops=ops)
    before = made(shape, Material.CEMENT)
    after = bodies.with_few_faces(made(shape, Material.CEMENT), lambda face: face.normal.y > 0.99)
    return {{"before": seen(before), "after": seen(after), "joined": sum(joined)}}
"""


@pytest.mark.parametrize("bent", [False, True])
def test_a_hidden_side_gets_few_faces_and_nothing_else_changes(bent: bool, tmp_path: Path) -> None:
    found = look_at(tmp_path, HIDDEN.replace("BENT", str(bent)), tmp_path)

    before, after = found["before"], found["after"]
    assert before["closed"]
    assert after["closed"]
    assert after["loose"] == 0
    assert after["others"] == before["others"]
    assert after["materials"] == before["materials"]
    assert after["area"] == pytest.approx(before["area"], abs=1e-6)
    assert after["volume"] == pytest.approx(before["volume"], abs=1e-6)
    assert 0 < after["behind"] < 40 < before["behind"]
    # A flat one is laid anew from its rim, a bent one is left to Blender alone.
    assert found["joined"] == before["behind"] if bent else found["joined"] < 100


CUT = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    import bmesh
    from rebuild.church.kit import Material
    from rebuild.church.kit.faces import Face
    from rebuild.church.kit import walls
    from rebuild.church.kit.walls import behind, upright, wall
    from rebuild.views import Side
    from rebuild.volumes import box

    def seen(thing):
        form = bmesh.new()
        form.from_mesh(thing.data)
        places = [[tuple(corner.co) for corner in face.verts] for face in form.faces]
        found = {{
            "volume": form.calc_volume(signed=True),
            "closed": all(edge.is_contiguous for edge in form.edges),
            "touching": sum(len(set(ring)) < len(ring) for ring in places),
            "behind": sum(face.normal.x < -0.999 for face in form.faces),
        }}
        form.free()
        return found

    # The end is laid against the wall at the back, so what is round there loses its width.
    long = Face(0.0, 0.0, (10.0, 3.0), [[9000] * 2] * 2)
    back = Face({FACE.left}, {FACE.foot}, {FACE.step}, {ROWS})
    outline = [(2, 1), (9.05, 1), (9.05, 5), (2, 5)]
    shape = wall("Wall", Side.RIGHT, long, outline, 8.0, soft=(0, 0.006, 0.006, 0))
    shape = behind(shape, Side.BACK, back, 0.01)
    given, cut_out = [], walls.cut_out
    walls.cut_out = lambda thing, bodies: (given.append(seen(thing)), cut_out(thing, bodies))
    cuts = box("One", (8.8, 3, 3, 9.5, 4, 4)), box("Two", (8.8, 5, 2, 9.5, 6, 3))
    whole = seen(upright(shape, Side.RIGHT, Material.RED_PLASTER))
    return [whole, seen(upright(shape, Side.RIGHT, Material.RED_PLASTER, cuts)), *given]
"""


def test_what_is_cut_out_of_a_wall_leaves_it_closed(tmp_path: Path) -> None:
    whole, cut, first, second = look_at(tmp_path, CUT, tmp_path)

    # Two squares of 1 m, 20 cm deep.
    assert whole["volume"] - cut["volume"] == pytest.approx(0.4, abs=0.001)
    assert cut["closed"]
    # A face without a width has no clear inside. Given such faces, Blender turned a wall of the
    # church inside out with one processor and not with 16.
    assert whole["touching"] > 0
    assert first["volume"] == pytest.approx(whole["volume"], abs=1e-6)
    assert [stage["touching"] for stage in (first, second, cut)] == [0, 0, 0]
    assert first["closed"]
    assert 0 < cut["behind"] < 40


BEHIND = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit.faces import Face
    from rebuild.church.kit.walls import behind, wall
    from rebuild.views import Side

    long = Face(0.0, 0.0, (10.0, 3.0), [[9000] * 2] * 2)
    back = Face({FACE.left}, {FACE.foot}, {FACE.step}, {ROWS})
    shape = wall("Wall", Side.RIGHT, long, [(2, 1), (9.05, 1), (9.05, 5), (2, 5)], 8.0)
    return [shape.vertices.tolist(), behind(shape, Side.BACK, back, 0.01).vertices.tolist()]
"""


def test_a_wall_ends_before_the_uneven_face_of_the_next_one(tmp_path: Path) -> None:
    before, after = (np.array(v) for v in look_at(tmp_path, BEHIND, tmp_path))

    limit = FACE.at(before[:, 0], before[:, 2]) - 0.01
    assert (before[:, 1] > limit).any()  # Without it a part of the end would stand out.
    assert (before[:, 1] < limit).any()
    assert after[:, 1] == pytest.approx(np.minimum(before[:, 1], limit))
    assert np.array_equal(after[:, [0, 2]], before[:, [0, 2]])


COATS = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit import Material
    from rebuild.church.kit.objects import joined
    from rebuild.church.kit.runs import Edge, Run, bodies, starts
    from rebuild.church.kit.walls import coated
    from rebuild.views import Side

    # A step of 10 cm, and a lip over it.
    run = Run((((1000, 0),), ((1100, 0),), ((1100, 100),)), ((0, 1000, 0, 1100, 0, 1100, 100),))
    edges = [Edge(side, run, ((300, 0),), ((200, 0),)) for side in (Side.LEFT, Side.RIGHT)]
    _, second, _, top, foot, count = starts(edges)
    shape = joined("Lip", [body for e in edges for body in bodies("Lip", [e], [[0, 1, 2]])])
    white, blue, cement = Material.WHITE_PLASTER, Material.BLUE_PLASTER, Material.CEMENT
    thing = coated(shape, count, (white, 0), (blue, second), (cement, top), (white, foot))
    names = [material.name for material in thing.data.materials]
    return [
        [names[p.material_index], *p.normal[:], *p.center[:]] for p in thing.data.polygons
    ]
"""


def test_the_paint_of_a_run_changes_along_its_outline(tmp_path: Path) -> None:
    faces = look_at(tmp_path, COATS, tmp_path)

    outer = [face for face in faces if abs(face[4]) > 1.05]
    under = [face for face in faces if face[3] < -0.99 and abs(face[4]) > 1.0]
    above = [face for face in faces if face[3] > 0.99]
    assert {face[0] for face in outer if abs(face[1]) > 0.99} == {"blue plaster"}
    assert {face[0] for face in under} == {"white plaster"}
    assert {face[0] for face in above} == {"blue plaster"}  # from the lip on to the first point
    assert {face[0] for face in faces} == {"white plaster", "blue plaster", "cement"}
    assert {np.sign(face[4]) for face in outer} == {-1, 1}


ABOVE = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit import Material
    from rebuild.church.kit.runs import block
    from rebuild.church.kit.walls import coated

    shape = block("Block", (1, 2, 1.5, 2.6), ((0, 0), (0, 400), (50, 450), (50, 500), (20, 520)))
    thing = coated(shape, 4, (Material.WHITE_PLASTER, 0), above=Material.CEMENT)
    names = [material.name for material in thing.data.materials]
    return [[names[p.material_index], p.normal.z, p.center.z] for p in thing.data.polygons]
"""


def test_what_faces_up_can_have_a_material_of_its_own(tmp_path: Path) -> None:
    faces = look_at(tmp_path, ABOVE, tmp_path)

    # The lid and the edge around it that falls off a little, and nothing else.
    assert {name for name, _, height in faces if height > 0.505} == {"cement"}
    assert {name for name, _, height in faces if height < 0.505} == {"white plaster"}
    assert sum(name == "cement" for name, _, _ in faces) == 5


BLEACHED = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit import Material
    from rebuild.church.kit.runs import block
    from rebuild.church.kit.walls import bleached, coated
    from rebuild.for_blender import attributes

    shape = block("Block", (1, 2, 1.5, 2.6), ((0, 0), (0, 400)))
    thing = coated(shape, 4, (Material.RED_PLASTER, 0))
    bleached(thing, 0.8)
    return attributes.read(thing.data.attributes["tint_dust"]).ravel().tolist()
"""


def test_a_whole_wall_can_be_bleached(tmp_path: Path) -> None:
    dust = look_at(tmp_path, BLEACHED, tmp_path)

    assert dust == pytest.approx([0.8] * 8)


GROWN = f"""
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]


def look(path):
    from rebuild.church.kit import Material, stone
    from rebuild.church.kit.dirt import on_top
    from rebuild.church.kit.runs import Edge, Run, bodies
    from rebuild.church.kit.walls import coated, grown
    from rebuild.for_blender import attributes
    from rebuild.views import Side

    # A step whose outline has four points, on 40 places along the wall.
    run = Run((((8000, 500),), ((8100, 600),)), ((0.0, 8000, 500, 8100, 600),))
    edge = Edge(Side.LEFT, run, ((100, 0),), ((100, 0),))
    (shape,) = bodies("Step", [edge], [[0.5 * i for i in range(40)]])

    def stored(top=None, **more):
        thing = coated(shape, 4, (Material.CEMENT, 0))
        grown(thing, [0, 0.5, 1, 0.2], axis=1, seed=7, **more)
        if top is not None:
            on_top(thing, [0, 0, top, 0], [False, False, True, False], axis=1, seed=8)
        found = attributes.read(thing.data.attributes[stone.GROWTH])
        places = [corner.co.y for corner in thing.data.vertices]
        return [places, found.ravel().tolist()]

    return {{
        "even": stored(differs=0),
        "once": stored(),
        "again": stored(),
        "along": stored(differs=0, along=[(0, 0), (9, 0), (10, 0.25), (20, 0.25)]),
        "top": stored(0.5),
    }}
"""


def test_dirt_differs_along_a_wall(tmp_path: Path) -> None:
    seen = look_at(tmp_path, GROWN, tmp_path)

    even, once = (np.array(seen[key][1]).reshape(-1, 4) for key in ("even", "once"))
    assert even == pytest.approx(np.tile([0, 0.5, 1, 0.2], (40, 1)))
    # Where there is none or nothing else it stays, and between them it comes and goes.
    assert once[:, [0, 2]] == pytest.approx(even[:, [0, 2]])
    assert once[:, 1].min() < 0.4 and once[:, 1].max() > 0.6
    assert once.min() >= 0 and once.max() <= 1
    assert seen["again"] == seen["once"]
    # By a quarter more on a half, from y 10 on.
    places, found = (np.array(values).reshape(-1, 4) for values in seen["along"])
    assert found[places[:, 1] < 9, 1] == pytest.approx(0.5)
    assert found[places[:, 1] > 10, 1] == pytest.approx(0.75)
    # What looks up differs much less, and the rest keeps what it has.
    top = np.array(seen["top"][1]).reshape(-1, 4)
    assert top[:, [0, 1, 3]] == pytest.approx(once[:, [0, 1, 3]])
    assert 0.4 < top[:, 2].min() < 0.48 and 0.52 < top[:, 2].max() < 0.6
