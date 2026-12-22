"""Lets a test look at a file through the real Blender."""

import json
from pathlib import Path

from lidar_to_3d.blender import run_script

# `look` is defined by the test's own script and returns what to report.
FRAME = """
import json
import sys

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
{look}
print("SEEN " + json.dumps(look(sys.argv[sys.argv.index("--") + 1])))
"""


def look_at(path: Path, look: str, scripts: Path) -> dict:
    """Call the function `look` defined in the source `look` on `path` in Blender."""
    script = scripts / "look.py"
    script.write_text(FRAME.format(look=look))
    printed = run_script(script, str(path)).splitlines()
    (seen,) = [line.removeprefix("SEEN ") for line in printed if line.startswith("SEEN ")]
    return json.loads(seen)
