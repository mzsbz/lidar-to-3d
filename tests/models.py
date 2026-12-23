"""Reads finished models without the code that wrote them.

OBJ and GLB go through trimesh. What it does not read, and the whole of an FBX, is read here with
NumPy and the standard library alone.
"""

import json
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import trimesh


@dataclass(frozen=True)
class Seen:
    """What a file says. Every array has one entry for each corner of each triangle, in order.

    Positions and normals have Y up, without the file's transform. V counts from the bottom.
    """

    positions: np.ndarray
    uvs: np.ndarray | None
    normals: np.ndarray | None
    moved_by: tuple[float, ...] = (0.0, 0.0, 0.0)
    image: bytes | None = None


def read(path: Path) -> Seen:
    match path.suffix.lower():
        case ".glb":
            return read_glb(path)
        case ".obj":
            return read_obj(path)
        case ".fbx":
            return Fbx.read(path).seen()
    raise ValueError(f"{path} is no model")


def to_scan(values: np.ndarray) -> np.ndarray:
    """From Y up to the axes of the scan, with Z up. In double precision."""
    x, y, z = np.moveaxis(np.asarray(values, dtype=np.float64), -1, 0)
    return np.stack([x, -z, y], axis=-1)


def _with_trimesh(path: Path, has_uvs: bool, has_normals: bool) -> Seen:
    # Never with `maintain_order=True`: it gives wrong UVs for an OBJ, without a word.
    # `process=False` keeps the triangles that have no area.
    (surface,) = trimesh.load_scene(path, process=False).geometry.values()
    faces = surface.faces
    return Seen(
        np.asarray(surface.vertices)[faces],
        np.asarray(surface.visual.uv)[faces] if has_uvs else None,
        # Without normals in the file it would work out its own.
        np.asarray(surface.vertex_normals)[faces] if has_normals else None,
    )


def read_obj(path: Path) -> Seen:
    text = path.read_text()
    seen = _with_trimesh(path, "\nvt " in text, "\nvn " in text)
    image = path.with_suffix(".jpg")
    return Seen(
        seen.positions,
        seen.uvs,
        seen.normals,
        image=image.read_bytes() if image.exists() else None,
    )


def read_glb(path: Path) -> Seen:
    document, binary = glb_parts(path)
    (node,) = document["nodes"]
    ((primitive,),) = (mesh["primitives"] for mesh in document["meshes"])
    attributes = primitive["attributes"]
    seen = _with_trimesh(path, "TEXCOORD_0" in attributes, "NORMAL" in attributes)
    image = None
    if "images" in document:
        (declared,) = document["images"]
        view = document["bufferViews"][declared["bufferView"]]
        image = binary[view["byteOffset"] :][: view["byteLength"]]
    assert not {"matrix", "rotation", "scale"} & set(node)
    moved_by = tuple(node.get("translation", (0.0, 0.0, 0.0)))
    return Seen(seen.positions, seen.uvs, seen.normals, moved_by, image)


def glb_parts(path: Path) -> tuple[dict[str, Any], bytes]:
    """The JSON of a GLB and its binary part."""
    content = path.read_bytes()
    magic, version, size = struct.unpack_from("<4sII", content)
    assert (magic, version, size) == (b"glTF", 2, len(content))
    length, kind = struct.unpack_from("<I4s", content, 12)
    assert kind == b"JSON"
    start = 20 + length
    binary_length, kind = struct.unpack_from("<I4s", content, start)
    assert kind == b"BIN\0"
    assert start + 8 + binary_length == len(content)
    return json.loads(content[20:start]), content[start + 8 :]


@dataclass(frozen=True)
class Node:
    """One entry of an FBX: a name, values, and further entries."""

    name: str
    values: list[Any]
    inside: list["Node"] = field(default_factory=list)

    def all(self, name: str) -> list["Node"]:
        return [node for node in self.inside if node.name == name]

    def one(self, name: str) -> "Node":
        (found,) = self.all(name)
        return found

    def properties(self) -> dict[str, list[Any]]:
        """What its `Properties70` say: the values under each name."""
        return {
            entry.values[0].decode(): entry.values[4:] for entry in self.one("Properties70").inside
        }


@dataclass(frozen=True)
class Fbx:
    """A binary FBX of version 7.4 with one surface."""

    root: Node

    @classmethod
    def read(cls, path: Path) -> "Fbx":
        content = path.read_bytes()
        assert content.startswith(b"Kaydara FBX Binary  \0\x1a\0")
        assert struct.unpack_from("<I", content, 23) == (7400,)
        return cls(Node("", [], _fbx_nodes(content, 27, len(content))))

    @property
    def settings(self) -> dict[str, list[Any]]:
        return self.root.one("GlobalSettings").properties()

    def object(self, name: str) -> Node:
        return self.root.one("Objects").one(name)

    def objects(self, name: str) -> list[Node]:
        return self.root.one("Objects").all(name)

    @property
    def transform(self) -> dict[str, list[float]]:
        """Its parts under the names of the format. A part that is missing does nothing."""
        said = self.object("Model").properties()
        nothing = {"Lcl Translation": 0.0, "Lcl Rotation": 0.0, "Lcl Scaling": 1.0}
        assert not {name for name in said if "Pivot" in name or "PreRotation" in name}
        return {name: said.get(name, [value] * 3) for name, value in nothing.items()}

    @property
    def look(self) -> dict[str, list[Any]]:
        """The properties of its only material. What it leaves out is in the file's template."""
        (template,) = [
            kind.one("PropertyTemplate").properties()
            for kind in self.root.one("Definitions").all("ObjectType")
            if kind.values[0] == b"Material"
        ]
        return template | self.object("Material").properties()

    def seen(self) -> Seen:
        surface = self.object("Geometry")
        corners = surface.one("PolygonVertexIndex").values[0].reshape(-1, 3).copy()
        assert (corners[:, :2] >= 0).all()
        assert (corners[:, 2] < 0).all()  # marks the last corner of each triangle
        corners[:, 2] = ~corners[:, 2]
        images = [clip.one("Content").values[0] for clip in self.objects("Video")]
        assert len(images) <= 1
        return Seen(
            surface.one("Vertices").values[0].reshape(-1, 3)[corners],
            _layer(surface, "LayerElementUV", "UV", "UVIndex", 2, corners),
            _layer(surface, "LayerElementNormal", "Normals", "NormalsIndex", 3, corners),
            tuple(self.transform["Lcl Translation"]),
            images[0] if images else None,
        )


def _layer(
    surface: Node, layer: str, values: str, index: str, width: int, corners: np.ndarray
) -> np.ndarray | None:
    """One value for each corner, however the layer numbers them."""
    if not surface.all(layer):
        return None
    found = surface.one(layer)
    result = found.one(values).values[0].reshape(-1, width)
    if found.all(index):
        result = result[found.one(index).values[0]]
    match found.one("MappingInformationType").values[0]:
        case b"ByPolygonVertex":
            return result.reshape(-1, 3, width)
        case b"ByVertice":
            return result[corners]
    raise ValueError(f"{layer} has a mapping this reader does not know")


_ARRAYS = {b"d": "<f8", b"f": "<f4", b"i": "<i4", b"l": "<i8", b"b": "?"}
_NUMBERS = {b"D": "<d", b"F": "<f", b"I": "<i", b"L": "<q", b"C": "<?", b"Y": "<h"}


def _fbx_nodes(content: bytes, start: int, end: int) -> list[Node]:
    result = []
    while start < end:
        stop, count, length, name_length = struct.unpack_from("<IIIB", content, start)
        if stop == 0:  # the end of a list
            break
        first = start + 13 + name_length
        values, place = [], first
        for _ in range(count):
            value, place = _fbx_value(content, place)
            values.append(value)
        assert place == first + length
        name = content[start + 13 : first].decode()
        result.append(Node(name, values, _fbx_nodes(content, place, stop)))
        start = stop
    return result


def _fbx_value(content: bytes, start: int) -> tuple[Any, int]:
    """The value at this place, and where the next one starts."""
    kind, start = content[start : start + 1], start + 1
    if kind in _ARRAYS:
        count, is_packed, length = struct.unpack_from("<III", content, start)
        raw = content[start + 12 :][:length]
        array = np.frombuffer(zlib.decompress(raw) if is_packed else raw, _ARRAYS[kind])
        assert len(array) == count
        return array, start + 12 + length
    if kind in (b"S", b"R"):
        (length,) = struct.unpack_from("<I", content, start)
        return content[start + 4 :][:length], start + 4 + length
    form = _NUMBERS[kind]
    return struct.unpack_from(form, content, start)[0], start + struct.calcsize(form)
