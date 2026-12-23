"""Writes a GLB: glTF 2.0 in one file, with the image inside."""

import json
import struct
from pathlib import Path
from typing import Any

import numpy as np

from lidar_to_3d import LidarTo3dError, explained
from lidar_to_3d.ingest import Position
from lidar_to_3d.obj import once_each

_LARGEST = 2**32 - 1  # bytes: the format counts them in 32 bits

# Numbers from the specification of glTF.
_FLOAT, _WHOLE = 5126, 5125
_FOR_VERTICES, _FOR_TRIANGLES = 34962, 34963
_LINEAR, _LINEAR_IN_SMALLER_COPIES, _CLAMPED = 9729, 9987, 33071

_GREY = [0.6, 0.6, 0.6, 1]


def y_up(values: np.ndarray) -> np.ndarray:
    """Positions or directions from the scan's axes, with Z up, to those of a model."""
    x, y, z = values.T
    return np.column_stack([x, z, 0 - y])  # not -y, which makes -0 of 0


def write(
    path: Path,
    vertices: np.ndarray,
    triangles: np.ndarray,
    uvs: np.ndarray | None,
    jpeg: bytes | None,
    normals: np.ndarray,
    shift: Position | None,
) -> None:
    """Write a surface in the scan's axes, which the file moves by `shift`.

    `uvs` has two numbers for each corner of each triangle, with V from the bottom, and
    `normals` three for each vertex. Without colours, `uvs` and `jpeg` are None.
    """
    content = _Content()
    attributes = {}
    if uvs is not None:
        vertex, places, triangles = _split(triangles, uvs)
        vertices, normals = vertices[vertex], normals[vertex]
        # V counts from the top. In double precision, so that the image does not move.
        flipped = np.column_stack([places[:, 0], 1 - places[:, 1].astype(np.float64)])
        attributes["TEXCOORD_0"] = content.add("VEC2", flipped)
    positions = y_up(vertices).astype(np.float32)
    attributes["NORMAL"] = content.add("VEC3", y_up(normals))
    attributes["POSITION"] = content.add(
        "VEC3", positions, min=positions.min(axis=0).tolist(), max=positions.max(axis=0).tolist()
    )
    indices = content.add("SCALAR", triangles.reshape(-1, 1))

    look: dict[str, Any] = {"metallicFactor": 0, "roughnessFactor": 1}
    image = {}
    if jpeg is None:
        look["baseColorFactor"] = _GREY
    else:
        look["baseColorTexture"] = {"index": 0}
        image = {
            "textures": [{"source": 0, "sampler": 0}],
            "images": [{"bufferView": content.view(jpeg), "mimeType": "image/jpeg"}],
            "samplers": [
                {
                    "magFilter": _LINEAR,
                    "minFilter": _LINEAR_IN_SMALLER_COPIES,
                    "wrapS": _CLAMPED,
                    "wrapT": _CLAMPED,
                }
            ],
        }
    node: dict[str, Any] = {"name": "scan", "mesh": 0}
    if shift is not None:
        x, y, z = shift
        node["translation"] = [x, z, 0 - y]
    surface = {"attributes": attributes, "indices": indices, "material": 0}
    document = {
        "asset": {"version": "2.0", "generator": "lidar-to-3d"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [node],
        "meshes": [{"name": "scan", "primitives": [surface]}],
        "materials": [{"name": "scan", "doubleSided": True, "pbrMetallicRoughness": look}],
        **image,
        "accessors": content.accessors,
        "bufferViews": content.views,
        "buffers": [{"byteLength": content.size}],
    }
    text = json.dumps(document, separators=(",", ":"), allow_nan=False).encode()
    text += b" " * _missing(len(text))
    size = 12 + 8 + len(text) + 8 + content.size
    if size > _LARGEST:
        raise LidarTo3dError(
            f"the GLB would have {size / 1e9:.1f} GB, and the format allows 4 GB. "
            "Pass a smaller --triangles."
        )
    with explained(f"{path} could not be written"), path.open("wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, size))
        file.write(struct.pack("<I4s", len(text), b"JSON") + text)
        file.write(struct.pack("<I4s", content.size, b"BIN\0"))
        for part in content.parts:
            file.write(part)
            file.write(b"\0" * _missing(len(part)))


def _split(triangles: np.ndarray, uvs: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One vertex for each pair of a position and a UV, because a vertex of a GLB has one UV.

    Returns which vertex each was, its UV, and the triangles with the new numbers.
    """
    places, numbers = once_each(uvs)
    # As one number each, pairs are sorted much faster.
    pairs, corners = np.unique(
        triangles.astype(np.int64).ravel() * len(places) + numbers.ravel(), return_inverse=True
    )
    return pairs // len(places), places[pairs % len(places)], corners.reshape(-1, 3)


class _Content:
    """The binary part of the file, and what the JSON says about it."""

    def __init__(self) -> None:
        self.parts: list[bytes] = []
        self.views: list[dict[str, int]] = []
        self.accessors: list[dict[str, Any]] = []
        self.size = 0

    def add(self, kind: str, values: np.ndarray, **more: list[float]) -> int:
        """Add an array with one row for each value. Returns the number of its accessor."""
        is_triangles = kind == "SCALAR"
        raw = values.astype("<u4" if is_triangles else "<f4").tobytes()
        accessor = {
            "bufferView": self.view(raw, _FOR_TRIANGLES if is_triangles else _FOR_VERTICES),
            "componentType": _WHOLE if is_triangles else _FLOAT,
            "count": len(values),
            "type": kind,
        }
        self.accessors.append(accessor | more)
        return len(self.accessors) - 1

    def view(self, raw: bytes, target: int | None = None) -> int:
        """Add bytes. Returns the number under which the JSON knows them."""
        view = {"buffer": 0, "byteOffset": self.size, "byteLength": len(raw)}
        self.views.append(view if target is None else view | {"target": target})
        self.parts.append(raw)
        self.size += len(raw) + _missing(len(raw))
        return len(self.views) - 1


def _missing(length: int) -> int:
    """How many bytes to add, since every part starts at a multiple of four."""
    return -length % 4
