"""Ingest: from the scan to the working cloud and the colour cloud."""

import math
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Self

import numpy as np

from lidar_to_3d import InputError, LidarTo3dError, StageNotBuiltError, explained, ply

if TYPE_CHECKING:
    import open3d as o3d

type Position = tuple[float, float, float]

_AXES = ("x", "y", "z")
_CHANNELS = ("red", "green", "blue")
_COLOUR_TYPES = (np.uint8, np.uint16)

_POSITION_FIELDS = [(name, "<f4") for name in _AXES]
_COLOUR_FIELDS = [(name, "u1") for name in _CHANNELS]
_PLY_TYPES = {"<f4": "float", "u1": "uchar"}


@dataclass(frozen=True)
class WorkingCloud:
    """The scan thinned to the detail the mesh needs, cropped. It has no colours.

    A stored position plus the shift is the position in the scan.
    """

    path: Path
    NAME: ClassVar = "working-cloud.ply"

    @classmethod
    def at(cls, work: Path) -> Self:
        return cls(work / cls.NAME)

    @classmethod
    def write(cls, work: Path, points: np.ndarray, shift: Position) -> Self:
        """Write `points`, which already have the shift taken off."""
        cloud = cls.at(work)
        _write_cloud(cloud.path, points, None, shift)
        return cloud

    @property
    def shift(self) -> Position:
        return _read_shift(self.path)

    def read(self) -> "o3d.geometry.PointCloud":
        return _read_cloud(self.path, _POSITION_FIELDS)


@dataclass(frozen=True)
class ColourCloud:
    """The scan thinned less than the working cloud, cropped, with colours.

    A stored position plus the shift is the position in the scan.
    """

    path: Path
    NAME: ClassVar = "colour-cloud.ply"

    @classmethod
    def at(cls, work: Path) -> Self:
        return cls(work / cls.NAME)

    @classmethod
    def write(cls, work: Path, points: np.ndarray, colours: np.ndarray, shift: Position) -> Self:
        """Write `points`, which already have the shift taken off, and their 8-bit colours."""
        cloud = cls.at(work)
        _write_cloud(cloud.path, points, colours, shift)
        return cloud

    @property
    def shift(self) -> Position:
        return _read_shift(self.path)

    def read(self) -> "o3d.geometry.PointCloud":
        return _read_cloud(self.path, _POSITION_FIELDS + _COLOUR_FIELDS)


@dataclass(frozen=True)
class CropBox:
    """The part of the scan to use, in the scan's own coordinates."""

    minimum: Position
    maximum: Position

    def __post_init__(self) -> None:
        for axis, low, high in zip("XYZ", self.minimum, self.maximum, strict=True):
            for name, value in ((f"{axis}MIN", low), (f"{axis}MAX", high)):
                if not math.isfinite(value):
                    raise InputError(f"The crop box needs finite numbers, but {name} is {value}.")
            if low >= high:
                raise InputError(
                    f"The crop box is empty: {axis}MIN ({low:g}) must be below "
                    f"{axis}MAX ({high:g})."
                )


def check_scan(path: Path) -> ply.Header:
    """Refuse a scan that cannot be used, from the start of the file alone."""
    if path.is_dir():
        raise InputError(f"The scan {path} is a folder. Give the path of a PLY file.")
    if not path.exists():
        raise InputError(f"The scan {path} does not exist. Check the path.")
    try:
        header = ply.read_header(path)
    except OSError as error:
        raise InputError(f"The scan {path} cannot be read: {error.strerror}.") from error
    except ply.HeaderError as error:
        raise InputError(f"The scan {path} cannot be used: {error}.") from error
    problem = _unusable_points(header) or _unusable_colours(header)
    if problem:
        raise InputError(f"The scan {path} cannot be used: {problem}.")
    return header


def _unusable_points(header: ply.Header) -> str | None:
    if header.points < 1 or not set(_AXES) <= set(header.names):
        return "it lists no points with x, y and z"
    if header.elements[0] != "vertex":
        return "its points are not the first element of the file"
    for declared in header.properties:
        if declared.is_list:
            return f"the property '{declared.name}' of its points is a list"
    return None


def _unusable_colours(header: ply.Header) -> str | None:
    channels = [declared for declared in header.properties if declared.name in _CHANNELS]
    if len(channels) not in (0, len(_CHANNELS)):
        return "its points have only some of red, green and blue"
    for channel in channels:
        if channel.number not in _COLOUR_TYPES:
            return (
                f"its colours have the type {channel.type}, "
                "but must be whole numbers in 8 or 16 bits (uchar or ushort)"
            )
    return None


def check_detail(detail: float) -> None:
    """Refuse a detail that no scan could be thinned to."""
    if not math.isfinite(detail) or detail <= 0:
        raise InputError(f"The detail must be a finite number above zero, not {detail}.")


def run(
    scan: Path, crop: CropBox | None, detail: float | None, work: Path
) -> tuple[WorkingCloud, ColourCloud | None]:
    raise StageNotBuiltError


def _read_cloud_header(path: Path) -> ply.Header:
    try:
        return ply.read_header(path)
    except ply.HeaderError as error:
        raise LidarTo3dError(f"{path} is damaged: {error}") from error


def _read_shift(path: Path) -> Position:
    for comment in _read_cloud_header(path).comments:
        match comment.split():
            case ["shift", x, y, z]:
                try:
                    return float(x), float(y), float(z)
                except ValueError:
                    break
    raise LidarTo3dError(f"{path} does not say by how much it is shifted")


def _read_cloud(path: Path, fields: list[tuple[str, str]]) -> "o3d.geometry.PointCloud":
    # Takes about a second, which every process that ingest starts would pay as well.
    import open3d as o3d

    _read_shift(path)
    header = _read_cloud_header(path)
    expected = [name for name, _ in fields]
    if header.names != expected:
        raise LidarTo3dError(
            f"{path} must have the properties {' '.join(expected)}, not {' '.join(header.names)}"
        )
    # Open3D only logs a warning for a damaged file. It returns no points, or for a
    # file that ends early the full number of them, with arbitrary values in the gap.
    if path.stat().st_size != header.size + header.points * np.dtype(fields).itemsize:
        raise LidarTo3dError(f"{path} is damaged: its size does not match its number of points")
    cloud = o3d.io.read_point_cloud(path, format="ply")
    if cloud.is_empty():
        raise LidarTo3dError(f"{path} is damaged: no points could be read from it")
    return cloud


def _write_cloud(
    path: Path, points: np.ndarray, colours: np.ndarray | None, shift: Position
) -> None:
    """Write a binary PLY with the shift in a comment.

    Open3D's own writer stores doubles, twice the size, and cannot add a comment.
    """
    if points.ndim != 2 or points.shape[1] != 3:
        raise ValueError(f"points must be n x 3, not {points.shape}")
    if colours is not None and (colours.shape != points.shape or colours.dtype != np.uint8):
        raise ValueError(
            f"colours must be 8-bit and {points.shape}, not {colours.dtype} and {colours.shape}"
        )
    if len(points) == 0:
        raise LidarTo3dError(f"there are no points to write to {path.name}")

    fields = _POSITION_FIELDS + ([] if colours is None else _COLOUR_FIELDS)
    vertices = np.empty(len(points), dtype=fields)
    with np.errstate(over="ignore"):  # refused below, with a message
        for column, (name, _) in enumerate(_POSITION_FIELDS):
            vertices[name] = points[:, column]
    if not all(np.isfinite(vertices[name]).all() for name, _ in _POSITION_FIELDS):
        raise LidarTo3dError(
            f"{path.name} cannot be written: a position is not a finite number in single precision"
        )
    if colours is not None:
        for column, (name, _) in enumerate(_COLOUR_FIELDS):
            vertices[name] = colours[:, column]

    x, y, z = (float(value) for value in shift)
    header = [
        "ply",
        "format binary_little_endian 1.0",
        f"comment shift {x!r} {y!r} {z!r}",
        f"element vertex {len(vertices)}",
        *(f"property {_PLY_TYPES[kind]} {name}" for name, kind in fields),
        "end_header",
    ]
    with explained(f"{path} could not be written"), path.open("wb") as file:
        file.write(("\n".join(header) + "\n").encode())
        file.write(vertices)
