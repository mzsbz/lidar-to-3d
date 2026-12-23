import multiprocessing
import os
import signal
import subprocess
import tempfile
import time
import traceback
from collections.abc import Iterator
from pathlib import Path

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


def test_alone_returns_the_result_of_another_process() -> None:
    assert workers.alone(worker_tasks.add, 3, second=4) == 7
    assert workers.alone(worker_tasks.process_id, 0) != os.getpid()
    assert multiprocessing.active_children() == []


def test_alone_raises_an_error_for_the_user_as_it_is() -> None:
    with pytest.raises(LidarTo3dError) as failure:
        workers.alone(worker_tasks.fail, LidarTo3dError("the roof fell in"))

    assert type(failure.value) is LidarTo3dError
    assert str(failure.value) == "the roof fell in"
    assert multiprocessing.active_children() == []


def test_alone_raises_a_bug_with_its_place() -> None:
    with pytest.raises(ZeroDivisionError) as failure:
        workers.alone(worker_tasks.fail, ZeroDivisionError("a bug"))

    shown = "".join(traceback.format_exception(failure.value))
    assert "worker_tasks.py" in shown
    assert "raise error" in shown


def test_alone_shows_what_python_prints_and_nothing_else(capfd) -> None:
    workers.alone(worker_tasks.print_and_write_past_python)

    assert capfd.readouterr() == ("printed", "")


@pytest.mark.parametrize(
    ("function", "argument"),
    [(worker_tasks.end_itself, 3), (worker_tasks.fail, MemoryError())],
    ids=["killed", "MemoryError"],
)
def test_alone_explains_that_the_memory_ran_out(function, argument) -> None:
    with pytest.raises(LidarTo3dError, match="memory ran out"):
        workers.alone(function, argument)

    assert multiprocessing.active_children() == []


def test_alone_shows_the_last_lines_of_a_library_that_aborts(capfd) -> None:
    with pytest.raises(LidarTo3dError) as failure:
        workers.alone(worker_tasks.abort, 30)

    message, *lines = str(failure.value).splitlines()
    assert "SIGABRT" in message
    assert "try again" in message
    assert lines == [f"line {number} of the library" for number in range(10, 30)]
    assert capfd.readouterr() == ("", "")


def test_alone_explains_a_process_that_leaves_without_a_result() -> None:
    with pytest.raises(LidarTo3dError, match=r"exit code 5.*printed nothing"):
        workers.alone(worker_tasks.leave, 5)


def test_alone_leaves_no_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    workers.alone(worker_tasks.add, 1, 2)
    with pytest.raises(LidarTo3dError):
        workers.alone(worker_tasks.abort, 1)

    assert list(tmp_path.iterdir()) == []


def test_a_result_within_the_limit_comes_back() -> None:
    assert workers.alone_within(20, worker_tasks.add, 3, second=4) == 7
    with pytest.raises(LidarTo3dError, match="task 1 is odd"):
        workers.alone_within(20, worker_tasks.fail_when_odd, 1)

    assert multiprocessing.active_children() == []


def test_a_library_that_computes_past_the_limit_is_ended(capfd) -> None:
    start = time.monotonic()

    with pytest.raises(workers.TookTooLongError, match="within 2 s") as failure:
        workers.alone_within(2, worker_tasks.compute_without_end)

    assert 2 <= time.monotonic() - start < 3
    assert isinstance(failure.value, LidarTo3dError)
    assert multiprocessing.active_children() == []
    assert capfd.readouterr() == ("computing\n", "")


def test_ctrl_c_is_as_before_after_alone() -> None:
    before = signal.getsignal(signal.SIGINT)

    workers.alone(worker_tasks.add, 1, 2)

    assert signal.getsignal(signal.SIGINT) is before
    assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == set()


def start(work: str, wait_for: str) -> subprocess.Popen[str]:
    command = processes.start_python("worker_tasks.py", work)
    processes.wait_for_line(command, wait_for)
    return command


@pytest.mark.parametrize(
    ("delay", "times"), [*((tenth / 10, 1) for tenth in range(1, 11)), (0.2, 2), (0.7, 2)]
)
def test_ctrl_c_ends_every_process_without_a_traceback(delay: float, times: int) -> None:
    command = start("nap", "started")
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
    command = start("nap", "started")
    time.sleep(delay)

    command.kill()
    command.wait()

    assert processes.wait_until_empty(command.pid, 5)


# In the tests below the function never ends by itself, and one call of Open3D takes many
# times longer than what is allowed here. So they do not depend on when the signal comes.
@pytest.mark.parametrize(("work", "times"), [("alone", 1), ("alone", 3), ("within", 1)])
def test_ctrl_c_ends_alone_while_a_library_computes(work: str, times: int) -> None:
    command = start(work, "computing")

    interrupt(command, times)


@pytest.mark.parametrize("delay", [tenth / 10 for tenth in range(10)])
def test_ctrl_c_ends_alone_at_any_moment(delay: float) -> None:
    command = start("alone", "started")
    time.sleep(delay)

    interrupt(command, times=1)


def interrupt(command: subprocess.Popen[str], times: int) -> None:
    """Press Ctrl-C and check that everything ends within two seconds and without a word."""
    end = time.monotonic() + 2
    for _ in range(times):
        os.killpg(command.pid, signal.SIGINT)
        time.sleep(0.03)
    _, errors = command.communicate(timeout=20)

    assert processes.wait_until_empty(command.pid, end - time.monotonic())
    assert command.returncode == 130
    assert errors == ""


@pytest.mark.parametrize("work", ["alone", "within", "pool"])
def test_a_computing_process_ends_when_the_command_is_killed(work: str) -> None:
    command = start(work, "computing")

    command.kill()
    command.wait()

    assert processes.wait_until_empty(command.pid, 2)
