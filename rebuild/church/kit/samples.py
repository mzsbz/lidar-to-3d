"""The samples on which the user judges the kit. rebuild/samples.py says what one is."""

from collections.abc import Callable
from typing import Any

from rebuild.box import Box
from rebuild.church.kit import red_wall
from rebuild.samples import Sample
from rebuild.views import Camera, Side, View

type Place = tuple[float, float, float]


def _of_a_material(
    name: str,
    title: str,
    side: Side,
    box: tuple[float, ...],
    scale: float,
    position: Place,
    target: Place,
    lens: float = 50,
) -> Sample:
    """The function in material_samples.py with the same name builds it."""

    def build(stage: Any) -> None:
        from rebuild.church.kit import material_samples

        maker: Callable[[Any], None] = getattr(material_samples, name.replace("-", "_"))
        maker(stage)

    camera = Camera(name, position, target, lens, (1200, 900))
    return Sample(name, title, camera, build, View(name, side, Box.of(list(box)), scale))


def _roof_tile(stage: Any) -> None:
    from rebuild.church.kit.roofs import tiled_roof

    # The plane of the scan's points there.
    slope = [(x, y, 14.2234 - 0.5314 * (x - 3.8)) for x, y in
             ((4.8, 12.8), (4.8, 14.4), (2.95, 14.4), (2.95, 12.8))]  # fmt: skip
    stage.add(tiled_roof([slope]).slopes[0], "Piece of the nave roof")


SAMPLES: list[Sample] = [
    Sample(
        "red-wall",
        "Red wall with its repairs",
        Camera("red-wall", (12.65, 20.05, 2.95), (10.8, 21.25, 3.3), 26, (1600, 1100)),
        red_wall.build,
        View(
            "red-wall",
            Side.RIGHT,
            Box.of([10.4, red_wall.START, red_wall.FOOT, 12.4, red_wall.END, red_wall.TOP]),
            300,
        ),
    ),
    _of_a_material(
        "cement", "Cement", Side.FRONT, (6.6, -1.6, 0.05, 9.0, -1.0, 1.0), 400,
        (6.9, -3.2, 1.45), (7.9, -1.35, 0.55),
    ),
    _of_a_material(
        "sandstone", "Sandstone", Side.FRONT, (-1.72, -0.2, 1.6, -1.2, 0.35, 3.2), 500,
        (-0.55, -1.5, 2.65), (-1.46, 0.0, 2.35),
    ),
    Sample(
        "roof-tile",
        "Roof tile",
        Camera("roof-tile", (6.0, 12.0, 14.9), (3.85, 13.6, 14.15), 50, (1200, 900)),
        _roof_tile,
        View("roof-tile", Side.TOP, Box.of([3.0, 13.0, 10, 4.6, 14.2, 17]), 500),
    ),
    _of_a_material(
        "painted-wood", "Painted wood", Side.RIGHT, (10.5, 7.95, 2.55, 11.0, 8.95, 4.1), 500,
        (12.1, 7.6, 3.5), (10.66, 8.4, 3.3),
    ),
    _of_a_material(
        "painted-metal", "Painted metal", Side.RIGHT, (12.7, 3.5, 0.95, 13.1, 7.0, 2.0), 300,
        (14.1, 4.7, 2.0), (12.9, 4.35, 1.6),
    ),
    _of_a_material(
        "bare-metal", "Bare metal", Side.RIGHT, (10.4, 17.2, 4.3, 11.0, 18.35, 5.5), 500,
        (11.7, 17.4, 4.95), (10.72, 17.77, 4.9),
    ),
    _of_a_material(
        "bronze", "Bronze", Side.FRONT, (-9.9, 0.6, 14.9, -9.05, 1.6, 15.65), 600,
        (-9.0, -0.3, 15.5), (-9.49, 1.05, 15.27),
    ),
    _of_a_material(
        "clear-glass", "Clear glass", Side.FRONT, (-0.42, 0.0, 7.6, 0.55, 0.3, 8.8), 500,
        (0.9, -1.8, 8.0), (0.06, 0.19, 8.2),
    ),
    _of_a_material(
        "coloured-glass", "Coloured glass", Side.FRONT, (-0.55, 0.0, 9.0, 0.68, 0.3, 9.6), 500,
        (0.6, -1.4, 9.0), (0.06, 0.19, 9.27),
    ),
    _of_a_material(
        "asphalt", "Asphalt", Side.TOP, (5, -8.5, -1, 8, -6.5, 1), 300,
        (5.6, -10.0, 1.4), (6.4, -7.7, -0.17),
    ),
    _of_a_material(
        "earth", "Earth", Side.TOP, (14.8, 41.6, 0.8, 16.8, 43.2, 2.4), 400,
        (15.4, 40.3, 3.2), (15.8, 42.3, 1.73),
    ),
    _of_a_material(
        "grass", "Grass", Side.TOP, (15.0, 36.5, 0.8, 17.5, 39.0, 2.4), 400,
        (15.9, 34.8, 3.2), (16.2, 37.6, 1.57),
    ),
]  # fmt: skip
