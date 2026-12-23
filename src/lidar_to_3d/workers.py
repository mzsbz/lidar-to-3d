"""Running functions in processes of their own, with Ctrl-C and dead processes handled.

:func:`pool` runs one function over many short tasks. :func:`alone` runs one that can take
long, in a process that can be ended at any moment, and :func:`alone_within` ends it after a
time.
"""

import ctypes
import os
import signal
import sys
import traceback
from collections import deque
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import contextmanager, suppress
from multiprocessing import get_context, parent_process
from multiprocessing.connection import Connection
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import NoReturn

from lidar_to_3d import LidarTo3dError, explained, interrupts

OUT_OF_MEMORY = (
    "the system ended one of the processes, most likely because the memory ran out. "
    "Close other programs and try again."
)

# How much of what a library printed becomes part of a message.
_LINES_SHOWN = 20
_BYTES_READ = 20_000

_PR_SET_PDEATHSIG = 1  # from <linux/prctl.h>


class TookTooLongError(LidarTo3dError):
    """A function did not return within its time."""


class Pool:
    """Made by :func:`pool`. The processes start when there is work for more than one."""

    def __init__(self, ctrl_c: interrupts.Held) -> None:
        self._executor: ProcessPoolExecutor | None = None
        self._ctrl_c = ctrl_c

    def map[Task, Result](
        self, function: Callable[[Task], Result], tasks: Sequence[Task]
    ) -> Iterator[Result]:
        """The results in the order of the tasks. A single task runs in this process.

        An error in a task is raised here; of several, the one of the earliest task.
        """
        if len(tasks) < 2:
            results = map(function, tasks)
        else:
            results = self._map_in_processes(function, tasks)
        for result in results:
            self._ctrl_c.check()
            yield result

    def _map_in_processes[Task, Result](
        self, function: Callable[[Task], Result], tasks: Sequence[Task]
    ) -> Iterator[Result]:
        if self._executor is None:
            # A process that is started by fork would copy the locks of NumPy's threads.
            self._executor = ProcessPoolExecutor(
                os.process_cpu_count(),
                mp_context=get_context("spawn"),
                initializer=_end_with_the_command,
            )
        try:
            # The executor starts its processes while tasks are submitted.
            with ctrl_c_only_here():
                futures = deque(self._executor.submit(function, task) for task in tasks)
            while futures:
                yield futures.popleft().result()
        except BrokenProcessPool as error:
            raise LidarTo3dError(OUT_OF_MEMORY) from error

    def close(self) -> None:
        """Wait for the tasks in progress, drop the others and end the processes."""
        if self._executor is not None:
            self._executor.shutdown(cancel_futures=True)


@contextmanager
def pool() -> Iterator[Pool]:
    """Processes for as long as the context lasts. Only for the main thread.

    In the meantime Ctrl-C is held back, and raised after the task in progress. Raised at
    once, it would tear the executor's own code apart, which can hang or leave processes behind.
    """
    with interrupts.held() as ctrl_c:
        result = Pool(ctrl_c)
        try:
            yield result
        finally:
            result.close()


def alone[**Arguments, Result](
    function: Callable[Arguments, Result], *args: Arguments.args, **kwargs: Arguments.kwargs
) -> Result:
    """Run one function in a process of its own. Only for the main thread.

    Ctrl-C ends the process at once, whatever it is doing. Libraries like Open3D do not let
    Python react before their call returns, so a thread or the function itself could not.

    An error in the function is raised here. What the function prints is shown. What a library
    writes past Python is not, but its last lines are in the message if the process breaks down.
    """
    return alone_within(None, function, *args, **kwargs)


def alone_within[**Arguments, Result](
    seconds: float | None,
    function: Callable[Arguments, Result],
    *args: Arguments.args,
    **kwargs: Arguments.kwargs,
) -> Result:
    """:func:`alone` with a limit, which includes the start of the process.

    After it the process is ended, whatever it is doing, and `TookTooLongError` is raised.
    """
    context = get_context("spawn")
    with explained("no temporary file could be made"):
        log = NamedTemporaryFile(prefix="lidar-to-3d-")  # noqa: SIM115
    with log:
        receiver, sender = context.Pipe(duplex=False)
        process = context.Process(
            target=_run_alone, args=(sender, log.name, function, args, kwargs)
        )
        try:
            # No Ctrl-C between the start and knowing that there is something to end.
            with interrupts.held(), ctrl_c_only_here():
                process.start()
            sender.close()
            if not receiver.poll(seconds):  # the end of the process counts as an answer
                raise TookTooLongError(f"the work did not finish within {seconds:g} s")
            try:
                result, error, trace = receiver.recv()
            except EOFError:
                process.join()
                raise LidarTo3dError(_breakdown(process.exitcode, log.name)) from None
        finally:
            with interrupts.held():
                if process.pid is not None:
                    process.kill()
                    process.join()
                receiver.close()
    if isinstance(error, MemoryError):
        raise LidarTo3dError(OUT_OF_MEMORY) from error
    if error is not None:
        if not isinstance(error, LidarTo3dError):  # a bug, so say where it is
            error.add_note(f"\nIn the process that ran {function.__name__}:\n\n{trace}")
        raise error
    return result


def _run_alone(sender: Connection, log: str, function: Callable, args: tuple, kwargs: dict) -> None:
    """What the process of :func:`alone_within` does."""
    _end_with_the_command()
    _be_ended_first()
    _hide_what_libraries_print(log)
    result = error = trace = None
    try:
        result = function(*args, **kwargs)
    except Exception as raised:
        error, trace = raised, traceback.format_exc()
    sys.stdout.flush()
    sender.send((result, error, trace))


def _hide_what_libraries_print(log: str) -> None:
    """Send what is written past Python to a file. `print` works as before."""
    shown = sys.stdout
    sys.stdout = open(  # noqa: SIM115
        os.dup(shown.fileno()), "w", buffering=1, encoding=shown.encoding, errors=shown.errors
    )
    with open(log, "ab") as file:
        os.dup2(file.fileno(), 1)
        os.dup2(file.fileno(), 2)


def _breakdown(exit_code: int | None, log: str) -> str:
    """Why a process ended without a result."""
    if exit_code == -signal.SIGKILL:
        return OUT_OF_MEMORY
    if exit_code is not None and exit_code < 0:
        cause = f"the signal {signal.Signals(-exit_code).name}"
    else:
        cause = f"the exit code {exit_code}"
    with open(log, "rb") as file:
        file.seek(max(0, os.path.getsize(log) - _BYTES_READ))
        lines = file.read().decode("utf-8", "replace").splitlines()[-_LINES_SHOWN:]
    printed = "\n".join(["It printed:", *lines]) if lines else "It printed nothing."
    return (
        f"the process that did the work broke down with {cause}. "
        f"This can be a rare accident, so try again. {printed}"
    )


@contextmanager
def ctrl_c_only_here() -> Iterator[None]:
    """For starting processes: the Ctrl-C a terminal sends to all of them reaches only this one.

    They inherit the block.
    """
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT})
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)


def _end_with_the_command() -> None:
    """Runs first in every process: let the system end it when the command is killed."""
    command = parent_process()
    assert command is not None and command.pid is not None
    _end_with(command.pid)


def _end_with(parent: int) -> None:
    """Let the system end this process when its parent ends, for whatever reason.

    A thread that waits for the parent's end would not run while a library computes.
    """
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(_PR_SET_PDEATHSIG, signal.SIGKILL) != 0:
        raise OSError(ctypes.get_errno(), "prctl failed")
    if os.getppid() != parent:  # it was killed before the call above
        os._exit(1)


def _be_ended_first() -> None:
    """When the memory runs out, the system should end this process and no other."""
    with suppress(OSError):
        Path("/proc/self/oom_score_adj").write_text("1000")


def become(program: list[str], parent: int) -> NoReturn:
    """Turn this process into another program, which keeps both of the settings above."""
    _end_with(parent)
    _be_ended_first()
    os.execv(program[0], program)
