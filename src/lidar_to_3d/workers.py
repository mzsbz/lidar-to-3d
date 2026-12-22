"""Running one function over many tasks in processes, with Ctrl-C and dead processes handled."""

import os
import signal
import threading
from collections import deque
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import contextmanager
from multiprocessing import get_context, parent_process

from lidar_to_3d import LidarTo3dError, interrupts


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
            # The executor starts its processes while tasks are submitted. They inherit the
            # block, so the Ctrl-C that a terminal sends to all of them reaches only this one.
            mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT})
            try:
                futures = deque(self._executor.submit(function, task) for task in tasks)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, mask)
            while futures:
                yield futures.popleft().result()
        except BrokenProcessPool as error:
            raise LidarTo3dError(
                "the system ended one of the processes, most likely because the memory ran out. "
                "Close other programs and try again."
            ) from error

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


def _end_with_the_command() -> None:
    """Runs first in every process: end it when the command is killed.

    It would wait for its next task forever otherwise.
    """
    command = parent_process()
    assert command is not None

    def watch() -> None:
        command.join()
        os._exit(1)

    threading.Thread(target=watch, daemon=True).start()
