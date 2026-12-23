"""OBJ files: the layout that texturing hands to export, and the one the user gets."""

import re
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

import numpy as np

from lidar_to_3d import LidarTo3dError, explained

_MATERIAL = "scan"
_LINES_AT_ONCE = 100_000

# The whole file, as :func:`write` lays it out without normals. The possessive `*+` and `++` keep
# no way back for each line, which would take more memory than the file.
_LAYOUT = r"""mtllib [^\n]+
(?P<vertices>(?:v N N N
)*+)(?P<uvs>(?:vt N N
)*+)usemtl scan
(?P<corners>(?:f C C C
)++)"""
_NUMBER = r"-?\d[-+.e\d]*+"


def _layout(corner: str) -> re.Pattern[bytes]:
    return re.compile(_LAYOUT.replace("N", _NUMBER).replace("C", corner).encode())


_WITH_UVS, _WITHOUT_UVS = _layout(r"\d++/\d++"), _layout(r"\d++")


def write(
    path: Path,
    material: Path,
    vertices: np.ndarray,
    triangles: np.ndarray,
    uvs: np.ndarray | None = None,
    normals: np.ndarray | None = None,
) -> None:
    """Write a surface that uses `material`, a file in the same folder.

    `uvs` has two numbers for each corner of each triangle, `normals` three for each vertex.
    Nine digits give back single precision exactly.
    """
    # What a corner names: its position, its UV and its normal.
    named = [triangles]
    places = np.empty((0, 2), dtype=np.float32)
    if uvs is not None:
        places, numbers = _once_each(uvs)
        named.append(numbers)
    corner = "%d" if uvs is None else "%d/%d"
    if normals is not None:
        named.append(triangles)
        corner = "%d//%d" if uvs is None else "%d/%d/%d"
    corners = np.stack(named, axis=2).reshape(len(triangles), -1) + 1
    # A file name on Linux can be any bytes, and comes back as the same ones.
    with (
        explained(f"{path} could not be written"),
        path.open("w", encoding="utf-8", errors="surrogateescape") as file,
    ):
        file.write(f"mtllib {material.name}\n")
        _write_lines(file, "v %.9g %.9g %.9g\n", vertices)
        _write_lines(file, "vt %.9g %.9g\n", places)
        if normals is not None:
            _write_lines(file, "vn %.4f %.4f %.4f\n", normals)
        file.write(f"usemtl {_MATERIAL}\n")
        _write_lines(file, f"f {corner} {corner} {corner}\n", corners)


def write_material(path: Path, *lines: str) -> None:
    """Write the file with the material that :func:`write` names."""
    with explained(f"{path} could not be written"):
        text = "".join(f"{line}\n" for line in (f"newmtl {_MATERIAL}", *lines))
        path.write_text(text, encoding="utf-8", errors="surrogateescape")


def read(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """The vertices, triangles and UVs that :func:`write` got. Not for a file with normals.

    Not with Open3D's reader: it splits the vertices and does not report damage.
    """
    with explained(f"{path} could not be read"):
        content = path.read_bytes()
    damaged = LidarTo3dError(f"{path} is damaged: it does not hold a whole surface")
    found = _WITH_UVS.fullmatch(content) or _WITHOUT_UVS.fullmatch(content)
    if found is None:
        raise damaged
    has_uvs = found.re is _WITH_UVS
    try:
        vertices = _numbers(found["vertices"], b"v ", np.float32).reshape(-1, 3)
        places = _numbers(found["uvs"], b"vt ", np.float32).reshape(-1, 2)
        named = _numbers(found["corners"].replace(b"/", b" "), b"f ", np.int64) - 1
    except (ValueError, OverflowError):
        raise damaged from None
    named = named.reshape(-1, 3, 2 if has_uvs else 1)
    if (
        not np.isfinite(vertices).all()
        or not np.isfinite(places).all()
        or (len(places) > 0 and not has_uvs)
        or named.min() < 0
        or named[:, :, 0].max() >= len(vertices)
        or (has_uvs and named[:, :, 1].max() >= len(places))
    ):
        raise damaged
    return vertices, named[:, :, 0], places[named[:, :, 1]] if has_uvs else None


def _once_each(uvs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Every different pair once, and the number of its pair for each corner."""
    # As one number each, places are sorted much faster than as pairs.
    names, numbers = np.unique(
        np.ascontiguousarray(uvs, dtype=np.float32).reshape(-1, 2).view(np.uint64).ravel(),
        return_inverse=True,
    )
    return names.view(np.float32).reshape(-1, 2), numbers.reshape(-1, 3)


def _write_lines(file: TextIO, line: str, values: np.ndarray) -> None:
    for part in _parts(values):
        file.write(line * len(part) % tuple(part.ravel().tolist()))


def _parts(values: np.ndarray) -> Iterator[np.ndarray]:
    for first in range(0, len(values), _LINES_AT_ONCE):
        yield values[first : first + _LINES_AT_ONCE]


def _numbers(lines: bytes, start: bytes, kind: type) -> np.ndarray:
    with np.errstate(over="ignore"):  # the caller looks for what is not finite
        return np.array(lines.replace(start, b"").split(), dtype=kind)
