"""From the surface laid flat and the colour cloud to the image and the finished files."""

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

import numpy as np

from lidar_to_3d import LidarTo3dError, explained
from lidar_to_3d.ingest import ColourCloud
from lidar_to_3d.meshing import Mesh
from lidar_to_3d.messages import silence_open3d
from lidar_to_3d.nearest import Nearest
from lidar_to_3d.places import Places

if TYPE_CHECKING:
    from lidar_to_3d.texturing import TexturedMesh

_ROWS_AT_ONCE = 256
_REACH = 8  # pixels that the colour reaches past the edge of a patch
_LINES_AT_ONCE = 100_000

_END_OF_PNG = b"\0\0\0\0IEND\xaeB`\x82"


def build(
    mesh: Mesh, colours: ColourCloud, uvs: Path, size: int, textured: "TexturedMesh"
) -> float:
    """Write the files of the textured mesh. Runs in a process of its own.

    `uvs` holds those of :class:`unwrapping.Unwrapped`. Returns how wide a pixel is on the
    surface, in metres.
    """
    silence_open3d()
    vertices, triangles = mesh.read()
    with explained(f"{uvs} could not be read"):
        flat = np.load(uvs)
    with_place = np.isfinite(flat).all(axis=(1, 2))
    points, paints = _read(colours)
    image = paint(vertices, triangles[with_place], flat[with_place], points, paints, size)
    del points, paints
    obj, material, picture = textured.files
    write_image(picture, image)
    del image
    with explained(f"{material} could not be written"):
        material.write_text(f"newmtl scan\nmap_Kd {picture.name}\n")
    _write_obj(obj, material, vertices, triangles, _every_place(vertices, triangles, flat))
    return _width_of_a_pixel(vertices[triangles[with_place]], flat[with_place]) / size


def _read(cloud: ColourCloud) -> tuple[np.ndarray, np.ndarray]:
    """In single precision and 8 bits: Open3D holds four times as much."""
    whole = cloud.read()
    colours = np.rint(np.asarray(whole.colors) * 255).astype(np.uint8)
    return np.asarray(whole.points).astype(np.float32), colours


def paint(
    vertices: np.ndarray,
    triangles: np.ndarray,
    uvs: np.ndarray,
    points: np.ndarray,
    colours: np.ndarray,
    size: int,
) -> np.ndarray:
    """The image, with its first row at the top, where V is 1. Every triangle needs its UVs."""
    places = Places(vertices, triangles, uvs, size)
    nearest = Nearest(points)

    def colour_at(positions: np.ndarray) -> np.ndarray:
        return colours[nearest.find(positions, 1)[0][:, 0]]

    image = np.zeros((size, size, 3), dtype=np.uint8)
    is_painted = np.zeros((size, size), dtype=bool)
    total, count = np.zeros(3), 0
    for first in range(0, size, _ROWS_AT_ONCE):
        rows = slice(first, min(first + _ROWS_AT_ONCE, size))
        covered, positions = places.rows(rows.start, rows.stop - rows.start)
        if len(positions) == 0:
            continue
        found = colour_at(positions)
        image[rows][covered] = found
        is_painted[rows] = covered
        total += found.sum(axis=0)
        count += len(found)

    # A patch can be so small that it covers the middle of no pixel.
    column, row = (uvs.mean(axis=1, dtype=np.float64) * size).astype(int).clip(0, size - 1).T
    hidden = ~is_painted[row, column]
    if hidden.any():
        found = colour_at(vertices[triangles[hidden]].mean(axis=1))
        image[row[hidden], column[hidden]] = found
        is_painted[row[hidden], column[hidden]] = True
        total += found.sum(axis=0)
        count += len(found)

    _spread(image, is_painted)
    image[~is_painted] = np.rint(total / count)
    return np.ascontiguousarray(image[::-1])


def _spread(image: np.ndarray, is_painted: np.ndarray) -> None:
    """Let the colours grow into the empty pixels around them. Changes both arrays."""
    size = len(image)
    enclosed = is_painted.copy()
    enclosed[1:] &= is_painted[:-1]
    enclosed[:-1] &= is_painted[1:]
    enclosed[:, 1:] &= is_painted[:, :-1]
    enclosed[:, :-1] &= is_painted[:, 1:]
    row, column = np.nonzero(is_painted & ~enclosed)
    for _ in range(_REACH):
        new = []
        for down, right in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            to_row, to_column = row + down, column + right
            inside = (to_row >= 0) & (to_row < size) & (to_column >= 0) & (to_column < size)
            inside[inside] = ~is_painted[to_row[inside], to_column[inside]]
            to_row, to_column = to_row[inside], to_column[inside]
            image[to_row, to_column] = image[row[inside], column[inside]]
            is_painted[to_row, to_column] = True
            new.append((to_row, to_column))
        row, column = (np.concatenate(part) for part in zip(*new, strict=True))


def write_image(path: Path, image: np.ndarray) -> None:
    import open3d as o3d

    is_written = o3d.io.write_image(path, o3d.geometry.Image(image))
    # On a full disk it reports success if the image is small.
    if not is_written or not _ends_like_a_png(path):
        raise LidarTo3dError(
            f"{path} is incomplete. Most likely the disk is full, so make room and try again."
        )


def _ends_like_a_png(path: Path) -> bool:
    with explained(f"{path} could not be read"), path.open("rb") as file:
        file.seek(0, 2)
        file.seek(max(0, file.tell() - len(_END_OF_PNG)))
        return file.read(len(_END_OF_PNG)) == _END_OF_PNG


def _every_place(vertices: np.ndarray, triangles: np.ndarray, uvs: np.ndarray) -> np.ndarray:
    """A triangle without a place gets the middle of the nearest triangle that has one."""
    with_place = np.isfinite(uvs).all(axis=(1, 2))
    if with_place.all():
        return uvs
    middles = vertices[triangles].mean(axis=1)
    neighbour = Nearest(middles[with_place]).find(middles[~with_place], 1)[0][:, 0]
    result = uvs.copy()
    result[~with_place] = uvs[with_place][neighbour].mean(axis=1, keepdims=True)
    return result


def _write_obj(
    path: Path, material: Path, vertices: np.ndarray, triangles: np.ndarray, uvs: np.ndarray
) -> None:
    """Nine digits give back single precision exactly."""
    # As one number each, places are sorted much faster than as pairs.
    names, numbers = np.unique(
        np.ascontiguousarray(uvs, dtype=np.float32).reshape(-1, 2).view(np.uint64).ravel(),
        return_inverse=True,
    )
    places = names.view(np.float32).reshape(-1, 2)
    corners = np.stack([triangles, numbers.reshape(-1, 3)], axis=2).reshape(-1, 6) + 1
    with explained(f"{path} could not be written"), path.open("w") as file:
        file.write(f"mtllib {material.name}\n")
        _write_lines(file, "v %.9g %.9g %.9g\n", vertices)
        _write_lines(file, "vt %.9g %.9g\n", places)
        file.write("usemtl scan\n")
        _write_lines(file, "f %d/%d %d/%d %d/%d\n", corners)


def _write_lines(file: TextIO, line: str, values: np.ndarray) -> None:
    for part in _parts(values):
        file.write(line * len(part) % tuple(part.ravel().tolist()))


def _parts(values: np.ndarray) -> Iterator[np.ndarray]:
    for first in range(0, len(values), _LINES_AT_ONCE):
        yield values[first : first + _LINES_AT_ONCE]


def _width_of_a_pixel(corners: np.ndarray, uvs: np.ndarray) -> float:
    """In an image of one pixel. Half of the surface has wider pixels, the other narrower."""
    a, b, c = (corners[:, i].astype(np.float64) for i in range(3))
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    (au, av), (bu, bv), (cu, cv) = (uvs[:, i].astype(np.float64).T for i in range(3))
    flat = np.abs((bu - au) * (cv - av) - (bv - av) * (cu - au))
    with np.errstate(divide="ignore"):  # a triangle can be a line in the image
        widths = np.sqrt(areas / flat)
    order = np.argsort(widths)
    share = np.cumsum(areas[order])
    return float(widths[order][np.searchsorted(share, share[-1] / 2)])
