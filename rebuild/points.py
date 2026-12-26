"""The scan's points at full detail, in the frame and sorted by place, on disk."""

import os
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property, partial
from pathlib import Path

import numpy as np

from lidar_to_3d import LidarTo3dError, explained, ply, workers
from rebuild import scan
from rebuild.box import Box
from rebuild.building import Frame

# Metres. The cubes start at multiples of it, so that no square of 20 cm is in two of them.
CUBE = 2.0

_POINT = np.dtype([("place", "<f4", 3), ("colour", "u1", 3)])
_GREY = 128  # for a scan without colours
_HALF = 2**20  # cubes on each side of zero


@dataclass(frozen=True)
class Points:
    """The points in a blueprint's folder. Only what is asked for is read."""

    folder: Path

    @property
    def file(self) -> Path:
        return self.folder / "points.bin"

    @property
    def index(self) -> Path:
        """Which cubes there are, and how many points each has, in the order of the file."""
        return self.folder / "points.npz"

    @cached_property
    def _cubes(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The number of each cube along the three axes, its first point, and its points."""
        with explained(f"{self.index} could not be read"), np.load(self.index) as arrays:
            cubes, counts = arrays["cubes"], arrays["counts"]
        return cubes, np.cumsum(counts) - counts, counts

    @cached_property
    def _all(self) -> np.ndarray:
        with explained(f"{self.file} could not be read"):
            return np.memmap(self.file, dtype=_POINT, mode="r")

    @property
    def count(self) -> int:
        return int(self._cubes[2].sum())

    def each_cube(
        self, near: Sequence[Box] | None = None
    ) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """The positions and colours of the points, one cube after the other.

        With `near` only the cubes that touch one of these boxes, each with all of its points.
        """
        _, firsts, counts = self._cubes
        wanted = np.ones(len(firsts), dtype=bool)
        if near is not None:
            wanted = np.any([self._touched(box) for box in near], axis=0)
        for first, count in zip(firsts[wanted], counts[wanted], strict=True):
            yield self._read(first, count)

    def _touched(self, box: Box) -> np.ndarray:
        """Which cubes share a place with a box."""
        cubes = self._cubes[0]
        lower = np.floor(np.array(box.lower) / CUBE)
        return ((cubes >= lower) & (cubes * CUBE < np.array(box.upper))).all(axis=1)

    def in_box(self, box: Box) -> tuple[np.ndarray, np.ndarray]:
        """The positions and colours of the points inside a box."""
        _, firsts, counts = self._cubes
        touched = self._touched(box)
        found = []
        for first, count in zip(firsts[touched], counts[touched], strict=True):
            places, colours = self._read(first, count)
            inside = box.holds(places)
            found.append((places[inside], colours[inside]))
        if not found:
            return np.empty((0, 3), np.float32), np.empty((0, 3), np.uint8)
        places, colours = zip(*found, strict=True)
        return np.concatenate(places), np.concatenate(colours)

    def _read(self, first: int, count: int) -> tuple[np.ndarray, np.ndarray]:
        some = self._all[first : first + count]
        return np.array(some["place"]), np.array(some["colour"])


def write(folder: Path, path: Path, header: ply.Header, frame: Frame) -> Points:
    """Sort every point of the scan that has a finite position. It never holds all of them."""
    result = Points(folder)
    sort = partial(_sort_piece, path, header, frame, folder)
    with workers.pool() as pool:
        sorted_pieces = list(scan.each_piece(pool, sort, path, header))
    keys = np.concatenate([found for _, found, _ in sorted_pieces])
    counts = np.concatenate([count for *_, count in sorted_pieces])
    if not len(keys):
        raise LidarTo3dError(f"none of the points in {path} has a position of finite numbers")
    cubes, cube_of = np.unique(keys, return_inverse=True)
    totals = np.bincount(cube_of, weights=counts).astype(np.int64)
    # Where the next points of each cube belong in the file.
    following = np.cumsum(totals) - totals
    with explained(f"{result.file} could not be written"), result.file.open("wb") as file:
        done = 0
        for piece, piece_keys, _ in sorted_pieces:
            content = memoryview(piece.read_bytes())
            piece.unlink()
            start = 0
            for i in range(done, done + len(piece_keys)):
                size = int(counts[i]) * _POINT.itemsize
                _write_at(file.fileno(), content[start : start + size], int(following[cube_of[i]]))
                following[cube_of[i]] += counts[i]
                start += size
            done += len(piece_keys)
    numbers = np.stack([cubes >> 42, (cubes >> 21) & (2 * _HALF - 1), cubes & (2 * _HALF - 1)], 1)
    with explained(f"{result.index} could not be written"):
        np.savez(result.index, cubes=numbers - _HALF, counts=totals)
    return result


def _write_at(file: int, content: memoryview, point: int) -> None:
    at = point * _POINT.itemsize
    while content:
        written = os.pwrite(file, content, at)
        content, at = content[written:], at + written


def _sort_piece(
    path: Path, header: ply.Header, frame: Frame, folder: Path, piece: ply.Piece
) -> tuple[Path, np.ndarray, np.ndarray]:
    """Runs in a process of its own. Returns the file, its cubes and how many points each has."""
    positions, colours = ply.read(path, header, piece)
    finite = np.isfinite(positions).all(axis=1)
    points = np.empty(np.count_nonzero(finite), dtype=_POINT)
    points["place"] = frame.place(positions[finite])
    points["colour"] = _GREY if colours is None else _in_8_bits(colours[finite], header)
    # From the stored positions, so that rounding puts no point outside its cube.
    cubes = np.floor(points["place"].astype(np.float64) / CUBE).astype(np.int64) + _HALF
    if len(cubes) and (cubes.min() < 0 or cubes.max() >= 2 * _HALF):
        raise LidarTo3dError(f"a point of {path} lies more than 2,000 km from the building")
    keys = cubes[:, 0] << 42 | cubes[:, 1] << 21 | cubes[:, 2]
    order = np.argsort(keys, kind="stable")
    found, counts = np.unique(keys, return_counts=True)
    result = folder / f"piece-{piece.first}.bin"
    with explained(f"{result} could not be written"):
        result.write_bytes(points[order].tobytes())
    return result, found, counts


def _in_8_bits(colours: np.ndarray, header: ply.Header) -> np.ndarray:
    (red,) = [declared for declared in header.properties if declared.name == "red"]
    return colours // (np.iinfo(red.number).max // 255)
