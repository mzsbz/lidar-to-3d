"""Commands started in a process group of their own, to see what they leave running."""

import os
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

_started: list[int] = []


def start(*command: str | Path) -> subprocess.Popen[str]:
    """Start a command as a terminal would: with a group that Ctrl-C can be sent to."""
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        process_group=0,
        cwd=Path(__file__).parent,
    )
    _started.append(process.pid)
    return process


def kill_all() -> None:
    """Kill what a failed test left running. Some of it would never end by itself."""
    while _started:
        with suppress(ProcessLookupError):
            os.killpg(_started.pop(), signal.SIGKILL)


def start_python(script: str, *arguments: str) -> subprocess.Popen[str]:
    return start(sys.executable, script, *arguments)


def wait_for_line(command: subprocess.Popen[str], line: str) -> None:
    """Wait until the command prints this line. Raises when it ends without it."""
    assert command.stdout is not None
    if not any(printed == f"{line}\n" for printed in command.stdout):
        raise AssertionError(f"it ended without '{line}': {command.communicate()[1]}")


def running(group: int) -> list[int]:
    """The processes of a group that have not ended."""
    found = []
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            # The name, in brackets, may hold spaces.
            state, _, its_group = stat.read_text().rpartition(")")[2].split()[:3]
        except (FileNotFoundError, ProcessLookupError):
            continue
        if int(its_group) == group and state != "Z":
            found.append(int(stat.parent.name))
    return found


def wait_until_empty(group: int, seconds: float) -> bool:
    """Whether every process of the group ends within this time."""
    end = time.monotonic() + seconds
    while running(group):
        if time.monotonic() > end:
            return False
        time.sleep(0.02)
    return True
