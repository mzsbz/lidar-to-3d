"""Meshing: from the working cloud to the mesh.

The rules are in docs/arcs/closed/2026-12-24-scan-to-model/design-meshing.md. Every length
here is a multiple of one measure, see :class:`Measure`.
"""

import math
import re
from dataclasses import dataclass
from decimal import ROUND_CEILING
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Self

import numpy as np

from lidar_to_3d import InputError, LidarTo3dError, explained, facing, workers
from lidar_to_3d.ingest import WorkingCloud
from lidar_to_3d.messages import points as count_points
from lidar_to_3d.messages import silence_open3d, three_digits
from lidar_to_3d.nearest import Nearest

if TYPE_CHECKING:
    import open3d as o3d

DEFAULT_TRIANGLES = 1_000_000
LEAST_TRIANGLES = 100  # a ball is still a ball

# Lengths in measures.
_LIMIT = 10  # of gaps and of loose pieces
_REACH = 1.65  # of the scanned surface around a point, a little more than sqrt(2)
_CELL = 2.2  # of Poisson's grid

# With more than one thread, Open3D's Poisson crashes now and then, seen only on small scans
# (#12). Near this many points one thread takes about as long as all of them. Below it is
# mostly faster, above it slower.
_ONE_THREAD_UP_TO = 3_000_000

# From the points to the end of that grid. Any nearer than half the limit, and all of the
# surface that runs on past the edge of a scan would look like a closed gap.
_MARGIN = 6

# The points of a scan must span this. The surface reaches 1.65 past them on each side, so
# nothing smaller can give a piece that gets to the limit.
_SMALLEST = 4
# Poisson computes in single precision, and with cells finer than this it shows.
_LONGEST = 16_000

# The median distance to the sixth-nearest point, times this, is 1 for one point per square,
# on a grid or at random.
_SIXTH_TO_SPACING = 0.7236
_POINTS_ASKED = 100_000
# From here on the spacing is mentioned. Below it, a finer detail still helps.
_CLEARLY_COARSER = 1.5

_NEIGHBOURS_FOR_NORMALS = 30
# Keeps the rims of openings in place, and with them the thin bridges between pieces.
_RIM_WEIGHT = 100

# Bytes, above everything measured with up to 14 million points.
_MEMORY_AT_LEAST = 1e9
_MEMORY_PER_POINT = 500

_HEADER = """ply
format binary_little_endian 1.0
element vertex {vertices}
property float x
property float y
property float z
element face {triangles}
property list uchar int vertex_indices
end_header
"""
_FACE = np.dtype([("corners", "u1"), ("indices", "<i4", 3)])


@dataclass(frozen=True)
class Mesh:
    """Triangles in the same shifted positions as the clouds. No colours, no UVs."""

    path: Path
    NAME: ClassVar = "mesh.ply"

    @classmethod
    def at(cls, work: Path) -> Self:
        return cls(work / cls.NAME)

    @classmethod
    def write(cls, work: Path, vertices: np.ndarray, triangles: np.ndarray) -> Self:
        """Write a binary PLY. Each triangle is three indices into `vertices`."""
        if vertices.ndim != 2 or vertices.shape[1] != 3:
            raise ValueError(f"vertices must be n x 3, not {vertices.shape}")
        if triangles.ndim != 2 or triangles.shape[1] != 3:
            raise ValueError(f"triangles must be n x 3, not {triangles.shape}")
        if not np.issubdtype(triangles.dtype, np.integer):
            raise ValueError(f"triangles must be whole numbers, not {triangles.dtype}")
        if len(triangles) == 0:
            raise LidarTo3dError(f"there are no triangles to write to {cls.NAME}")
        if triangles.min() < 0 or triangles.max() >= len(vertices):
            raise ValueError(f"triangles must be indices into the {len(vertices)} vertices")

        faces = np.empty(len(triangles), dtype=_FACE)
        faces["corners"] = 3
        faces["indices"] = triangles
        header = _HEADER.format(vertices=len(vertices), triangles=len(faces))
        mesh = cls.at(work)
        with explained(f"{mesh.path} could not be written"), mesh.path.open("wb") as file:
            file.write(header.encode())
            file.write(np.ascontiguousarray(vertices, dtype="<f4"))
            file.write(faces)
        return mesh

    def read(self) -> tuple[np.ndarray, np.ndarray]:
        """The vertices, in single precision, and the triangles, as they were written.

        Not with Open3D's reader: for a damaged file it returns no mesh or a partly arbitrary one.
        """
        with explained(f"{self.path} could not be read"):
            content = self.path.read_bytes()
        layout = _HEADER.format(vertices=r"(\d+)", triangles=r"(\d+)")
        header = re.match(layout.encode(), content)
        if header is None:
            raise LidarTo3dError(f"{self.path} is damaged: it does not start like a mesh")
        vertex_count, triangle_count = map(int, header.groups())
        faces_start = header.end() + 12 * vertex_count
        if len(content) != faces_start + _FACE.itemsize * triangle_count:
            raise LidarTo3dError(
                f"{self.path} is damaged: its size does not match its numbers of vertices and "
                "triangles"
            )
        vertices = np.frombuffer(content[header.end() : faces_start], dtype="<f4").reshape(-1, 3)
        faces = np.frombuffer(content[faces_start:], dtype=_FACE)
        triangles = faces["indices"]
        if (
            triangle_count == 0
            or (faces["corners"] != 3).any()
            or triangles.min() < 0
            or triangles.max() >= vertex_count
        ):
            raise LidarTo3dError(
                f"{self.path} is damaged: its triangles are missing or do not fit its vertices"
            )
        return vertices, np.ascontiguousarray(triangles)


def check_triangles(triangles: int) -> None:
    """Refuse a number of triangles that leaves nothing of most shapes."""
    if triangles < LEAST_TRIANGLES:
        raise InputError(
            f"The number of triangles must be at least {LEAST_TRIANGLES}, not {triangles}."
        )


@dataclass(frozen=True)
class Measure:
    """What every length in meshing is a multiple of.

    The detail is how fine the shape should be, the spacing how fine the points can show it.
    """

    detail: float
    spacing: float

    @classmethod
    def of(cls, points: np.ndarray, detail: float) -> Self:
        asked = points
        if len(points) > _POINTS_ASKED:
            chosen = np.random.default_rng(0).choice(len(points), _POINTS_ASKED, replace=False)
            asked = points[chosen]
        # The nearest point to each is the point itself.
        _, distances = Nearest(points).find(asked, 7)
        return cls(detail, float(np.median(distances[:, -1])) * _SIXTH_TO_SPACING)

    @property
    def length(self) -> float:
        return max(self.detail, self.spacing)

    @property
    def limit(self) -> float:
        return _LIMIT * self.length

    @property
    def is_spacing(self) -> bool:
        """Whether the spacing decided by so much that a finer detail hardly changes it."""
        return self.spacing >= _CLEARLY_COARSER * self.detail


def run(cloud: WorkingCloud, triangles: int, work: Path) -> Mesh:
    """Build the surface in a process of its own, because Ctrl-C cannot stop Open3D."""
    return workers.alone(build, cloud, triangles, work)


def build(cloud: WorkingCloud, triangles: int, work: Path) -> Mesh:
    """All of the stage, in this process."""
    silence_open3d()
    points = np.asarray(cloud.read().points)
    measure = Measure.of(points, cloud.detail)
    if measure.is_spacing:
        print(
            f"The points are {three_digits(measure.spacing)} m apart, so gaps and loose pieces "
            f"are measured by that and not by the detail of {three_digits(measure.detail)} m. "
            "A finer --detail would hardly change it."
        )
    _check(points, measure)

    print("Finding out which side is outside")
    normals, is_clear = facing.outward(points, _normals(points), measure.length)
    if not is_clear:
        print(
            "It is not clear which side is outside: front and back can be seen equally well. "
            "So the whole surface faces the same way."
        )
    print("Building the surface, which can take minutes")
    surface = _poisson(points, normals, measure)
    del normals

    print("Closing gaps and removing loose pieces")
    surface = _keep_what_was_scanned(surface, points, measure)
    surface, removed = _without_small_pieces(surface, measure)
    if len(surface.triangles) == 0:
        raise LidarTo3dError(_too_small(measure))
    if len(surface.triangles) > triangles:
        print("Simplifying the surface")
        # This breaks thin bridges, so there are small pieces again.
        surface, more = _without_small_pieces(_simplify(surface, triangles), measure)
        removed += more
        if len(surface.triangles) == 0:
            raise LidarTo3dError(
                "nothing is left of the surface with so few triangles. "
                f"Pass a larger --triangles than {triangles}."
            )
    print(f"Loose pieces smaller than {three_digits(measure.limit)} m are removed: {removed:,}.")
    if len(surface.triangles) > 1.1 * triangles:
        print(
            "The surface cannot be simplified further, so it keeps more triangles than the "
            f"{triangles:,} wanted."
        )
    print(f"The mesh has {len(surface.triangles):,} triangles.")
    return Mesh.write(work, surface.vertices, surface.triangles)


def _check(points: np.ndarray, measure: Measure) -> None:
    """Refuse what cannot work, before the steps that take long."""
    size = np.ptp(points, axis=0)
    diagonal, longest = float(np.linalg.norm(size)), float(size.max())
    if diagonal < _SMALLEST * measure.length:
        raise LidarTo3dError(_too_small(measure))

    if longest > _LONGEST * measure.length:
        what = "distance between its points" if measure.is_spacing else "detail"
        coarser = three_digits(longest / _LONGEST, ROUND_CEILING)
        raise LidarTo3dError(
            f"the part used is {longest:,.0f} m long, more than {_LONGEST:,} times the {what}, "
            f"{three_digits(measure.length)} m. Leave out points far away with --crop, or pass "
            f"--detail {coarser} or coarser."
        )

    needed = _MEMORY_AT_LEAST + _MEMORY_PER_POINT * len(points)
    free = _free_memory()
    if needed > free:
        ways = ["Close other programs"]
        fitting = (free - _MEMORY_AT_LEAST) / _MEMORY_PER_POINT
        # Fewer points are left than this says, because the points of a surface that become
        # one lie in a square, not in a line.
        if fitting > 0 and _LIMIT * (detail := measure.length * len(points) / fitting) < diagonal:
            ways.append(f"pass --detail {three_digits(detail, ROUND_CEILING)} or coarser")
        ways.append("use only a part of the scan with --crop")
        raise LidarTo3dError(
            f"the surface of {count_points(len(points))} needs about "
            f"{math.ceil(needed / 1e8) / 10:.1f} GB of memory, but only "
            f"{math.floor(free / 1e8) / 10:.1f} GB are free. "
            f"{', '.join(ways[:-1])}, or {ways[-1]}."
        )


def _too_small(measure: Measure) -> str:
    problem = "no part of the scan is large enough for a surface"
    limit = three_digits(measure.limit)
    if measure.is_spacing:
        return (
            f"{problem}. The points are {three_digits(measure.spacing)} m apart, and a part "
            f"must measure at least ten times that, {limit} m. Scan it with points closer "
            "together, or use a larger part of the scan."
        )
    return (
        f"{problem}. A part must measure at least {limit} m, ten times the detail. Pass a finer "
        "--detail, or leave out points far away with --crop, which makes the detail finer as well."
    )


def _free_memory() -> float:
    """What new programs can use without swapping, in bytes."""
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    raise OSError("/proc/meminfo does not say how much memory is available")


@dataclass(frozen=True)
class _Surface:
    vertices: np.ndarray  # single precision
    triangles: np.ndarray  # three numbers of vertices each

    @classmethod
    def of(cls, mesh: "o3d.geometry.TriangleMesh") -> Self:
        return cls(np.asarray(mesh.vertices, np.float32), np.array(mesh.triangles, np.int32))

    def only(self, chosen: np.ndarray) -> Self:
        """The chosen triangles, and only the vertices they need."""
        used, triangles = np.unique(self.triangles[chosen], return_inverse=True)
        return type(self)(self.vertices[used], triangles.reshape(-1, 3).astype(np.int32))

    def areas(self) -> np.ndarray:
        a, b, c = (self.vertices[self.triangles[:, i]].astype(np.float64) for i in range(3))
        return np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2


def _normals(points: np.ndarray) -> np.ndarray:
    """The direction across the surface at each point. Which of the two ways is arbitrary."""
    import open3d as o3d

    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    # A number of neighbours and not a radius: on a sparse part a radius finds none.
    cloud.estimate_normals(o3d.geometry.KDTreeSearchParamKNN(_NEIGHBOURS_FOR_NORMALS))
    return np.asarray(cloud.normals)


def _poisson(points: np.ndarray, normals: np.ndarray, measure: Measure) -> _Surface:
    """A surface through the points that closes every gap, however large."""
    import open3d as o3d

    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    cloud.normals = o3d.utility.Vector3dVector(normals)
    # The grid has 2^depth cells along `scale` times the longest side, which must be more than
    # that side. The depth alone would make the size of a cell jump by a factor of two.
    longest = np.ptp(points, axis=0).max()
    cell = _CELL * measure.length
    side = max(1.1 * longest, longest + 2 * _MARGIN * measure.length)
    depth = math.ceil(math.log2(side / cell))
    threads = 1 if len(points) <= _ONE_THREAD_UP_TO else -1  # -1: one for each processor
    mesh, _ = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
        cloud, depth=depth, scale=2**depth * cell / longest, linear_fit=True, n_threads=threads
    )
    return _Surface.of(mesh)


def _keep_what_was_scanned(surface: _Surface, points: np.ndarray, measure: Measure) -> _Surface:
    """Remove what no point supports, unless it closes a gap up to the limit."""
    nearest = Nearest(points)

    def distances(places: np.ndarray) -> np.ndarray:
        return nearest.find(places, 1)[1][:, 0]

    farthest = distances(surface.vertices)[surface.triangles].max(axis=1)
    kept = farthest <= _REACH * measure.length
    areas = surface.areas()
    scanned = areas[kept].sum()

    # What is left are patches. Each closes a gap, or spans an opening.
    unsure = np.flatnonzero(~kept)
    corners = surface.vertices[surface.triangles[unsure]]
    farthest = farthest[unsure]
    # The triangles are large here, so their corners alone would miss the middle of a gap.
    for places in (
        corners.mean(axis=1),
        *(corners[:, [i, (i + 1) % 3]].mean(axis=1) for i in range(3)),
    ):
        if len(places) > 0:
            np.maximum(farthest, distances(places), out=farthest)
    patch = _joined(*_sharing_an_edge(surface.triangles[unsure]), len(unsure))
    farthest_in_patch = np.zeros(len(unsure))
    np.maximum.at(farthest_in_patch, patch, farthest)
    gaps = unsure[farthest_in_patch[patch] <= measure.limit / 2]
    kept[gaps] = True
    print(
        f"Gaps up to {three_digits(measure.limit)} m are closed: "
        f"{three_digits(areas[gaps].sum())} m2 added to {three_digits(scanned)} m2 scanned."
    )
    return surface.only(kept)


def _without_small_pieces(surface: _Surface, measure: Measure) -> tuple[_Surface, int]:
    """Remove the pieces below the limit. Also returns how many there were.

    A piece is triangles that hang together through their corners. Every vertex must be used.
    """
    vertices, triangles = surface.vertices, surface.triangles
    first, second, third = triangles.T
    piece = _joined(np.concatenate([first, second]), np.concatenate([second, third]), len(vertices))
    low, high = np.full_like(vertices, np.inf), np.full_like(vertices, -np.inf)
    np.minimum.at(low, piece, vertices)
    np.maximum.at(high, piece, vertices)
    numbers = np.unique(piece)
    is_small = np.zeros(len(vertices), dtype=bool)
    is_small[numbers] = np.linalg.norm(high[numbers] - low[numbers], axis=1) < measure.limit
    return surface.only(~is_small[piece[first]]), int(is_small.sum())


def _simplify(surface: _Surface, triangles: int) -> _Surface:
    import open3d as o3d

    mesh = o3d.geometry.TriangleMesh(
        o3d.utility.Vector3dVector(surface.vertices.astype(np.float64)),
        o3d.utility.Vector3iVector(surface.triangles),
    )
    simplified = _Surface.of(
        mesh.simplify_quadric_decimation(triangles, boundary_weight=_RIM_WEIGHT)
    )
    return simplified.only(np.ones(len(simplified.triangles), dtype=bool))


def _sharing_an_edge(triangles: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pairs of triangles that have an edge in common."""
    edges = np.sort(np.concatenate([triangles[:, [i, (i + 1) % 3]] for i in range(3)]), axis=1)
    names = (edges[:, 0].astype(np.int64) << 32) + edges[:, 1]
    order = np.argsort(names, kind="stable")
    same = np.flatnonzero(np.diff(names[order]) == 0)
    owners = order % max(len(triangles), 1)
    return owners[same], owners[same + 1]


def _joined(first: np.ndarray, second: np.ndarray, count: int) -> np.ndarray:
    """The group of each number below `count`, when these pairs belong together.

    A group is named by its smallest number.
    """
    group = np.arange(count)
    while True:
        a, b = group[first], group[second]
        apart = a != b
        if not apart.any():
            return group
        first, second, a, b = first[apart], second[apart], a[apart], b[apart]
        np.minimum.at(group, np.maximum(a, b), np.minimum(a, b))
        while not np.array_equal(shorter := group[group], group):
            group = shorter
