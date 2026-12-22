"""Runs the command and presses Ctrl-C at a chosen place, for test_cli.py.

    python press_ctrl_c.py PLACE <arguments of the command>

The first press comes while ingest reads the scan. After that there is one more each time
the program passes PLACE, so nothing depends on timing.
"""

import atexit
import os
import shutil
import signal
import sys
import time

from lidar_to_3d import cli, ply


def press() -> None:
    signal.raise_signal(signal.SIGINT)


def press_before(owner: object, name: str) -> None:
    original = getattr(owner, name)

    def pressed(*args, **kwargs):
        press()
        return original(*args, **kwargs)

    setattr(owner, name, pressed)


class AtTheVeryEnd:
    """Lives as long as this module, which Python clears after the last handler is gone."""

    def __del__(self, kill=os.kill, process=os.getpid(), number=signal.SIGINT) -> None:  # noqa: B008
        kill(process, number)


def hang(*_, **__) -> None:
    print("deleting", flush=True)
    time.sleep(60)


place = sys.argv.pop(1)
press_before(ply, "read")
if place in ("deleting", "everywhere"):
    press_before(shutil, "rmtree")
if place in ("explaining", "everywhere"):
    press_before(sys.stderr, "write")
if place in ("exiting", "everywhere"):
    atexit.register(press)
if place in ("shutting down", "everywhere"):
    at_the_very_end = AtTheVeryEnd()
if place == "a deletion that hangs":
    shutil.rmtree = hang

if __name__ == "__main__":
    sys.exit(cli.command())
