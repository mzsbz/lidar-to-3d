"""Laying the surface flat: which place of the image each corner of each triangle gets.

xatlas does it. When it hangs or fails, Blender does, with a script in `for_blender`.
The rules are in docs/arcs/closed/2026-12-24-scan-to-model/design-texturing.md.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

import numpy as np

from lidar_to_3d import LidarTo3dError, blender, explained, workers
from lidar_to_3d.meshing import Mesh

_FOR_BLENDER = Path(__file__).with_name("for_blender") / "unwrap.py"

# Of the average area. xatlas ignores triangles below about 1e-7, and the average becomes 1.
_SMALLEST_AREA = 1 / 5_000_000
# Of the whole surface. A long scan would otherwise become patches as long as itself, which
# keep most of the image empty.
_LARGEST_PATCH = 1 / 64
# xatlas takes more than twice as long for twice as many triangles.
_TRIANGLES_PER_BLOCK = 62_500
_PADDING = 2  # pixels around each patch, before scaling to the size asked for
# In pixels between patches. A viewer blends the four pixels around a place, so it reaches
# over a pixel beyond the edge of a patch, and a pixel has the colour of a patch that covers
# only its middle. Closer than this, it can blend in the colour of another patch.
_LEAST_APART = 2
# xatlas leaves at least four empty pixels between patches at that padding.
_LEAST_SCALE = _LEAST_APART / 4
_LEAST_WITH_PLACE = 0.999  # of the triangles that xatlas gets

_SECONDS = 60
_SECONDS_PER_MILLION = 240


@dataclass(frozen=True)
class Prepared:
    """What both methods can work with: no triangle without area, and the average area is 1."""

    vertices: np.ndarray  # single precision
    triangles: np.ndarray
    kept: np.ndarray  # for each triangle of the mesh, whether it is among these

    def of_all(self, uvs: np.ndarray) -> np.ndarray:
        """The UVs of every triangle of the mesh, NaN for those that were left out."""
        result = np.full((len(self.kept), 3, 2), np.nan, dtype=np.float32)
        result[self.kept] = uvs
        return result

    def save(self, path: Path) -> None:
        with explained(f"{path} could not be written"), path.open("wb") as file:
            np.savez(file, vertices=self.vertices, triangles=self.triangles, kept=self.kept)

    @classmethod
    def load(cls, path: Path) -> Self:
        with explained(f"{path} could not be read"), np.load(path) as arrays:
            return cls(arrays["vertices"], arrays["triangles"], arrays["kept"])


@dataclass(frozen=True)
class Unwrapped:
    # Triangles x 3 x 2, single precision, from 0 to 1. NaN for a triangle without a place.
    uvs: np.ndarray
    is_tight: bool  # whether patches can lie so close that their colours mix


@dataclass(frozen=True)
class _Layout:
    """What xatlas returned, before anyone looked at it."""

    uvs: np.ndarray  # for the prepared triangles, NaN for one without a patch
    images: int
    scale: float  # from pixels of xatlas to pixels of the image asked for


def run(mesh: Mesh, size: int, folder: Path) -> Unwrapped:
    """Lay the mesh flat for an image of this size. Files between the steps go to `folder`."""
    path = folder / "surface.npz"
    seconds = time_limit(workers.alone(_prepare_alone, mesh, path))
    try:
        return workers.alone_within(seconds, xatlas_alone, path, size)
    except workers.TookTooLongError:
        reason = f"xatlas did not finish within {seconds} s"
    except LidarTo3dError as error:
        reason = f"xatlas failed: {str(error).rstrip('.')}"
    print(
        f"{reason}. Blender unwraps the surface instead, so the texture is less sharp.", flush=True
    )
    return with_blender(path, size, seconds)


def time_limit(triangles: int) -> int:
    """In seconds. A machine three times slower with one processor needs less."""
    return round(_SECONDS + _SECONDS_PER_MILLION * triangles / 1_000_000)


def _prepare_alone(mesh: Mesh, path: Path) -> int:
    """Returns the number of triangles that are left."""
    prepared = prepare(*mesh.read())
    prepared.save(path)
    return len(prepared.triangles)


def prepare(vertices: np.ndarray, triangles: np.ndarray) -> Prepared:
    """Leave out triangles without area, on some of which Blender hangs, and scale the rest."""
    a, b, c = (vertices[triangles[:, i]].astype(np.float64) for i in range(3))
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    first, second, third = triangles.T
    areas[(first == second) | (second == third) | (third == first)] = 0
    if not (areas > 0).any():
        raise LidarTo3dError("no triangle of the mesh has an area, so there is nothing to colour")
    kept = areas >= _SMALLEST_AREA * areas[areas > 0].mean()

    used, numbers = np.unique(triangles[kept], return_inverse=True)
    places = vertices[used].astype(np.float64)
    middle = (places.min(axis=0) + places.max(axis=0)) / 2
    places = (places - middle) / np.sqrt(areas[kept].mean())
    return Prepared(places.astype(np.float32), numbers.reshape(-1, 3).astype(np.int32), kept)


def xatlas_alone(path: Path, size: int) -> Unwrapped:
    """What runs in a process of its own."""
    return with_xatlas(Prepared.load(path), size)


def with_xatlas(prepared: Prepared, size: int) -> Unwrapped:
    layout = _lay_out(prepared, size)
    with_place = np.isfinite(layout.uvs).all(axis=(1, 2)).mean()
    if layout.images != 1 or with_place < _LEAST_WITH_PLACE:
        images = "1 image" if layout.images == 1 else f"{layout.images} images"
        raise LidarTo3dError(
            f"its result cannot be used: {images}, and {100 * with_place:.1f} % of the triangles "
            "have a place"
        )
    # The clipping takes off what rounding added.
    return Unwrapped(prepared.of_all(layout.uvs.clip(0, 1)), layout.scale < _LEAST_SCALE)


def _lay_out(prepared: Prepared, size: int) -> _Layout:
    """Cut the surface into patches and pack them, block by block, into one image."""
    import xatlas

    atlas = xatlas.Atlas()
    blocks = _blocks(prepared)
    charts = xatlas.ChartOptions()
    charts.max_chart_area = len(prepared.triangles) * _LARGEST_PATCH
    packing = xatlas.PackOptions()
    packing.resolution = size
    packing.padding = _PADDING
    packing.bilinear = False
    try:
        for block in blocks:
            used, numbers = np.unique(prepared.triangles[block], return_inverse=True)
            atlas.add_mesh(prepared.vertices[used], numbers.reshape(-1, 3).astype(np.uint32))
        atlas.generate(charts, packing)
    except (RuntimeError, ValueError) as error:
        raise LidarTo3dError(f"it reported '{error}'") from error

    # The image comes out a little larger or smaller than asked for, and not quite square.
    width, height = atlas.width, atlas.height
    longest = max(width, height, 1)
    uvs = np.full((len(prepared.triangles), 3, 2), np.nan)
    for number, block in enumerate(blocks):
        _, corners, places = atlas[number]
        image, _ = atlas.get_mesh_vertex_assignment(number)
        places = places.astype(np.float64) * (width, height) / longest
        places[image != 0] = np.nan  # without a patch
        uvs[block] = places[corners]
    return _Layout(uvs, atlas.atlas_count, size / longest)


def _blocks(prepared: Prepared) -> list[np.ndarray]:
    """The numbers of the triangles of each block. Blocks are halved along their longest side."""
    middles = prepared.vertices[prepared.triangles].mean(axis=1)
    done, waiting = [], [np.arange(len(middles))]
    while waiting:
        block = waiting.pop()
        if len(block) <= _TRIANGLES_PER_BLOCK:
            done.append(block)
            continue
        longest = np.ptp(middles[block], axis=0).argmax()
        block = block[np.argsort(middles[block, longest], kind="stable")]
        half = len(block) // 2
        waiting += [block[half:], block[:half]]
    return done


def with_blender(path: Path, size: int, seconds: int) -> Unwrapped:
    """The same for the prepared surface in this file. It fills less of the image."""
    result = path.with_name("unwrapped.npz")
    blender.run_script(_FOR_BLENDER, str(path), str(result), str(size), seconds=seconds)
    with explained(f"{result} could not be read"), np.load(result) as arrays:
        uvs, margin = arrays["uvs"], float(arrays["margin"])
    # Each of two neighbours has the margin around it.
    return Unwrapped(Prepared.load(path).of_all(uvs.clip(0, 1)), 2 * margin < _LEAST_APART)
