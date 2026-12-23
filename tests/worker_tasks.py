"""Functions for test_workers.py. Run as a script, it runs one of them until it is stopped.

    python worker_tasks.py nap|pool|alone|within

They need a module of their own, because every process imports it again.
"""

import os
import signal
import sys
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from lidar_to_3d import LidarTo3dError, interrupts, meshing, workers
from lidar_to_3d.ingest import WorkingCloud


def slow_when_early(number: int) -> int:
    """Finishes in the opposite order of the tasks."""
    time.sleep(0.2 if number == 0 else 0)
    return number * number


def process_id(_: int) -> int:
    return os.getpid()


def fail_when_odd(number: int) -> int:
    # The later failure comes first.
    time.sleep(0.3 if number == 1 else 0)
    if number % 2:
        raise LidarTo3dError(f"task {number} is odd")
    return number


def end_itself(number: int) -> int:
    if number == 3:
        os.kill(os.getpid(), signal.SIGKILL)
    time.sleep(0.01)
    return number


def nap(_: int) -> None:
    time.sleep(0.05)


def add(first: int, second: int) -> int:
    return first + second


def fail(error: Exception) -> None:
    raise error


def print_and_write_past_python() -> None:
    print("printed", end="")
    os.write(1, b"past Python to 1")
    os.write(2, b"past Python to 2")


def abort(lines: int) -> None:
    for number in range(lines):
        os.write(2, b"line %d of the library\n" % number)
    os.abort()


def leave(exit_code: int) -> None:
    os._exit(exit_code)


def compute_without_end(_: int = 0) -> None:
    """Calls Open3D again and again. Each call takes many seconds, in which Python stands still."""
    import open3d as o3d

    ball = np.random.default_rng(0).normal(size=(200_000, 3))
    ball /= np.linalg.norm(ball, axis=1, keepdims=True)
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(ball))
    cloud.normals = o3d.utility.Vector3dVector(ball)
    print("computing", flush=True)
    while True:
        o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(cloud, depth=9)


def build_with_warnings(cloud: WorkingCloud, work: Path) -> None:
    """Meshing, with both kinds of warnings that Open3D prints on the way."""
    import open3d as o3d

    poisson = meshing._poisson

    def warn_and_go_on(*args):
        os.write(1, b"[WARNING] bad average roots: 3\n")  # as from its copy of PoissonRecon
        assert o3d.io.read_point_cloud(work / "absent.ply").is_empty()  # from Open3D itself
        return poisson(*args)

    meshing._poisson = warn_and_go_on
    meshing.build(cloud, 1_000_000, work)


def nap_in_the_pool() -> None:
    map_in_a_pool(nap, range(2_000))


def compute_in_the_pool() -> None:
    map_in_a_pool(compute_without_end, range(2))


def compute_alone() -> None:
    workers.alone(compute_without_end)


def compute_within_a_limit() -> None:
    workers.alone_within(60, compute_without_end)


def map_in_a_pool(function: Callable[[int], None], tasks: range) -> None:
    with workers.pool() as pool:
        for _ in pool.map(function, tasks):
            pass


if __name__ == "__main__":
    work = {
        "nap": nap_in_the_pool,
        "pool": compute_in_the_pool,
        "alone": compute_alone,
        "within": compute_within_a_limit,
    }
    with interrupts.once():
        try:
            print("started", flush=True)
            work[sys.argv[1]]()
        except KeyboardInterrupt:
            interrupts.ignore_until_exit()
            sys.exit(130)
