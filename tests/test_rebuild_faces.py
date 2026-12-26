"""Curves through a table of measured places, which the front builds its mouldings on."""

import numpy as np
import pytest

from rebuild.church.front import faces

PLACES = np.array([0.0, 1.0, 1.5, 4.0])


@pytest.mark.parametrize("values", [
    np.array([2.0, 5.0, 4.0, 7.0]),
    np.array([[2.0, 0.0], [5.0, 1.0], [4.0, 3.0], [7.0, 2.0]]),
], ids=["numbers", "points"])  # fmt: skip
def test_it_goes_through_every_row(values: np.ndarray) -> None:
    assert faces.curve(PLACES, PLACES, values) == pytest.approx(values)


def test_a_straight_line_stays_straight() -> None:
    at = np.linspace(0, 4, 50)

    assert faces.curve(at, PLACES, 3 * PLACES - 1) == pytest.approx(3 * at - 1)


def test_it_does_not_bend_at_a_row() -> None:
    values = np.array([2.0, 5.0, 4.0, 7.0])
    tiny = 1e-6

    for row in PLACES[1:-1]:
        before, there, after = faces.curve(np.array([row - tiny, row, row + tiny]), PLACES, values)
        assert (after - there) / tiny == pytest.approx((there - before) / tiny, abs=0.001)
