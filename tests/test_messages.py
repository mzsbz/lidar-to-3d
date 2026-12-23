from decimal import ROUND_CEILING

import pytest

from lidar_to_3d.messages import points, three_digits


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (0.018232475, "0.0182"),
        (0.18268, "0.183"),
        (0.05, "0.05"),
        (7.3e-7, "0.00000073"),
        (0.9996, "1"),
        (4766.0, "4770"),
        (123456.7, "123000"),
    ],
)
def test_a_length_has_three_digits_and_no_exponent(value: float, text: str) -> None:
    assert three_digits(value) == text


def test_a_length_can_be_rounded_up() -> None:
    assert three_digits(0.12301, ROUND_CEILING) == "0.124"
    assert three_digits(0.125, ROUND_CEILING) == "0.125"


@pytest.mark.parametrize(
    ("count", "text"), [(0, "0 points"), (1, "1 point"), (14_159_086, "14,159,086 points")]
)
def test_a_number_of_points(count: int, text: str) -> None:
    assert points(count) == text
