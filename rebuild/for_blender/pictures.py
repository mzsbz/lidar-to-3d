"""Runs in Blender: draws pictures of a file.

    blender ... --python pictures.py -- JOB

JOB is a JSON file: `file` is the Blender file and `shots` the pictures. A shot has a `path`, a
`light` and a `camera` as rebuild/views.py describes it. The lights:

- none: the materials alone, for the scan, whose material shines by itself
- soft: neutral daylight on the file's own materials
- grey: everything in one grey, lit from behind the viewer's left shoulder

The background is transparent. The lights and cameras in the file are not used.
"""

import json
import sys

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix, Vector  # pyright: ignore[reportMissingImports]

SAMPLES = {"none": 16, "soft": 64, "grey": 48}
SKY = {"none": 0.0, "soft": 0.35, "grey": 0.35}
SUN = {"none": 0.0, "soft": 2.0, "grey": 2.4}


def use_the_gpu_if_there_is_one(scene) -> None:
    """Never with OptiX: on the project's machine Blender then fell back to the processor."""
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "CUDA"
    preferences.refresh_devices()
    for device in preferences.devices:
        device.use = device.type == "CUDA"
    scene.cycles.device = "GPU" if preferences.has_active_device() else "CPU"
    print(f"DEVICE {scene.cycles.device}")


def prepare(scene):
    """Settings that all pictures share. Returns the sun, the sky and the grey."""
    for thing in list(bpy.data.objects):
        if thing.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(thing)
    scene.render.engine = "CYCLES"
    use_the_gpu_if_there_is_one(scene)
    scene.cycles.use_denoising = False
    scene.cycles.seed = 0
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    # The colours of the scan come out as they are.
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1

    sky = bpy.data.worlds.new("sky")
    sky.use_nodes = True
    scene.world = sky
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.angle = 0.1
    scene.collection.objects.link(sun)
    grey = bpy.data.materials.new("grey")
    grey.use_nodes = True
    grey.node_tree.nodes.clear()
    matt = grey.node_tree.nodes.new("ShaderNodeBsdfDiffuse")
    matt.inputs["Color"].default_value = (0.7, 0.7, 0.7, 1)
    result = grey.node_tree.nodes.new("ShaderNodeOutputMaterial")
    grey.node_tree.links.new(matt.outputs["BSDF"], result.inputs["Surface"])
    return sun, sky.node_tree.nodes["Background"], grey


def look(scene, camera: dict):
    """Stand where the camera is. Returns its axes: right, up and backwards."""
    lens = bpy.data.cameras.new("camera")
    right, up = Vector(camera["right"]), Vector(camera["up"])
    backwards = right.cross(up)
    if "lens" in camera:
        lens.lens = camera["lens"]
        lens.sensor_width = 36
        lens.clip_start, lens.clip_end = 0.05, 1000
    else:
        lens.type = "ORTHO"
        lens.ortho_scale = camera["metres"]
        lens.clip_start, lens.clip_end = 1e-6, camera["depth"]
    thing = bpy.data.objects.new("camera", lens)
    matrix = Matrix([right, up, backwards]).transposed().to_4x4()
    matrix.translation = camera["position"]
    thing.matrix_world = matrix
    scene.collection.objects.link(thing)
    scene.camera = thing
    scene.render.resolution_x, scene.render.resolution_y = camera["size"]
    return right, up, backwards


def is_open(scene, camera: dict, right, up, towards_the_sun) -> bool:
    """Whether sunlight reaches the place from which most of the picture is seen.

    A straight-on view can start inside the building. Everything would be in the shadow of what
    is in front of it and not in the picture.
    """
    if "lens" in camera:
        return True
    layers = bpy.context.evaluated_depsgraph_get()
    steps = [i / 8 - 0.5 for i in range(9)]
    width, height = (side * camera["metres"] / max(camera["size"]) for side in camera["size"])
    middle = Vector(camera["position"])
    blocked = sum(
        scene.ray_cast(layers, middle + right * x * width + up * y * height, towards_the_sun)[0]
        for x in steps
        for y in steps
    )
    return blocked < len(steps) ** 2 / 2


def main() -> None:
    with open(sys.argv[sys.argv.index("--") + 1]) as file:
        job = json.load(file)
    bpy.ops.wm.open_mainfile(filepath=job["file"], load_ui=False)
    scene = bpy.context.scene
    sun, sky, grey = prepare(scene)
    for shot in job["shots"]:
        light = shot["light"]
        right, up, backwards = look(scene, shot["camera"])
        sun.data.energy = SUN[light]
        towards_the_sun = backwards + up * 0.9 - right * 0.7
        sun.data.use_shadow = is_open(scene, shot["camera"], right, up, towards_the_sun)
        sun.matrix_world = towards_the_sun.to_track_quat("Z", "Y").to_matrix().to_4x4()
        sky.inputs["Strength"].default_value = SKY[light]
        sky.inputs["Color"].default_value = (1, 1, 1, 1)
        scene.cycles.samples = SAMPLES[light]
        for layer in scene.view_layers:
            layer.material_override = grey if light == "grey" else None
        scene.render.filepath = shot["path"]
        bpy.ops.render.render(write_still=True)


main()
