"""Open3D and Blender compute on the GPU. Where there is no usable NVIDIA GPU, these tests fail."""

from pathlib import Path

import open3d as o3d
import pytest

from lidar_to_3d.blender import run_script

pytestmark = pytest.mark.gpu

BAKE_ON_GPU = """
import bpy

preferences = bpy.context.preferences.addons["cycles"].preferences
preferences.compute_device_type = "CUDA"
preferences.refresh_devices()
for device in preferences.devices:
    device.use = device.type == "CUDA"
assert preferences.has_active_device(), "no CUDA device"

bpy.ops.mesh.primitive_plane_add()
plane = bpy.context.object
image = bpy.data.images.new("bake", 8, 8, float_buffer=True)
material = bpy.data.materials.new("red")
nodes = material.node_tree.nodes
nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 0, 0, 1)
nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1
target = nodes.new("ShaderNodeTexImage")
target.image = image
nodes.active = target
plane.data.materials.append(material)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.cycles.samples = 1
bpy.ops.object.bake(type="EMIT")
red, green, blue = image.pixels[:3]
assert red > 0.9 and green < 0.1 and blue < 0.1, (red, green, blue)
print("BAKE OK")
"""


def test_open3d_computes_on_cuda() -> None:
    assert o3d.core.cuda.is_available()

    points = o3d.core.Tensor(
        [[0.0, 0.0, 0.0], [2.0, 4.0, 6.0]],
        dtype=o3d.core.float32,
        device=o3d.core.Device("CUDA:0"),
    )

    assert points.mean(dim=0).cpu().numpy().tolist() == [1.0, 2.0, 3.0]


@pytest.mark.blender
def test_blender_bakes_on_the_gpu(tmp_path: Path) -> None:
    script = tmp_path / "bake.py"
    script.write_text(BAKE_ON_GPU)

    assert "BAKE OK" in run_script(script)
