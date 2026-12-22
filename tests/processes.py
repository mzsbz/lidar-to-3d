"""Commands started in a process group of their own, to see what they leave running."""

import subprocess
import sys
import time
from pathlib import Path


def start(*command: str | Path) -> subprocess.Popen[str]:
    """Start a command as a terminal would: with a group that Ctrl-C can be sent to."""
    return subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        process_group=0,
        cwd=Path(__file__).parent,
    )


def start_python(script: str) -> subprocess.Popen[str]:
    return start(sys.executable, script)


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
