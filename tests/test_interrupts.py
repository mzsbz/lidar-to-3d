import signal
from collections.abc import Iterator

import pytest

from lidar_to_3d import interrupts


@pytest.fixture(autouse=True)
def handler_from_before() -> Iterator[None]:
    before = signal.getsignal(signal.SIGINT)
    yield
    signal.signal(signal.SIGINT, before)


def press() -> None:
    signal.raise_signal(signal.SIGINT)


def test_only_the_first_press_is_raised() -> None:
    before = signal.getsignal(signal.SIGINT)

    with interrupts.once():
        with pytest.raises(KeyboardInterrupt):
            press()
        press()
        press()

    assert signal.getsignal(signal.SIGINT) is before


def test_no_press_is_raised_once_the_run_is_decided() -> None:
    with interrupts.once():
        interrupts.disarm()
        press()


def test_disarming_leaves_the_handler_of_others_alone() -> None:
    interrupts.disarm()

    with pytest.raises(KeyboardInterrupt):
        press()


def test_a_held_press_is_raised_at_the_end_and_only_once() -> None:
    passed = []

    with interrupts.once():
        with pytest.raises(KeyboardInterrupt), interrupts.held() as ctrl_c:
            ctrl_c.check()
            press()
            press()
            passed.append("not torn apart")
        press()

    assert passed == ["not torn apart"]


def test_a_held_press_counts_even_if_something_else_fails() -> None:
    with pytest.raises(KeyboardInterrupt), interrupts.held():
        press()
        raise ZeroDivisionError


def test_a_held_press_can_be_raised_early() -> None:
    with pytest.raises(KeyboardInterrupt), interrupts.held() as ctrl_c:
        press()
        ctrl_c.check()
        pytest.fail("the check did not raise")


def test_ignoring_until_exit_outlasts_the_context() -> None:
    with interrupts.once():
        interrupts.ignore_until_exit()

    assert signal.getsignal(signal.SIGINT) is signal.SIG_IGN


def test_a_job_that_ignores_ctrl_c_goes_on_ignoring_it() -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)

    with interrupts.once(), interrupts.held() as ctrl_c:
        press()
        ctrl_c.check()

    assert signal.getsignal(signal.SIGINT) is signal.SIG_IGN
