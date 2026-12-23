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

from lidar_to_3d import (
    LidarTo3dError,
    colouring,
    export,
    images,
    interrupts,
    meshing,
    unwrapping,
    workers,
)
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


# These take the place of unwrapping.xatlas_alone.


def hang(*_) -> None:
    while True:
        time.sleep(1)


def crash(*_) -> None:
    os.abort()


def have_a_bug(*_) -> None:
    raise ZeroDivisionError("a bug")


def let_xatlas_raise(path: Path, size: int) -> unwrapping.Unwrapped:
    import xatlas

    class Atlas:
        def add_mesh(self, *_) -> None:
            raise RuntimeError("no such chart")

    setattr(xatlas, "Atlas", Atlas)  # noqa: B010
    return unwrapping.xatlas_alone(path, size)


def let_xatlas_return_nothing_usable(path: Path, size: int) -> unwrapping.Unwrapped:
    lay_out = unwrapping._lay_out

    def without_every_tenth(*arguments):
        layout = lay_out(*arguments)
        layout.uvs[::10] = np.nan
        return layout

    unwrapping._lay_out = without_every_tenth
    return unwrapping.xatlas_alone(path, size)


# This takes the place of colouring.build.


def build_on_a_full_disk(*arguments) -> float:
    textured = arguments[-1]
    textured.path.symlink_to("/dev/full")
    return colouring.build(*arguments)


# This takes the place of export.build.


def compress_without_end(_surface, _moved_by, model: export.Model) -> None:
    """Python stands still during each of the calls."""
    noise = np.random.default_rng(0).integers(0, 256, (8192, 8192, 3), dtype=np.uint8)
    print("compressing", flush=True)
    while True:
        images.write(model.path.with_suffix(".jpg"), noise)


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
