"""Which place of the surface each pixel of the image covers: the position map.

It never exists as a whole. At the largest size it would take 3.2 GB.
"""

import numpy as np

_NOTHING = 0xFFFFFFFF  # Open3D's number for a ray that hits no triangle


class Places:
    """The triangles laid flat, seen by one ray through the middle of each pixel."""

    def __init__(
        self, vertices: np.ndarray, triangles: np.ndarray, uvs: np.ndarray, size: int
    ) -> None:
        """`uvs` has two numbers from 0 to 1 for each of the three corners of each triangle."""
        import open3d as o3d

        self._corners = vertices[triangles]
        self._size = size
        corners = np.zeros((3 * len(triangles), 3), dtype=np.float32)
        corners[:, :2] = uvs.reshape(-1, 2) * np.float32(size)
        numbers = np.arange(len(corners), dtype=np.uint32).reshape(-1, 3)
        self._flat = o3d.t.geometry.RaycastingScene()
        self._flat.add_triangles(
            o3d.core.Tensor.from_numpy(corners), o3d.core.Tensor.from_numpy(numbers)
        )

    def rows(self, first: int, count: int) -> tuple[np.ndarray, np.ndarray]:
        """For some rows of the image, counted from the bottom like V.

        Returns which pixels are covered, count x size, and the positions of those, in order.
        """
        import open3d as o3d

        rays = np.zeros((count, self._size, 6), dtype=np.float32)
        rays[:, :, 0] = np.arange(self._size) + 0.5
        rays[:, :, 1] = (np.arange(first, first + count) + 0.5)[:, None]
        rays[:, :, 2], rays[:, :, 5] = 1, -1  # from above straight down
        seen = self._flat.cast_rays(o3d.core.Tensor.from_numpy(rays))
        triangle = seen["primitive_ids"].numpy()
        covered = triangle != _NOTHING
        a, b, c = (self._corners[triangle[covered], i] for i in range(3))
        second, third = np.split(seen["primitive_uvs"].numpy()[covered], 2, axis=1)
        return covered, a + second * (b - a) + third * (c - a)
