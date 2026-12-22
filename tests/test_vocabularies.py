"""Pins the members of every closed vocabulary, so that a change to one is deliberate."""

from lidar_to_3d.export import ModelFormat
from lidar_to_3d.pipeline import Stage


def test_model_formats() -> None:
    assert [str(member) for member in ModelFormat] == ["glb", "fbx", "obj"]


def test_stages_in_the_order_they_run() -> None:
    assert [str(member) for member in Stage] == ["ingest", "meshing", "texturing", "export"]
