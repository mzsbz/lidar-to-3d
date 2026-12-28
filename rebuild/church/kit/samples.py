"""The samples on which the user judges the kit. rebuild/samples.py says what one is."""

from importlib import import_module
from typing import Any

from rebuild.box import Box
from rebuild.church.kit import red_wall
from rebuild.samples import Sample
from rebuild.views import Camera, Side, View

type Place = tuple[float, float, float]


def _sample(
    name: str,
    title: str,
    side: Side,
    box: tuple[float, ...],
    scale: float,
    position: Place,
    target: Place,
    lens: float = 50,
    module: str = "material_samples",
    size: tuple[int, int] = (1200, 800),
) -> Sample:
    """The function with the same name in that module of the kit builds it."""

    def build(stage: Any) -> None:
        maker = getattr(import_module(f"rebuild.church.kit.{module}"), name.replace("-", "_"))
        maker(stage)

    camera = Camera(name, position, target, lens, size)
    return Sample(name, title, camera, build, View(name, side, Box.of(list(box)), scale))


def _of_a_builder(*args: Any, **more: Any) -> Sample:
    return _sample(*args, module="builder_samples", **more)


def _of_a_plaster(
    name: str, title: str, box: tuple[float, ...], scale: float, position: Place, target: Place
) -> Sample:
    module = "plaster_samples"
    return _sample(name, title, Side.FRONT, box, scale, position, target, 40, module=module)


def _every_mark(stage: Any) -> None:
    from rebuild.church.kit.plaster_samples import every_mark

    every_mark(stage)


def _roof_tile(stage: Any) -> None:
    from rebuild.church.kit.roofs import tiled_roof

    # The plane of the scan's points there.
    slope = [(x, y, 14.2234 - 0.5314 * (x - 3.8)) for x, y in
             ((4.8, 12.8), (4.8, 14.4), (2.95, 14.4), (2.95, 12.8))]  # fmt: skip
    stage.add(tiled_roof([slope]).slopes[0], "Piece of the nave roof")


# What matters most comes first, because the sheet is long and looked at on a phone. A title is
# short enough for one line of it.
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
    Sample(
        "flaked-wall",
        "The same wall where its red scales off",
        Camera("flaked-wall", (12.35, 19.85, 3.35), (10.81, 20.6, 3.8), 40, (1500, 1100)),
        red_wall.flaked,
        View("flaked-wall", Side.RIGHT, Box.of([10.4, 19.55, 3.0, 12.4, 21.5, 4.65]), 500),
    ),
    _of_a_plaster(
        "white-plaster", "White plaster of the front", (2.5, -0.1, 3.3, 5.3, 0.2, 5.4), 400,
        (5.6, -2.4, 4.0), (3.95, 0.0, 4.35),
    ),
    _of_a_plaster(
        "blue-plaster", "Blue plaster of a tower", (7.8, -0.4, 1.5, 11.1, 0.2, 3.7),
        360, (11.0, -3.3, 2.9), (9.45, -0.1, 2.6),
    ),
    _of_a_plaster(
        "light-blue-plaster", "Light blue foot of a bell chamber",
        (-11.5, -0.1, 11.6, -9.7, 0.4, 12.9), 500, (-9.6, -2.6, 12.9), (-10.6, 0.05, 12.25),
    ),
    _of_a_plaster(
        "cream-plaster", "Cream plaster of a spire", (-10.65, 0.8, 21.4, -8.4, 2.2, 23.4), 400,
        (-7.9, -2.3, 22.0), (-9.5, 1.3, 22.4),
    ),
    _of_a_builder(
        "cornice", "Cornice, where white meets blue", Side.FRONT,
        (10.15, -1.0, 10.45, 12.5, 0.3, 11.6), 400, (13.0, -2.9, 10.3), (11.3, -0.2, 11.0),
        42,
    ),
    _of_a_builder(
        "crumbled-cornice", "Cornice with crumbled lime", Side.TOP,
        (8.9, -0.75, 11.2, 10.4, -0.1, 11.6), 400, (10.75, -1.7, 11.95), (9.82, -0.6, 11.4),
        45,
    ),
    _of_a_builder(
        "front-window", "Front window with its balcony", Side.FRONT,
        (-1.0, -0.45, 6.35, 1.11, 0.3, 9.95), 300, (1.75, -4.6, 7.7), (0.055, 0.0, 8.1),
        40, size=(900, 1200),
    ),
    _of_a_builder(
        "nave-window", "Nave window with its balcony", Side.RIGHT,
        (10.4, 16.8, 6.5, 11.3, 18.7, 9.45), 300, (14.8, 16.2, 7.6), (10.9, 17.75, 7.95),
        40, size=(900, 1200),
    ),
    _of_a_builder(
        "rear-window", "Lower window of the rear wing", Side.LEFT,
        (-9.7, 33.7, 2.35, -9.1, 35.7, 5.4), 300, (-13.0, 36.0, 3.6), (-9.35, 34.7, 3.85),
        40, size=(900, 1200),
    ),
    _of_a_builder(
        "tower-window", "Round window of a tower", Side.FRONT,
        (-10.1, -0.3, 8.6, -8.85, 0.2, 9.85), 400, (-8.7, -2.4, 9.0), (-9.484, -0.1, 9.233),
        50,
    ),
    _of_a_builder(
        "tower-window-panes", "The same with its light panes", Side.FRONT,
        (-10.1, -0.3, 8.6, -8.85, 0.2, 9.85), 400, (-8.7, -2.4, 9.0), (-9.484, -0.1, 9.233),
        50,
    ),
    _of_a_builder(
        "nave-round-window", "Round nave window with bare irons", Side.RIGHT,
        (10.4, 16.95, 4.1, 11.0, 18.6, 5.7), 400, (13.3, 16.2, 4.7), (10.85, 17.77, 4.9),
    ),
    _of_a_builder(
        "side-door", "Side door", Side.RIGHT,
        (10.4, 26.0, 1.2, 11.1, 28.1, 5.6), 300, (15.6, 25.4, 2.9), (10.8, 27.05, 3.35),
        40, size=(900, 1200),
    ),
    _of_a_builder(
        "main-door-leaf", "Main door, one leaf swung inwards", Side.RIGHT,
        (-2.4, 0.2, 1.05, -1.1, 1.5, 4.95), 300, (3.2, 2.1, 2.9), (-1.6, 0.85, 3.0),
        42, size=(900, 1200),
    ),
    Sample(
        "every-mark",
        "All kinds of marks, all invented",
        Camera("every-mark", (5.0, 1.1, 1.0), (0.0, 1.86, 0.84), 40, (1500, 750)),
        _every_mark,
    ),
    _of_a_builder(
        "roof", "Nave roof with its ridge", Side.TOP,
        (-1.6, 12.9, 14, 1.8, 14.9, 17), 400, (3.6, 10.9, 17.9), (0.15, 13.9, 15.85),
        45,
    ),
    _of_a_builder(
        "sagging-roof", "Sunken nave roof with two light tiles", Side.TOP,
        (5.4, 23.9, 10.5, 9.4, 28.7, 14), 250, (12.6, 21.6, 14.2), (7.6, 26.3, 12.2), 40,
    ),
    _of_a_builder(
        "low-wall", "Low wall with a pier and a corner block", Side.RIGHT,
        (10.3, 24.9, 10.66, 11.5, 32.15, 11.75), 200, (15.0, 23.6, 12.5), (11.0, 28.5, 11.0), 32,
    ),
    Sample(
        "roof-tile",
        "Roof tile",
        Camera("roof-tile", (6.0, 12.0, 14.9), (3.85, 13.6, 14.15), 50, (1200, 900)),
        _roof_tile,
        View("roof-tile", Side.TOP, Box.of([3.0, 13.0, 10, 4.6, 14.2, 17]), 500),
    ),
    _sample(
        "sandstone", "Sandstone", Side.FRONT, (-1.72, -0.2, 1.6, -1.2, 0.35, 3.2), 500,
        (-0.55, -1.5, 2.65), (-1.46, 0.0, 2.35),
    ),
    _sample(
        "cement", "Cement", Side.FRONT, (6.6, -1.6, 0.05, 9.0, -1.0, 1.0), 400,
        (6.9, -3.2, 1.45), (7.9, -1.35, 0.55),
    ),
    _sample(
        "worn-cement", "Worn cement: left end of the platform", Side.FRONT,
        (-13.2, -1.6, 0.2, -9.4, -1.0, 1.0), 400, (-13.6, -3.6, 1.5), (-11.9, -1.35, 0.55), 40,
    ),
    _sample(
        "painted-wood", "Painted wood", Side.RIGHT, (10.5, 7.95, 2.55, 11.0, 8.95, 4.1), 500,
        (12.1, 7.6, 3.5), (10.66, 8.4, 3.3),
    ),
    _sample(
        "painted-metal", "Painted metal", Side.RIGHT, (12.7, 3.5, 0.95, 13.1, 7.0, 2.0), 300,
        (14.1, 4.7, 2.0), (12.9, 4.35, 1.6),
    ),
    _sample(
        "blue-metal", "Blue metal: cross on the gable", Side.FRONT,
        (-0.4, 0.5, 17.75, 0.67, 0.9, 19.15), 500, (0.75, -2.6, 18.3), (0.135, 0.68, 18.5),
    ),
    _sample(
        "bronze", "Bronze", Side.FRONT, (-9.9, 0.6, 14.9, -9.05, 1.6, 15.65), 600,
        (-9.0, -0.3, 15.5), (-9.49, 1.05, 15.27),
    ),
    _sample(
        "clear-glass", "Clear glass", Side.FRONT, (-0.42, 0.0, 7.85, 0.55, 0.3, 8.6), 500,
        (0.9, -1.8, 8.0), (0.06, 0.19, 8.2),
    ),
    _sample(
        "coloured-glass", "Coloured glass", Side.FRONT, (-0.55, 0.0, 9.0, 0.68, 0.3, 9.6), 500,
        (0.6, -1.4, 9.0), (0.06, 0.19, 9.27),
    ),
    _sample(
        "paving", "Paving of the forecourt", Side.TOP, (8.5, -6.0, -1, 12.3, -3.1, 1), 300,
        (11.4, -8.3, 1.3), (10.2, -5.0, -0.08), 40,
    ),
    _sample(
        "asphalt", "Asphalt", Side.TOP, (5, -8.5, -1, 8, -6.5, 1), 300,
        (5.6, -10.0, 1.4), (6.4, -7.7, -0.17),
    ),
    _sample(
        "earth", "Earth", Side.TOP, (14.8, 41.7, 0.8, 16.8, 43.1, 2.4), 400,
        (15.4, 40.3, 3.2), (15.8, 42.3, 1.73),
    ),
    _sample(
        "grass", "Grass", Side.TOP, (15.0, 36.9, 0.8, 17.5, 38.6, 2.4), 400,
        (15.9, 34.8, 3.2), (16.2, 37.6, 1.57),
    ),
]  # fmt: skip
