"""Images in files, through Open3D, with the failures that it does not report."""

from pathlib import Path

import numpy as np

from lidar_to_3d import LidarTo3dError, explained

JPEG_QUALITY = 90  # of 100

# How a complete file ends.
_ENDS = {".png": b"\0\0\0\0IEND\xaeB`\x82", ".jpg": b"\xff\xd9"}


def write(path: Path, image: np.ndarray) -> None:
    """Write a PNG or a JPEG, as the extension says. The first row of `image` is at the top."""
    import open3d as o3d

    quality = JPEG_QUALITY if path.suffix == ".jpg" else -1  # -1 is Open3D's own choice
    with o3d.utility.VerbosityContextManager(o3d.utility.VerbosityLevel.Error):
        is_written = o3d.io.write_image(path, o3d.geometry.Image(image), quality)
    # The end is looked at as well, so that nothing depends on what Open3D reports.
    if not is_written or not _is_complete(path):
        raise LidarTo3dError(
            f"{path} is incomplete. Most likely no space is left on the disk, so make room and "
            "try again."
        )


def read_png(path: Path) -> np.ndarray:
    """The image, height x width x channels, with its first row at the top."""
    import open3d as o3d

    # Open3D would only log a warning for a file that ends early.
    if _is_complete(path):
        with o3d.utility.VerbosityContextManager(o3d.utility.VerbosityLevel.Error):
            image = np.asarray(o3d.io.read_image(path))
        if image.size > 0:
            return image
    raise LidarTo3dError(f"{path} is damaged: it does not hold a whole image")


def _is_complete(path: Path) -> bool:
    end = _ENDS[path.suffix]
    with explained(f"{path} could not be read"), path.open("rb") as file:
        file.seek(0, 2)
        file.seek(max(0, file.tell() - len(end)))
        return file.read(len(end)) == end
