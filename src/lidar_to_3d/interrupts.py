r"""What Ctrl-C does: it stops a run once, and nothing can interrupt the clean-up after that.

Python's own handler raises `KeyboardInterrupt` for every press, wherever the program is. A
second one would break off the deletion of the working folder, or end the process while it
says what happened or shuts down. SIGTERM and SIGQUIT (Ctrl-\) still end it at any time.
"""

import signal
from collections.abc import Iterator
from contextlib import contextmanager


class _Once:
    """A handler that raises for the first Ctrl-C only."""

    def __init__(self) -> None:
        self.armed = True

    def __call__(self, *_: object) -> None:
        if self.armed:
            self.armed = False
            raise KeyboardInterrupt


class Held:
    """Whether Ctrl-C was pressed since :func:`held` began."""

    def __init__(self) -> None:
        self.pressed = False

    def note(self, *_: object) -> None:
        self.pressed = True

    def check(self) -> None:
        """Raise now if it was pressed. For places where that is safe."""
        if self.pressed:
            raise KeyboardInterrupt


@contextmanager
def once() -> Iterator[None]:
    """Raise `KeyboardInterrupt` for the first Ctrl-C and ignore the ones after it.

    Like everything here, only for the main thread. The handler from before comes back at
    the end, unless :func:`ignore_until_exit` was called.
    """
    before = signal.getsignal(signal.SIGINT)
    if before is signal.SIG_IGN:  # a job in the background, which Ctrl-C is not meant for
        yield
        return
    handler = _Once()
    signal.signal(signal.SIGINT, handler)
    try:
        yield
    finally:
        if signal.getsignal(signal.SIGINT) is handler:
            signal.signal(signal.SIGINT, before)


def disarm() -> None:
    """Ignore Ctrl-C for the rest of :func:`once`: what the run does is decided."""
    handler = signal.getsignal(signal.SIGINT)
    if isinstance(handler, _Once):
        handler.armed = False


def ignore_until_exit() -> None:
    """Ignore Ctrl-C until the process is gone.

    A handler written in Python does not last that long: when the interpreter shuts down, it
    puts the system's own back, which ends the process with the wrong exit code.
    """
    signal.signal(signal.SIGINT, signal.SIG_IGN)


@contextmanager
def held() -> Iterator[Held]:
    """Hold Ctrl-C back while something must not be torn apart. It takes effect at the end."""
    noted = Held()
    before = signal.getsignal(signal.SIGINT)
    if before is signal.SIG_IGN:
        yield noted
        return
    signal.signal(signal.SIGINT, noted.note)
    try:
        yield noted
    finally:
        signal.signal(signal.SIGINT, before)
        if noted.pressed:
            signal.raise_signal(signal.SIGINT)
