"""The scan's file, read in pieces."""

from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path

from lidar_to_3d import ply, workers


def each_piece[Result](
    pool: workers.Pool,
    function: Callable[[ply.Piece], Result],
    path: Path,
    header: ply.Header,
) -> Iterator[Result]:
    """Run a function on every piece of the scan, and give the results in the scan's order.

    Raises when the file ends before its last point.
    """
    spans = ply.cut(path, header)
    counts = list(pool.map(partial(ply.count, path, header), spans))
    return pool.map(function, ply.pieces(path, header, spans, counts))
