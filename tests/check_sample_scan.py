"""Checks the command on the sample scan: time, memory, counts, averages, surface, colours and
the finished model in every format.

    uv run python tests/check_sample_scan.py <boa_morte.ply>

Not a test that pytest collects: the scan is 6.76 GB and not in git. It is only read.
Where to get it is in docs/arcs/closed/2026-12-24-scan-to-model/arc.md. What the stages
write goes to a temporary folder, about 1.7 GB with the models, plus 2.2 GB while the command runs.
Meshing needs 9 GB of free memory. The FBX needs Blender, and the GLB gltf_validator: use
`nix develop`.
"""

import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from itertools import islice
from pathlib import Path

import flat
import gltf
import models
import numpy as np
import processes
from test_colouring import read_obj

from lidar_to_3d import ingest, normals, ply, unwrapping
from lidar_to_3d.ingest import ColourCloud, WorkingCloud
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.pipeline import Stage
from lidar_to_3d.texturing import TexturedMesh

# A regression is more than this. It is no promise to the user.
MOST_SECONDS = {Stage.INGEST: 120, Stage.MESHING: 400, Stage.TEXTURING: 200, Stage.EXPORT: 20}
MOST_MEMORY = {Stage.INGEST: 6e9, Stage.MESHING: 10e9, Stage.TEXTURING: 6e9, Stage.EXPORT: 3e9}

# From a C program written only for this comparison: it reads the scan with strtod, takes
# 1/4000 and 1/8000 of the longest side, numbers the cubes in another way, sorts the numbers
# and counts the different ones. It keeps coordinates in single precision, so a few points
# on the border of a cube fall on its other side.
C_PROGRAM = {WorkingCloud: 14_159_086, ColourCloud: 34_556_009}
COUNT_TOLERANCE = 1e-4

SHIFT = (-4.0, -7.0, -54.0)

COMPARED_POINTS = 2_000_000
POSITION_TOLERANCE = 1e-5  # metres
COLOUR_TOLERANCE = 1  # of 255

# The distance between the points of the working cloud, measured while meshing was planned.
MEASURE = 0.018268  # metres
LIMIT = "0.183 m"
TRIANGLES = (950_000, 1_000_000)
AREA_ADDED = (300, 400)  # m2
# The share of places that must lie within this many measures.
SURFACE_TO_POINTS = {0.95: 2, 1: 6}
POINTS_TO_SURFACE = {0.5: 0.5, 0.9: 3}
LEAST_FACING_UP = 0.97  # of what is seen from straight above
PLACES = 1_000_000

IMAGE_SIZE = 8192
LONGEST_UNWRAPPING = 0.2  # of the time limit
LEAST_FILLED = 0.64
WIDEST_PIXEL = 0.011  # metres, at the median of the surface
LEAST_WITH_COLOUR = 0.999
# At the edge of a patch a place can fall on a pixel whose middle is outside. Its colour comes
# from the pixel next to it, so it is not compared. When this was written, 1.1 % did.
LEAST_COMPARED = 0.98

# How far a normal may be off in each format. An OBJ has four digits.
NORMAL_TOLERANCE = {"church.glb": 1e-6, "church.fbx": 1e-6, "church.obj": 1e-4}
UV_TOLERANCE = 1e-7
# Of all corners. On small folds a normal points behind its triangle: 0.4 % when this was planned.
LEAST_IN_FRONT = 0.99
JPEG_TOLERANCE = 8  # of 255, on average

# The stage alone, on the folder that the command kept.
EXPORT_ALONE = """
import sys
from pathlib import Path

from lidar_to_3d import export
from lidar_to_3d.ingest import WorkingCloud
from lidar_to_3d.texturing import TexturedMesh

work = Path(sys.argv[1])
shift = WorkingCloud.at(work).shift
export.run(TexturedMesh.at(work), shift, False, work, sys.argv[2])
"""


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python tests/check_sample_scan.py <boa_morte.ply>", file=sys.stderr)
        return 2
    scan = Path(sys.argv[1])
    with tempfile.TemporaryDirectory(prefix="sample-scan-") as folder:
        problems = check_command(scan, Path(folder))
        problems += check_mesh(Path(folder))
        problems += check_texture(Path(folder))
        problems += check_models(Path(folder))
        problems += compare_with_open3d(scan, Path(folder))
    for problem in problems:
        print(f"FAILED: {problem}")
    print("FAILED" if problems else "Everything is as expected.")
    return 1 if problems else 0


def check_command(scan: Path, folder: Path) -> list[str]:
    """Run the installed command on the whole scan and look at what it leaves."""
    command = subprocess.Popen(
        ["lidar-to-3d", scan, "-o", folder / "church.glb", "--keep-work"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        process_group=0,
    )
    assert command.stdout is not None and command.stderr is not None
    stages = Stages(command.pid)
    lines = []
    printed_at = {}
    for line in command.stdout:
        print(line, end="", flush=True)
        lines.append(line)
        printed_at[line.strip()] = time.monotonic()
        if line.startswith("Running "):
            stages.begin(line.split()[1])
    message = command.stderr.read()
    command.wait()
    stages.end()
    print(message, end="")

    problems = []
    if command.returncode != 0 or message:
        problems.append(f"the command ended with {command.returncode} and said: {message}")
    for stage in MOST_SECONDS:
        problems += check_limits(stages, stage, stage)
    problems += check_output("".join(lines))
    if "Colouring the pixels" in printed_at:
        seconds = printed_at["Colouring the pixels"] - printed_at["Unwrapping the surface"]
        share = seconds / unwrapping.time_limit(TRIANGLES[0])
        print(f"unwrapping: {seconds:.1f} s, {share:.0%} of its limit")
        if share > LONGEST_UNWRAPPING:
            problems.append(f"unwrapping took {share:.0%} of its time limit")
    if processes.running(command.pid):
        problems.append("a process is left")
    works = list(folder.glob("church-work-*"))
    if len(works) != 1:
        return [*problems, "there is no working folder"]
    for kind, expected in C_PROGRAM.items():
        cloud = kind.at(works[0])
        if not cloud.path.exists():
            problems.append(f"{kind.NAME} is missing")
            continue
        points = ply.read_header(cloud.path).points
        print(f"{kind.NAME}: {points:,} points, {points / expected - 1:+.5%} from the C program")
        if abs(points / expected - 1) > COUNT_TOLERANCE:
            problems.append(f"{kind.NAME} has {points:,} points, not about {expected:,}")
        if cloud.shift != SHIFT:
            problems.append(f"{kind.NAME} has the shift {cloud.shift}, not {SHIFT}")
    return problems


class Stages:
    """Measures time and memory of a process group, for each stage of its own."""

    def __init__(self, group: int) -> None:
        self.seconds: dict[str, float] = {}
        self.memory: dict[str, int] = {}
        self._stage = ""
        self._start = time.monotonic()
        self._ended = threading.Event()
        self._watcher = threading.Thread(target=self._watch, args=(group,))
        self._watcher.start()

    def begin(self, stage: str) -> None:
        now = time.monotonic()
        self.seconds[self._stage] = now - self._start
        self._stage, self._start = stage, now

    def end(self) -> None:
        self.begin("")
        self._ended.set()
        self._watcher.join()

    def _watch(self, group: int) -> None:
        while not self._ended.wait(0.1):
            stage = self._stage
            used = sum(map(memory, processes.running(group)))
            self.memory[stage] = max(self.memory.get(stage, 0), used)


def check_limits(stages: Stages, stage: Stage, name: str) -> list[str]:
    seconds, most_memory = stages.seconds.get(stage, 0), stages.memory.get(stage, 0)
    print(f"{name}: {seconds:.1f} s, {most_memory / 1e9:.2f} GB in all processes together")
    problems = []
    if seconds > MOST_SECONDS[stage]:
        problems.append(f"{name} took more than {MOST_SECONDS[stage]} s")
    if most_memory > MOST_MEMORY[stage]:
        problems.append(f"{name} used more than {MOST_MEMORY[stage] / 1e9:.0f} GB")
    return problems


def check_output(printed: str) -> list[str]:
    """The limits and the area that meshing names, and the size of a pixel."""
    problems = []
    if printed.count(LIMIT) != 2:
        problems.append(f"the output does not name the limit {LIMIT} for gaps and for pieces")
    area = re.search(r"([\d.]+) m2 added", printed)
    if area is None or not AREA_ADDED[0] <= float(area[1]) <= AREA_ADDED[1]:
        problems.append(f"the area added is not {AREA_ADDED[0]} to {AREA_ADDED[1]} m2")
    pixel = re.search(r"One pixel covers about ([\d.]+) m", printed)
    if pixel is None or float(pixel[1]) > WIDEST_PIXEL:
        problems.append(f"a pixel does not cover {WIDEST_PIXEL} m or less")
    if "Blender" in printed or "image is small" in printed:
        problems.append("xatlas failed, or patches are too close together")
    if "apart" in printed or "not clear" in printed:
        problems.append("the output has a remark that does not apply to this scan")
    return problems


def check_mesh(folder: Path) -> list[str]:
    """Compare the finished file with the points, and look at it from above."""
    import open3d as o3d

    works = list(folder.glob("church-work-*"))
    if len(works) != 1 or not Mesh.at(works[0]).path.exists():
        return ["there is no mesh"]
    mesh = o3d.io.read_triangle_mesh(Mesh.at(works[0]).path)
    points = np.asarray(WorkingCloud.at(works[0]).read().points).astype(np.float32)
    problems = []
    count = len(mesh.triangles)
    if not TRIANGLES[0] <= count <= TRIANGLES[1]:
        problems.append(f"the mesh has {count:,} triangles")

    def tensor(values: np.ndarray) -> o3d.core.Tensor:
        return o3d.core.Tensor.from_numpy(np.ascontiguousarray(values, dtype=np.float32))

    rays = o3d.t.geometry.RaycastingScene()
    rays.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    o3d.utility.random.seed(0)
    places = np.asarray(mesh.sample_points_uniformly(PLACES).points)
    search = o3d.core.nns.NearestNeighborSearch(tensor(points))
    search.knn_index()
    to_points = np.sqrt(search.knn_search(tensor(places), 1)[1].numpy()[:, 0])
    generator = np.random.default_rng(0)
    chosen = points[generator.choice(len(points), PLACES, replace=False)]
    to_surface = rays.compute_distance(tensor(chosen)).numpy()
    for name, distances, limits in (
        ("surface to points", to_points, SURFACE_TO_POINTS),
        ("points to surface", to_surface, POINTS_TO_SURFACE),
    ):
        for share, most in limits.items():
            found = np.quantile(distances, share) / MEASURE
            print(f"{name}: {share:.0%} within {found:.2f} measures")
            if found > most:
                problems.append(f"{name}: {share:.0%} are within {found:.2f}, not {most}")

    low, high = points.min(axis=0), points.max(axis=0)
    down = np.zeros((PLACES, 6))
    down[:, :3] = generator.uniform(low, high, (PLACES, 3))
    down[:, 2], down[:, 5] = high[2] + 1, -1
    seen = rays.cast_rays(tensor(down))
    is_hit = np.isfinite(seen["t_hit"].numpy())
    up = (seen["primitive_normals"].numpy()[is_hit][:, 2] > 0).mean()
    print(f"seen from above: {up:.2%} faces up")
    if up < LEAST_FACING_UP:
        problems.append(f"only {up:.1%} of what is seen from above faces up")
    return problems


def check_texture(folder: Path) -> list[str]:
    """Work out from the finished files what the pixels show, and compare it with the points."""
    import open3d as o3d

    works = list(folder.glob("church-work-*"))
    if len(works) != 1 or not TexturedMesh.at(works[0]).path.exists():
        return ["there is no textured mesh"]
    textured = TexturedMesh.at(works[0])
    vertices, triangles, uvs = read_obj(textured.path)
    image = np.asarray(o3d.io.read_image(textured.path.with_name("colour.png")))[::-1]
    problems = []
    if image.shape != (IMAGE_SIZE, IMAGE_SIZE, 3):
        return [f"the image has the shape {image.shape}"]
    seen = flat.rasterise(vertices, triangles, uvs, IMAGE_SIZE)
    filled = seen.covered.mean()
    print(f"image: {filled:.1%} filled")
    if filled < LEAST_FILLED:
        problems.append(f"only {filled:.1%} of the image is filled")

    corners = vertices[triangles].astype(np.float64)
    chosen, weights = flat.random_places(flat.areas(corners), PLACES)
    places = (weights[:, :, None] * uvs[chosen].astype(np.float64)).sum(axis=1)
    patch = flat.patches(triangles, uvs)
    rows, columns = flat.around(places, IMAGE_SIZE)
    owner = seen.owner[rows, columns]
    is_foreign = (owner >= 0) & (patch[owner] != patch[chosen][:, None])
    blended = is_foreign.any(axis=1).sum()
    print(f"image: {len(np.unique(patch)):,} patches, {blended:,} of {PLACES:,} places blended")
    if blended:
        problems.append(f"at {blended:,} places a viewer blends in the colour of another patch")

    column, row = (places * IMAGE_SIZE).astype(int).clip(0, IMAGE_SIZE - 1).T
    is_covered = seen.covered[row, column]
    row, column = row[is_covered], column[is_covered]
    cloud = ColourCloud.at(works[0]).read()
    points = np.asarray(cloud.points).astype(np.float32)
    colours = np.rint(np.asarray(cloud.colors) * 255).astype(np.uint8)
    search = o3d.core.nns.NearestNeighborSearch(o3d.core.Tensor.from_numpy(points))
    search.knn_index()
    middles = o3d.core.Tensor.from_numpy(seen.positions[row, column].astype(np.float32))
    nearest = search.knn_search(middles, 1)[0].numpy()[:, 0]
    right = (image[row, column] == colours[nearest]).all(axis=1).mean()
    print(f"image: {right:.3%} of {len(row):,} pixels have the colour of the nearest point")
    if right < LEAST_WITH_COLOUR:
        problems.append(f"only {right:.3%} of the pixels have the colour of the nearest point")
    if is_covered.mean() < LEAST_COMPARED:
        problems.append(f"only {is_covered.mean():.2%} of the places are on a covered pixel")
    return problems


def check_models(folder: Path) -> list[str]:
    """Read the command's GLB, and an OBJ and an FBX of the same surface, with other programs."""
    import open3d as o3d

    works = list(folder.glob("church-work-*"))
    if len(works) != 1 or not TexturedMesh.at(works[0]).path.exists():
        return ["there is no textured mesh to compare the models with"]
    textured = TexturedMesh.at(works[0])
    vertices, triangles, uvs = read_obj(textured.path)
    smooth = normals.smooth(vertices, triangles)
    corners = vertices[triangles].astype(np.float64)
    facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    in_front = ((smooth[triangles] * facing[:, None]).sum(axis=2) >= 0).mean()
    print(f"normals: {in_front:.2%} of the corners have one that points to the front")
    problems = []
    if in_front < LEAST_IN_FRONT:
        problems.append(f"only {in_front:.2%} of the normals point to the front")

    pictures = []
    for name, tolerance in NORMAL_TOLERANCE.items():
        path = folder / name
        if name != "church.glb":
            problems += export_alone(works[0], folder, name)
        if not path.exists():
            problems.append(f"there is no {name}")
            continue
        seen = models.read(path)
        offset = path.with_suffix(".offset.json")
        moved_by = models.to_scan(np.array(seen.moved_by))
        if name == "church.obj":
            moved_by = moved_by + json.loads(offset.read_text())["offset"]
        elif offset.exists():
            problems.append(f"{name} has an offset file")
        if tuple(moved_by) != SHIFT:
            problems.append(f"{name} belongs at {moved_by}, not at {SHIFT}")
        if not np.array_equal(models.to_scan(seen.positions).astype(np.float32), corners):
            problems.append(f"{name} does not have the triangles of the textured mesh")
            continue
        assert seen.uvs is not None and seen.normals is not None and seen.image is not None
        uvs_off = np.abs(seen.uvs - uvs).max()
        normals_off = np.abs(models.to_scan(seen.normals) - smooth[triangles]).max()
        length_off = np.abs(np.linalg.norm(seen.normals, axis=2) - 1).max()
        print(
            f"{name}: {path.stat().st_size / 1e6:.1f} MB, {len(seen.positions):,} triangles in "
            f"place, UVs {uvs_off:.1e} off at most, normals {normals_off:.1e}, their length "
            f"{length_off:.1e}"
        )
        if uvs_off > UV_TOLERANCE or max(normals_off, length_off) > tolerance:
            problems.append(f"{name} has wrong UVs or normals")
        pictures.append(seen.image)
    if len(set(pictures)) != 1:
        return [*problems, "the models do not have the same image"]

    (folder / "seen.jpg").write_bytes(pictures[0])
    found = np.asarray(o3d.io.read_image(folder / "seen.jpg"))
    colours = np.asarray(o3d.io.read_image(textured.path.with_name("colour.png")))
    if found.shape != colours.shape:
        return [*problems, f"the JPEG has the shape {found.shape}"]
    off = np.mean(
        [np.abs(a.astype(np.int16) - b).mean() for a, b in zip(found, colours, strict=True)]
    )
    print(f"JPEG: {len(pictures[0]) / 1e6:.1f} MB, {off:.1f} of 255 off on average")
    if off > JPEG_TOLERANCE:
        problems.append("the JPEG does not look like the image of the textured mesh")
    try:
        gltf.assert_valid(folder / "church.glb")
        print("gltf_validator: no error and no warning")
    except AssertionError as error:
        problems.append(str(error))
    return problems


def export_alone(work: Path, folder: Path, name: str) -> list[str]:
    """Run only the export stage, measure it, and move the model next to the other ones."""
    command = subprocess.Popen(
        [sys.executable, "-c", EXPORT_ALONE, work, name],
        process_group=0,
    )
    stages = Stages(command.pid)
    stages.begin(Stage.EXPORT)
    code = command.wait()
    stages.end()
    if code != 0:
        return [f"export to {name} ended with {code}"]
    for file in (work / "model").iterdir():
        file.rename(folder / file.name)
    (work / "model").rmdir()
    return check_limits(stages, Stage.EXPORT, f"export to {name}")


def memory(process: int) -> int:
    """The memory of one process in bytes. What several share is divided between them."""
    try:
        for line in Path(f"/proc/{process}/smaps_rollup").read_text().splitlines():
            if line.startswith("Pss:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass  # it has just ended
    return 0


def compare_with_open3d(scan: Path, folder: Path) -> list[str]:
    """Average the first points of the scan with Open3D as well, in the same cubes."""
    import open3d as o3d

    header = ply.read_header(scan)
    part = folder / "part.ply"
    with scan.open("rb") as whole, part.open("wb") as file:
        for line in islice(whole, header.lines + COMPARED_POINTS):
            is_count = line.startswith(b"element vertex")
            file.write(b"element vertex %d\n" % COMPARED_POINTS if is_count else line)
    clouds = ingest.run(part, None, None, folder)

    points = o3d.io.read_point_cloud(part)
    positions = np.asarray(points.points)
    assert len(positions) == COMPARED_POINTS
    low, high = positions.min(axis=0), positions.max(axis=0)
    problems = []
    for cloud, divisions in zip(clouds, (4000, 8000), strict=True):
        assert cloud is not None
        edge = (high - low).max() / divisions
        theirs, _, _ = points.voxel_down_sample_and_trace(edge, low, high + edge)
        ours = cloud.read()
        ours.translate(cloud.shift)
        # Every point has a partner in the other cloud, both ways.
        distances = [
            np.asarray(a.compute_point_cloud_distance(b)).max()
            for a, b in ((ours, theirs), (theirs, ours))
        ]
        summary = f"{len(ours.points):,} points, {max(distances) * 1000:.6f} mm apart at most"
        wrong = len(ours.points) != len(theirs.points) or max(distances) > POSITION_TOLERANCE
        if ours.has_colors():
            tree = o3d.geometry.KDTreeFlann(theirs)
            partners = [tree.search_knn_vector_3d(point, 1)[1][0] for point in ours.points]
            difference = np.asarray(ours.colors) - np.asarray(theirs.colors)[partners]
            most = np.abs(difference).max() * 255
            summary += f", colours {most:.3f} of 255"
            wrong |= bool(most > COLOUR_TOLERANCE)
        print(f"Against Open3D at 1/{divisions}: {summary}")
        if wrong:
            problems.append(
                f"{cloud.path.name} is not what Open3D makes of the same points: "
                f"{len(theirs.points):,} points against {summary}"
            )
    return problems


if __name__ == "__main__":
    sys.exit(main())
