"""LiDAR point clouds to textured meshes."""


class LidarTo3dError(Exception):
    """A failure whose message tells the user what went wrong."""


class InputError(LidarTo3dError):
    """The user's input was refused before any work started."""


class StageNotBuiltError(Exception):
    """Raised by a stage that does nothing yet. Goes away with the last such stage."""
