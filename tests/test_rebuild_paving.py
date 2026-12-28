"""The paving of the kit: how large its stones are, how they follow a border, and its sample."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from lidar_to_3d.blender import run_script
from rebuild import drawings, outlines, samples
from rebuild.box import Box
from rebuild.building import Building
from rebuild.drawings import Light, Shot
from rebuild.parts import PartsList
from rebuild.views import Side, View

pytestmark = pytest.mark.blender

ROOT = Path(__file__).parents[1]
CHURCH = ROOT / "rebuild" / "church"

BEGIN = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / "src")!r}]
from pathlib import Path

import bpy
import numpy as np
from rebuild.church.kit import paving

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
SQUARE = ((0, 0), (3, 0), (3, 3), (0, 3))


def level(places):
    return np.zeros(len(places))
"""

# The band of light stones is 30 cm wide and follows a circle around a place below the square.
MIDDLE, INNER, OUTER = (1.5, -1.5), 2.85, 3.15
STONE = 0.06

BAND = f"""
turns = np.radians(np.linspace(115, 65, 41))
rim = [({MIDDLE[0]} + r * np.cos(a), {MIDDLE[1]} + r * np.sin(a))
       for r, way in (({OUTER}, turns), ({INNER}, turns[::-1])) for a in way]
laid = paving.lay("Square", SQUARE, level, [paving.Inlay(rim)], stone={STONE})
paving.tint([laid.ground, *laid.inlays], [paving.Tint(1.5, 1.5, 50, 50, joint=-1)])
bpy.ops.wm.save_as_mainfile(filepath=f"{{out}}/paving.blend")
"""

CHOSEN = """
laid = paving.lay("Square", SQUARE, level)
spots = [paving.Tint(1.5, 1.5, 50, 50, joint=-1),
         paving.Tint(0.5, 1.5, 0.3, 2, joint=1),
         paving.Tint(2.5, 0.7, 0.3, 0.4, joint=-1, missing=0.5),
         paving.Tint(2.5, 2.3, 0.3, 0.4, joint=-1, earth=1)]
paving.tint([laid.ground], spots)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/paving.blend")
"""

COVERED = """
turns = np.radians(np.arange(0, 360, 6))
flower = [(1.5 + r * np.cos(a), 1.5 + r * np.sin(a))
          for a in turns for r in [0.8 + 0.35 * np.sin(5 * a)]]
laid = paving.lay("Square", SQUARE, level, [paving.Inlay(flower)], course=paving.Course(30, 2))
meshes = [thing.data for thing in (laid.ground, *laid.inlays)]
print("FOUND", sum(face.area for mesh in meshes for face in mesh.polygons))
print("FOUND", min(face.normal.z for mesh in meshes for face in mesh.polygons))
"""

SAMPLE = """
from rebuild import outlines, samples
from rebuild.building import Building
from rebuild.for_blender.site import Stage
from rebuild.parts import PartsList

building = Building.read(Path(paving.__file__).parents[1])
walls = outlines.read_all(building.outlines, PartsList.read(building.parts))
(sample,) = samples.chosen(samples.read(building), ["paving"])
stage = Stage(sample.name, walls)
sample.build(stage)
stage.gather()
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/paving.blend")
"""


def drawn(folder: Path, script: str, *views: View) -> list[np.ndarray]:
    """Pictures of what a few lines in Blender lay, with values from 0 to 255."""
    path = folder / "script.py"
    path.write_text(BEGIN + script)
    run_script(path, str(folder))
    paths = [folder / f"{view.name}.png" for view in views]
    drawings.render(
        folder / "paving.blend",
        [Shot(view, Light.OVERCAST, path) for view, path in zip(views, paths, strict=True)],
    )
    result = []
    for path in paths:
        with Image.open(path) as picture:
            result.append(np.asarray(picture.convert("RGB"), float))
    return result


def from_above(name: str, x: float, y: float, width: float, height: float, scale: float) -> View:
    return View(name, Side.TOP, Box.of([x, y, -1, x + width, y + height, 1]), scale)


def pieces(is_stone: np.ndarray) -> np.ndarray:
    """A number for each pixel of a stone, the same for all that hang together. 0 is a joint."""
    result = np.where(is_stone, np.arange(1, is_stone.size + 1).reshape(is_stone.shape), 0)
    while True:
        best = np.pad(result, 1)
        best = np.max([best[1:-1, 1:-1], best[:-2, 1:-1], best[2:, 1:-1], best[1:-1, :-2],
                       best[1:-1, 2:]], axis=0) * is_stone  # fmt: skip
        if (best == result).all():
            return result
        result = best


class Stones:
    """The stones of a picture with dark joints, seen from straight above.

    `joint` says how light a joint may be, from 0 like the darkest place to 1 like most stones.
    Where two stones nearly touch, a pixel shows a little of both beside the joint.
    """

    def __init__(self, picture: np.ndarray, view: View, joint: float = 0.5) -> None:
        grey = picture.mean(axis=2)
        dark, stone = np.percentile(grey, (1, 70))
        self.is_joint = grey < dark + joint * (stone - dark)
        names, self.of, pixels = np.unique(
            pieces(~self.is_joint), return_inverse=True, return_counts=True
        )
        self.of = self.of.reshape(grey.shape)
        rows, columns = np.indices(grey.shape)
        flat = self.of.ravel()
        x0, y1 = view.box.lower[0], view.box.upper[1]
        self.x = x0 + (np.bincount(flat, columns.ravel()) / pixels + 0.5) / view.scale
        self.y = y1 - (np.bincount(flat, rows.ravel()) / pixels + 0.5) / view.scale
        self.area = pixels / view.scale**2
        self.light = np.bincount(flat, grey.ravel()) / pixels
        # Crumbs in the joints are no stones.
        self.counts = (names > 0) & (self.area > 0.15 * STONE**2)


def test_a_square_metre_has_as_many_stones_as_their_size_says(tmp_path: Path) -> None:
    view = from_above("square", 0.1, 0.1, 2.8, 2.8, 500)
    close = from_above("band", 0.2, 1.05, 2.6, 0.68, 1000)  # light joints are finer

    picture, band = drawn(tmp_path, BAND, view, close)

    stones = Stones(picture, view)
    x, y = stones.x[stones.counts], stones.y[stones.counts]
    for corner in ((0.25, 0.15), (1.75, 0.15), (0.2, 1.75), (1.8, 1.75)):
        inside = (np.abs(x - corner[0] - 0.5) < 0.5) & (np.abs(y - corner[1] - 0.5) < 0.5)
        assert 220 <= inside.sum() <= 340, corner
    # And no stone is much larger than asked for, such as two that have grown together.
    assert np.mean(stones.area[stones.counts] > 2 * STONE**2) < 0.02
    stones = Stones(band, close, joint=0.7)  # which takes some grey stones beside it for joints
    x, y = stones.x[stones.counts] - MIDDLE[0], stones.y[stones.counts] - MIDDLE[1]
    away, turn = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    in_band = (away > INNER) & (away < OUTER) & (np.abs(turn - 90) < 23)
    size = np.radians(46) * (OUTER**2 - INNER**2) / 2
    assert 220 <= in_band.sum() / size <= 340
    assert np.mean(stones.area[stones.counts][in_band] > 2 * STONE**2) < 0.02


def test_the_stones_of_a_border_lie_in_rows_along_its_curve(tmp_path: Path) -> None:
    view = from_above("border", 0.4, 0.9, 2.2, 1.0, 600)

    (picture,) = drawn(tmp_path, BAND, view)

    stones = Stones(picture, view)
    # The same picture with the curve pulled straight: each row is one distance from the middle.
    away = np.arange(INNER - 0.12, OUTER + 0.12, 0.001)
    turn = np.radians(np.arange(72, 108, 0.02))
    x = MIDDLE[0] + away[:, None] * np.cos(turn)
    y = MIDDLE[1] + away[:, None] * np.sin(turn)
    rows = ((view.box.upper[1] - y) * view.scale).astype(int)
    columns = ((x - view.box.lower[0]) * view.scale).astype(int)
    joints = stones.is_joint[rows, columns].mean(axis=1)

    def beside(place: float, reach: float = 0.008) -> float:
        return joints[np.abs(away - place) < reach].max()

    # Five rows of light stones, and one of grey stones on either side of them.
    between = [joints[np.abs(away - INNER - (i + 0.5) * STONE) < 0.01].mean() for i in range(-1, 6)]
    for i in range(6):
        assert beside(INNER + i * STONE) > 2 * np.mean(between), i
    # The border ends with a joint, and no stone reaches over it.
    assert min(beside(INNER), beside(OUTER)) > 0.6
    far = np.hypot(stones.x - MIDDLE[0], stones.y - MIDDLE[1])
    is_seen = stones.counts & (np.abs(stones.x - 1.5) < 0.9)
    light = stones.light[is_seen & (far > INNER) & (far < OUTER)]
    next_to_it = is_seen & (
        ((far > INNER - STONE) & (far < INNER)) | ((far > OUTER) & (far < OUTER + STONE))
    )
    assert np.percentile(light, 10) > 1.1 * np.percentile(stones.light[next_to_it], 90)
    # Whole stones: a row that is cut by the border would have many that are a half or less.
    size = stones.area[next_to_it]
    assert np.median(size) > 0.55 * STONE**2
    assert np.mean(size < 0.3 * STONE**2) < 0.1


def test_plain_and_stones_cover_the_paving_once(tmp_path: Path) -> None:
    """Also around a line with deep bays, where the stones have to squeeze in."""
    script = tmp_path / "script.py"
    script.write_text(BEGIN + COVERED)

    printed = run_script(script, str(tmp_path))

    (covered, lowest) = (
        float(line.split()[1]) for line in printed.splitlines() if line.startswith("FOUND")
    )
    assert covered == pytest.approx(9, abs=1e-5)
    assert lowest > 0.999  # every face looks up


def test_joints_earth_and_missing_stones_are_where_the_caller_wants_them(tmp_path: Path) -> None:
    view = from_above("square", 0, 0, 3, 3, 300)

    (picture,) = drawn(tmp_path, CHOSEN, view)

    def part(x: float, y: float) -> np.ndarray:
        """60 cm by 60 cm around a place, as grey values."""
        row, column = round((3 - y) * 300), round(x * 300)
        return picture[row - 90 : row + 90, column - 90 : column + 90].mean(axis=2)

    pale, dark = part(0.5, 1.5), part(1.5, 1.5)
    gaps, earth = part(2.5, 0.7), part(2.5, 2.3)
    # Mortar hides the net of joints that is there where they are washed out.
    assert np.percentile(pale, 5) / np.median(pale) > 1.2 * np.percentile(dark, 5) / np.median(dark)
    assert np.percentile(earth, 5) / np.median(earth) > 1.2 * (
        np.percentile(dark, 5) / np.median(dark)
    )

    def holes(some: np.ndarray) -> float:
        """How much of it lies as deep as a joint and is as wide as a stone, in squares of 3 cm."""
        squares = some.reshape(20, 9, 20, 9)
        return float(np.mean(np.median(squares, axis=(1, 3)) < 0.85 * np.median(dark)))

    assert holes(gaps) > holes(dark) + 0.1


def test_the_sample_copies_a_flower_and_plain_paving_of_the_forecourt(tmp_path: Path) -> None:
    """What `samples` lays beside the scan: test_rebuild_samples.py proves that it does."""
    (place,) = [s.place for s in samples.read(Building.read(CHURCH)) if s.name == "paving"]
    assert place is not None
    assert (place.side, place.scale) == (Side.TOP, 300)
    parts = PartsList.read(CHURCH / "parts.toml")
    forecourt = parts.find(162)
    assert forecourt is not None
    (lower, upper) = (np.array(corner[:2]) for corner in (place.box.lower, place.box.upper))
    assert any(
        (lower >= box.lower[:2]).all() and (upper <= box.upper[:2]).all()
        for box in forecourt.places
    )
    flowers: dict[int, list[outlines.Outline]] = {}
    for outline in outlines.read(CHURCH / "outlines" / "ground.toml", parts).outlines:
        if outline.entry == 167 and outline.place:
            flowers.setdefault(outline.place, []).append(outline)
    whole = [
        petals
        for petals in flowers.values()
        if all((lower < petal.box[0]).all() and (petal.box[1] < upper).all() for petal in petals)
    ]
    (petals,) = whole

    (picture,) = drawn(tmp_path, SAMPLE, place)

    grey = picture.mean(axis=2)
    rows, columns = np.indices(grey.shape)
    x = lower[0] + (columns.ravel() + 0.5) / place.scale
    y = upper[1] - (rows.ravel() + 0.5) / place.scale
    depth, _ = outlines.nearest(petals, np.stack([x, y], axis=1), 0.5)
    depth = depth.reshape(grey.shape)
    assert np.median(grey[depth > 0.01]) > 1.08 * np.median(grey[depth < -0.05])
    assert np.mean(depth < -0.3) > 0.3  # the rest is plain paving
