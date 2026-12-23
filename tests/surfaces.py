"""Surfaces for the tests of export: vertices, triangles and, with colours, UVs."""

from typing import NamedTuple

import numpy as np
import scene
from test_unwrapping import ball


class Surface(NamedTuple):
    vertices: np.ndarray
    triangles: np.ndarray
    uvs: np.ndarray | None

    @property
    def corners(self) -> np.ndarray:
        """The position of each corner of each triangle."""
        return self.vertices[self.triangles]


def rectangle(with_uvs: bool = True) -> Surface:
    triangles = np.array(scene.TRIANGLES)
    uvs = np.array(scene.UVS, dtype=np.float32)[triangles]
    return Surface(np.array(scene.VERTICES, dtype=np.float32), triangles, uvs if with_uvs else None)


def odd_ball(with_uvs: bool = True) -> Surface:
    """A ball with a triangle twice, two back to back, one without area and one that names a
    corner twice. Its UVs are random, so nearly every edge is one between two patches."""
    vertices, triangles = ball()
    a, b, c = triangles[40]
    triangles = np.concatenate(
        [triangles, [triangles[7], (c, b, a), (a, b, b), (a, a, a)]], dtype=np.int64
    )
    uvs = np.random.default_rng(0).random((len(triangles), 3, 2)).astype(np.float32)
    uvs[100] = uvs[101]  # some places are used more than once
    return Surface(vertices, triangles, uvs if with_uvs else None)
