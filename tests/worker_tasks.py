"""Functions for test_workers.py. Run as a script, it keeps the processes busy.

They need a module of their own, because every process imports it again.
"""

import os
import signal
import sys
import time

from lidar_to_3d import LidarTo3dError, interrupts, workers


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


if __name__ == "__main__":
    print("started", flush=True)
    with interrupts.once():
        try:
            with workers.pool() as pool:
                for _ in pool.map(nap, range(2_000)):
                    pass
        except KeyboardInterrupt:
            interrupts.ignore_until_exit()
            sys.exit(130)
