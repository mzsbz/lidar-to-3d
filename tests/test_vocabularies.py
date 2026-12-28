"""Pins the members of every closed vocabulary, so that a change to one is deliberate."""

from lidar_to_3d.export import ModelFormat
from lidar_to_3d.pipeline import Stage
from rebuild.church.kit import Material
from rebuild.drawings import Light
from rebuild.outlines import Mark, Runs
from rebuild.parts import Action, Check, Facing, Region, Seen
from rebuild.views import Axis, Side


def test_model_formats() -> None:
    assert [str(member) for member in ModelFormat] == ["glb", "fbx", "obj"]


def test_stages_in_the_order_they_run() -> None:
    assert [str(member) for member in Stage] == ["ingest", "meshing", "texturing", "export"]


def test_regions_in_the_order_they_are_built() -> None:
    assert [str(member) for member in Region] == [
        "front",
        "towers",
        "nave",
        "rear_wing",
        "surroundings",
    ]


def test_words_of_the_parts_list() -> None:
    assert [str(member) for member in Action] == ["build", "leave out"]
    assert [str(member) for member in Seen] == ["seen", "partly seen", "invented"]


def test_words_of_the_reasons() -> None:
    assert [str(member) for member in Check] == ["parts list", "distance", "thin surface"]
    # The order stands for the axes: x, y, z, and for each the direction against it first.
    assert [str(member) for member in Facing] == ["left", "right", "front", "back", "down", "up"]


def test_lights() -> None:
    assert [str(member) for member in Light] == ["none", "soft", "grey", "afternoon", "overcast"]


def test_materials_of_the_kit() -> None:
    """A name joins this list together with its material and its sample."""
    assert [str(member) for member in Material] == [
        "red plaster",
        "white plaster",
        "blue plaster",
        "light blue plaster",
        "cream plaster",
        "cement",
        "sandstone",
        "roof tile",
        "painted wood",
        "flaked wood",
        "painted metal",
        "blue metal",
        "rusty metal",
        "bare metal",
        "bronze",
        "clear glass",
        "dark glass",
        "light glass",
        "coloured glass",
        "asphalt",
        "earth",
        "grass",
        "paving",
    ]


def test_kinds_of_marks_on_a_wall() -> None:
    assert [str(member) for member in Mark] == ["repair", "faded", "stain", "writing", "crack"]


def test_directions_of_a_stain() -> None:
    assert [str(member) for member in Runs] == ["down", "across"]


def test_words_for_views_and_sections() -> None:
    assert [str(member) for member in Side] == ["front", "back", "left", "right", "top"]
    assert [str(member) for member in Axis] == ["x", "y", "z"]
