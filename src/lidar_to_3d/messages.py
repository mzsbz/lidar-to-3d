"""Numbers as the messages of several stages show them."""

from decimal import ROUND_HALF_EVEN, Decimal


def points(count: int) -> str:
    return "1 point" if count == 1 else f"{count:,} points"


def three_digits(value: float, rounding: str = ROUND_HALF_EVEN) -> str:
    """A length with three significant digits, written so that `--detail` accepts it."""
    exact = Decimal(value)
    last = Decimal(1).scaleb(exact.adjusted() - 2)
    return f"{exact.quantize(last, rounding=rounding).normalize():f}"
