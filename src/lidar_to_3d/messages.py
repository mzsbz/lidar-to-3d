"""What the messages of several stages have in common."""

from decimal import ROUND_HALF_EVEN, Decimal


def silence_open3d() -> None:
    """Keep Open3D's own remarks from the user, for the rest of the process.

    It prints them through Python, where `workers.alone` does not hide them.
    """
    import open3d as o3d

    with o3d.utility.VerbosityContextManager(o3d.utility.VerbosityLevel.Error):
        o3d.utility.reset_print_function()  # says so, if allowed to


def points(count: int) -> str:
    return "1 point" if count == 1 else f"{count:,} points"


def three_digits(value: float, rounding: str = ROUND_HALF_EVEN) -> str:
    """A length with three significant digits, written so that `--detail` accepts it."""
    exact = Decimal(value)
    last = Decimal(1).scaleb(exact.adjusted() - 2)
    return f"{exact.quantize(last, rounding=rounding).normalize():f}"
