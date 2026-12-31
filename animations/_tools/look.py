"""The look of every picture: the marble, the light, the floor and the camera. What Ben chose is in _shared/look.md."""
from common import *  # noqa: F403
from bpy_extras.object_utils import world_to_camera_view

SIZES = {"preview": (400, 12), "large": (900, 12), "check": (400, 12), "moving": (360, 8), "numbers": (400, 12)}  # dots and samples. The final film has its own in settings.json


def detail_picture(mesh):
    """The normal map that came with the model, if there is one. It holds fine detail."""
    for m in mesh.data.materials:
        for node in m.node_tree.nodes if m and m.node_tree else []:
            if node.type == "NORMAL_MAP" and node.inputs["Color"].links:
                source = node.inputs["Color"].links[0].from_node
                while source.type != "TEX_IMAGE" and source.inputs and source.inputs[0].links:
                    source = source.inputs[0].links[0].from_node
                if source.type == "TEX_IMAGE" and source.image:
                    return source.image
    return None


def marble(mesh):
    """Keep both noise patterns fixed to the undeformed skin, even through Geometry Nodes."""
    import numpy as np

    detail = detail_picture(mesh)
    data = mesh.data
    co = np.empty((len(data.vertices), 3), dtype=np.float32)
    data.vertices.foreach_get("co", co.ravel())
    # Match Generated's per-axis bounds once. The elbow modifier can move
    # Generated coordinates, but carries these point values through unchanged.
    co -= co.min(axis=0)
    co /= np.maximum(co.max(axis=0), 1e-8)
    rest = data.attributes.new("MarbleRest", "FLOAT_VECTOR", "POINT")
    rest.data.foreach_set("vector", co.ravel())

    m = bpy.data.materials.new("marble")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    where = n.new("ShaderNodeAttribute")
    where.attribute_name = rest.name
    cloud = n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 5, 6
    vein = n.new("ShaderNodeTexNoise")
    vein.inputs["Scale"].default_value, vein.inputs["Detail"].default_value = 3.2, 12
    vein.inputs["Distortion"].default_value = 1.6
    thin = n.new("ShaderNodeValToRGB")
    thin.color_ramp.elements[0].position, thin.color_ramp.elements[0].color = 0.485, (0, 0, 0, 1)
    thin.color_ramp.elements[1].position, thin.color_ramp.elements[1].color = 0.515, (0, 0, 0, 1)
    thin.color_ramp.elements.new(0.5).color = (1, 1, 1, 1)
    stone = n.new("ShaderNodeValToRGB")
    stone.color_ramp.elements[0].position, stone.color_ramp.elements[0].color = 0.3, (0.60, 0.595, 0.58, 1)
    stone.color_ramp.elements[1].position, stone.color_ramp.elements[1].color = 0.7, (0.74, 0.735, 0.72, 1)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    weak = n.new("ShaderNodeMath")
    weak.operation, weak.inputs[1].default_value = "MULTIPLY", 0.28
    for t in (cloud, vein):
        link.new(where.outputs["Vector"], t.inputs["Vector"])
    link.new(cloud.outputs[0], stone.inputs["Fac"])
    link.new(vein.outputs[0], thin.inputs["Fac"])
    link.new(thin.outputs["Color"], weak.inputs[0])
    link.new(weak.outputs[0], mix.inputs["Factor"])
    link.new(stone.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.36, 0.36, 0.37, 1)
    link.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.48
    if detail:
        tex, bump = n.new("ShaderNodeTexImage"), n.new("ShaderNodeNormalMap")
        tex.image = detail
        link.new(tex.outputs["Color"], bump.inputs["Color"])
        link.new(bump.outputs["Normal"], b.inputs["Normal"])
        level, less = n.new("ShaderNodeAttribute"), n.new("ShaderNodeMath")  # raised.py sets it. Without it, full detail
        level.attribute_name, less.operation, less.inputs[0].default_value = "Level", "SUBTRACT", 1
        link.new(level.outputs["Fac"], less.inputs[1])
        link.new(less.outputs[0], bump.inputs["Strength"])
    return m


def light(name, at, aim, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = power, size, color
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def sharp(scene, settings, quality):
    """How big and how clean the next pictures are. It can change while the same character stands there."""
    size, scene.cycles.samples = SIZES.get(quality) or (settings["size"], settings["samples"])
    scene.render.resolution_x = scene.render.resolution_y = size


def stage(settings, quality):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.render.use_persistent_data = True
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:  # use the graphics card if there is one
        for kind in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
            try:
                prefs.preferences.compute_device_type = kind
                prefs.preferences.get_devices()
            except TypeError:
                continue
            if any(d.type == kind for d in prefs.preferences.devices):
                for d in prefs.preferences.devices:
                    d.use = True
                s.cycles.device = "GPU"
                break
    s.view_settings.view_transform = "Standard"
    sharp(s, settings, quality)
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.world = bpy.data.worlds.new("World")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.80, 0.88, 1.0, 1), 0.34
    bpy.ops.mesh.primitive_plane_add(size=30)
    bpy.context.object.is_shadow_catcher = True
    s.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    s.camera.data.lens = 85
    bpy.context.collection.objects.link(s.camera)
    return s


def aim(scene, azimuth, height, points):
    """Frame every point. azimuth 0 = front, 90 = his left side, 180 = back."""
    cam = scene.camera
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    middle = (low + high) / 2
    a = math.radians(azimuth)
    way = Vector((math.sin(a), -math.cos(a), height)).normalized()
    cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
    far = 6.0
    for _ in range(12):
        cam.location = middle + way * far
        bpy.context.view_layer.update()
        seen = [world_to_camera_view(scene, cam, p) for p in points]
        x = [v.x for v in seen]
        y = [v.y for v in seen]
        view = cam.matrix_world.to_3x3()
        width = 36 / 85 * far
        middle += view @ Vector(((max(x) + min(x)) / 2 - .5, (max(y) + min(y)) / 2 - .5, 0)) * width
        far *= max(max(x) - min(x), max(y) - min(y)) / 0.86
    # lights follow the camera, so every clip is lit the same way
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    side = Vector((math.cos(a), math.sin(a), 0))
    front = Vector((math.sin(a), -math.cos(a), 0))
    up = Vector((0, 0, 1))
    light("key", middle + front * 2.2 - side * 2.4 + up * 2.6, middle, 95, 1.5, (1, .95, .88))
    light("fill", middle + front * 2.4 + side * 2.8 + up * .6, middle, 22, 2.5, (.84, .91, 1))
    light("rim", middle - front * 2.4 + side * 1.4 + up * 2.2, middle, 45, 1.2, (1, 1, 1))
