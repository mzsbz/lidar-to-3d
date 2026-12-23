"""The one way this project runs Blender."""

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

from lidar_to_3d import LidarTo3dError, interrupts, workers

# Python starts in Blender's place and then becomes Blender, so that Blender is tied to the
# command from its first moment. `preexec_fn` would do that without another program, but is
# not safe in a process with threads, and NumPy has some.
_BECOME = (
    "import sys; from lidar_to_3d import workers; workers.become(sys.argv[2:], int(sys.argv[1]))"
)


# To follow a sentence that says that Blender was not found.
WHERE_IT_COMES_FROM = (
    "The project's development shell provides it: run the command inside `nix develop`."
)

_FULL_DISK = "No space left on device"  # as the system words it


class BlenderError(LidarTo3dError):
    """Blender is missing, or a script failed in it."""


def is_found() -> bool:
    return shutil.which("blender") is not None


def run_script(script: Path, *args: str, seconds: float | None = None) -> str:
    """Run a Python script in Blender and return everything Blender printed.

    The script finds `args` after `--` in its `sys.argv`. After `seconds` Blender is ended,
    whatever it is doing. It also ends when the command does. Only for the main thread.
    """
    blender = shutil.which("blender")
    if blender is None:
        raise BlenderError(f"Blender was not found. {WHERE_IT_COMES_FROM}")
    # Without --python-exit-code, Blender exits 0 even when the script raises.
    flags = ["--background", "--factory-startup", "--python-exit-code", "1"]
    # -P: nothing in the current folder can take the place of a module.
    become = [sys.executable, "-P", "-c", _BECOME, str(os.getpid())]
    process = None
    try:
        # No Ctrl-C between the start and knowing that there is something to end.
        with interrupts.held(), workers.ctrl_c_only_here():
            process = subprocess.Popen(
                [*become, blender, *flags, "--python", str(script), "--", *args],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
            )
        printed, _ = process.communicate(timeout=seconds)
        exit_code = process.returncode
    except subprocess.TimeoutExpired:
        raise BlenderError(f"Blender did not finish {script.name} within {seconds:g} s.") from None
    finally:
        if process is not None:
            with interrupts.held():
                process.kill()
                process.wait()
                assert process.stdout is not None
                process.stdout.close()
    if exit_code == -signal.SIGKILL:
        raise BlenderError(f"Blender failed on {script.name}: {workers.OUT_OF_MEMORY}")
    if exit_code != 0 and _FULL_DISK in printed:
        raise BlenderError(
            f"Blender failed on {script.name}: no space left on the disk. Make room and try again."
        )
    if exit_code != 0:
        raise BlenderError(
            f"Blender failed on {script.name} (exit code {exit_code}). It printed:\n{printed}"
        )
    return printed
