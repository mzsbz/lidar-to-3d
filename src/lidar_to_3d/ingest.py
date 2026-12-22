"""Reading LiDAR scans."""

from pathlib import Path

import open3d as o3d


def load_point_cloud(path: Path) -> o3d.geometry.PointCloud:
    """Read a PLY scan.

    Open3D only logs a warning for an unreadable file and returns an empty
    cloud, so an empty result is raised here as an error.
    """
    if not path.is_file():
        raise FileNotFoundError(path)
    cloud = o3d.io.read_point_cloud(path, format="ply")
    if cloud.is_empty():
        raise ValueError(f"no points could be read from {path}")
    return cloud
