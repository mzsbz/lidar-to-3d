"""Runs a script in Blender as the command does, for test_blender.py.

python run_blender.py <script> <argument for the script>
"""

import sys
from pathlib import Path

from lidar_to_3d import blender, interrupts

if __name__ == "__main__":
    with interrupts.once():
        try:
            blender.run_script(Path(sys.argv[1]), sys.argv[2])
        except KeyboardInterrupt:
            interrupts.ignore_until_exit()
            sys.exit(130)
