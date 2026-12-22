"""Checks ingest on the sample scan: time, memory, point counts and averages.

    uv run python tests/check_sample_scan.py <boa_morte.ply>

Not a test that pytest collects: the scan is 6.76 GB and not in git. It is only read.
Where to get it is in docs/arcs/open/scan-to-model/arc.md. The clouds go to a temporary
folder, about 1 GB, plus 2.2 GB while the command runs.
"""

import subprocess
import sys
import tempfile
import time
from itertools import islice
from pathlib import Path

import numpy as np
import processes

from lidar_to_3d import ingest, ply
from lidar_to_3d.ingest import ColourCloud, WorkingCloud

# A regression is more than this. It is no promise to the user.
MOST_SECONDS = 120
MOST_MEMORY = 6e9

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


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python tests/check_sample_scan.py <boa_morte.ply>", file=sys.stderr)
        return 2
    scan = Path(sys.argv[1])
    with tempfile.TemporaryDirectory(prefix="sample-scan-") as folder:
        problems = check_command(scan, Path(folder)) + compare_with_open3d(scan, Path(folder))
    for problem in problems:
        print(f"FAILED: {problem}")
    print("FAILED" if problems else "Everything is as expected.")
    return 1 if problems else 0


def check_command(scan: Path, folder: Path) -> list[str]:
    """Run the installed command on the whole scan and look at what it leaves."""
    start = time.monotonic()
    command = subprocess.Popen(
        ["lidar-to-3d", scan, "-o", folder / "church.glb", "--keep-work"],
        stderr=subprocess.PIPE,
        text=True,
        process_group=0,
    )
    most_memory = 0
    while command.poll() is None:
        most_memory = max(most_memory, sum(map(memory, processes.running(command.pid))))
        time.sleep(0.1)
    seconds = time.monotonic() - start
    assert command.stderr is not None
    message = command.stderr.read()
    print(message, end="")
    print(f"Time: {seconds:.1f} s. Memory of all processes: {most_memory / 1e9:.2f} GB.")

    problems = []
    if command.returncode != 1 or "meshing stage is not built" not in message:
        problems.append(f"the command did not stop at meshing, but with {command.returncode}")
    if seconds > MOST_SECONDS:
        problems.append(f"it took more than {MOST_SECONDS} s")
    if most_memory > MOST_MEMORY:
        problems.append(f"it used more than {MOST_MEMORY / 1e9:.0f} GB")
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
