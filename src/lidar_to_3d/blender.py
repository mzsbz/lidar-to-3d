"""The one way this project runs Blender."""

import subprocess
from pathlib import Path

from lidar_to_3d import LidarTo3dError


class BlenderError(LidarTo3dError):
    """Blender is missing, or a script failed in it."""


def run_script(script: Path, *args: str) -> str:
    """Run a Python script in Blender and return everything Blender printed.

    The script finds `args` after `--` in its `sys.argv`.
    """
    # Without --python-exit-code, Blender exits 0 even when the script raises.
    command = ["blender", "--background", "--factory-startup", "--python-exit-code", "1"]
    try:
        result = subprocess.run(
            [*command, "--python", str(script), "--", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as error:
        raise BlenderError(
            "Blender was not found. The project's development shell provides it: "
            "run the command inside `nix develop`."
        ) from error
    if result.returncode != 0:
        raise BlenderError(
            f"Blender failed on {script.name} (exit code {result.returncode}). "
            f"It printed:\n{result.stdout}"
        )
    return result.stdout
