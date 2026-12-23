from collections.abc import Iterator

import processes
import pytest


@pytest.fixture(autouse=True)
def nothing_is_left_running() -> Iterator[None]:
    yield
    processes.kill_all()
