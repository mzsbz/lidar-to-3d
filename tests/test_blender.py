"""The pinned Blender can do what texture baking needs, without a display."""

import subprocess

import pytest

pytestmark = pytest.mark.blender

PROBE = """
import bpy
bpy.context.scene.render.engine = "CYCLES"
bpy.ops.wm.ply_import.get_rna_type()
bpy.ops.export_scene.gltf.get_rna_type()
bpy.ops.wm.obj_export.get_rna_type()
print("PROBE OK")
"""


def test_blender_runs_headless_with_baking_and_export() -> None:
    # Without --python-exit-code, Blender exits 0 even when the script raises.
    command = ["blender", "--background", "--factory-startup", "--python-exit-code", "1"]
    result = subprocess.run(
        [*command, "--python-expr", PROBE], capture_output=True, text=True, timeout=120
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "PROBE OK" in result.stdout
