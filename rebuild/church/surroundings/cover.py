"""What covers the soil: where the scan shows grass, bare earth and dry leaves. NumPy alone.

Read from pictures of the scan from straight above, with 60 to 220 pixels for each metre, where
earth has 1.3 times the light of the grass beside it. Trees threw their shade on most of it, and two
photos of different light meet on the left lawn at y 40, so only how the places differ is seen, and
not each colour. How the grass thins out at a line is invented, because a kerb stood there.
"""

from collections.abc import Sequence
from dataclasses import astuple, dataclass

import numpy as np

from rebuild.church.surroundings import plan


@dataclass(frozen=True)
class Spot:
    """A place on the soil. It fades into those around it."""

    x: float
    y: float
    wide: float  # metres along x and along y until little is left of it
    deep: float
    grown: float  # -1 bare earth, 0 patchy grass, 1 thick
    green: float = 0.0  # -1 dry, 1 fresh
    brown: float = 0.0  # 0 red earth, 1 brown
    litter: float = 0.0  # 0 clean, 1 full of dry leaves


LAWN_LEFT = (
    Spot(-15.0, 30.2, 1.6, 1.2, 0.35, 0.15, 0.2, 0.1),
    Spot(-14.6, 32.3, 1.4, 1.2, 0.0, 0.25, 0.4, 0.45),
    Spot(-15.0, 34.3, 1.5, 1.3, -0.1, 0.2, 0.5, 0.5),
    Spot(-15.0, 36.6, 1.5, 1.2, 0.7, 0.8, 0.4, 0.1),
    Spot(-15.2, 38.8, 1.5, 1.3, 0.75, 0.9, 0.4, 0.1),
    Spot(-15.4, 40.6, 1.2, 0.6, -0.35, -0.2, 0.7, 0.45),
    Spot(-15.4, 42.2, 0.8, 1.2, 0.0, -0.3, 0.6, 0.45),
    Spot(-14.6, 42.6, 0.4, 1.4, 0.3, -0.45, 0.4, 0.2),
    Spot(-14.0, 44.2, 0.4, 1.4, 0.4, 0.45, 0.3, 0.1),
    Spot(-15.3, 44.4, 0.8, 1.0, -0.05, -0.2, 0.7, 0.55),
    Spot(-15.2, 46.2, 0.9, 0.7, -0.3, 0.0, 0.8, 0.6),
)
LAWN_RIGHT = (
    Spot(16.3, 25.9, 2.2, 0.8, -1.0, 0.0, 0.3, 0.5),
    Spot(15.6, 28.2, 1.2, 1.3, -0.95, 0.0, 0.45, 0.6),
    Spot(17.6, 27.8, 1.0, 1.4, -0.9, 0.0, 0.3, 0.45),
    Spot(17.4, 30.0, 1.2, 1.0, -1.0, 0.0, 0.05, 0.1),
    Spot(15.4, 30.3, 0.6, 0.9, -0.75, -0.2, 0.3, 0.45),
    Spot(16.7, 31.6, 1.0, 0.5, -0.6, -0.2, 0.3, 0.4),
    Spot(15.9, 32.9, 0.8, 0.8, 0.35, 0.45, 0.1, 0.05),
    Spot(17.7, 33.4, 0.9, 1.1, -0.35, -0.25, 0.2, 0.25),
    Spot(15.2, 34.6, 0.6, 1.2, 0.15, -0.55, 0.1, 0.1),
    Spot(16.8, 35.6, 1.4, 1.1, 0.1, 0.1, 0.1, 0.1),
    Spot(14.4, 37.4, 0.7, 1.3, 0.2, -0.7, 0.0, 0.05),
    Spot(13.7, 39.6, 0.5, 1.3, 0.1, -0.7, 0.0, 0.05),
    Spot(15.2, 38.8, 0.8, 1.4, 0.0, -0.1, 0.1, 0.1),
    Spot(16.9, 38.6, 1.0, 1.0, 0.5, 0.5, 0.0, 0.0),
    Spot(18.0, 40.6, 0.7, 1.1, 0.2, 0.15, 0.0, 0.0),
    Spot(15.6, 41.0, 1.4, 0.5, -0.45, -0.2, 0.0, 0.0),
    Spot(14.2, 41.4, 0.6, 0.7, -0.6, -0.5, 0.0, 0.05),
    Spot(16.2, 42.6, 1.9, 1.0, -1.05, 0.0, 0.0, 0.0),
    Spot(18.0, 43.0, 0.7, 0.8, -0.8, 0.0, 0.2, 0.2),
)
BANK = (
    Spot(-9.4, 53.8, 0.9, 1.4, 0.35, -0.05, 0.3, 0.15),
    Spot(-9.0, 52.2, 0.9, 0.5, -0.4, 0.0, 0.5, 0.2),
    Spot(-8.6, 51.2, 1.6, 0.5, -0.65, 0.1, 0.6, 0.45),
    Spot(-7.4, 53.3, 1.0, 1.2, -0.6, 0.0, 0.7, 0.5),
    Spot(-5.6, 52.2, 1.2, 1.0, -0.55, 0.0, 0.7, 0.6),
    Spot(-4.6, 54.3, 1.2, 0.8, -0.1, -0.1, 0.5, 0.4),
    Spot(-3.2, 51.4, 1.4, 0.6, 0.05, 0.3, 0.5, 0.35),
    Spot(-1.8, 53.4, 1.1, 1.0, 0.45, 0.5, 0.4, 0.15),
    Spot(0.4, 52.2, 1.5, 1.2, 0.35, 0.35, 0.4, 0.2),
    Spot(1.8, 54.2, 1.6, 0.8, 0.4, -0.3, 0.4, 0.2),
    Spot(3.4, 52.4, 1.2, 1.2, 0.2, 0.1, 0.4, 0.25),
    Spot(5.8, 53.0, 1.1, 1.6, -0.9, -0.2, 0.35, 0.2),
    Spot(8.2, 53.0, 1.5, 1.8, -0.5, -0.1, 0.5, 0.55),
)
BED_LEFT = (
    Spot(-13.4, 53.6, 0.4, 1.2, 0.35, -0.35, 0.3, 0.1),
    Spot(-14.5, 53.9, 0.9, 0.9, 0.05, 0.0, 0.6, 0.45),
    Spot(-14.2, 51.6, 1.4, 0.7, -1.0, 0.0, 0.3, 0.15),
)
BED_RIGHT = (
    Spot(14.0, 49.6, 1.0, 1.8, -0.7, -0.2, 0.4, 0.45),
    Spot(16.6, 48.4, 1.6, 1.4, -0.75, 0.0, 0.5, 0.5),
    Spot(15.0, 53.0, 1.6, 1.8, -0.35, 0.0, 0.5, 0.5),
)
# Behind y 55.7 the path is grey with leaves, and grass comes up along the rim.
UPPER_PATH = (
    Spot(-14.4, 55.6, 1.0, 0.8, -0.5, -0.1, 0.8, 0.55),
    Spot(-11.6, 55.4, 1.6, 0.3, -1.0, 0.0, 0.65, 0.2),
    Spot(-8.6, 55.3, 1.4, 0.3, -0.7, 0.0, 0.7, 0.3),
    Spot(-5.2, 55.3, 1.6, 0.3, -0.45, -0.1, 0.8, 0.45),
    Spot(-0.8, 55.3, 2.2, 0.3, -0.4, -0.1, 0.8, 0.4),
    Spot(4.4, 55.3, 2.2, 0.3, -0.75, -0.3, 0.7, 0.45),
    Spot(9.4, 55.4, 2.2, 0.5, -0.8, 0.0, 0.8, 0.6),
    Spot(-9.5, 56.0, 3.0, 0.3, -1.0, 0.0, 0.95, 0.7),
    Spot(-2.5, 56.0, 3.0, 0.3, -0.85, 0.0, 1.0, 0.8),
    Spot(4.5, 56.0, 3.0, 0.3, -0.9, 0.0, 1.0, 0.75),
    Spot(12.0, 55.8, 1.8, 0.5, -0.8, 0.0, 0.8, 0.6),
)

_THIN = (0.03, 0.50)  # metres from a line: nothing grows, and the grass is as it is further in
_DUST = 0.22  # how much brown lies on the red earth everywhere


def at(
    places: np.ndarray, spots: Sequence[Spot], line: Sequence[plan.Pair] = (), seed: int = 0
) -> np.ndarray:
    """What lies at places, n x 2: a row for each with `grown`, `green`, `brown` and `litter`.

    From the `line` of the soil inwards the grass comes only slowly.
    """
    numbers = np.array([astuple(spot) for spot in spots])
    away = (places[:, None] - numbers[:, :2]) / numbers[:, 2:4]
    # So that a place far from all of them is like the nearest one.
    squares = (away**2).sum(axis=2)
    weight = np.exp(squares.min(axis=1, keepdims=True) - squares)
    result = weight @ numbers[:, 4:] / weight.sum(axis=1, keepdims=True)
    broad, fine = (clouds(places, seed + i, long) for i, long in enumerate((2.6, 0.9)))
    result[:, 0] += 0.15 * broad + 0.16 * fine
    result[:, 1] += 0.18 * clouds(places, seed + 2, 1.7)
    if line:
        inside = plan.away(places, line) + 0.16 * fine
        share = np.clip((inside - _THIN[0]) / (_THIN[1] - _THIN[0]), 0, 1)
        result[:, 0] = np.minimum(result[:, 0], -1.05 + share * (result[:, 0] + 1.05))
    result[:, 2] += _DUST
    result[:, 2:] = np.clip(result[:, 2:], 0, 1)
    return result


def clouds(places: np.ndarray, seed: int, long: float) -> np.ndarray:
    """Soft clouds about that many metres long, around 0. Two thirds lie between -1 and 1."""
    random = np.random.default_rng(seed + 700)
    ways, begins = random.uniform(0, 2 * np.pi, (2, 14))
    lengths = long * random.uniform(0.55, 1.6, 14)
    waves = np.stack([np.cos(ways), np.sin(ways)]) * 2 * np.pi / lengths
    return np.sin(places @ waves + begins).sum(axis=1) / np.sqrt(7)
