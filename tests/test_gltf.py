"""The check with the official validator finds defects and cannot pass by accident."""

import json
import struct
import zlib
from collections.abc import Callable
from pathlib import Path

import gltf
import numpy as np
import pytest


def png() -> bytes:
    """A red pixel."""

    def chunk(kind: bytes, content: bytes) -> bytes:
        checksum = zlib.crc32(kind + content)
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", checksum)

    header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    pixels = zlib.compress(b"\0\xff\0\0")
    parts = chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + parts


def a_glb(
    positions=((0, 0, 0), (1, 0, 0), (0, 1, 0)),
    normals=((0, 0, 1),) * 3,
    indices=(0, 1, 2),
    image: bytes | None = None,
) -> bytes:
    """One triangle with an image."""
    parts = [
        np.array(positions, dtype="<f4").tobytes(),
        np.array(normals, dtype="<f4").tobytes(),
        np.array([(0, 0), (1, 0), (0, 1)], dtype="<f4").tobytes(),
        np.array(indices, dtype="<u4").tobytes(),
        png() if image is None else image,
    ]
    views, content = [], b""
    for part, target in zip(parts, (34962, 34962, 34962, 34963, None), strict=True):
        view = {"buffer": 0, "byteOffset": len(content), "byteLength": len(part)}
        views.append(view | ({"target": target} if target else {}))
        content += part + b"\0" * (-len(part) % 4)

    def accessor(view: int, kind: str, **more) -> dict:
        number = 5125 if kind == "SCALAR" else 5126
        return {"bufferView": view, "componentType": number, "count": 3, "type": kind} | more

    material = {"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}
    attributes = {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}
    document = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": attributes, "indices": 3, "material": 0}]}],
        "materials": [material],
        "textures": [{"source": 0}],
        "images": [{"bufferView": 4, "mimeType": "image/png"}],
        "accessors": [
            accessor(0, "VEC3", min=[0, 0, 0], max=[1, 1, 0]),
            accessor(1, "VEC3"),
            accessor(2, "VEC2"),
            accessor(3, "SCALAR"),
        ],
        "bufferViews": views,
        "buffers": [{"byteLength": len(content)}],
    }
    text = json.dumps(document).encode()
    text += b" " * (-len(text) % 4)
    chunks = struct.pack("<I4s", len(text), b"JSON") + text
    chunks += struct.pack("<I4s", len(content), b"BIN\0") + content
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def test_a_correct_file_passes(tmp_path: Path) -> None:
    path = tmp_path / "right.glb"
    path.write_bytes(a_glb())

    gltf.assert_valid(path)


@pytest.mark.parametrize(
    ("make", "message"),
    [
        (lambda: a_glb(indices=(0, 1, 3)), "ACCESSOR_INDEX_OOB"),
        (lambda: a_glb(positions=((0, 0, 0), (1, 0, 0), (0, np.nan, 0))), "ACCESSOR_INVALID_FLOAT"),
        (lambda: a_glb()[:-20], "GLB_"),
        (lambda: a_glb(normals=((0, 0, 1), (0, 0, 1), (0, 0, 0))), "ACCESSOR_VECTOR3_NON_UNIT"),
        (lambda: a_glb(image=b"no picture at all"), "IMAGE_"),
    ],
    ids=["index out of range", "not a number", "cut", "normal without length", "broken image"],
)
def test_a_defect_fails(tmp_path: Path, make: Callable[[], bytes], message: str) -> None:
    path = tmp_path / "wrong.glb"
    path.write_bytes(make())

    with pytest.raises(AssertionError, match=message):
        gltf.assert_valid(path)


@pytest.mark.parametrize(
    ("script", "message"),
    [
        (None, "gltf_validator was not found"),
        ("", "gave no report"),
        ("echo all is well", "gave no report"),
        ("echo '{}'", "gave no report"),
        ("echo '[]'", "gave no report"),
        (
            """echo '{"validatorVersion": "1", "issues": {"numErrors": 0, "numWarnings": 0, """
            """"messages": [], "truncated": false}}'""",
            "has the version 1",
        ),
    ],
    ids=["missing", "silent", "no JSON", "empty", "a list", "another version"],
)
def test_a_validator_that_does_not_work_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script: str | None, message: str
) -> None:
    path = tmp_path / "right.glb"
    path.write_bytes(a_glb())
    if script is not None:
        command = tmp_path / "gltf_validator"
        command.write_text(f"#!/bin/sh\n{script}\n")
        command.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(AssertionError, match=message):
        gltf.assert_valid(path)
