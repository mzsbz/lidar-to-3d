from pathlib import Path

import numpy as np
import pytest

from lidar_to_3d.ingest import load_point_cloud

COLOURED_SCAN = """\
ply
format ascii 1.0
element vertex 3
property float x
property float y
property float z
property uchar red
property uchar green
property uchar blue
end_header
0 0 0 255 0 0
1 0 0 0 255 0
0 2 0 0 0 255
"""


def test_loads_points_and_colours_from_a_ply(tmp_path: Path) -> None:
    scan = tmp_path / "scan.ply"
    scan.write_text(COLOURED_SCAN)

    cloud = load_point_cloud(scan)

    np.testing.assert_allclose(np.asarray(cloud.points), [[0, 0, 0], [1, 0, 0], [0, 2, 0]])
    np.testing.assert_allclose(np.asarray(cloud.colors), np.eye(3))


def test_rejects_a_file_without_readable_points(tmp_path: Path) -> None:
    scan = tmp_path / "scan.ply"
    scan.write_text("not a ply file")

    with pytest.raises(ValueError, match="no points"):
        load_point_cloud(scan)
