"""The readers in models.py, on files put together by hand."""

import json
import struct
import zlib
from pathlib import Path

import models
import numpy as np
import pytest

# A square of two triangles, the first of them once more from behind, one that names a corner
# twice, and one whose corners lie on a line.
POSITIONS = np.array(
    [(0, 0, 0), (3, 0, 0), (3, 2, 0), (0, 2, 0.1), (6, 0, 0)], dtype=np.float32
) + np.float32(0.3)
TRIANGLES = np.array([(0, 1, 2), (0, 2, 3), (2, 1, 0), (0, 1, 1), (0, 1, 4)])
UVS = np.random.default_rng(0).random((7, 2)).astype(np.float32)
UV_NUMBERS = np.array([(0, 1, 2), (3, 4, 5), (6, 5, 4), (0, 0, 1), (2, 2, 6)])
NORMALS = np.array([(0, 0, 1), (0, 1, 0), (1, 0, 0), (0, 0.6, 0.8), (0, 0, -1)], dtype=np.float32)
PICTURE = b"\xff\xd8 not really a picture \xff\xd9"
MOVED_BY = (32500040.0, 812.0, -5800031.0)


def write_obj(path: Path, has_uvs: bool) -> None:
    lines = ["mtllib model.mtl"]
    lines += [f"v {x:.9g} {y:.9g} {z:.9g}" for x, y, z in POSITIONS]
    if has_uvs:
        lines += [f"vt {u:.9g} {v:.9g}" for u, v in UVS]
    lines += [f"vn {x:.4f} {y:.4f} {z:.4f}" for x, y, z in NORMALS]
    lines.append("usemtl scan")
    for triangle, places in zip(TRIANGLES + 1, UV_NUMBERS + 1, strict=True):
        words = [
            f"{corner}/{place if has_uvs else ''}/{corner}"
            for corner, place in zip(triangle, places, strict=True)
        ]
        lines.append(f"f {' '.join(words)}")
    path.write_text("\n".join(lines) + "\n")
    path.with_suffix(".mtl").write_text("newmtl scan\nKd 1 1 1\n")


def write_glb(path: Path) -> None:
    corners = TRIANGLES.ravel()
    uvs = UVS[UV_NUMBERS.ravel()].astype(np.float64)
    uvs[:, 1] = 1 - uvs[:, 1]
    parts = [POSITIONS[corners], NORMALS[corners], uvs, np.arange(len(corners))]
    kinds = [("VEC3", "<f4"), ("VEC3", "<f4"), ("VEC2", "<f4"), ("SCALAR", "<u4")]
    accessors, views, binary = [], [], b""
    for number, (part, (kind, form)) in enumerate(zip(parts, kinds, strict=True)):
        raw = part.astype(form).tobytes()
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)})
        accessors.append(
            {
                "bufferView": number,
                "componentType": 5125 if kind == "SCALAR" else 5126,
                "count": len(corners),
                "type": kind,
            }
        )
        binary += raw
    views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(PICTURE)})
    binary += PICTURE + b"\0" * (-len(PICTURE) % 4)
    attributes = {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}
    document = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "translation": MOVED_BY}],
        "meshes": [{"primitives": [{"attributes": attributes, "indices": 3, "material": 0}]}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
        "textures": [{"source": 0}],
        "images": [{"bufferView": 4, "mimeType": "image/jpeg"}],
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(binary)}],
    }
    text = json.dumps(document).encode()
    text += b" " * (-len(text) % 4)
    with path.open("wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(binary)))
        file.write(struct.pack("<I4s", len(text), b"JSON") + text)
        file.write(struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def assert_seen(seen: models.Seen, has_uvs: bool = True) -> None:
    np.testing.assert_array_equal(seen.positions.astype(np.float32), POSITIONS[TRIANGLES])
    assert seen.normals is not None
    np.testing.assert_allclose(seen.normals, NORMALS[TRIANGLES], atol=1e-7)
    if has_uvs:
        assert seen.uvs is not None
        np.testing.assert_allclose(seen.uvs, UVS[UV_NUMBERS], atol=1e-7)
    else:
        assert seen.uvs is None


@pytest.mark.parametrize("has_uvs", [True, False])
def test_an_obj(tmp_path: Path, has_uvs: bool) -> None:
    write_obj(tmp_path / "model.obj", has_uvs)

    seen = models.read(tmp_path / "model.obj")

    assert_seen(seen, has_uvs)
    assert seen.image is None


def test_a_glb(tmp_path: Path) -> None:
    write_glb(tmp_path / "model.glb")

    seen = models.read(tmp_path / "model.glb")

    assert_seen(seen)
    assert seen.moved_by == MOVED_BY
    assert seen.image == PICTURE


def test_from_y_up_to_the_scan() -> None:
    """A tower of 3 m that stands 2 m north of zero."""
    assert models.to_scan(np.array([(1, 3, -2)])).tolist() == [[1, 2, 3]]


type Entry = tuple[str, list, list]


def entry(name: str, *values, inside: list[Entry] | None = None) -> Entry:
    return name, list(values), inside or []


def packed(start: int, one: Entry) -> bytes:
    """An entry of an FBX that begins at this byte of the file."""
    name, values, inside = one
    raw = b"".join(map(value, values))
    content = struct.pack("<B", len(name)) + name.encode() + raw
    if inside:
        for each in inside:
            content += packed(start + 12 + len(content), each)
        content += b"\0" * 13
    return struct.pack("<III", start + 12 + len(content), len(values), len(raw)) + content


def value(one) -> bytes:
    match one:
        case np.ndarray():
            raw = zlib.compress(one.tobytes())
            kind = {"f8": b"d", "i4": b"i"}[one.dtype.str[1:]]
            return kind + struct.pack("<III", one.size, 1, len(raw)) + raw
        case str():
            return b"S" + struct.pack("<I", len(one)) + one.encode()
        case bytes():
            return b"R" + struct.pack("<I", len(one)) + one
        case int():
            return b"L" + struct.pack("<q", one)
        case float():
            return b"D" + struct.pack("<d", one)
    raise TypeError(one)


def said(**properties) -> Entry:
    return entry(
        "Properties70",
        inside=[
            entry("P", name.replace("_", " "), "", "", "", *values)
            for name, values in properties.items()
        ],
    )


@pytest.mark.parametrize("by_vertex", [False, True])
def test_an_fbx(tmp_path: Path, by_vertex: bool) -> None:
    corners = TRIANGLES.astype("<i4")
    corners[:, 2] = ~corners[:, 2]
    normals = NORMALS if by_vertex else NORMALS[TRIANGLES]
    kind = "ByVertice" if by_vertex else "ByPolygonVertex"
    surface = [
        entry("Vertices", POSITIONS.astype("<f8")),
        entry("PolygonVertexIndex", corners),
        entry(
            "LayerElementNormal",
            0,
            inside=[
                entry("MappingInformationType", kind),
                entry("Normals", normals.astype("<f8")),
            ],
        ),
        entry(
            "LayerElementUV",
            0,
            inside=[
                entry("MappingInformationType", "ByPolygonVertex"),
                entry("UV", UVS.astype("<f8")),
                entry("UVIndex", UV_NUMBERS.astype("<i4")),
            ],
        ),
    ]
    template = entry("PropertyTemplate", inside=[said(DiffuseColor=[0.0] * 3, Shininess=[20.0])])
    entries = [
        entry("Definitions", inside=[entry("ObjectType", "Material", inside=[template])]),
        entry("GlobalSettings", inside=[said(UpAxis=[1])]),
        entry(
            "Objects",
            inside=[
                entry("Geometry", 1, inside=surface),
                entry("Model", 2, inside=[said(Lcl_Translation=MOVED_BY)]),
                entry("Material", 3, inside=[said(DiffuseColor=[1.0, 0.5, 0.25])]),
                entry("Video", 4, inside=[entry("Content", PICTURE)]),
            ],
        ),
    ]
    content = b"Kaydara FBX Binary  \0\x1a\0" + struct.pack("<I", 7400)
    for each in entries:
        content += packed(len(content), each)
    (tmp_path / "model.fbx").write_bytes(content + b"\0" * 13 + b"the end")

    fbx = models.Fbx.read(tmp_path / "model.fbx")
    seen = models.read(tmp_path / "model.fbx")

    assert_seen(seen)
    assert seen.moved_by == MOVED_BY
    assert seen.image == PICTURE
    assert fbx.settings == {"UpAxis": [1]}
    assert fbx.transform["Lcl Scaling"] == [1.0] * 3
    assert fbx.look == {"DiffuseColor": [1.0, 0.5, 0.25], "Shininess": [20.0]}
