"""Pins the members of every closed vocabulary, so that a change to one is deliberate."""

from lidar_to_3d.export import ModelFormat


def test_model_formats() -> None:
    assert [str(member) for member in ModelFormat] == ["glb", "obj"]
