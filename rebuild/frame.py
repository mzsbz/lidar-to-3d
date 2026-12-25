"""Measures the frame of a building on today's model and on the scan."""

from functools import partial
from pathlib import Path

import numpy as np

from lidar_to_3d import LidarTo3dError, ingest, ply, workers
from rebuild import scan, surface
from rebuild.box import Box
from rebuild.building import Building, Frame, turn
from rebuild.surface import Surface

_UPRIGHT = 0.1  # the largest vertical part of a wall's normal
_NEARLY = 0.3  # degrees around the main direction that still count for it
_TOP = 0.15  # the share of the height in which the front is looked for
_WALL_BIN = 0.01  # metres
_WALL_DEPTH = 0.03  # metres around the most common position that still count for it


def measure(building: Building, scan_path: Path, model_path: Path) -> Frame:
    """The frame as it follows from the files, whatever is recorded."""
    header = ingest.check_scan(scan_path)
    model = surface.read_model(model_path)
    front = _front(model)
    turned = Surface(model.vertices @ turn(front).T, model.triangles)
    boxes = building.measure
    left = _wall(turned, boxes.left, "left", 0, -1)
    right = _wall(turned, boxes.right, "right", 0, 1)
    wall = _wall(turned, boxes.front, "front", 1, -1)
    ground = _ground(scan_path, header, front, boxes.ground)
    origin = ((left + right) / 2, wall, ground)
    # To a tenth of a millimetre. More digits would only look exact.
    x, y, z = (round(value, 4) for value in origin)
    return Frame(round(front, 4), (x, y, z), header.points, scan_path.stat().st_size)


def difference(recorded: Frame, measured: Frame) -> str:
    """In words, with the sign of measured minus recorded."""
    degrees = (measured.front - recorded.front + 180) % 360 - 180
    x, y, z = np.subtract(measured.origin, recorded.origin) * 1000
    return f"{degrees:+.4f} degrees; {x:+.1f} mm in x, {y:+.1f} mm in y, {z:+.1f} mm in z"


def _front(model: Surface) -> float:
    """The direction in which the front faces, in degrees."""
    is_wall = np.abs(model.normals[:, 2]) < _UPRIGHT
    areas = model.areas[is_wall]
    if not areas.sum() > 0:
        raise LidarTo3dError("the model has no upright walls, so its front cannot be found")
    x, y, _ = model.normals[is_wall].T
    angles = np.degrees(np.arctan2(y, x)) % 90
    counts, edges = np.histogram(angles, bins=900, range=(0, 90), weights=areas)
    around = counts + np.roll(counts, 1) + np.roll(counts, -1)
    main = float(edges[around.argmax()] + 0.05)
    for _ in range(20):
        apart = (angles - main + 45) % 90 - 45
        near = np.abs(apart) < _NEARLY
        main += float(np.average(apart[near], weights=areas[near]))
    # The four walls differ by a quarter turn. The front is where the highest parts are.
    middles = model.corners.mean(axis=1)
    low, high = middles.min(axis=0), middles.max(axis=0)
    is_top = middles[:, 2] > high[2] - _TOP * (high[2] - low[2])
    top = np.average(middles[is_top], axis=0, weights=model.areas[is_top] + 1e-12)
    ways = main + 90 * np.arange(4)
    directions = np.column_stack([np.cos(np.radians(ways)), np.sin(np.radians(ways))])
    # From the middle of the walls: ground reaches farther on one side than on another.
    centre = np.average(middles[is_wall], axis=0, weights=areas)
    return float(ways[np.argmax(directions @ (top - centre)[:2])] % 360)


def _wall(turned: Surface, box: Box, name: str, axis: int, sign: int) -> float:
    """Where along an axis most of the wall lies that faces this way in the box."""
    middles = turned.corners.mean(axis=1)
    found = box.holds(middles) & (turned.normals[:, axis] * sign > 0.9)
    places, areas = middles[found, axis], turned.areas[found]
    if not areas.sum() > 0:
        raise LidarTo3dError(f"no wall faces the right way in the box '{name}' of [measure]")
    bins = np.arange(places.min() - _WALL_BIN, places.max() + 2 * _WALL_BIN, _WALL_BIN)
    counts, edges = np.histogram(places, bins=bins, weights=areas)
    near = np.abs(places - edges[counts.argmax()] - _WALL_BIN / 2) < _WALL_DEPTH
    return _median(places[near], areas[near])


def _median(values: np.ndarray, weights: np.ndarray) -> float:
    order = np.argsort(values)
    total = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(total, total[-1] / 2)])


def _ground(path: Path, header: ply.Header, front: float, box: Box) -> float:
    measure = partial(_heights, path, header, front, box)
    with workers.pool() as pool:
        heights = list(scan.each_piece(pool, measure, path, header))
    found = np.concatenate(heights)
    if not len(found):
        raise LidarTo3dError("the scan has no point in the box 'ground' of [measure]")
    return float(np.median(found))


def _heights(
    path: Path, header: ply.Header, front: float, box: Box, piece: ply.Piece
) -> np.ndarray:
    """Runs in a process of its own."""
    positions, _ = ply.read(path, header, piece)
    turned = positions @ turn(front).T
    return turned[box.holds(turned), 2]
