import multiprocessing
import os
import signal
import subprocess
import time
from collections.abc import Iterator

import processes
import pytest
import worker_tasks

from lidar_to_3d import LidarTo3dError, workers


@pytest.fixture(autouse=True)
def no_endless_wait() -> Iterator[None]:
    """Fail a test that hangs."""

    def give_up(*_):
        raise TimeoutError("the processes did not finish")

    before = signal.signal(signal.SIGALRM, give_up)
    signal.alarm(30)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, before)


def test_results_come_in_the_order_of_the_tasks() -> None:
    with workers.pool() as pool:
        assert list(pool.map(worker_tasks.slow_when_early, range(20))) == [
            number * number for number in range(20)
        ]
        # The same processes serve several rounds.
        assert list(pool.map(worker_tasks.slow_when_early, [3, 2])) == [9, 4]

    assert multiprocessing.active_children() == []


def test_several_tasks_run_in_other_processes() -> None:
    with workers.pool() as pool:
        assert os.getpid() not in list(pool.map(worker_tasks.process_id, range(4)))


def test_a_single_task_runs_in_this_process() -> None:
    with workers.pool() as pool:
        assert list(pool.map(worker_tasks.process_id, [0])) == [os.getpid()]
        assert multiprocessing.active_children() == []


def test_no_tasks_give_no_results() -> None:
    with workers.pool() as pool:
        assert list(pool.map(worker_tasks.process_id, [])) == []


def test_the_first_error_in_order_arrives_as_it_is() -> None:
    received = []

    with pytest.raises(LidarTo3dError) as failure, workers.pool() as pool:
        for result in pool.map(worker_tasks.fail_when_odd, range(8)):
            received.append(result)

    assert type(failure.value) is LidarTo3dError
    assert str(failure.value) == "task 1 is odd"
    assert received == [0]
    assert multiprocessing.active_children() == []


def test_a_process_that_is_killed_is_an_error() -> None:
    start = time.monotonic()

    with pytest.raises(LidarTo3dError, match="memory"), workers.pool() as pool:
        list(pool.map(worker_tasks.end_itself, range(50)))

    assert time.monotonic() - start < 10
    assert multiprocessing.active_children() == []


def test_ctrl_c_is_as_before_when_the_pool_is_gone() -> None:
    before = signal.getsignal(signal.SIGINT)

    with workers.pool() as pool:
        list(pool.map(worker_tasks.process_id, [0]))

    assert signal.getsignal(signal.SIGINT) is before


def test_ctrl_c_during_the_last_task_is_not_lost() -> None:
    with pytest.raises(KeyboardInterrupt), workers.pool():
        os.kill(os.getpid(), signal.SIGINT)


def start_busy_processes() -> subprocess.Popen[str]:
    command = processes.start_python("worker_tasks.py")
    assert command.stdout is not None
    assert command.stdout.readline() == "started\n"
    return command


@pytest.mark.parametrize(
    ("delay", "times"), [*((tenth / 10, 1) for tenth in range(1, 11)), (0.2, 2), (0.7, 2)]
)
def test_ctrl_c_ends_every_process_without_a_traceback(delay: float, times: int) -> None:
    command = start_busy_processes()
    time.sleep(delay)

    for _ in range(times):
        os.killpg(command.pid, signal.SIGINT)
        time.sleep(0.05)
    _, errors = command.communicate(timeout=20)

    assert command.returncode == 130
    assert errors == ""
    assert processes.wait_until_empty(command.pid, 1)


@pytest.mark.parametrize("delay", [0.1, 1])
def test_the_processes_end_when_the_command_is_killed(delay: float) -> None:
    command = start_busy_processes()
    time.sleep(delay)

    command.kill()
    command.wait()

    assert processes.wait_until_empty(command.pid, 5)
