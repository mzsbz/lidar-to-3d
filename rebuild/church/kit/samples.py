"""The samples on which the user judges the kit. rebuild/samples.py says what one is."""

from rebuild.box import Box
from rebuild.church.kit import red_wall
from rebuild.samples import Sample
from rebuild.views import Camera, Side, View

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
]
