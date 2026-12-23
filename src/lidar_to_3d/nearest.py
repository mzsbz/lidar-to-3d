"""The nearest points to any place."""

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import open3d as o3d


class Nearest:
    """Finds the nearest of these points."""

    def __init__(self, points: np.ndarray) -> None:
        # Takes about a second, which every process that ingest starts would pay as well.
        import open3d as o3d

        self._count = len(points)
        self._search = o3d.core.nns.NearestNeighborSearch(_tensor(points))
        self._search.knn_index()

    def find(self, places: np.ndarray, count: int) -> tuple[np.ndarray, np.ndarray]:
        """The numbers of the points nearest to each place and their distances, nearest first.

        There are fewer than `count` of them if there are fewer points.
        """
        numbers, squares = self._search.knn_search(_tensor(places), min(count, self._count))
        return numbers.numpy(), np.sqrt(squares.numpy())


def _tensor(positions: np.ndarray) -> "o3d.core.Tensor":
    import open3d as o3d

    return o3d.core.Tensor.from_numpy(np.ascontiguousarray(positions, dtype=np.float32))
