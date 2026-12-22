"""Writes scans of any kind: every encoding, number type and order of properties."""

from collections.abc import Sequence
from pathlib import Path

import numpy as np

ENCODINGS = ["ascii", "binary_little_endian", "binary_big_endian"]
NUMBERS = {"uchar": "u1", "ushort": "u2", "int": "i4", "float": "f4", "double": "f8"}

# Name, PLY type and values of one property of the points.
type Column = tuple[str, str, np.ndarray]


def columns(
    positions: np.ndarray,
    colours: np.ndarray | None = None,
    kind: str = "double",
    colour_kind: str = "uchar",
) -> list[Column]:
    result = [(name, kind, positions[:, i]) for i, name in enumerate("xyz")]
    if colours is not None:
        channels = ("red", "green", "blue")
        result += [(name, colour_kind, colours[:, i]) for i, name in enumerate(channels)]
    return result


def write(
    path: Path, properties: Sequence[Column], encoding: str = "ascii", faces: int = 0
) -> Path:
    """A scan with the given properties, followed by triangles if asked for."""
    count = len(properties[0][2])
    header = [
        "ply",
        f"format {encoding} 1.0",
        f"element vertex {count}",
        *(f"property {kind} {name}" for name, kind, _ in properties),
        *([f"element face {faces}", "property list uchar int vertex_indices"] if faces else []),
        "end_header",
    ]
    if encoding == "ascii":
        # Python writes the shortest text that gives the same double again.
        rows = zip(*(values.tolist() for _, _, values in properties), strict=True)
        lines = [" ".join(map(repr, row)) for row in rows]
        body = "".join(f"{line}\n" for line in [*lines, *["3 0 1 2"] * faces]).encode()
    else:
        order = "<" if encoding == "binary_little_endian" else ">"
        points = np.empty(count, dtype=[(n, order + NUMBERS[kind]) for n, kind, _ in properties])
        for name, _, values in properties:
            points[name] = values
        triangles = np.zeros(faces, dtype=[("corners", "u1"), ("indices", order + "i4", 3)])
        triangles["corners"] = 3
        body = points.tobytes() + triangles.tobytes()
    path.write_bytes("".join(f"{line}\n" for line in header).encode() + body)
    return path
