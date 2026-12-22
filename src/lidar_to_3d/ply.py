"""PLY files: the header, and reading the points of a scan in pieces."""

import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import numpy as np

from lidar_to_3d import LidarTo3dError, explained

PIECE_BYTES = 16 * 2**20

_AXES = ["x", "y", "z"]
_CHANNELS = ["red", "green", "blue"]

type ByteOrder = Literal["<", ">"] | None

# The first word of the format line, and NumPy's sign for the byte order.
_ENCODINGS: dict[str, ByteOrder] = {
    "ascii": None,
    "binary_little_endian": "<",
    "binary_big_endian": ">",
}
_HEADER_LIMIT = 1_000_000  # bytes

# Every number type has two names. The values are NumPy's.
_TYPES = {
    **{"char": "i1", "uchar": "u1", "short": "i2", "ushort": "u2"},
    **{"int": "i4", "uint": "u4", "float": "f4", "double": "f8"},
    **{"int8": "i1", "uint8": "u1", "int16": "i2", "uint16": "u2"},
    **{"int32": "i4", "uint32": "u4", "float32": "f4", "float64": "f8"},
}


# From one byte of a file up to, but not including, another.
type Span = tuple[int, int]


class HeaderError(Exception):
    """What is wrong with a PLY header, worded to follow a colon."""


@dataclass(frozen=True)
class Property:
    """One value of a point. The type is a PLY name, or `list`."""

    name: str
    type: str

    @property
    def is_list(self) -> bool:
        return self.type == "list"

    @property
    def number(self) -> np.dtype:
        """The number type, in this machine's byte order."""
        return np.dtype(_TYPES[self.type])


@dataclass
class Header:
    size: int = 0  # bytes, up to and including the line `end_header`
    lines: int = 0  # the same in lines
    byte_order: ByteOrder = None  # None for ASCII
    elements: list[str] = field(default_factory=list)
    points: int = 0
    properties: list[Property] = field(default_factory=list)  # of a point
    comments: list[str] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        """The names of a point's properties."""
        return [declared.name for declared in self.properties]

    @property
    def point(self) -> np.dtype:
        """One point in a binary file."""
        order = self.byte_order or "="
        return np.dtype([(p.name, p.number.newbyteorder(order)) for p in self.properties])


def read_header(path: Path) -> Header:
    with path.open("rb") as file:
        start = file.read(_HEADER_LIMIT)
    # The last piece is dropped: it is not a whole line.
    first, *lines = start.split(b"\n")[:-1] or [b""]
    if first.strip() != b"ply":
        raise HeaderError("it is not a PLY file")

    header = Header(size=len(first) + 1, lines=1)
    formats = 0
    for raw_line in lines:
        header.size += len(raw_line) + 1
        header.lines += 1
        line = raw_line.decode("utf-8", "replace").strip()
        match line.split():
            case ["end_header"]:
                if formats != 1:
                    raise HeaderError("its header is broken, it needs exactly one format line")
                return header
            case ["format", encoding, "1.0"] if encoding in _ENCODINGS:
                header.byte_order = _ENCODINGS[encoding]
                formats += 1
            case ["comment", *rest]:
                header.comments.append(" ".join(rest))
            case ["obj_info", *_]:
                pass
            case ["element", element, count] if (
                count.isdecimal() and element not in header.elements
            ):
                header.elements.append(element)
                if element == "vertex":
                    header.points = int(count)
            case ["property", kind, *rest] if rest and header.elements:
                if header.elements[-1] == "vertex":
                    _add_property(header, kind, rest)
            case _:
                raise HeaderError(f"its header is broken at the line '{line[:80]}'")
    raise HeaderError("its header never ends")


def _add_property(header: Header, kind: str, rest: list[str]) -> None:
    name = rest[-1]
    if kind != "list" and kind not in _TYPES:
        raise HeaderError(f"its header has the unknown type '{kind}' for the property '{name}'")
    if name in header.names:
        raise HeaderError(f"its header lists the property '{name}' of a point twice")
    header.properties.append(Property(name, kind))


@dataclass(frozen=True)
class Piece:
    """A part of the file that holds whole points."""

    start: int  # bytes
    end: int
    first: int  # how many points come before it
    points: int


def cut(path: Path, header: Header) -> list[Span]:
    """Divide what follows the header, at line ends in ASCII and between points in binary."""
    with explained(f"{path} could not be read"):
        size = path.stat().st_size
        if header.byte_order is not None:
            point = header.point.itemsize
            size = min(size, header.size + header.points * point)
            step = max(1, PIECE_BYTES // point) * point
            starts = [*range(header.size, size, step)]
        else:
            starts = [header.size] if header.size < size else []
            with path.open("rb") as file:
                while starts and starts[-1] + PIECE_BYTES < size:
                    file.seek(starts[-1] + PIECE_BYTES)
                    file.readline()
                    if file.tell() >= size:
                        break
                    starts.append(file.tell())
    return list(zip(starts, [*starts[1:], size], strict=False))


def count(path: Path, header: Header, span: Span) -> int:
    """The number of points in a part of a binary file, or of lines in one of an ASCII file."""
    if header.byte_order is not None:
        return (span[1] - span[0]) // header.point.itemsize
    content = _content(path, *span)
    return content.count(b"\n") + (not content.endswith(b"\n"))


def pieces(path: Path, header: Header, spans: list[Span], counts: list[int]) -> list[Piece]:
    """The parts that hold points, for :func:`read`. Raises when points are missing."""
    result = []
    first = 0
    for (start, end), found in zip(spans, counts, strict=True):
        points = min(found, header.points - first)
        if points > 0:
            result.append(Piece(start, end, first, points))
            first += points
    if first < header.points:
        raise LidarTo3dError(
            f"{path} ends too early: {header.points - first:,} of {header.points:,} points are "
            "missing. Copy or export the scan again."
        )
    return result


def read(path: Path, header: Header, piece: Piece) -> tuple[np.ndarray, np.ndarray | None]:
    """The positions of the points in a piece and, if they have any, their colours.

    Both are n x 3 doubles. The colours are in the scan's own unit.
    """
    content = _content(path, piece.start, piece.end)
    if header.byte_order is None:
        rows = _rows(path, header, piece, content)
        values = dict(zip(header.names, rows.T, strict=True))
    else:
        point = header.point
        if len(content) < piece.points * point.itemsize:
            raise LidarTo3dError(f"{path} became shorter while it was read")
        points = np.frombuffer(content, dtype=point, count=piece.points)
        values = {name: points[name] for name in _AXES + _CHANNELS if name in header.names}

    def table(names: list[str]) -> np.ndarray:
        return np.column_stack([values[name].astype(np.float64) for name in names])

    return table(_AXES), table(_CHANNELS) if _CHANNELS[0] in values else None


def _content(path: Path, start: int, end: int) -> bytes:
    with explained(f"{path} could not be read"), path.open("rb") as file:
        file.seek(start)
        return file.read(end - start)


def _rows(path: Path, header: Header, piece: Piece, content: bytes) -> np.ndarray:
    lines = content.split(b"\n")[: piece.points]
    rows = _parse(header, lines)
    if rows is not None:
        return rows
    # Find the first line that cannot be read: all before `good` can, one before `bad` cannot.
    good, bad = 0, len(lines)
    while bad - good > 1:
        middle = (good + bad) // 2
        if _parse(header, lines[good:middle]) is None:
            bad = middle
        else:
            good = middle
    line = lines[good].decode("utf-8", "replace").strip()
    shown = line if len(line) <= 80 else line[:80] + "…"
    raise LidarTo3dError(
        f"line {header.lines + piece.first + good + 1} of {path} cannot be read: '{shown}'. "
        f"{_fault(header, line)}. Copy or export the scan again."
    )


def _parse(header: Header, lines: list[bytes]) -> np.ndarray | None:
    """The numbers in these lines, one row for each, or None if a line is damaged."""
    with warnings.catch_warnings():
        # NumPy warns when all lines are empty. The number of rows shows it as well.
        warnings.simplefilter("ignore", UserWarning)
        try:
            # Without `comments=None` the rest of a line after a # would go unnoticed.
            rows = np.loadtxt(lines, comments=None, ndmin=2)
        except ValueError:
            return None
    # Empty lines are left out of the rows.
    if rows.shape != (len(lines), len(header.properties)):
        return None
    for declared, values in zip(header.properties, rows.T, strict=True):
        if declared.name in _CHANNELS and not _are_colours(values, _limit(declared)):
            return None
    return rows


def _limit(channel: Property) -> int:
    return int(np.iinfo(channel.number).max)


def _are_colours(values: np.ndarray, limit: int) -> bool:
    return bool(((values == np.floor(values)) & (values >= 0) & (values <= limit)).all())


def _fault(header: Header, line: str) -> str:
    """What is wrong with a line that :func:`_parse` does not accept."""
    words = line.split()
    if len(words) != len(header.properties):
        return f"It has {len(words)} values instead of {len(header.properties)}"
    for declared, word in zip(header.properties, words, strict=True):
        try:
            value = np.loadtxt([word], comments=None, ndmin=1)
        except ValueError:
            return f"'{word}' is not a number"
        if declared.name in _CHANNELS and not _are_colours(value, _limit(declared)):
            return f"The colour '{word}' is not a whole number from 0 to {_limit(declared)}"
    return "NumPy does not accept it"
