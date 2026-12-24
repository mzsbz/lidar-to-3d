import re
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

import numpy as np
import open3d as o3d
import pytest
import scene
import shapes
import worker_tasks
from in_blender import look_at

from lidar_to_3d import LidarTo3dError, cli, facing, ingest, meshing, messages, workers
from lidar_to_3d.ingest import WorkingCloud
from lidar_to_3d.meshing import Mesh

LOOK = """
def look(path):
    bpy.ops.wm.ply_import(filepath=path)
    (thing,) = bpy.data.objects
    return {
        "vertices": [list(thing.matrix_world @ v.co) for v in thing.data.vertices],
        "triangles": [list(face.vertices) for face in thing.data.polygons],
    }
"""


def test_a_mesh_survives(tmp_path: Path) -> None:
    mesh = scene.mesh(tmp_path)

    read = o3d.io.read_triangle_mesh(tmp_path / "mesh.ply")

    assert mesh.path == tmp_path / "mesh.ply"
    np.testing.assert_array_equal(np.asarray(read.vertices), scene.VERTICES)
    np.testing.assert_array_equal(np.asarray(read.triangles), scene.TRIANGLES)


def test_a_mesh_is_a_binary_ply_of_positions_and_triangles_only(tmp_path: Path) -> None:
    mesh = scene.mesh(tmp_path)

    header = mesh.path.read_bytes().split(b"end_header")[0].decode().splitlines()
    assert header == [
        "ply",
        "format binary_little_endian 1.0",
        "element vertex 4",
        "property float x",
        "property float y",
        "property float z",
        "element face 2",
        "property list uchar int vertex_indices",
    ]


def test_a_mesh_is_read_as_it_was_written(tmp_path: Path) -> None:
    generator = np.random.default_rng(0)
    vertices = generator.normal(size=(1000, 3)).astype(np.float32) * 1000
    triangles = generator.integers(0, 1000, (2000, 3))

    read_vertices, read_triangles = Mesh.write(tmp_path, vertices, triangles).read()

    assert read_vertices.dtype == np.float32
    np.testing.assert_array_equal(read_vertices, vertices)
    np.testing.assert_array_equal(read_triangles, triangles)


def swap(old: bytes, new: bytes) -> Callable[[bytes], bytes]:
    def swapped(content: bytes) -> bytes:
        assert content.count(old) == 1
        return content.replace(old, new)

    return swapped


@pytest.mark.parametrize(
    "damage",
    [
        lambda content: content[:-1],
        lambda content: content + b"\0",
        lambda content: content[:40],
        lambda content: b"",
        lambda content: b"solid roof\n" + content,
        swap(b"binary_little_endian", b"binary_big_endian"),
        swap(b"property float z\n", b"property float z\nproperty uchar red\n"),
        swap(b"property float z\n", b""),
        swap(b"element vertex 4", b"element vertex 5"),
        swap(b"element vertex 4", b"element vertex -4"),
        swap(b"element face 2", b"element face 1"),
        swap(b"element face 2", b"element face 0"),
        # The last triangle is 0 2 3, and there are four vertices.
        lambda content: content[:-4] + (4).to_bytes(4, "little"),
        lambda content: content[:-4] + (-1).to_bytes(4, "little", signed=True),
        # It says that it has four corners.
        lambda content: content[:-13] + b"\4" + content[-12:],
    ],
    ids=[
        *("a byte short", "a byte too many", "ends in the header", "empty", "not a PLY"),
        *("big endian", "with colours", "without z", "too few vertices", "negative number"),
        *("too few triangles", "no triangles", "vertex too high", "vertex negative", "a quad"),
    ],
)
def test_a_damaged_mesh_is_refused_with_its_name(
    tmp_path: Path, damage: Callable[[bytes], bytes]
) -> None:
    mesh = scene.mesh(tmp_path)
    mesh.path.write_bytes(damage(mesh.path.read_bytes()))

    with pytest.raises(LidarTo3dError, match=re.escape(str(mesh.path))):
        mesh.read()


def test_a_missing_mesh_is_explained(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match=r"mesh\.ply could not be read: No such file"):
        Mesh.at(tmp_path).read()


def test_a_mesh_without_triangles_is_not_written(tmp_path: Path) -> None:
    with pytest.raises(LidarTo3dError, match="no triangles"):
        Mesh.write(tmp_path, np.array(scene.VERTICES), np.empty((0, 3), dtype=np.int32))

    assert list(tmp_path.iterdir()) == []


def test_a_full_disk_is_reported_with_the_file(tmp_path: Path) -> None:
    (tmp_path / "mesh.ply").symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=f"{tmp_path}/mesh.ply.*No space left on device"):
        scene.mesh(tmp_path)


@pytest.mark.parametrize(
    ("vertices", "triangles"),
    [
        (scene.VERTICES, [(0, 1, 4)]),
        (scene.VERTICES, [(0, 1, -1)]),
        (scene.VERTICES, [(0, 1, 2, 3)]),
        (scene.VERTICES, [(0.0, 1.0, 2.0)]),
        ([(0, 0), (1, 0), (1, 1)], [(0, 1, 2)]),
    ],
    ids=["index too high", "index negative", "quads", "fractional indices", "flat vertices"],
)
def test_arrays_that_do_not_fit_are_not_written(tmp_path: Path, vertices, triangles) -> None:
    with pytest.raises(ValueError, match="must be"):
        Mesh.write(tmp_path, np.array(vertices), np.array(triangles))

    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def here(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mesh in this process: starting another one each time would take a second."""
    monkeypatch.setattr(workers, "alone", lambda function, *args: function(*args))


def meshed(
    work: Path, points: np.ndarray, detail: float = 1, triangles: int = 1_000_000
) -> "Surface":
    cloud = WorkingCloud.write(work, points, scene.NO_SHIFT, detail)
    return Surface(meshing.run(cloud, triangles, work).path)


class Surface:
    """A finished mesh, seen by rays."""

    def __init__(self, path: Path) -> None:
        mesh = o3d.io.read_triangle_mesh(path)
        self.vertices = np.asarray(mesh.vertices)
        self.triangles = np.asarray(mesh.triangles)

    def rays(
        self, turned_back: Callable[[np.ndarray], np.ndarray] = lambda vertices: vertices
    ) -> o3d.t.geometry.RaycastingScene:
        """For rays through a scene that was turned, so that the test can use its places."""
        result = o3d.t.geometry.RaycastingScene()
        result.add_triangles(
            o3d.core.Tensor.from_numpy(turned_back(self.vertices).astype(np.float32)),
            o3d.core.Tensor.from_numpy(self.triangles.astype(np.uint32)),
        )
        return result


def hits(rays: o3d.t.geometry.RaycastingScene, places: np.ndarray, top: float, depth: float):
    """Which of these places a ray from above meets, on its way from `top` down by `depth`."""
    lines = np.zeros((len(places), 6), dtype=np.float32)
    lines[:, :2], lines[:, 2], lines[:, 5] = places, top, -1
    return rays.cast_rays(o3d.core.Tensor.from_numpy(lines))["t_hit"].numpy() < depth


def disc(centre: tuple[float, float], width: float) -> np.ndarray:
    """Places spread over a disc, up to its rim."""
    steps = np.linspace(-width / 2, width / 2, 41)
    places = np.stack(np.meshgrid(steps, steps), axis=-1).reshape(-1, 2)
    return places[np.linalg.norm(places, axis=1) <= width / 2] + centre


def distances(places: np.ndarray, points: np.ndarray) -> np.ndarray:
    """From each place to the nearest point, by comparing all pairs."""
    return np.concatenate(
        [
            np.linalg.norm(part[:, None] - points[None], axis=2).min(axis=1)
            for part in np.array_split(places, len(places) // 500 + 1)
        ]
    )


@pytest.mark.parametrize(
    ("detail", "length"), [(0.5, 1.0233), (1, 1.0233), (2, 2)], ids=["fine", "equal", "coarse"]
)
def test_the_measure_of_a_grid(detail: float, length: float) -> None:
    # Four neighbours are 1 m away and the next four sqrt(2) m, so the sixth is one of those:
    # 0.7236 * 1.41421 = 1.0233.
    points = shapes.sheet("grid", 1, (100, 100))

    assert meshing.Measure.of(points, detail).length == pytest.approx(length, abs=1e-4)


def test_the_measure_of_a_dense_scan_is_its_detail() -> None:
    dense = shapes.sheet("grid", 0.2, (100, 100))
    points = shapes.thinned(shapes.tilted(dense, 33), 1)

    assert meshing.Measure.of(points, 1).length == 1


def test_the_measure_is_the_same_every_time() -> None:
    points = shapes.pierced_floor("random", 0.25)
    assert len(points) > 100_000  # so that some are chosen

    first, second = (meshing.Measure.of(points, 0.01) for _ in range(2))

    assert first == second


@pytest.mark.parametrize("count", range(1, 7))
def test_the_measure_of_a_handful_of_points(count: int) -> None:
    # A point every metre on a line: the last neighbour there is of the middle point.
    points = np.array([(i, 0, 0) for i in range(count)], dtype=float)
    last = [0, 1, 2, 2.5, 3, 4][count - 1]

    assert meshing.Measure.of(points, 0.5).length == pytest.approx(max(0.5, 0.7236 * last))


# How a scan is made, so that its measure is 1: the kind, how far apart its points are before
# thinning, the detail, and how many times the detail they are apart afterwards, on a level and
# on a tilted scan.
SCANS = [
    ("grid", 0.5, 1, 1.02, 0.91),
    ("random", 0.2, 1, 1.01, 0.88),
    ("random", 0.75, 0.83, 1.23, 1.19),
    ("random", 0.87, 0.667, 1.5, 1.5),
    ("grid", 0.98, 0.667, 1.5, 1.5),
    ("random", 0.95, 0.5, 2, 2),
    ("random", 1, 0.333, 3, 3),
    ("grid", 0.98, 0.333, 3, 3),
]


def check_the_pierced_floor(surface: Surface, tilt: float, size: float = 1) -> None:
    """Small holes are closed and small squares gone, larger ones are not."""
    rays = surface.rays(lambda vertices: shapes.tilted(vertices, -tilt) / size)
    for width, centre in shapes.HOLES.items():
        if width < 10:
            assert hits(rays, disc(centre, width), 15, 30).all(), f"hole of {width}"
        else:
            assert not hits(rays, disc(centre, width - 4), 15, 30).any(), f"hole of {width}"
    for diagonal, centre in shapes.SQUARES.items():
        is_there = hits(rays, disc(centre, 4), 45, 30)
        assert is_there.all() if diagonal > 10 else not is_there.any(), f"square of {diagonal}"


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("tilt", [0, 33], ids=["level", "tilted"])
@pytest.mark.parametrize(("kind", "pitch", "detail", "level", "tilted"), SCANS)
def test_what_is_closed_and_removed_does_not_depend_on_the_density(
    tmp_path: Path, kind: str, pitch: float, detail: float, level: float, tilted: float, tilt: float
) -> None:
    points = shapes.thinned(shapes.tilted(shapes.pierced_floor(kind, pitch), tilt), detail)
    measure = meshing.Measure.of(points, detail)
    assert measure.length == pytest.approx(1, abs=0.06)
    assert measure.spacing / detail == pytest.approx(tilted if tilt else level, rel=0.04)

    surface = meshed(tmp_path, points, detail)

    check_the_pierced_floor(surface, tilt)
    check_the_rim(surface, points, tilt, measure.length)


def check_the_rim(surface: Surface, points: np.ndarray, tilt: float, measure: float) -> None:
    """Nothing in the opening of 20 measures is far from a point."""
    weights = np.random.default_rng(8).dirichlet([0.5] * 3, 20)
    places = np.einsum("sc,tcx->tsx", weights, surface.vertices[surface.triangles]).reshape(-1, 3)
    centre = shapes.tilted(np.array([*shapes.HOLES[20], 0]), tilt)
    inside = places[np.linalg.norm(places - centre, axis=1) < 11]
    around = points[np.linalg.norm(points - centre, axis=1) < 16]
    assert len(inside) > 0
    assert distances(inside, around).max() <= 2 * measure


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("side", [8, 12, 25, 31, 63, 64])
def test_the_edge_of_a_small_scan_does_not_overhang(tmp_path: Path, side: int) -> None:
    """Poisson's grid ends somewhere around the points, and near them at some of these sizes."""
    points = shapes.sheet("grid", 1, (side, side))

    surface = meshed(tmp_path, points)

    assert distances(samples(surface, 4000), points).max() < 2 * 1.0233


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("size", [0.001, 1000])
def test_size_does_not_matter(tmp_path: Path, size: float) -> None:
    points = shapes.thinned(shapes.tilted(shapes.pierced_floor("random", 0.75), 33), 0.83)

    surface = meshed(tmp_path, points * size, 0.83 * size)

    check_the_pierced_floor(surface, 33, size)


@pytest.mark.usefixtures("here")
def test_a_coarser_detail_closes_larger_gaps(tmp_path: Path) -> None:
    points = shapes.pierced_floor("random", 0.5, larger=2)

    check_the_pierced_floor(meshed(tmp_path, shapes.thinned(points, 2), 2), 0, 2)

    # With the finer detail, the hole that is 18 wide stays open.
    finer = meshed(tmp_path, shapes.thinned(points, 1), 1)
    rays = finer.rays(lambda vertices: vertices / 2)
    assert not hits(rays, disc(shapes.HOLES[9], 9 - 2), 15, 30).any()


@pytest.mark.usefixtures("here")
def test_a_distant_piece_is_kept(tmp_path: Path) -> None:
    points, _ = shapes.join(*(shapes.ball((x, 0, 0), 40, density=1) for x in (0, 3000)))

    rays = meshed(tmp_path, points, 1).rays()

    for x in (0, 3000):
        assert hits(rays, disc((x, 0), 60), 100, 100).all()


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize(
    ("kind", "pitch", "least", "most"),
    [("grid", 1.5, 1, 1), ("random", 1.5, 0.99, 1), ("random", 4, 0, 0.3)],
)
def test_a_sparser_part_beside_a_dense_one(
    tmp_path: Path, kind: str, pitch: float, least: float, most: float
) -> None:
    """It is measured like the rest. A little sparser it is covered, much sparser it is not."""
    dense = shapes.thinned(shapes.sheet("random", 0.2, (100, 60)), 1)
    sparse = shapes.moved(shapes.sheet(kind, pitch, (40, 60)), 100 + pitch / 2, 0, 0)
    points = np.concatenate([dense, sparse])
    assert meshing.Measure.of(points, 1).length == pytest.approx(1, abs=0.03)

    rays = meshed(tmp_path, points, 1).rays()

    x, y = np.meshgrid(np.linspace(105, 135, 100), np.linspace(5, 55, 100))
    assert least <= hits(rays, np.column_stack([x.ravel(), y.ravel()]), 10, 20).mean() <= most


@pytest.mark.usefixtures("here")
def test_a_ball_is_simplified_to_about_the_wanted_number(tmp_path: Path) -> None:
    points, _ = shapes.ball((0, 0, 0), 57, density=1)

    assert len(meshed(tmp_path, points).triangles) == pytest.approx(25_000, rel=0.1)
    surface = meshed(tmp_path, points, triangles=1000)

    assert 950 <= len(surface.triangles) <= 1000
    assert (np.abs(np.linalg.norm(surface.vertices, axis=1) - 57) < 2).all()


@pytest.mark.usefixtures("here")
def test_a_surface_with_fewer_triangles_than_wanted_stays_as_it_is(tmp_path: Path, capsys) -> None:
    points = shapes.sheet("grid", 1, (120, 80))

    as_it_is = len(meshed(tmp_path, points).triangles)
    just_enough = len(meshed(tmp_path, points, triangles=as_it_is * 11 // 10).triangles)

    assert 4000 < as_it_is < 10_000
    assert just_enough == pytest.approx(as_it_is, rel=0.01)
    printed = capsys.readouterr().out
    assert "Simplifying" not in printed
    assert f"The mesh has {as_it_is:,} triangles.\n" in printed


def rim(surface: Surface) -> np.ndarray:
    """Places along the edge of the opening of 20 measures."""
    edges = np.sort(surface.triangles[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    edges, count = np.unique(edges, axis=0, return_counts=True)
    start, end = (surface.vertices[edges[count == 1, i]] for i in (0, 1))
    places = np.concatenate([start + (end - start) * part for part in np.linspace(0, 1, 9)])
    return places[np.linalg.norm(places - (*shapes.HOLES[20], 0), axis=1) < 13]


def sizes(surface: Surface) -> list[float]:
    """The diagonal of the box around each piece. Triangles hang together through corners."""
    piece = list(range(len(surface.vertices)))

    def first(corner: int) -> int:
        while piece[corner] != corner:
            piece[corner] = piece[piece[corner]]
            corner = piece[corner]
        return corner

    for a, b, c in surface.triangles.tolist():
        piece[first(a)] = piece[first(b)] = first(c)
    found: dict[int, list[int]] = {}
    for corner in np.unique(surface.triangles).tolist():
        found.setdefault(first(corner), []).append(corner)
    return [float(np.linalg.norm(np.ptp(surface.vertices[c], axis=0))) for c in found.values()]


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("seed_pitch", [0.2, 0.75])
def test_openings_keep_their_shape_when_simplified(tmp_path: Path, seed_pitch: float) -> None:
    detail = 1 if seed_pitch == 0.2 else 0.83
    points = shapes.thinned(shapes.pierced_floor("random", seed_pitch), detail)
    fine = meshed(tmp_path, points, detail)

    coarse = meshed(tmp_path, points, detail, triangles=len(fine.triangles) // 10)

    assert len(coarse.triangles) <= len(fine.triangles) // 10
    check_the_pierced_floor(coarse, 0)
    before, after = rim(fine), rim(coarse)
    assert min(len(before), len(after)) > 0
    assert max(distances(before, after).max(), distances(after, before).max()) < 2


@pytest.mark.usefixtures("here")
def test_simplifying_keeps_the_rims_of_small_pieces(tmp_path: Path) -> None:
    """A rough floor costs more to simplify than the flat squares above it, which come first."""
    floor, _ = shapes.floor(90, density=1)
    floor[:, 2] += np.random.default_rng(0).normal(size=len(floor)) * 0.3
    square = shapes.sheet("grid", 1, (8, 8))
    squares = [shapes.moved(square, 16 * x, 16 * y, 30) for x in range(5) for y in range(5)]
    points = np.concatenate([floor, *squares])
    fine = meshed(tmp_path, points)

    coarse = meshed(tmp_path, points, triangles=len(fine.triangles) // 20)

    places = o3d.core.Tensor.from_numpy(samples(fine, 8000).astype(np.float32))
    assert coarse.rays().compute_distance(places).numpy().max() < 1


@pytest.fixture
def bow_tie() -> meshing._Surface:
    """Two triangles that touch in a corner: one spans 4 measures, the other 20."""
    corners = [(0, 0, 0), (4, 0, 0), (4, 3, 0), (-20, 0, 0), (-20, 5, 0)]
    return meshing._Surface(
        np.array(corners, dtype=np.float32), np.array([(0, 1, 2), (0, 4, 3)], dtype=np.int32)
    )


def test_two_gaps_that_touch_in_a_corner_are_two_gaps(bow_tie: meshing._Surface) -> None:
    points = np.array([(0, 0, 0), (4, 0, 0)], dtype=float)

    kept = meshing._keep_what_was_scanned(bow_tie, points, meshing.Measure(1, 1))

    assert kept.vertices.tolist() == [[0, 0, 0], [4, 0, 0], [4, 3, 0]]


@pytest.mark.parametrize(("measure", "kept", "removed"), [(2, 2, 0), (3, 0, 1)])
def test_triangles_that_touch_in_a_corner_are_one_piece(
    bow_tie: meshing._Surface, measure: float, kept: int, removed: int
) -> None:
    """Together they span 24.5 and alone 5 and 20.6."""
    surface, count = meshing._without_small_pieces(bow_tie, meshing.Measure(measure, 0))

    assert (len(surface.triangles), count) == (kept, removed)


@pytest.mark.usefixtures("here")
def test_pieces_broken_off_by_simplifying_are_removed(tmp_path: Path, capsys) -> None:
    points = shapes.twigs()
    limit = 10 * meshing.Measure.of(points, 1).length

    finest = meshed(tmp_path, points, 1)
    coarse = meshed(tmp_path, points, 1, triangles=len(finest.triangles) // 10)

    assert min(sizes(finest)) >= limit
    assert min(sizes(coarse)) >= limit
    before, after = re.findall(r"are removed: (\d+)\.", capsys.readouterr().out)
    assert int(after) > int(before)  # otherwise nothing broke off, and this test shows nothing


@pytest.mark.usefixtures("here")
def test_a_number_that_cannot_be_reached_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    # Simplifying only stops early on a ragged surface. Balls that face outward give a smooth
    # one, so the lower half of each is turned inward here. Their middles are at height 0.
    outward = facing.outward

    def half_inward(points: np.ndarray, *args) -> tuple[np.ndarray, bool]:
        normals, is_clear = outward(points, *args)
        return np.where(points[:, 2:] < 0, -normals, normals), is_clear

    monkeypatch.setattr(facing, "outward", half_inward)

    surface = meshed(tmp_path, shapes.small_balls(5, 17), triangles=100)

    assert len(surface.triangles) > 110
    printed = capsys.readouterr().out
    assert "cannot be simplified further" in printed
    assert "100 wanted" in printed
    assert f"The mesh has {len(surface.triangles):,} triangles.\n" in printed


def test_a_large_scan_gets_all_threads_and_a_small_one_a_single_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    given = []

    def poisson(*_, n_threads: int, **__) -> tuple[o3d.geometry.TriangleMesh, None]:
        given.append(n_threads)
        corners = o3d.utility.Vector3dVector(np.eye(3))
        return o3d.geometry.TriangleMesh(corners, o3d.utility.Vector3iVector([(0, 1, 2)])), None

    monkeypatch.setattr(o3d.geometry.TriangleMesh, "create_from_point_cloud_poisson", poisson)
    monkeypatch.setattr(meshing, "_ONE_THREAD_UP_TO", 5)
    points, normals = shapes.floor(10)

    for count in (5, 6):
        meshing._poisson(points[:count], normals[:count], meshing.Measure(1, 1))

    assert given == [1, -1]


def samples(surface: Surface, count: int) -> np.ndarray:
    """Places spread evenly over the surface."""
    a, b, c = np.moveaxis(surface.vertices[surface.triangles], 1, 0)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    generator = np.random.default_rng(10)
    chosen = generator.choice(len(areas), count, p=areas / areas.sum())
    weights = generator.dirichlet([1, 1, 1], count)
    return np.einsum("ic,icx->ix", weights, surface.vertices[surface.triangles[chosen]])


@pytest.mark.usefixtures("here")
def test_two_runs_agree(tmp_path: Path) -> None:
    # On a large scan, threads add numbers up in a changing order. Another order of the points
    # does the same here. More than one thread could crash and end all tests (#12).
    points = shapes.thinned(shapes.pierced_floor("random", 0.2), 1)
    shuffled = np.random.default_rng(0).permutation(points)

    runs = [meshed(tmp_path, order, triangles=2000) for order in (points, shuffled)]

    one_way, other_way = (np.unique(run.vertices, axis=0) for run in runs)
    assert not np.array_equal(one_way, other_way)
    for run in runs:
        check_the_pierced_floor(run, 0)
    first, second = (len(run.triangles) for run in runs)
    assert first == pytest.approx(second, rel=0.01)
    assert len(sizes(runs[0])) == len(sizes(runs[1]))
    for one, other in (runs, runs[::-1]):
        places = o3d.core.Tensor.from_numpy(samples(one, 20_000).astype(np.float32))
        apart = other.rays().compute_distance(places).numpy()
        assert np.quantile(apart, 0.99) < 0.1


def share_of_fronts(surface: Surface, points: np.ndarray, facing: np.ndarray) -> float:
    """Look at each point from close by, on its outer side. How often is the front seen?"""
    lines = np.column_stack([points + 3 * facing, -facing]).astype(np.float32)
    seen = surface.rays().cast_rays(o3d.core.Tensor.from_numpy(lines))
    hit = seen["t_hit"].numpy() < 6
    assert hit.mean() > 0.95
    return float(((seen["primitive_normals"].numpy() * facing).sum(axis=1)[hit] > 0).mean())


@pytest.mark.usefixtures("here")
def test_a_town_faces_outward(tmp_path: Path, capsys) -> None:
    points, facing = shapes.town(density=1)

    surface = meshed(tmp_path, points)

    assert share_of_fronts(surface, points, facing) > 0.98
    level = facing[:, 2] == 1
    assert share_of_fronts(surface, points[level], facing[level]) > 0.98
    assert "not clear" not in capsys.readouterr().out


def fronts_from(surface: Surface, ways: np.ndarray, count: int = 4000) -> float:
    """Look from far away, from each of these directions. How often is the front seen?"""
    rays = surface.rays()
    generator = np.random.default_rng(9)
    low, high = surface.vertices.min(axis=0), surface.vertices.max(axis=0)
    reach = np.linalg.norm(high - low)
    fronts = []
    for way in ways:
        across = np.cross(way, [0, 1, 0] if abs(way[0]) > 0.9 else [1, 0, 0])
        across /= np.linalg.norm(across)
        aside, along = (generator.random((2, count, 1)) - 0.5) * reach
        starts = (low + high) / 2 + reach * way + aside * across + along * np.cross(way, across)
        lines = np.column_stack([starts, np.tile(-way, (count, 1))]).astype(np.float32)
        seen = rays.cast_rays(o3d.core.Tensor.from_numpy(lines))
        hit = np.isfinite(seen["t_hit"].numpy())
        fronts.append(seen["primitive_normals"].numpy()[hit] @ way > 0)
    return float(np.concatenate(fronts).mean())


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize(
    ("shape", "least_above", "least_below"),
    [
        (shapes.figurine(25, 4, 8), 0.99, 0.995),
        (shapes.box((0, 0, 0), (300, 300, 30)), 0.99, 0.98),
        (shapes.box((0, 0, 0), (60, 60, 10)), 0.995, 0.995),
        (shapes.box((0, 0, 0), (120, 120, 15)), 0.995, 0.995),
        (shapes.lens(3), 0.995, 0.995),
    ],
    ids=["figurine", "large box", "box 60 wide", "box 120 wide", "lens"],
)
def test_a_closed_shape_shows_its_front_from_above_and_below(
    tmp_path: Path, shape: shapes.Surface, least_above: float, least_below: float, seed: int
) -> None:
    generator = np.random.default_rng([7, seed])
    points, _ = shapes.two_thirds(shape, generator)  # one in a square of one measure

    surface = meshed(tmp_path, points + generator.normal(size=points.shape) * 0.05)

    ways = facing._directions()
    assert fronts_from(surface, ways) >= least_above
    assert fronts_from(surface, -ways) >= least_below


@pytest.mark.usefixtures("here")
def test_a_level_floor_faces_up(tmp_path: Path) -> None:
    points, facing = shapes.floor(60, density=1)

    assert share_of_fronts(meshed(tmp_path, points), points, facing) == 1


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("degrees", [0, 50])
def test_a_facade_alone_has_only_a_front_and_the_run_says_so(
    tmp_path: Path, capsys, degrees: float
) -> None:
    points, facing = shapes.patch((0, 0, 0), (60, 0, 0), (0, 0, 60), (0, -1, 0), density=1)
    points, facing = shapes.turned(points, degrees), shapes.turned(facing, degrees)

    surface = meshed(tmp_path, points)

    assert share_of_fronts(surface, points, facing) in (0, 1)
    # No back and no sides: every part of the surface lies in the plane of the wall.
    assert np.abs(shapes.turned(surface.vertices, -degrees)[:, 1]).max() < 0.5
    printed = capsys.readouterr().out
    assert "It is not clear which side is outside" in printed


def a_floor_with_a_gap_and_a_crumb() -> np.ndarray:
    """A point every centimetre on 1 m by 1 m, without a strip 8 cm wide, and a crumb above."""
    floor = shapes.sheet("grid", 0.01, (1, 1))
    x, y, _ = floor.T
    gap = (x > 0.301) & (x < 0.379) & (y > 0.2) & (y < 0.8)
    crumb = shapes.moved(shapes.sheet("grid", 0.01, (0.04, 0.04)), 0.7, 0.7, 0.5)
    return np.concatenate([floor[~gap], crumb])


def test_the_output_of_an_ordinary_run(tmp_path: Path, capfd) -> None:
    meshed(tmp_path, a_floor_with_a_gap_and_a_crumb(), 0.01, triangles=500)

    printed, errors = capfd.readouterr()
    assert errors == ""
    number = r"([\d.,]+)"
    expected = rf"""Finding out which side is outside
Building the surface, which can take minutes
Closing gaps and removing loose pieces
Gaps up to 0\.102 m are closed: {number} m2 added to {number} m2 scanned\.
Simplifying the surface
Loose pieces smaller than 0\.102 m are removed: 1\.
The mesh has (\d+) triangles\.
"""
    match = re.fullmatch(expected, printed)
    assert match, printed
    added, scanned, triangles = (float(value) for value in match.groups())
    # Every point stands for one square centimetre.
    assert scanned + added == pytest.approx(1, rel=0.1)
    # The gap is 8 by 60 measures. The scanned surface reaches 1.65 into it from every side,
    # and the triangles across that line, on average half of 2.2 wide beyond it, count as added.
    assert added == pytest.approx((8 - 3.3 + 2.2) * (60 - 3.3 + 2.2) * 1e-4, rel=0.1)
    assert triangles <= 500


def test_warnings_of_open3d_do_not_appear(tmp_path: Path, capfd) -> None:
    # Open3D has none of its own about this sheet, so the run is given some.
    cloud = WorkingCloud.write(tmp_path, shapes.sheet("grid", 1, (60, 60)), scene.NO_SHIFT, 1)

    workers.alone(worker_tasks.build_with_warnings, cloud, tmp_path)

    printed, errors = capfd.readouterr()
    assert errors == ""
    assert "WARNING" not in printed
    assert printed.startswith("Finding out which side is outside\n")
    assert "The mesh has" in printed


@pytest.mark.usefixtures("here")
def test_a_coarse_wall_is_whole(tmp_path: Path, capsys) -> None:
    # A point every 10 cm, while 1/4000 of its 3 m is 0.75 mm.
    surface = Surface(meshing.run(scene.working_cloud(tmp_path), 1_000_000, tmp_path).path)

    x, z = np.meshgrid(np.linspace(scene.LEFT, scene.RIGHT, 50), np.linspace(1, 4, 50))
    lines = np.zeros((x.size, 6), dtype=np.float32)
    lines[:, 0], lines[:, 1], lines[:, 2], lines[:, 4] = x.ravel(), 0, z.ravel(), 1
    seen = surface.rays().cast_rays(o3d.core.Tensor.from_numpy(lines))["t_hit"].numpy()
    np.testing.assert_allclose(seen, scene.DEPTH, atol=0.01)
    printed = capsys.readouterr().out
    assert printed.startswith(
        "The points are 0.102 m apart, so gaps and loose pieces are measured by that and not by "
        "the detail of 0.00075 m. A finer --detail would hardly change it.\n"
    )
    assert "Gaps up to 1.02 m are closed" in printed
    assert "smaller than 1.02 m" in printed


@pytest.mark.usefixtures("here")
def test_a_spacing_near_the_detail_is_not_mentioned(tmp_path: Path, capsys) -> None:
    meshed(tmp_path, shapes.sheet("grid", 1.2, (60, 60)), 1)

    assert "apart" not in capsys.readouterr().out


def handful(count: int, apart: float) -> np.ndarray:
    return np.random.default_rng(11).random((count, 3)) * apart


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize(
    "points",
    [
        *(handful(count, 1.0) for count in (1, 2, 3, 10)),
        np.concatenate(
            [shapes.moved(shapes.sheet("grid", 1, (5, 5)), 20 * i, 0, 0) for i in range(5)]
        ),
    ],
    ids=["1 point", "2 points", "3 points", "10 points", "small pieces"],
)
def test_too_little_for_a_surface_is_explained(tmp_path: Path, points: np.ndarray) -> None:
    with pytest.raises(LidarTo3dError, match="no part of the scan is large enough") as failure:
        meshed(tmp_path, points, 1)

    assert "finer --detail" in str(failure.value)
    assert "--crop" in str(failure.value)
    limit = messages.three_digits(meshing.Measure.of(points, 1).limit)
    assert f"at least {limit} m" in str(failure.value)
    assert not (tmp_path / "mesh.ply").exists()


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize(
    "points",
    [handful(3, 1.0), handful(10, 1.0), shapes.sheet("grid", 0.1, (0.55, 0.55))],
    ids=["3 points", "10 points", "50 cm"],
)
def test_points_too_far_apart_are_explained(tmp_path: Path, points: np.ndarray) -> None:
    with pytest.raises(LidarTo3dError, match="no part of the scan is large enough") as failure:
        meshed(tmp_path, points, 0.000125)

    apart = messages.three_digits(meshing.Measure.of(points, 0.000125).spacing)
    assert f"The points are {apart} m apart" in str(failure.value)
    assert "--detail" not in str(failure.value)
    assert not (tmp_path / "mesh.ply").exists()


def named_detail(error: LidarTo3dError) -> float:
    """The detail that a message suggests, read as the command would read it."""
    (value,) = re.findall(r"--detail ([^ ,]+)", str(error))
    options = cli._parser().parse_args(["scan.ply", "-o", "a.glb", "--detail", value])
    ingest.check_detail(options.detail)
    assert re.fullmatch(r"[\d.]+", value)
    return options.detail


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize("detail", [0.018, 0.0018], ids=["detail", "spacing"])
def test_a_stray_point_far_away_is_refused(tmp_path: Path, detail: float) -> None:
    # A sheet with a point every 18 mm, and one point 5 km away.
    points = np.concatenate([shapes.sheet("grid", 0.018, (1, 1)), [(5000, 0, 0)]])

    with pytest.raises(LidarTo3dError, match=r"5,000 m long.*16,000.*--crop") as failure:
        meshed(tmp_path, points, detail)

    named = named_detail(failure.value)
    assert named == pytest.approx(5000 / 16_000, rel=0.01)
    coarser = shapes.thinned(points, named)
    meshing._check(coarser, meshing.Measure.of(coarser, named))


@pytest.mark.parametrize(("away", "is_refused"), [(15_900, False), (16_100, True)])
def test_how_long_a_scan_may_be(away: float, is_refused: bool) -> None:
    points = np.concatenate([shapes.sheet("grid", 0.5, (30, 30)), [(away, 0, 0)]])

    with pytest.raises(LidarTo3dError, match="16,000") if is_refused else nullcontext():
        meshing._check(points, meshing.Measure.of(points, 1))


@pytest.mark.usefixtures("here")
@pytest.mark.parametrize(("pitch", "detail"), [(0.25, 1), (1, 1 / 3)], ids=["detail", "spacing"])
def test_too_little_memory_is_refused_with_a_detail_that_fits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pitch: float, detail: float
) -> None:
    scan = shapes.tilted(shapes.sheet("random", pitch, (200, 200)), 20)
    points = shapes.thinned(scan, detail)
    needed = 1e9 + 500 * len(points)
    free = 1e9 + 500 * len(points) * 0.6
    monkeypatch.setattr(meshing, "_free_memory", lambda: free)

    with pytest.raises(LidarTo3dError, match=r"memory.*--crop") as failure:
        meshed(tmp_path, points, detail)

    message = str(failure.value)
    assert f"needs about {np.ceil(needed / 1e8) / 10:.1f} GB" in message
    assert f"only {np.floor(free / 1e8) / 10:.1f} GB" in message
    assert not (tmp_path / "mesh.ply").exists()
    named = named_detail(failure.value)
    assert named > meshing.Measure.of(points, detail).length
    meshed(tmp_path, shapes.thinned(scan, named), named)


def test_100_million_points_do_not_fit_in_13_gb(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(meshing, "_free_memory", lambda: 13e9)
    points = np.zeros((100_000_000, 3), dtype=np.int8)  # small, only their number matters
    points[-1] = 100

    with pytest.raises(LidarTo3dError, match=r"100,000,000 points.*51\.0 GB.*13\.0 GB") as failure:
        meshing._check(points, meshing.Measure(0.01, 0.01))

    # 24 million fit, and 0.01 * 100 / 24 leaves at most as many.
    assert named_detail(failure.value) == 0.0417


@pytest.mark.usefixtures("here")
def test_memory_that_is_too_small_for_any_detail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(meshing, "_free_memory", lambda: 0.4e9)

    with pytest.raises(LidarTo3dError, match=r"only 0\.4 GB.*Close other programs") as failure:
        meshed(tmp_path, shapes.sheet("grid", 1, (60, 60)))

    assert "--detail" not in str(failure.value)


def test_the_free_memory_is_read_from_the_system() -> None:
    assert 1e8 < meshing._free_memory() < 1e13


@pytest.mark.usefixtures("here")
def test_too_few_triangles_for_any_piece(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Open3D would leave this sheet in one piece, so crumbs are put in its place.
    monkeypatch.setattr(
        meshing, "_simplify", lambda surface, _: surface.only(np.arange(len(surface.triangles)) < 3)
    )

    with pytest.raises(LidarTo3dError, match=r"nothing is left.*larger --triangles than 100"):
        meshed(tmp_path, shapes.sheet("grid", 1, (60, 60)), triangles=100)

    assert not (tmp_path / "mesh.ply").exists()


@pytest.mark.usefixtures("here")
def test_a_disk_that_fills_up_during_the_stage_is_reported_with_the_file(tmp_path: Path) -> None:
    (tmp_path / "mesh.ply").symlink_to("/dev/full")

    with pytest.raises(LidarTo3dError, match=f"{tmp_path}/mesh.ply.*No space left on device"):
        meshed(tmp_path, shapes.sheet("grid", 1, (60, 60)))


@pytest.mark.blender
def test_blender_reads_the_same_mesh(tmp_path: Path) -> None:
    seen = look_at(scene.mesh(tmp_path).path, LOOK, tmp_path)

    np.testing.assert_allclose(seen["vertices"], scene.VERTICES)
    assert seen["triangles"] == [list(triangle) for triangle in scene.TRIANGLES]
