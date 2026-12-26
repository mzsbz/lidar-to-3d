"""Reads and writes the values stored on a mesh. Runs in Blender only."""

from typing import Any

import numpy as np

# How Blender calls what one value consists of, and how many numbers that are.
_NUMBERS = {
    "FLOAT": ("value", 1),
    "INT": ("value", 1),
    "INT8": ("value", 1),
    "BOOLEAN": ("value", 1),
    "FLOAT2": ("vector", 2),
    "FLOAT_VECTOR": ("vector", 3),
    "FLOAT4": ("vector", 4),
    "FLOAT_COLOR": ("color", 4),
    "BYTE_COLOR": ("color", 4),
    "QUATERNION": ("value", 4),
    "FLOAT4X4": ("value", 16),
    "INT16_2D": ("value", 2),
    "INT32_2D": ("value", 2),
}
WHOLE = ("INT", "INT8", "BOOLEAN", "INT16_2D", "INT32_2D")  # nothing lies between two of them


def is_text(attribute: Any) -> bool:
    return attribute.data_type == "STRING"


def read(attribute: Any) -> np.ndarray:
    """All values, one row for each."""
    if is_text(attribute):
        return np.array([value.value for value in attribute.data], dtype=np.bytes_)[:, None]
    name, count = _NUMBERS[attribute.data_type]
    kind = {"BOOLEAN": bool}.get(
        attribute.data_type, np.int32 if attribute.data_type in WHOLE else np.float32
    )
    values = np.empty(len(attribute.data) * count, kind)
    attribute.data.foreach_get(name, values)
    return values.reshape(-1, count)


def write(mesh: Any, name: str, kind: str, domain: str, values: np.ndarray) -> None:
    attribute = mesh.attributes.new(name, kind, domain)
    attribute.data.foreach_set(_NUMBERS[kind][0], values.ravel())
