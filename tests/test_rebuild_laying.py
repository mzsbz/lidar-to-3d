"""Where the stones of a paving lie: they fill the room around a border once, without Blender."""

from collections import Counter

import numpy as np
import pytest

from rebuild.church.kit import borders
from rebuild.church.kit.borders import Inlay, Net
from rebuild.church.kit.laying import Course

STONE = 0.06


def ring(random: np.random.Generator, x: float, y: float) -> list[tuple[float, float]]:
    """A closed line with some bays, up to a metre away from its middle."""
    turn = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    bays = 1 + 0.35 * np.sin(random.integers(1, 4) * turn + random.uniform(0, 6))
    far = random.uniform(0.2, 0.7) * bays
    flat = random.uniform(0.4, 1)
    return list(zip(x + far * np.cos(turn), y + flat * far * np.sin(turn), strict=True))


def area(corners: np.ndarray) -> float:
    """Against the clock it is above 0."""
    x, y = corners.T
    return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2)


def check(net: Net) -> None:
    """Every side belongs to two stones, or to one and the plain, and no stone is a crumb."""
    sides = Counter(
        side for stone in net.stones for side in zip(stone, [*stone[1:], stone[0]], strict=True)
    )
    rim = {*net.rim, *((b, a) for a, b in net.rim)}
    assert max(sides.values()) == 1
    assert all((b, a) in sides or (a, b) in rim for a, b in sides)
    assert all(((a, b) in sides) != ((b, a) in sides) for a, b in net.rim)
    assert min(area(net.places[stone]) for stone in net.stones) > 0.05 * STONE**2


@pytest.mark.parametrize("seed", range(6))
def test_the_stones_around_a_border_fill_their_room_once(seed: int) -> None:
    random = np.random.default_rng(seed)
    inlay = Inlay(ring(random, 3, 2))

    (net,) = borders.nets([inlay], Course(random.uniform(0, 90), seed), STONE, seed)

    check(net)
    light = sum(
        area(net.places[stone])
        for stone, number in zip(net.stones, net.inlay, strict=True)
        if number == 0
    )
    assert light == pytest.approx(area(np.array(inlay.outline)), rel=0.03)


def test_a_border_at_a_wall_is_not_laid_on_below_the_wall() -> None:
    floor = [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)]
    border = Inlay([(0.5, 1.7), (3.5, 1.7), (3.5, 2.0), (0.5, 2.0)])

    (net,) = borders.nets([border], Course(), STONE, 0, [floor])

    check(net)
    assert net.places[:, 1].max() < 2 + STONE


def test_light_stones_that_lie_alone_are_one_stone_each() -> None:
    alone = [
        Inlay([(x + 0.027 * a, 1 + 0.027 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for x in (1.0, 1.4, 1.52)
    ]

    found = borders.nets(alone, Course(), STONE, 0)

    for net in found:
        check(net)
    light = Counter(number for net in found for number in net.inlay if number >= 0)
    assert light == {0: 1, 1: 1, 2: 1}


def test_a_light_stone_within_a_single_grey_one_is_not_lost() -> None:
    """They are so small that a grey one can lie all around some of them."""
    alone = [
        Inlay([(x + 0.02 * a, y + 0.02 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for x in np.arange(1, 4, 0.11)
        for y in np.arange(1, 2, 0.31)
    ]

    found = borders.nets(alone, Course(), STONE, 0)

    for net in found:
        check(net)
    assert {number for net in found for number in net.inlay if number >= 0} == {*range(len(alone))}


def test_the_same_seed_lays_the_same_stones() -> None:
    inlay = Inlay(ring(np.random.default_rng(1), 3, 2))

    one, two = (borders.nets([inlay], Course(20, 3), STONE, 4)[0] for _ in range(2))

    assert one.stones == two.stones
    assert (one.places == two.places).all()
