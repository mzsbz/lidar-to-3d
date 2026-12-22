"""LiDAR point clouds to textured meshes."""

from collections.abc import Iterator
from contextlib import contextmanager


class LidarTo3dError(Exception):
    """A failure whose message tells the user what went wrong."""


class InputError(LidarTo3dError):
    """The user's input was refused before any work started."""


class StageNotBuiltError(Exception):
    """Raised by a stage that does nothing yet. Goes away with the last such stage."""


@contextmanager
def explained(failure: str) -> Iterator[None]:
    """Turn an error of the operating system into a message: `failure`, then the reason."""
    try:
        yield
    except OSError as error:
        raise LidarTo3dError(f"{failure}: {error.strerror or error}") from error
