"""Ingest: from the scan to the working cloud and the colour cloud."""

import math
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from decimal import ROUND_CEILING
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, ClassVar, Self

import numpy as np

from lidar_to_3d import InputError, LidarTo3dError, explained, messages, ply, workers

if TYPE_CHECKING:
    import open3d as o3d

type Position = tuple[float, float, float]

POINTS_PER_BUCKET = 500_000

# How many cubes fit along the longest side of the used points.
_DEFAULT_CUBES = 4_000
_MOST_CUBES = 1_000_000

_AXES = ("x", "y", "z")
_CHANNELS = ("red", "green", "blue")
_COLOUR_TYPES = (np.uint8, np.uint16)
# The share of points without a colour from which on the run mentions them.
_WORTH_A_REMARK = 1 / 1000

_POSITION_FIELDS = [(name, "<f4") for name in _AXES]
_COLOUR_FIELDS = [(name, "u1") for name in _CHANNELS]
_PLY_TYPES = {"<f4": "float", "u1": "uchar"}


@dataclass(frozen=True)
class WorkingCloud:
    """The scan thinned to the detail the mesh needs, cropped. It has no colours.

    A stored position plus the shift is the position in the scan. The detail is the width in
    metres of the cubes whose points became one.
    """

    path: Path
    NAME: ClassVar = "working-cloud.ply"

    @classmethod
    def at(cls, work: Path) -> Self:
        return cls(work / cls.NAME)

    @classmethod
    def write(cls, work: Path, points: np.ndarray, shift: Position, detail: float) -> Self:
        """Write `points`, which already have the shift taken off."""
        if not _is_usable_detail(detail):
            raise ValueError(f"the detail must be a finite number above zero, not {detail}")
        cloud = cls.at(work)
        _write_cloud(cloud.path, points, None, shift, detail)
        return cloud

    @property
    def shift(self) -> Position:
        return _read_shift(self.path)

    @property
    def detail(self) -> float:
        return _read_detail(self.path)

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

    def holds(self, positions: np.ndarray) -> np.ndarray:
        """Which of these positions lie in the box, its faces included."""
        return ((positions >= self.minimum) & (positions <= self.maximum)).all(axis=1)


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
    if not _is_usable_detail(detail):
        raise InputError(f"The detail must be a finite number above zero, not {detail}.")


def _is_usable_detail(detail: float) -> bool:
    return math.isfinite(detail) and detail > 0


def run(
    scan: Path, crop: CropBox | None, detail: float | None, work: Path
) -> tuple[WorkingCloud, ColourCloud | None]:
    """Thin the scan. There is no colour cloud when the scan has no colours.

    A point that is exactly black in the scan has no colour. It counts for the shape only.
    """
    header = check_scan(scan)
    with _folder_for_sums(work) as folder, workers.pool() as pool:
        pieces = _find_points(pool, scan, header)
        used, has_colours = _measure(pool, scan, header, crop, pieces)
        grid = _Grid.over(used, _edge(used, detail))
        shift = _shift(used)
        print(f"Detail: {messages.three_digits(grid.edge)} m", flush=True)

        buckets = math.ceil(used.points / POINTS_PER_BUCKET)
        with _Progress("Thinning the scan", len(pieces) + buckets) as progress:
            thin = partial(_thin, scan, header, crop, grid, buckets, folder)
            rows = _rows_by_bucket(progress.follow(pool.map(thin, pieces)), buckets)
            merge = partial(_merge, header, grid, shift)
            merged = list(progress.follow(pool.map(merge, rows)))

    points, colour_points, colours = (np.concatenate(part) for part in zip(*merged, strict=True))
    del merged
    working_cloud = WorkingCloud.write(work, points, shift, grid.edge)
    kept = f"Kept {messages.points(len(points))} for the shape"
    if not has_colours:
        print(f"{kept}.", flush=True)
        return working_cloud, None
    colour_cloud = ColourCloud.write(work, colour_points, colours, shift)
    print(f"{kept} and {len(colour_points):,} for the colours.", flush=True)
    return working_cloud, colour_cloud


def _folder_for_sums(work: Path) -> TemporaryDirectory[str]:
    with explained(f"{work} cannot be written to"):
        return TemporaryDirectory(dir=work, prefix="sums-", ignore_cleanup_errors=True)


def _find_points(pool: workers.Pool, scan: Path, header: ply.Header) -> list[ply.Piece]:
    spans = ply.cut(scan, header)
    count = partial(ply.count, scan, header)
    if header.byte_order is None:
        with _Progress("Counting the points", len(spans)) as progress:
            counts = list(progress.follow(pool.map(count, spans)))
    else:
        counts = [count(span) for span in spans]  # follows from the size of the file
    return ply.pieces(scan, header, spans, counts)


@dataclass(frozen=True)
class _Extent:
    """How many points there are, and their smallest and largest coordinates."""

    points: int
    low: np.ndarray
    high: np.ndarray

    @classmethod
    def of(cls, positions: np.ndarray) -> Self:
        low = positions.min(axis=0, initial=np.inf)
        return cls(len(positions), low, positions.max(axis=0, initial=-np.inf))

    @classmethod
    def around(cls, parts: Iterable[Self]) -> Self:
        points, lows, highs = zip(
            *((part.points, part.low, part.high) for part in parts), strict=True
        )
        return cls(sum(points), np.min(lows, axis=0), np.max(highs, axis=0))

    @property
    def size(self) -> np.ndarray:
        return self.high - self.low


def _measure(
    pool: workers.Pool,
    scan: Path,
    header: ply.Header,
    crop: CropBox | None,
    pieces: list[ply.Piece],
) -> tuple[_Extent, bool]:
    """Say how large the scan is and whether it has colours.

    Returns the extent of the points to use, and whether any of them has a colour.
    """
    with _Progress("Measuring the scan", len(pieces)) as progress:
        measure = partial(_measure_piece, scan, header, crop)
        valid_parts, used_parts, black_parts = zip(
            *progress.follow(pool.map(measure, pieces)), strict=True
        )
    valid, used = _Extent.around(valid_parts), _Extent.around(used_parts)

    if valid.points == 0:
        raise LidarTo3dError(
            f"none of the {messages.points(header.points)} in {scan} has a position of "
            "finite numbers"
        )
    if used.points == 0:
        ranges = (
            f"{low:.3f} to {high:.3f} in {axis}"
            for axis, low, high in zip("XYZ", valid.low, valid.high, strict=True)
        )
        raise LidarTo3dError(
            f"no point lies inside the crop box. The scan reaches from {', '.join(ranges)}. "
            "Choose a box that overlaps it."
        )
    size = " x ".join(f"{side:,.2f}" for side in used.size)
    print(f"The scan has {messages.points(header.points)}. The part used is {size} m.", flush=True)
    if valid.points < header.points:
        skipped = messages.points(header.points - valid.points)
        print(f"Skipped {skipped} whose position is not a finite number.", flush=True)
    if used.points < valid.points:
        outside = messages.points(valid.points - used.points)
        print(f"Outside the box: {outside}. Used: {used.points:,}.", flush=True)

    black = sum(black_parts)
    if _CHANNELS[0] not in header.names:
        print("The scan has no colours.", flush=True)
        return used, False
    if black == used.points:
        print(
            "Every point used is exactly black, so the scan counts as one without colours.",
            flush=True,
        )
        return used, False
    if black >= _WORTH_A_REMARK * used.points:
        print(
            f"Exactly black, which counts as no colour: {messages.points(black)}. Their places "
            "take the colour of the nearest point that has one.",
            flush=True,
        )
    return used, True


def _measure_piece(
    scan: Path, header: ply.Header, crop: CropBox | None, piece: ply.Piece
) -> tuple[_Extent, _Extent, int]:
    """The extent of the valid points, and of those to use, and how many of these are black."""
    positions, colours = ply.read(scan, header, piece)
    valid = _is_valid(positions)
    used = valid if crop is None else valid & crop.holds(positions)
    black = 0 if colours is None else np.count_nonzero(~_has_colour(colours[used]))
    return _Extent.of(positions[valid]), _Extent.of(positions[used]), int(black)


def _is_valid(positions: np.ndarray) -> np.ndarray:
    return np.isfinite(positions).all(axis=1)


def _has_colour(colours: np.ndarray) -> np.ndarray:
    """By the scan's own numbers: a colour in 16 bits can become 0 0 0 in 8 and still be one."""
    return (colours != 0).any(axis=1)


def _edge(used: _Extent, detail: float | None) -> float:
    """The width of the working cloud's cubes."""
    longest = float(used.size.max())
    if detail is not None:
        # Finer cubes would be filled with the rounding errors of single precision. The
        # limit also keeps their numbers within 64 bits.
        if detail < longest / _MOST_CUBES:
            finest = messages.three_digits(longest / _MOST_CUBES, ROUND_CEILING)
            raise LidarTo3dError(
                "the detail is too fine for a scan of this size. "
                f"The finest possible is {finest} m."
            )
        return detail
    # If all points lie in one place, any width gives one cube.
    return longest / _DEFAULT_CUBES or 1.0


# Up to here, in metres, single precision holds every whole number, and beyond it no other.
_WHOLE_IN_SINGLE = 2**24


def _shift(used: _Extent) -> Position:
    """The middle in X and Y and the lowest point in Z, in whole metres.

    Many programs keep the place of a model in single precision, so it must hold the shift.
    """
    x, y, _ = used.low / 2 + used.high / 2
    shift = np.array([x, y, used.low[2]])
    if np.abs(shift).max() > np.finfo(np.float32).max:
        raise LidarTo3dError("the scan lies too far from zero for a model. Move it closer.")
    is_far = np.abs(shift) > _WHOLE_IN_SINGLE
    x, y, z = np.where(is_far, shift.astype(np.float32), np.rint(shift)) + 0.0
    return float(x), float(y), float(z)


@dataclass(frozen=True)
class _Grid:
    """The cubes of the working cloud, each made of eight fine ones for the colour cloud.

    A fine cube has the number of its coarse cube times 8, plus which of the eight it is.
    """

    low: np.ndarray
    edge: float
    cubes: np.ndarray  # how many coarse ones there are along each axis

    @classmethod
    def over(cls, used: _Extent, edge: float) -> Self:
        return cls(used.low, edge, (_fine(used.size, edge) >> 1) + 1)

    def place(self, positions: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The number of each point's fine cube, and its position in its coarse cube."""
        offsets = positions - self.low
        fine = _fine(offsets, self.edge)
        coarse = fine >> 1
        _, ny, nz = self.cubes
        numbers = (coarse[:, 0] * ny + coarse[:, 1]) * nz + coarse[:, 2]
        eighths = (fine & 1) @ np.array([4, 2, 1])
        return numbers * 8 + eighths, offsets - coarse * self.edge

    def corners(self, numbers: np.ndarray) -> np.ndarray:
        """Where the coarse cubes with these numbers start, seen from the lowest corner."""
        _, ny, nz = self.cubes
        rest, z = np.divmod(numbers, nz)
        x, y = np.divmod(rest, ny)
        return np.column_stack([x, y, z]) * self.edge


def _fine(offsets: np.ndarray, edge: float) -> np.ndarray:
    return np.floor(offsets / (edge / 2)).astype(np.int64)


# The rows of one bucket in one file: the file, the first row and the number of rows.
type _Rows = tuple[Path, int, int]


def _row(header: ply.Header) -> np.dtype:
    """A cube with the sums of its points: x, y, z, the colours if any, and the count.

    A cube that has points with a colour and points without has two rows.
    """
    width = 7 if _CHANNELS[0] in header.names else 4
    return np.dtype([("cube", np.int64), ("has_colour", bool), ("sums", np.float64, (width,))])


def _thin(
    scan: Path,
    header: ply.Header,
    crop: CropBox | None,
    grid: _Grid,
    buckets: int,
    folder: str,
    piece: ply.Piece,
) -> tuple[Path, np.ndarray]:
    """Write the sums of each fine cube, sorted by bucket.

    Returns the file and where each bucket starts in it, followed by the number of rows.
    """
    positions, colours = ply.read(scan, header, piece)
    chosen = _is_valid(positions)
    if crop is not None:
        chosen &= crop.holds(positions)
    cubes, inside = grid.place(positions[chosen])
    # Summed from the corner of the coarse cube, the numbers stay small and exact.
    parts = [inside, np.ones((len(inside), 1))]
    has_colour = np.zeros(len(inside), dtype=bool)
    if colours is not None:
        parts.insert(1, colours[chosen])
        has_colour = _has_colour(colours[chosen])
    sums = np.concatenate(parts, axis=1)
    rows = np.concatenate(
        [
            _rows(header, kind, *_add_up(cubes[has_colour == kind], sums[has_colour == kind]))
            for kind in (True, False)
        ]
    )

    bucket = _bucket(rows["cube"], buckets)
    order = np.argsort(bucket, kind="stable")
    path = Path(folder) / str(piece.first)
    with explained(f"{path} could not be written"), path.open("wb") as file:
        file.write(rows[order])
    return path, np.searchsorted(bucket[order], np.arange(buckets + 1))


def _rows(header: ply.Header, has_colour: bool, cubes: np.ndarray, sums: np.ndarray) -> np.ndarray:
    rows = np.empty(len(cubes), dtype=_row(header))
    rows["cube"], rows["has_colour"], rows["sums"] = cubes, has_colour, sums
    return rows


def _add_up(cubes: np.ndarray, sums: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """One row for each cube, with the sum of its rows. Sorted by cube."""
    if len(cubes) == 0:
        return cubes, sums
    order = np.argsort(cubes, kind="stable")
    cubes = cubes[order]
    starts = np.flatnonzero(np.concatenate([[True], cubes[1:] != cubes[:-1]]))
    return cubes[starts], np.add.reduceat(sums[order], starts, axis=0)


def _bucket(cubes: np.ndarray, buckets: int) -> np.ndarray:
    """The bucket of each fine cube. The eight of a coarse cube share one."""
    # Multiplying spreads neighbours: a remainder would put a whole floor into one bucket.
    spread = (cubes >> 3).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
    upper = np.uint64(32)
    return ((spread >> upper) * np.uint64(buckets) >> upper).astype(np.int64)


def _rows_by_bucket(files: Iterable[tuple[Path, np.ndarray]], buckets: int) -> list[list[_Rows]]:
    result: list[list[_Rows]] = [[] for _ in range(buckets)]
    for path, starts in files:
        for bucket in np.flatnonzero(np.diff(starts)).tolist():
            start, end = starts[bucket : bucket + 2].tolist()
            result[bucket].append((path, start, end - start))
    return result


def _merge(
    header: ply.Header, grid: _Grid, shift: Position, parts: list[_Rows]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The averages of one bucket: positions for the shape, and positions and 8-bit colours.

    The last two are only of points that have a colour. Without any they are empty.
    """
    row = _row(header)
    rows = np.concatenate([_read_rows(row, *part) for part in parts] or [np.empty(0, row)])
    has_colour = rows["has_colour"]
    cubes, sums = _add_up(rows["cube"][has_colour], rows["sums"][has_colour])
    coarse, coarse_sums = _add_up(
        np.concatenate([cubes, rows["cube"][~has_colour]]) >> 3,
        np.concatenate([sums, rows["sums"][~has_colour]]),
    )
    origin = grid.low - shift

    def average(numbers: np.ndarray, sums: np.ndarray) -> np.ndarray:
        inside = sums[:, :3] / sums[:, -1:]
        return (origin + grid.corners(numbers) + inside).astype(np.float32)

    points = average(coarse, coarse_sums)
    if _CHANNELS[0] not in header.names:
        nothing = np.empty((0, 3))
        return points, nothing.astype(np.float32), nothing.astype(np.uint8)
    brightest = np.array(
        [np.iinfo(header.properties[header.names.index(name)].number).max for name in _CHANNELS]
    )
    colours = np.rint(sums[:, 3:6] * 255 / (sums[:, -1:] * brightest)).astype(np.uint8)
    return points, average(cubes >> 3, sums), colours


def _read_rows(row: np.dtype, path: Path, start: int, count: int) -> np.ndarray:
    with explained(f"{path} could not be read"), path.open("rb") as file:
        file.seek(start * row.itemsize)
        return np.frombuffer(file.read(count * row.itemsize), dtype=row)


class _Progress:
    """Prints a percentage: in place in a terminal, otherwise a line for every tenth."""

    def __init__(self, title: str, steps: int) -> None:
        self._title = title
        self._steps = steps
        self._done = 0
        self._shown = 0
        self._in_place = sys.stdout.isatty()

    def __enter__(self) -> Self:
        if self._in_place:
            self._print(0)
        return self

    def __exit__(self, *_: object) -> None:
        if self._in_place:
            print(flush=True)

    def follow[Result](self, results: Iterable[Result]) -> Iterator[Result]:
        """Pass the results on, each of them one step."""
        for result in results:
            self._done += 1
            percent = 100 * self._done // self._steps
            if percent // self._interval > self._shown // self._interval:
                self._print(percent if self._in_place else percent // 10 * 10)
            yield result

    @property
    def _interval(self) -> int:
        return 1 if self._in_place else 10

    def _print(self, percent: int) -> None:
        self._shown = percent
        text = f"{self._title}: {percent} %"
        if self._in_place:
            print(f"\r{text}", end="", flush=True)
        else:
            print(text, flush=True)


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


def _read_detail(path: Path) -> float:
    for comment in _read_cloud_header(path).comments:
        match comment.split():
            case ["detail", value]:
                try:
                    detail = float(value)
                except ValueError:
                    break
                if _is_usable_detail(detail):
                    return detail
    raise LidarTo3dError(f"{path} does not say to which detail it was thinned")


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
    path: Path,
    points: np.ndarray,
    colours: np.ndarray | None,
    shift: Position,
    detail: float | None = None,
) -> None:
    """Write a binary PLY with the shift, and the detail if there is one, in comments.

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
        *([] if detail is None else [f"comment detail {float(detail)!r}"]),
        f"element vertex {len(vertices)}",
        *(f"property {_PLY_TYPES[kind]} {name}" for name, kind in fields),
        "end_header",
    ]
    with explained(f"{path} could not be written"), path.open("wb") as file:
        file.write(("\n".join(header) + "\n").encode())
        file.write(vertices)
