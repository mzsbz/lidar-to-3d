"""Runs in Blender: draws pictures of a file.

    blender ... --python pictures.py -- JOB

JOB is a JSON file: `file` is the Blender file and `shots` the pictures. A shot has a `path`, a
`light` and a `camera` as rebuild/views.py describes it, the name of a `collection` if only that
one is to be drawn, or null, and `kelvin` for another warmth of the afternoon, or null. `floor` is
null or what rebuild/floor.py says of the floor. The lights:

- none: the materials alone, for the scan, whose material shines by itself
- soft: neutral daylight on the file's own materials
- grey: everything in one grey, lit from behind the viewer's left shoulder

Behind these the background is transparent. The other two are for judging the look:

- afternoon: a low, warm sun, a computed sky, and the colours of a film. The sun stands at the front
  right, unless the camera has a `sun` of its own
- overcast: a white sky with a weak, wide sun, which tints nothing. Colours come out as they are,
  so that a picture can be laid beside one of the scan

Only these two show the floor, if there is one.

The lights and cameras in the file are not used.
"""

import json
import math
import sys

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix, Vector  # pyright: ignore[reportMissingImports]

SAMPLES = {"none": 16, "soft": 64, "grey": 48}
SKY = {"none": 0.0, "soft": 0.35, "grey": 0.35}
SUN = {"none": 0.0, "soft": 2.0, "grey": 2.4}
FILM = ("afternoon", "overcast")
FILM_SAMPLES = 160  # the rest of the grain is removed
# How the church stands: x to the right of one who faces the front, y to the back.
AFTERNOON_SUN = (1, -0.42)  # where it stands, as x and y, unless a camera says otherwise
AFTERNOON_HEIGHT = math.radians(13)
AFTERNOON_KELVIN = 4300  # how warm its light is: the less, the more orange
# AgX bleaches what is bright. In stops: any lighter turns red plaster into salmon. The strong
# contrast keeps white plaster white with it.
AFTERNOON_EXPOSURE = -0.7
AFTERNOON_LOOK = "AgX - High Contrast"
OVERCAST_SUN = (0.3, -0.8, 1.5)
SKY_NODE = "computed sky"
HORIZON = 0.004  # how high the sky is looked at for its colour at the horizon, of 1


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
    scene.cycles.denoiser = "OPENIMAGEDENOISE"  # works on a processor as well
    scene.cycles.denoising_use_gpu = False
    scene.cycles.seed = 0
    scene.render.resolution_percentage = 100
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.gamma = 1

    sky = bpy.data.worlds.new("sky")
    sky.use_nodes = True
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    scene.collection.objects.link(sun)
    grey = bpy.data.materials.new("grey")
    grey.use_nodes = True
    grey.node_tree.nodes.clear()
    matt = grey.node_tree.nodes.new("ShaderNodeBsdfDiffuse")
    matt.inputs["Color"].default_value = (0.7, 0.7, 0.7, 1)
    result = grey.node_tree.nodes.new("ShaderNodeOutputMaterial")
    grey.node_tree.links.new(matt.outputs["BSDF"], result.inputs["Surface"])
    return sun, sky, grey


def computed_sky(has_floor: bool):
    """The sky of a late afternoon, without the sun itself, which is a light of its own.

    With a floor the camera sees the colour of the horizon below it, so that the floor can fade
    into that. The light on the building stays, because everything else sees the sky as it is.
    """
    world = bpy.data.worlds.new("afternoon")
    world.use_nodes = True
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = AFTERNOON_HEIGHT
    sky.name = SKY_NODE
    background = world.node_tree.nodes["Background"]
    background.inputs["Strength"].default_value = 0.11
    links = world.node_tree.links
    links.new(sky.outputs["Color"], background.inputs["Color"])
    if has_floor:
        add = world.node_tree.nodes.new
        way, apart = add("ShaderNodeTexCoord"), add("ShaderNodeSeparateXYZ")
        links.new(way.outputs["Generated"], apart.inputs["Vector"])
        above = add("ShaderNodeMath")
        above.operation = "MAXIMUM"
        links.new(apart.outputs["Z"], above.inputs[0])
        above.inputs[1].default_value = HORIZON
        height = add("ShaderNodeMix")  # of numbers, unless it is told otherwise
        links.new(add("ShaderNodeLightPath").outputs["Is Camera Ray"], height.inputs["Factor"])
        links.new(apart.outputs["Z"], height.inputs["A"])
        links.new(above.outputs["Value"], height.inputs["B"])
        together = add("ShaderNodeCombineXYZ")
        links.new(apart.outputs["X"], together.inputs["X"])
        links.new(apart.outputs["Y"], together.inputs["Y"])
        links.new(height.outputs["Result"], together.inputs["Z"])
        links.new(together.outputs["Vector"], sky.inputs["Vector"])
    return world


def linear(colour) -> list[float]:
    """A colour of 255 as Blender counts with it."""
    parts = [part / 255 for part in colour]
    return [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts] + [1.0]


def flat_faces(scene, name: str, faces: list):
    """An object of faces that share no corner. Each is a list of its corners."""
    mesh = bpy.data.meshes.new(name)
    corners = [corner for face in faces for corner in face]
    numbers = iter(range(len(corners)))
    mesh.from_pydata(corners, [], [[next(numbers) for _ in face] for face in faces])
    thing = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(thing)
    return thing


def lay_floor(scene, floor: dict) -> list:
    """Around the building, matt, and clear where it has faded into the horizon. With it comes what
    is added to the side of the ground, in the same material."""
    strip = flat_faces(scene, "side down to the floor", floor["strip"])
    for material in bpy.data.objects[floor["like"]].data.materials[:1]:
        strip.data.materials.append(material)
    thing = flat_faces(scene, "floor", [floor["corners"]])
    material = bpy.data.materials.new("floor")
    material.use_nodes = True
    thing.data.materials.append(material)
    tree = material.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new
    # The camera sees a light grey. Such a floor would brighten the shaded parts of the building,
    # so everything else sees the colour of paving.
    colour = add("ShaderNodeMix")
    colour.data_type = "RGBA"
    # It has a socket of the same name for each kind of value.
    thrown, seen = (socket for socket in colour.inputs if socket.type == "RGBA")
    seen.default_value, thrown.default_value = linear(floor["colour"]), linear(floor["bounce"])
    link(add("ShaderNodeLightPath").outputs["Is Camera Ray"], colour.inputs[0])
    matt = add("ShaderNodeBsdfDiffuse")
    (mixed,) = (socket for socket in colour.outputs if socket.type == "RGBA")
    link(mixed, matt.inputs["Color"])
    # The plane leans by a few degrees, which the low sun would show.
    upwards = add("ShaderNodeCombineXYZ")
    upwards.inputs["Z"].default_value = 1
    link(upwards.outputs["Vector"], matt.inputs["Normal"])
    away = add("ShaderNodeVectorMath")
    away.operation = "DISTANCE"
    level = add("ShaderNodeVectorMath")
    level.operation = "MULTIPLY"
    link(add("ShaderNodeNewGeometry").outputs["Position"], level.inputs[0])
    level.inputs[1].default_value = (1, 1, 0)
    link(level.outputs["Vector"], away.inputs[0])
    away.inputs[1].default_value = (*floor["middle"], 0)
    faded = add("ShaderNodeMapRange")
    faded.interpolation_type = "SMOOTHERSTEP"
    faded.inputs["From Min"].default_value, faded.inputs["From Max"].default_value = floor["fade"]
    link(away.outputs["Value"], faded.inputs["Value"])
    both = add("ShaderNodeMixShader")
    link(faded.outputs["Result"], both.inputs[0])
    link(matt.outputs["BSDF"], both.inputs[1])
    link(add("ShaderNodeBsdfTransparent").outputs["BSDF"], both.inputs[2])
    link(both.outputs["Shader"], add("ShaderNodeOutputMaterial").inputs["Surface"])
    return [thing, strip]


def colour_of(sun, kelvin: float) -> list[float]:
    """The colour of a glowing body, as strong as white light in its strongest part."""
    # Blender works it out only while the light uses it. Then it would count twice.
    sun.data.use_temperature, sun.data.temperature = True, kelvin
    colour = list(sun.data.temperature_color)
    sun.data.use_temperature = False
    return [part / max(colour) for part in colour]


def shine(sun, towards, energy: float, angle: float, colour=(1, 1, 1)) -> None:
    sun.data.energy, sun.data.angle, sun.data.color = energy, angle, colour
    sun.matrix_world = towards.to_track_quat("Z", "Y").to_matrix().to_4x4()


def use_view(
    scene, is_film: bool, transform: str = "Standard", look: str = "None", exposure: float = 0
) -> None:
    """How light becomes a colour. With *Standard* the scan's colours come out as they are."""
    scene.view_settings.view_transform = transform
    scene.view_settings.look = look
    scene.view_settings.exposure = exposure
    scene.render.film_transparent = not is_film
    scene.cycles.use_denoising = is_film


def light_for_film(scene, light: str, kelvin: float | None, side, sun, sky, afternoon) -> None:
    """`side` is where the afternoon sun stands, as x and y, or None for the usual place."""
    sun.data.use_shadow = True
    scene.cycles.samples = FILM_SAMPLES
    if light == "afternoon":
        scene.world = afternoon
        side = side or AFTERNOON_SUN
        afternoon.node_tree.nodes[SKY_NODE].sun_rotation = math.atan2(*side)
        x, y = Vector(side).normalized() * math.cos(AFTERNOON_HEIGHT)
        colour = colour_of(sun, kelvin or AFTERNOON_KELVIN)
        shine(sun, Vector((x, y, math.sin(AFTERNOON_HEIGHT))), 5.2, 0.01, colour)
        use_view(scene, True, "AgX", AFTERNOON_LOOK, AFTERNOON_EXPOSURE)
    else:
        scene.world = sky
        shade(sky, 0.9)
        shine(sun, Vector(OVERCAST_SUN), 0.5, 1.2)
        use_view(scene, True)


def light_for_comparing(scene, light: str, sun, sky, shot: dict, axes) -> None:
    right, up, backwards = axes
    towards_the_sun = backwards + up * 0.9 - right * 0.7
    scene.world = sky
    shade(sky, SKY[light])
    shine(sun, towards_the_sun, SUN[light], 0.1)
    sun.data.use_shadow = is_open(scene, shot["camera"], right, up, towards_the_sun)
    scene.cycles.samples = SAMPLES[light]
    use_view(scene, False)


def shade(sky, strength: float) -> None:
    background = sky.node_tree.nodes["Background"]
    background.inputs["Strength"].default_value = strength
    background.inputs["Color"].default_value = (1, 1, 1, 1)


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
    floor = lay_floor(scene, job["floor"]) if job["floor"] else []
    afternoon = computed_sky(bool(floor))
    for shot in job["shots"]:
        light, camera = shot["light"], shot["camera"]
        axes = look(scene, camera)
        # Each picture sets everything, so that none depends on the one before it.
        for thing in floor:
            thing.hide_render = thing.hide_viewport = light not in FILM
        if light in FILM:
            light_for_film(scene, light, shot["kelvin"], camera.get("sun"), sun, sky, afternoon)
        else:
            light_for_comparing(scene, light, sun, sky, shot, axes)
        for collection in scene.collection.children:
            collection.hide_render = shot["collection"] not in (None, collection.name)
        for layer in scene.view_layers:
            layer.material_override = grey if light == "grey" else None
        scene.render.filepath = shot["path"]
        bpy.ops.render.render(write_still=True)


main()
