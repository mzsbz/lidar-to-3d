"""The church file: from nothing, from scripts alone, the same every time, and every part marked."""

import json
import re
import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import rebuild_church as churches
import rebuild_scene as scene
from in_blender import look_at
from rebuild_church import Made

from lidar_to_3d import LidarTo3dError
from rebuild import assembly, checks
from rebuild.__main__ import main
from rebuild.assembly import Church, differences
from rebuild.building import CHURCH, Building
from rebuild.parts import PartsList, Region
from rebuild.volumes import Volumes

EMPTY = "def build(site):\n    pass\n"

type House = Callable[..., Building]


@pytest.fixture
def house(tmp_path: Path) -> House:
    """A copy of the small house with other scripts for some regions."""

    def made(is_reviewed: bool = True, **scripts: str) -> Building:
        folder = tmp_path / "house"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(scene.FOLDER, folder)
        for region, script in scripts.items():
            (folder / "regions" / f"{region}.py").write_text(script)
        if not is_reviewed:
            text = (folder / "parts.toml").read_text()
            (folder / "parts.toml").write_text(text.replace("reviewed = 2026-12-25\n", ""))
        return Building.read(folder)

    return made


def script(*lines: str) -> str:
    """A region's script that has a mesh at hand."""
    return "\n".join(
        [
            "import bpy",
            "from rebuild.for_blender.site import mesh_object",
            "from rebuild.volumes import box",
            "def build(site):",
            "    thing = mesh_object(box('thing', (0, 0, 0, 1, 1, 1)))",
            *(f"    {line}" for line in lines),
        ]
    )


# --- without Blender


def two_parts(**changes: object) -> Church:
    wall = scene.slab((0, 0, 0, 1, 1, 1), cells=1)
    parts = [
        Made("Wall", "front", wall, entry=1, materials=["Plaster"]),
        Made("Bar", "front", scene.slab((0, 0, 1, 1, 1, 2), cells=1), parent="Wall"),
    ]
    parts[1] = replace(parts[1], **changes)
    return churches.church(parts, {"Plaster": {"nodes": {"Noise": {"values": [{"value": 3.0}]}}}})


def test_two_equal_builds() -> None:
    assert differences(two_parts(), two_parts()) == []


def test_a_part_that_moved() -> None:
    moved = two_parts(shape=scene.slab((0, 0, 1, 1, 1, 2.0000002), cells=1))

    assert differences(two_parts(), moved) == ["the part 'Bar' has its corners in other places"]


def test_a_part_with_another_number_of_triangles() -> None:
    fewer = two_parts(shape=scene.slab((0, 0, 1, 1, 1, 2), "l", cells=1))

    assert differences(two_parts(), fewer) == ["the part 'Bar' has 12 triangles, then 10"]


def test_a_part_with_another_name() -> None:
    assert differences(two_parts(), two_parts(name="Beam")) == [
        "the part 'Bar' is only in the first build",
        "the part 'Beam' is only in the second build",
    ]


def test_a_part_with_another_mark_or_place_in_the_hierarchy() -> None:
    assert differences(two_parts(), two_parts(seen="invented")) == [
        "the part 'Bar' has seen 'seen', then 'invented'"
    ]
    assert "the part 'Bar' has parent 'Wall', then 'Front'" in differences(
        two_parts(), two_parts(parent=None, entry=1)
    )


def test_a_part_with_another_stored_value() -> None:
    first, second = (
        two_parts(values={"repair": "a1", "tone": "b2"}),
        two_parts(values={"repair": "c3"}),
    )

    assert differences(first, first) == []
    assert differences(first, second) == [
        "the part 'Bar' has other values stored as 'repair'",
        "the part 'Bar' has values stored as 'tone' only in the first build",
    ]


def test_a_part_with_another_mean_surface() -> None:
    low, high = (scene.slab((0, 0, 0, 1, 1, z), "lrfbd", cells=1) for z in (1.5, 1.6))

    assert differences(two_parts(mean=low), two_parts(mean=low)) == []
    for other in (two_parts(mean=high), two_parts()):
        assert differences(two_parts(mean=low), other) == [
            "the part 'Bar' states another mean surface"
        ]


def test_a_material_with_another_value() -> None:
    other = two_parts()
    other.materials["Plaster"]["nodes"]["Noise"]["values"][0]["value"] = 3.5

    assert differences(two_parts(), other) == [
        "the material 'Plaster' differs: nodes/Noise/values/0/value is 3.0, then 3.5"
    ]


@pytest.mark.parametrize("building", [CHURCH, scene.FOLDER], ids=["church", "small house"])
def test_no_region_reads_another(building: Path) -> None:
    folder = building / "regions"
    assert sorted(path.stem for path in folder.glob("*.py")) == sorted(map(str, Region))

    assert assembly.imports_between_regions(folder) == []


@pytest.mark.parametrize(
    ("line", "is_found"),
    [
        ("import towers", True),
        ("from towers import HEIGHT", True),
        ("from . import towers", True),
        ("from .towers import HEIGHT", True),
        ("from rebuild.church.regions import towers", True),
        ("import rebuild.church.regions.towers as t", True),
        ("def build(site):\n    from rebuild.church.regions.towers import HEIGHT", True),
        ("from rebuild.church.kit import towers", False),
        ("from rebuild.church import volumes", False),
        ("import front", False),
    ],
)
def test_an_import_of_another_region_is_found(tmp_path: Path, line: str, is_found: bool) -> None:
    folder = Path(shutil.copytree(scene.FOLDER / "regions", tmp_path / "regions"))
    (folder / "front.py").write_text(line)

    expected = [("front", "towers")] if is_found else []
    assert assembly.imports_between_regions(folder) == expected


def folder_of_a_region(tmp_path: Path, **files: str) -> Path:
    """The scripts of a church whose front has a folder. A name may be `front__wall`."""
    church = tmp_path / "church"
    shutil.copytree(scene.FOLDER / "regions", church / "regions")
    for name, text in {"front__wall": "", "kit__doors": "", **files}.items():
        path = church / f"{name.replace('__', '/')}.py"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
    return church


@pytest.mark.parametrize(
    "line",
    [
        "from rebuild.church.front import wall",
        "from rebuild.church.front.wall import WIDTH",
        "import rebuild.church.front.wall as w",
        "from rebuild.church import front",
        "from ..front import wall",
        "from ..front.wall import WIDTH",
        "from .. import front",
        "def build(site):\n    from rebuild.church.front import wall",
    ],
)
def test_imports_of_a_file_in_the_folder_of_another_region_are_found(
    tmp_path: Path, line: str
) -> None:
    church = folder_of_a_region(tmp_path, regions__towers=line)

    assert assembly.imports_between_regions(church / "regions") == [("towers", "front")]


@pytest.mark.parametrize(
    ("line", "is_found"),
    [
        ("from rebuild.church.regions import towers", True),
        ("from rebuild.church.regions.towers import HEIGHT", True),
        ("from ..regions import towers", True),
        ("from ..regions.towers import HEIGHT", True),
        ("from rebuild.church.towers import bells", True),
        ("from ..towers import bells", True),
        ("from rebuild.church.front import wall", False),
        ("from . import gable", False),
        ("from .towers import WIDTH", False),  # a file of its own
        ("from rebuild.church.kit import towers", False),
        ("from rebuild.church import volumes", False),
    ],
)
def test_imports_by_a_file_in_the_folder_of_a_region(
    tmp_path: Path, line: str, is_found: bool
) -> None:
    church = folder_of_a_region(tmp_path, front__wall=line)

    expected = [("front", "towers")] if is_found else []
    assert assembly.imports_between_regions(church / "regions") == expected


def test_a_region_imports_its_own_files(tmp_path: Path) -> None:
    line = "from rebuild.church.front import wall"
    church = folder_of_a_region(tmp_path, regions__front=line, front__gable="from . import wall")

    assert assembly.imports_between_regions(church / "regions") == []


@pytest.mark.parametrize(
    "line",
    [
        "from rebuild.church.front import wall",
        "import rebuild.church.front.wall",
        "from ..front.wall import WIDTH",
        "def build():\n    from ..front import wall",
    ],
)
def test_imports_of_a_region_s_folder_by_the_kit_are_found(tmp_path: Path, line: str) -> None:
    church = folder_of_a_region(tmp_path, kit__doors=line)

    assert assembly.imports_of_regions(church / "kit") == [("doors.py", "front")]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"towers": [(-3.5, 0.4', '"towers": [(-3.5, 0.3', "zone of 'front' and one of 'towers'"),
        ('"rear_wing": [(', '"rear": [(', "unknown region 'rear'"),
        ('"rear_wing": [box("Rough rear wing", (-HALF, NAVE_BACK, 0, HALF, BACK, WALLS))],', "",
         r"rough\(\) has nothing for the region 'rear_wing'"),
        ('"Rough rear wing"', '"Rough nave"', "'Rough nave'.*used twice"),
        ("ZONES", "ZONE", "does not define 'ZONES'"),
        ('return {', 'open_box = box("Open", (0, 0, 0, 1, 1, 1))\n    open_box.faces.pop()\n'
         '    return {"front": [open_box]} if True else {', "nothing for the region"),
    ],
)  # fmt: skip
def test_a_mistake_in_the_volumes(tmp_path: Path, old: str, new: str, message: str) -> None:
    text = (scene.FOLDER / "volumes.py").read_text()
    assert old in text
    (tmp_path / "volumes.py").write_text(text.replace(old, new, 1))

    with pytest.raises(LidarTo3dError, match=message):
        Volumes.read(tmp_path / "volumes.py")


def test_an_open_or_inverted_shape_is_refused(tmp_path: Path) -> None:
    text = (scene.FOLDER / "volumes.py").read_text()
    for change, message in (
        ("faces.pop()", "'Rough front' of 'front' is not a closed body"),
        ("faces[:] = [f[::-1] for f in shape.faces]", "'Rough front' of 'front' faces inwards"),
    ):
        changed = text.replace("def rough()", "def good()") + (
            "\n\ndef rough():\n    result = good()\n    shape = result['front'][0]\n"
            f"    shape.{change}\n    return result\n"
        )
        (tmp_path / "volumes.py").write_text(changed)

        with pytest.raises(LidarTo3dError, match=message):
            Volumes.read(tmp_path / "volumes.py")


# --- with Blender

LOOK = """
def look(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    return {
        thing.name: {
            "parent": thing.parent.name if thing.parent else None,
            "entry": thing.get("entry"),
            "seen": thing.get("seen"),
            "rough": thing.get("rough", False),
            "corners": [list(c) for c in thing.bound_box] if thing.type == "MESH" else None,
        }
        for thing in bpy.data.objects
    }
"""


def is_closed(church: Church, number: int) -> bool:
    """Whether each edge of a part's triangles is used once in each direction."""
    corners = church.triangles_of(number)
    _, names = np.unique(corners.reshape(-1, 3), axis=0, return_inverse=True)
    triangles = names.reshape(-1, 3)
    edges = Counter(map(tuple, np.concatenate([triangles[:, [i, (i + 1) % 3]] for i in range(3)])))
    return all(count == 1 and edges[b, a] == 1 for (a, b), count in list(edges.items()))


@pytest.mark.blender
def test_empty_regions_show_their_rough_shapes(house: House, tmp_path: Path) -> None:
    """Also without a review, and where nothing was built before."""
    building = house(is_reviewed=False, front=EMPTY, nave=EMPTY)
    out = tmp_path / "out"

    church = assembly.build(building, out)

    assert church.rough == set(Region)
    rough = {part.name: i for i, part in enumerate(church.parts) if part.rough}
    shapes = Volumes.read(building.volumes).rough
    assert set(rough) == {shape.name for shapes in shapes.values() for shape in shapes}
    assert all(is_closed(church, number) for number in rough.values())
    assert sorted(path.name for path in out.iterdir()) == [
        "church.blend",
        "church.json",
        "church.npz",
    ]
    seen = look_at(out / "church.blend", LOOK, tmp_path)
    assert seen["Rough nave"]["parent"] == "Nave"
    assert {name for name, thing in seen.items() if thing["rough"]} == set(rough)
    assert set(seen) - set(rough) == {region.shown for region in Region}


@pytest.mark.blender
def test_the_empty_regions_of_the_church(house: House, tmp_path: Path) -> None:
    """They stand in the small house here, whose volumes are fewer. Its front, its towers, its
    nave and its rear wing are its own, and there is nothing in the last three."""
    building = house(nave=EMPTY)
    empty = set(Region) - {Region.FRONT}
    for region in empty - {Region.TOWERS, Region.NAVE, Region.REAR_WING}:
        shutil.copy(CHURCH / "regions" / f"{region}.py", building.regions)

    assert assembly.build(building, tmp_path / "out").rough == empty


@pytest.mark.blender
def test_a_region_that_is_built_shows_its_parts_alone(house: House, tmp_path: Path) -> None:
    church = assembly.build(house(nave=EMPTY), tmp_path / "out")

    front = {part.name for part in church.parts if part.region == "front"}
    assert front == {"Front", "Front wall", "Ledge", "Door handle"}
    assert church.built == [Region.FRONT]
    assert church.rough == {Region.TOWERS, Region.NAVE, Region.REAR_WING, Region.SURROUNDINGS}


@pytest.mark.blender
def test_marks_are_inherited(house: House, tmp_path: Path) -> None:
    church = assembly.build(house(), tmp_path / "out")

    parts = {part.name: part for part in church.parts}
    window, bar = parts["Window 3"], parts["Window 3, bar"]
    assert (window.entry, window.seen, window.thing, window.parent) == (
        4, "seen", "Window 3", "Nave",
    )  # fmt: skip
    assert (bar.entry, bar.seen, bar.thing, bar.parent) == (
        4, "invented", "Window 3", "Window 3",
    )  # fmt: skip
    seen = look_at(tmp_path / "out" / "church.blend", LOOK, tmp_path)
    assert (seen["Window 3"]["entry"], seen["Window 3"]["seen"]) == (4, "seen")
    assert (seen["Window 3, bar"]["entry"], seen["Window 3, bar"]["seen"]) == (4, "invented")
    # The triangles are where the thing is.
    corners = church.triangles_of(church.parts.index(window)).reshape(-1, 3)
    np.testing.assert_allclose(corners.min(axis=0), scene.WINDOWS[2][:3], atol=1e-6)
    np.testing.assert_allclose(corners.max(axis=0), scene.WINDOWS[2][3:], atol=1e-6)


@pytest.mark.blender
def test_triangles_after_modifiers_and_turned_parents(house: House, tmp_path: Path) -> None:
    towers = script(
        "thing.location, thing.scale = (0, 1, 5), (-1, 1, 1)",
        "site.add(thing, 'Mirrored', entry=2, seen='seen')",
        "copies = thing.modifiers.new('copies', 'ARRAY')",
        "copies.count = 3",
        "child = mesh_object(box('child', (0, 0, 0, 0.1, 0.1, 0.1)))",
        "child.location = (1, 2, 5)",
        "site.add(child, 'Child', parent=thing)",
    )

    church = assembly.build(house(towers=towers), tmp_path / "out")

    numbers = {part.name: i for i, part in enumerate(church.parts)}
    copies = church.triangles_of(numbers["Mirrored"])
    assert len(copies) == 3 * 12
    a, b, c = np.moveaxis(copies.astype(float), 1, 0)
    assert np.einsum("ij,ij->", a, np.cross(b, c)) / 6 == pytest.approx(3)  # faces outwards
    assert copies.reshape(-1, 3).min(axis=0).tolist() == pytest.approx([-3, 1, 5])
    child = church.triangles_of(numbers["Child"]).reshape(-1, 3)
    assert child.min(axis=0).tolist() == pytest.approx([1, 2, 5], abs=1e-6)


@pytest.mark.blender
def test_a_second_build_is_equal(
    house: House, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ["--building", str(house().folder), "--out", str(tmp_path / "out")]

    assert main(["build", *options, "--twice"]) == 0

    assert "no difference" in capsys.readouterr().out
    assert (tmp_path / "out" / "church.blend").is_file()


@pytest.mark.blender
def test_noise_that_follows_the_clock_is_found(house: House, tmp_path: Path) -> None:
    towers = script(
        "import random, time",
        "for vertex in thing.data.vertices:",
        "    vertex.co.x += random.Random(time.time_ns()).random() / 100",
        "site.add(thing, 'Shaky bell', entry=2, seen='seen')",
    )

    with pytest.raises(LidarTo3dError, match="part 'Shaky bell' has its corners in other places"):
        assembly.build(house(towers=towers), tmp_path / "out", twice=True)

    assert not list((tmp_path / "out").iterdir())


@pytest.mark.blender
def test_a_stored_value_that_follows_the_clock_is_found(house: House, tmp_path: Path) -> None:
    towers = script(
        "import time",
        "wear = thing.data.attributes.new('wear', 'FLOAT', 'POINT')",
        "wear.data[3].value = time.time_ns() % 1000003",
        "site.add(thing, 'Worn bell', entry=2, seen='seen')",
    )

    with pytest.raises(LidarTo3dError, match="part 'Worn bell' has other values stored as 'wear'"):
        assembly.build(house(towers=towers), tmp_path / "out", twice=True)

    assert not list((tmp_path / "out").iterdir())


@pytest.mark.blender
def test_a_changed_material_is_found(house: House, tmp_path: Path) -> None:
    nave = (scene.FOLDER / "regions" / "nave.py").read_text()
    first = assembly.build(house(), tmp_path / "out")
    for old, new in (("default_value = 3", "default_value = 4"), ("(0.8, 0.75", "(0.7, 0.75")):
        assert old in nave
        second = assembly.build(house(nave=nave.replace(old, new)), tmp_path / "out")
        (found,) = differences(first, second)
        assert found.startswith("the material 'Plaster' differs: nodes/")


@pytest.mark.blender
def test_a_region_that_fails_leaves_the_earlier_church(house: House, tmp_path: Path) -> None:
    out = tmp_path / "out"
    assembly.build(house(), out)
    before = {path.name: path.read_bytes() for path in out.iterdir()}

    broken = script("raise ValueError('no such height')")
    with pytest.raises(LidarTo3dError, match=r"region 'towers' failed(.|\n)*no such height"):
        assembly.build(house(towers=broken), out)

    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


@pytest.mark.blender
@pytest.mark.parametrize(
    ("lines", "message"),
    [
        (["site.add(thing, 'Bell')"], "part 'Bell' of the region 'towers' has not got a number"),
        (["site.add(thing, 'Bell', entry=2)"], "part 'Bell'.*a mark for 'seen'"),
        (["site.add(thing, 'Bell', entry=2, seen='partly')"], "part 'Bell'.*'partly seen' or"),
        (["site.add(thing, ' ', entry=2, seen='seen')"], "has no name"),
        (["site.add(thing, 'Front wall', entry=2, seen='seen')"], "'Front wall'.*already"),
        (["pass"], "'towers' made 'thing' and neither handed it over"),
        (
            [
                "bpy.data.images.new('photo of the scan', 8, 8)",
                "site.add(thing, 'Bell', entry=2, seen='seen')",
            ],
            "'towers' uses the image 'photo of the scan'",
        ),
    ],
)
def test_what_the_build_refuses(
    house: House, tmp_path: Path, lines: list[str], message: str
) -> None:
    with pytest.raises(LidarTo3dError, match=message):
        assembly.build(house(towers=script(*lines)), tmp_path / "out")

    assert not list((tmp_path / "out").iterdir())


@pytest.mark.blender
def test_a_region_gets_outlines_by_the_name_of_their_wall(house: House, tmp_path: Path) -> None:
    towers = script(
        "wall = site.outlines('right')",
        "assert [mark.number for mark in wall.outlines] == [1, 2]",
        "site.add(thing, f'Bell of {wall.name}, {wall.side}', entry=2, seen='seen')",
    )

    church = assembly.build(house(towers=towers), tmp_path / "out")

    assert "Bell of right, right" in [part.name for part in church.parts]


def waves(mean: str) -> str:
    """A turned piece of a wavy roof, 2 by 1 m, that states this mean surface."""
    return script(
        "import numpy as np",
        "from rebuild.for_blender import mean",
        "from rebuild.volumes import Shape",
        "bpy.data.objects.remove(thing)",
        "def sheet(z, end=2.0, waves=0.0):",
        "    x, y = np.meshgrid(np.linspace(0, end, 41), [0.0, 1.0])",
        "    places = np.stack([x, y, z + waves * np.sin(10 * np.pi * x)], axis=-1)",
        "    faces = [(i, i + 1, i + 42, i + 41) for i in range(40)]",
        "    return Shape('Tiles', places.reshape(-1, 3), faces)",
        "roof = mesh_object(sheet(0.0, waves=0.02))",
        "roof.location, roof.rotation_euler = (0, 1, 5), (0, 0, np.pi / 2)",
        f"mean.state(roof, {mean})",
        "site.add(roof, 'Wavy roof', entry=2, seen='seen')",
    )


@pytest.mark.blender
def test_the_mean_surface_of_a_part_goes_where_the_part_is(house: House, tmp_path: Path) -> None:
    building = house(towers=waves("sheet(0.0)"))

    church = assembly.build(building, tmp_path / "out", twice=True)

    number = [part.name for part in church.parts].index("Wavy roof")
    assert set(church.mean_of.tolist()) == {number}
    places = church.means.vertices
    np.testing.assert_allclose(places.min(axis=0), [-1, 1, 5], atol=1e-6)
    np.testing.assert_allclose(places.max(axis=0), [0, 3, 5], atol=1e-6)
    assert (church.means.normals[:, 2] > 0.99).all()
    assert np.ptp(church.triangles_of(number)[:, :, 2]) == pytest.approx(0.04, abs=1e-3)


@pytest.mark.blender
@pytest.mark.parametrize(
    ("mean", "far"),
    [("sheet(-0.1)", "12 cm"), ("sheet(0.0, end=1.0)", "100 cm")],
    ids=["elsewhere", "half of it"],
)
def test_a_mean_surface_that_does_not_fit_its_part_stops_the_build(
    house: House, tmp_path: Path, mean: str, far: str
) -> None:
    with pytest.raises(LidarTo3dError, match=rf"part 'Wavy roof'.*{far}.*mean surface"):
        assembly.build(house(towers=waves(mean)), tmp_path / "out")

    assert not list((tmp_path / "out").iterdir())


SMEAR = """side = "front"
[[outline]]
number = 1
kind = "stain"
entry = 6
seen = "partly seen"
points = [[-2, 1], [-1, 1], [-1, 1.2], [-2, 1.2]]
"""


@pytest.mark.blender
@pytest.mark.parametrize("is_below", [True, False])
def test_a_mark_without_an_entry_belongs_to_its_wall(
    house: House, tmp_path: Path, is_below: bool
) -> None:
    front = script(
        "from rebuild.for_blender import marks",
        "thing.data.transform(__import__('mathutils').Matrix.Diagonal((6, 0.4, 6, 1)))",
        "thing.location.x = -3",
        "site.add(thing, 'Front wall', entry=6, seen='seen')",
        "(piece,) = marks.put([thing], site.outlines('front'))",
        f"parent = thing if {is_below} else None",
        "site.add(piece.thing, piece.name, piece.entry, piece.seen, parent)",
    )
    building = house(front=front)
    (building.outlines / "front.toml").write_text(SMEAR)

    church = assembly.build(building, tmp_path / "out")
    parts, volumes = PartsList.read(building.parts), Volumes.read(building.volumes)
    points = scene.points().astype(np.float32)
    report = checks.examine(parts, volumes, [], church, [points])

    built = {part.name: part for part in church.parts}
    wall, smear = built["Front wall"], built["Stain 1 of front"]
    assert (wall.entry, wall.seen, smear.entry, smear.seen) == (6, "seen", 6, "partly seen")
    (found,) = [entry for entry in report.entries if entry.number == 6]
    if is_below:
        assert smear.thing == wall.thing == "Front wall"
        assert found.problems == []
    else:
        assert "too many: 'Stain 1 of front' has no place on the list, which has 1" in (
            found.problems
        )


@pytest.mark.blender
def test_the_outlines_of_an_unknown_wall(house: House, tmp_path: Path) -> None:
    building = house(towers=script("site.outlines('north')"))
    shutil.copy(building.outlines / "right.toml", building.outlines / "right-2.toml")

    with pytest.raises(LidarTo3dError, match=r"'towers'.*the wall 'north'.*right, right-2"):
        assembly.build(building, tmp_path / "out")


@pytest.mark.blender
def test_a_damaged_file_of_outlines_stops_the_build(house: House, tmp_path: Path) -> None:
    """Before the first region, and whether a region asks for it or not."""
    out = tmp_path / "out"
    building = house()
    assembly.build(building, out)
    before = {path.name: path.read_bytes() for path in out.iterdir()}
    building = house(front="raise ValueError('a region was built')")
    text = (building.outlines / "right.toml").read_text()
    (building.outlines / "right.toml").write_text(text.replace('"repair"', '"patch"'))

    with pytest.raises(LidarTo3dError, match=r"right.toml, outline 1: 'kind' is 'patch'"):
        assembly.build(building, out)

    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


HEIGHTS = """spacing = 1.0
first = [0, 0]
rows = \"\"\"
100 300
100 300
\"\"\"
"""


def with_heights(building: Building, text: str) -> Building:
    building.heights.mkdir()
    (building.heights / "bank.toml").write_text(text)
    return building


@pytest.mark.blender
def test_a_region_gets_a_table_of_heights_by_its_name(house: House, tmp_path: Path) -> None:
    high = "thing.location.z = float(site.heights('bank').at([[0.5, 0.5]])[0])"
    building = with_heights(
        house(towers=script(high, "site.add(thing, 'Box', 2, 'seen')")), HEIGHTS
    )

    church = assembly.build(building, tmp_path / "out")

    number = [part.name for part in church.parts].index("Box")
    assert church.triangles_of(number)[..., 2].min() == pytest.approx(0.2, abs=1e-6)
    building = with_heights(house(towers="def build(site):\n    site.heights('hill')"), HEIGHTS)
    with pytest.raises(LidarTo3dError, match=r"'towers' asks for the heights 'hill'.*are bank"):
        assembly.build(building, tmp_path / "out")


@pytest.mark.blender
def test_damaged_heights_stop_the_build(house: House, tmp_path: Path) -> None:
    building = with_heights(house(), HEIGHTS.replace("300", "3OO"))

    with pytest.raises(LidarTo3dError, match=r"bank.toml: '3OO' is neither"):
        assembly.build(building, tmp_path / "out")

    assert not list((tmp_path / "out").iterdir())


@pytest.mark.blender
def test_the_build_prints_the_seconds_of_each_region(
    house: House, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    building = house(towers="import time\ndef build(site):\n    time.sleep(0.5)")

    assert main(["build", "--building", str(building.folder), "--out", str(tmp_path / "o")]) == 0

    (line,) = [one for one in capsys.readouterr().out.splitlines() if one.startswith("Seconds: ")]
    assert re.fullmatch(
        r"Seconds: front \d+\.\d, towers 0\.[5-9], nave \d+\.\d, rear_wing \d+\.\d, "
        r"surroundings \d+\.\d, and \d+\.\d for the rest\.",
        line,
    )


@pytest.mark.blender
def test_an_image_that_a_script_draws_itself_is_refused(house: House, tmp_path: Path) -> None:
    towers = script(
        "image = bpy.data.images.new('drawn from outlines', 8, 8)",
        "image.pixels[:] = [float(i % 3 == 0) for i in range(len(image.pixels))]",
        "material = bpy.data.materials.new('Plaster with repairs')",
        "material.use_nodes = True",
        "material.node_tree.nodes.new('ShaderNodeTexImage').image = image",
        "thing.data.materials.append(material)",
        "site.add(thing, 'Bell', entry=2, seen='seen')",
    )

    with pytest.raises(LidarTo3dError, match="'towers' uses the image 'drawn from outlines'"):
        assembly.build(house(towers=towers), tmp_path / "out")


@pytest.mark.blender
def test_a_linked_file_is_refused(house: House, tmp_path: Path) -> None:
    assembly.build(house(), tmp_path / "other")
    other = tmp_path / "other" / "church.blend"
    towers = script(
        f"with bpy.data.libraries.load({str(other)!r}, link=True) as (source, target):",
        "    target.materials = source.materials",
        "site.add(thing, 'Bell', entry=2, seen='seen')",
    )

    with pytest.raises(LidarTo3dError, match=r"'towers' refers to another Blender file.*church"):
        assembly.build(house(towers=towers), tmp_path / "out")


@pytest.mark.blender
def test_parts_need_a_reviewed_list(
    house: House, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    building = house(is_reviewed=False, nave=EMPTY)

    code = main(["build", "--building", str(building.folder), "--out", str(tmp_path / "out")])

    assert code == 1
    assert "the user has to review the parts list first" in capsys.readouterr().err
    assert not (tmp_path / "out" / "church.blend").exists()


@pytest.mark.blender
def test_a_correction_after_the_review_blocks_nothing(house: House, tmp_path: Path) -> None:
    building = house(nave=EMPTY)
    text = building.parts.read_text()
    old = 'seen = "invented"\nplaces = [[0.9, -0.05'
    assert old in text and "reviewed = 2026-12-25" in text
    building.parts.write_text(text.replace(old, old.replace("invented", "partly seen")))

    assert assembly.build(building, tmp_path / "out").built == [Region.FRONT]


def test_the_written_church_reads_back(tmp_path: Path) -> None:
    churches.write(two_parts(), tmp_path)

    assert differences(Church.read(tmp_path), two_parts()) == []
    assert json.loads((tmp_path / "church.json").read_text())["parts"][5]["name"] == "Wall"


def test_a_written_mean_surface_reads_back(tmp_path: Path) -> None:
    flat = scene.slab((0, 0, 0, 1, 1, 1.5), "lrfbd", cells=1)
    churches.write(two_parts(mean=flat), tmp_path)

    church = Church.read(tmp_path)

    assert differences(church, two_parts(mean=flat)) == []
    assert church.mean_of.tolist() == [6, 6]


def test_a_church_without_a_word_about_mean_surfaces_is_refused(tmp_path: Path) -> None:
    """One that an earlier version built."""
    made = two_parts()
    churches.write(made, tmp_path)
    vertices, triangles = made.surface.vertices, made.surface.triangles
    np.savez(tmp_path / "church.npz", vertices=vertices, triangles=triangles, part=made.part_of)

    with pytest.raises(LidarTo3dError, match=r"earlier version.*python -m rebuild build"):
        Church.read(tmp_path)


def test_a_missing_church_is_explained(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="python -m rebuild build"):
        Church.read(tmp_path)
