"""Render the finished wiring harness with Blender's Cycles: an ESP32-C3 SuperMini, its pull-ups and two AO3400A lumps.

Run with: python scripts/render_harness.py OUT_DIR [VIEW...]
"""

import itertools
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT = Path(sys.argv[1])
MM = 0.001
SAMPLES = 112
# view: (azimuth, elevation, width, height, fill width, fill height)
VIEWS = {
    "harness": (-100, 40, 2400, 1100, 0.94, 0.86),
    "harness-top": (-90, 89, 1800, 1150, 0.92, 0.88),
}

PITCH = 2.54
ROW = 7.62
BOARD_T = 1.0
PIN_X = [-8.89 + i * PITCH for i in range(8)]
PAD = {"5V": (PIN_X[0], -ROW), "GND": (PIN_X[1], -ROW), "3V3": (PIN_X[2], -ROW)}
PAD |= {"GPIO5": (PIN_X[0], ROW), "GPIO6": (PIN_X[1], ROW)}


bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, metallic=0.0, roughness=0.5, transmission=0.0, coat=0.0, ior=1.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    for key, value in (
        ("Base Color", (*color, 1.0)),
        ("Metallic", metallic),
        ("Roughness", roughness),
        ("Transmission Weight", transmission),
        ("Coat Weight", coat),
        ("IOR", ior),
    ):
        bsdf.inputs[key].default_value = value
    return mat


MAT = {
    "pcb": material("pcb", (0.012, 0.013, 0.016), roughness=0.38, coat=0.25),
    "green": material("green", (0.02, 0.2, 0.06), roughness=0.4, coat=0.3),
    "tin": material("tin", (0.84, 0.84, 0.86), 1.0, 0.22),
    "steel": material("steel", (0.78, 0.79, 0.8), 1.0, 0.3),
    "hole": material("hole", (0.01, 0.01, 0.01), roughness=0.9),
    "chip": material("chip", (0.03, 0.03, 0.035), roughness=0.55),
    "ceramic": material("ceramic", (0.75, 0.73, 0.68), roughness=0.5),
    "cap": material("cap", (0.55, 0.45, 0.32), roughness=0.5),
    "button": material("button", (0.9, 0.9, 0.88), roughness=0.45),
    "beige": material("beige", (0.78, 0.62, 0.42), roughness=0.45, coat=0.4),
    "brown": material("brown", (0.22, 0.08, 0.02), roughness=0.5),
    "black": material("black", (0.012, 0.012, 0.012), roughness=0.5),
    "orange": material("orange", (0.95, 0.35, 0.02), roughness=0.5),
    "gold": material("gold", (0.85, 0.6, 0.18), roughness=0.5),
    "red": material("red", (0.62, 0.02, 0.02), roughness=0.42, coat=0.2),
    "yellow": material("yellow", (0.85, 0.62, 0.02), roughness=0.42, coat=0.2),
    "teal": material("teal", (0.01, 0.38, 0.32), roughness=0.4, coat=0.2),
    "white": material("white", (0.82, 0.82, 0.8), roughness=0.45, coat=0.2),
    "jacket": material("jacket", (0.02, 0.02, 0.022), roughness=0.45, coat=0.2),
    "gray": material("gray", (0.1, 0.105, 0.11), roughness=0.45, coat=0.2),
    "package": material("package", (0.006, 0.006, 0.007), roughness=0.35, coat=0.5),
    "pad": material("pad", (0.3, 0.29, 0.27), 1.0, 0.65),
    "leg": material("leg", (0.97, 0.97, 0.98), 1.0, 0.08),
    "clear": material("clear", (1.0, 1.0, 1.0), roughness=0.02, transmission=1.0, ior=1.06, coat=0.4),
    "shrink": material("shrink", (0.96, 0.9, 0.78), roughness=0.14, transmission=1.0, ior=1.4),
}


def link(obj):
    bpy.context.collection.objects.link(obj)
    return obj


def box(name, size, location, mat, bevel=0.0, rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    sx, sy, sz = (s * MM / 2 for s in size)
    verts = [(x * sx, y * sy, z * sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    obj = link(bpy.data.objects.new(name, mesh))
    obj.location = Vector(location) * MM
    obj.rotation_euler = rotation
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel * MM, 4
    for poly in mesh.polygons:
        poly.use_smooth = bool(bevel)
    return obj


def cylinder(name, radius, depth, location, mat, axis=None, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius * MM, depth=depth * MM)
    obj = bpy.context.active_object
    obj.name = name
    obj.location = Vector(location) * MM
    if axis is not None:
        obj.rotation_euler = Vector(axis).normalized().to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def blob(location, radius, mat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius * MM)
    obj = bpy.context.active_object
    obj.location = Vector(location) * MM
    obj.scale = (1, 1, 0.55)
    obj.data.materials.append(mat or MAT["tin"])
    bpy.ops.object.shade_smooth()
    return obj


def smooth(points, steps=14):
    pts = [Vector(p) for p in points]
    pts = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1 : i + 3]
        for s in range(steps):
            t = s / steps
            out.append(
                0.5
                * (
                    2 * p1
                    + (p2 - p0) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                    + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t
                )
            )
    out.append(pts[-2])
    return out


def tube(name, points, radius, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = radius * MM, 5, True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (*(Vector(co) * MM), 1.0)
    curve.materials.append(mat)
    return link(bpy.data.objects.new(name, curve))


def along(points, fraction):
    lengths = [(b - a).length for a, b in itertools.pairwise(points)]
    target = sum(lengths) * fraction
    for (a, b), length in zip(itertools.pairwise(points), lengths):
        if target <= length:
            return a + (b - a) * (target / length), (b - a).normalized()
        target -= length
    return points[-1], (points[-1] - points[-2]).normalized()


def wire(name, control, radius, mat, conductor, tip=True):
    path = smooth(control)
    tube(name, path, radius, mat)
    if tip:
        end, direction = path[-1], (path[-1] - path[-2]).normalized()
        tube(f"{name}-tip", [end, end + direction * 4.5], conductor, MAT["tin"])
    return path


def resistor(name, center, axis, bands, length=6.3, radius=1.15):
    axis = Vector(axis).normalized()
    body = cylinder(name, radius, length, center, MAT["beige"], axis)
    mod = body.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments = 0.9 * MM, 5
    for i, color in enumerate(bands):
        offset = (-length / 2 + 1.35 + i * 0.95) if i < 3 else (length / 2 - 1.3)
        cylinder(f"{name}-band{i}", radius * 1.025, 0.55, Vector(center) + axis * offset, MAT[color], axis)


def c3_supermini():
    box("c3-pcb", (22.5, 18.0, BOARD_T), (0, 0, BOARD_T / 2), MAT["pcb"], bevel=0.25)
    for x in PIN_X:
        for y in (-ROW, ROW):
            cylinder("pad", 0.85, 0.06, (x, y, BOARD_T + 0.03), MAT["tin"], vertices=24)
            cylinder("hole", 0.42, 0.08, (x, y, BOARD_T + 0.035), MAT["hole"], vertices=20)
            box("castellation", (1.5, 0.9, BOARD_T + 0.04), (x, math.copysign(8.75, y), BOARD_T / 2), MAT["tin"])
    usb = box("usb-c", (7.35, 8.94, 3.2), (-11.25 + 7.35 / 2 - 1.4, 0, BOARD_T + 1.6), MAT["steel"], bevel=1.2)
    usb.modifiers["bevel"].limit_method = "ANGLE"
    box("usb-mouth", (0.3, 7.6, 1.9), (-11.25 - 1.4 - 0.05, 0, BOARD_T + 1.6), MAT["hole"], bevel=0.6)
    box("usb-tongue", (0.35, 5.6, 0.6), (-11.25 - 1.4 + 0.05, 0, BOARD_T + 1.6), MAT["chip"])
    box("esp32-c3", (5.0, 5.0, 0.85), (1.2, 0.4, BOARD_T + 0.43), MAT["chip"], bevel=0.12)
    box("antenna", (2.1, 6.0, 1.15), (9.6, 0.0, BOARD_T + 0.58), MAT["ceramic"], bevel=0.15)
    box("crystal", (2.0, 1.6, 0.55), (5.3, -3.2, BOARD_T + 0.28), MAT["steel"], bevel=0.12)
    box("ldo", (2.9, 1.6, 1.1), (-2.6, -4.2, BOARD_T + 0.55), MAT["chip"], bevel=0.1)
    for i, (x, y) in enumerate(((-3.4, 4.2), (-0.6, 4.6))):
        box(f"button{i}", (3.0, 2.0, 1.0), (x, y, BOARD_T + 0.5), MAT["steel"], bevel=0.1)
        box(f"button{i}-cap", (1.5, 0.9, 0.5), (x, y, BOARD_T + 1.15), MAT["button"], bevel=0.15)
    for i, (x, y, rot) in enumerate(
        ((5.2, 3.3, 0), (6.0, -0.6, 1.57), (4.0, 5.6, 0), (-5.0, 0.0, 1.57), (2.6, -4.6, 0))
    ):
        part = box(f"passive{i}", (1.6, 0.8, 0.45), (x, y, BOARD_T + 0.23), MAT["cap" if i % 2 else "black"])
        part.rotation_euler = (0, 0, rot)
        for side in (-1, 1):
            cap = box(f"passive{i}-end", (0.35, 0.82, 0.47), (side * 0.65, 0, 0), MAT["tin"])
            cap.parent = part
    box("led", (1.0, 0.5, 0.35), (7.4, 4.6, BOARD_T + 0.18), MAT["ceramic"])


def pullups():
    top = BOARD_T + 0.1
    for name, target, height, nudge in (("r-gpio6", "GPIO6", 5.7, 0.35), ("r-gpio5", "GPIO5", 8.2, -0.35)):
        sx, sy = PAD["3V3"]
        tx, ty = PAD[target]
        a = Vector((sx + nudge, sy, top))
        b = Vector((tx, ty, top))
        a_up, b_up = a + Vector((0, 1.0, height)), b + Vector((0, -1.0, height))
        tube(
            f"{name}-lead",
            [a, a + Vector((0, 0.3, height * 0.6)), a_up, b_up, b + Vector((0, -0.3, height * 0.6)), b],
            0.3,
            MAT["tin"],
        )
        resistor(name, (a_up + b_up) / 2, b_up - a_up, ("brown", "black", "orange", "gold"))
        blob(b, 1.0)
    blob(Vector((*PAD["3V3"], BOARD_T + 0.1)), 1.1)


def lump(name, origin, led_mat, gate_path_end):
    ox, oy = origin
    z0 = 0.55
    box(f"{name}-board", (10.0, 7.0, 0.8), (ox, oy, z0 + 0.4), MAT["green"], bevel=0.2)
    holes = {"G": 2.54, "D": 0.0, "S": -2.54}
    for y in holes.values():
        cylinder(f"{name}-pad", 0.8, 0.06, (ox + 3.6, oy + y, z0 + 0.83), MAT["tin"], vertices=24)
    top = z0 + 0.8
    for x, y in ((-2.6, 0.95), (-2.6, -0.95), (-0.2, 0.0)):
        box(f"{name}-fp", (1.1, 0.9, 0.05), (ox + x, oy + y, top + 0.025), MAT["pad"])
    body_z = top + 0.12 + 0.5
    box(f"{name}-ao3400a", (1.3, 2.9, 1.0), (ox - 1.4, oy, body_z), MAT["package"], bevel=0.08)
    for edge, side, y in ((-2.05, -1, 0.95), (-2.05, -1, -0.95), (-0.75, 1, 0.0)):
        foot_x = edge + side * 0.42
        box(f"{name}-leg-foot", (0.5, 0.42, 0.13), (ox + foot_x, oy + y, top + 0.115), MAT["leg"])
        box(f"{name}-leg-knee", (0.22, 0.42, 0.13), (ox + edge + side * 0.11, oy + y, body_z), MAT["leg"])
        box(f"{name}-leg-rise", (0.13, 0.42, 0.55), (ox + edge + side * 0.2, oy + y, top + 0.4), MAT["leg"])
        blob((ox + foot_x + side * 0.22, oy + y, top + 0.08), 0.28, MAT["tin"])
    for y in holes.values():
        blob((ox + 3.6, oy + y, z0 + 0.9), 0.95)
    box(f"{name}-shrink", (15.0, 9.6, 3.9), (ox + 0.6, oy, 1.95), MAT["clear"], bevel=1.5)
    out = []
    for key, mat in (("D", led_mat), ("S", MAT["gray"])):
        y = oy + holes[key]
        start = Vector((ox + 3.6, y, z0 + 1.1))
        out.append((start, mat))
    gate_path_end.append(Vector((ox + 3.6, oy + holes["G"], z0 + 1.1)))
    return out


def scene_parts():
    c3_supermini()
    pullups()
    top = BOARD_T + 0.35
    sx, sy = PAD["5V"]
    wire(
        "power",
        [
            (sx, sy, top),
            (sx - 0.6, sy - 3.5, 1.4),
            (sx - 3, sy - 9, 0.82),
            (sx - 14, sy - 14, 0.82),
            (sx - 30, sy - 14, 0.82),
        ],
        0.8,
        MAT["red"],
        0.32,
    )
    blob((sx, sy, top - 0.1), 1.05)
    gx, gy = PAD["GND"]
    wire(
        "ground",
        [
            (gx, gy, top),
            (gx + 0.2, gy - 3.5, 1.4),
            (gx + 1, gy - 11, 0.82),
            (gx - 10, gy - 19, 0.82),
            (gx - 30, gy - 21, 0.82),
        ],
        0.8,
        MAT["yellow"],
        0.32,
    )
    blob((gx, gy, top - 0.1), 1.05)

    lumps = {"a": (64.0, 17.0), "b": (61.0, -9.0)}
    ends = {}
    exits = {}
    for key, led in (("a", MAT["white"]), ("b", MAT["jacket"])):
        hole = []
        exits[key] = lump(f"lump-{key}", lumps[key], led, hole)
        ends[key] = hole[0]

    for key, pad, route in (
        ("a", "GPIO5", [(-10, 16, 0.5), (2, 26, 0.5), (22, 28, 0.5), (42, 22, 0.5)]),
        ("b", "GPIO6", [(-6, 15, 0.5), (10, 16, 0.5), (28, 4, 0.5), (44, -6.5, 0.5)]),
    ):
        px, py = PAD[pad]
        lx, ly = lumps[key]
        hole = ends[key]
        control = [(px, py, BOARD_T + 0.35), (px - 0.3, py + 3.5, 1.2), *route, (lx - 8.5, ly + 2.54, 1.5), hole]
        path = wire(f"gate-{key}", control, 0.27, MAT["teal"], 0.13, tip=False)
        blob((px, py, BOARD_T + 0.25), 0.9)
        center, direction = along(path, 0.42)
        center = Vector((center.x, center.y, 1.55))
        resistor(f"r100-{key}", center, direction, ("brown", "black", "brown", "gold"))
        sleeve = cylinder(f"r100-{key}-shrink", 1.75, 15.0, center, MAT["shrink"], direction)
        mod = sleeve.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = 0.8 * MM, 4

    for key, routes in (
        ("a", [[(80, 18, 0.82), (94, 22, 0.82), (110, 22, 0.82)], [(80, 15, 0.82), (92, 11, 0.82), (106, 10, 0.82)]]),
        (
            "b",
            [[(77, -9, 0.82), (92, -4, 0.82), (106, -2, 0.82)], [(77, -12, 0.82), (90, -18, 0.82), (103, -21, 0.82)]],
        ),
    ):
        for (start, mat), route in zip(exits[key], routes):
            wire(f"out-{key}", [start, start + Vector((3, 0, -0.2)), *route], 0.8, mat, 0.32)


def area(center, location, size, energy):
    light = bpy.data.lights.new("softbox", "AREA")
    light.size, light.energy = size, energy
    lamp = link(bpy.data.objects.new("softbox", light))
    lamp.location = center + Vector(location)
    lamp.rotation_euler = (center - lamp.location).to_track_quat("-Z", "Y").to_euler()


def sample_points(objects, depsgraph):
    points = []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        verts = list(mesh.vertices)
        points += [evaluated.matrix_world @ v.co for v in verts[:: max(1, len(verts) // 300)]]
        evaluated.to_mesh_clear()
    return points


try:
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = True
    use_gpu = any(d.type == "METAL" for d in preferences.devices)
except (KeyError, TypeError):
    use_gpu = False

scene_parts()
parts = [o for o in bpy.data.objects if o.type in {"MESH", "CURVE"}]

floor_mesh = bpy.data.meshes.new("floor")
floor_mesh.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)])
floor = link(bpy.data.objects.new("floor", floor_mesh))
floor.is_shadow_catcher = True

world = bpy.data.worlds.new("studio")
world.use_nodes = True
nodes, links = world.node_tree.nodes, world.node_tree.links
coordinates, split = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
ramp = nodes.new("ShaderNodeValToRGB")
for position, level in ((0.0, 0.08), (0.46, 0.16), (0.5, 0.9), (0.62, 0.35), (1.0, 0.75)):
    stop = ramp.color_ramp.elements.new(position)
    stop.color = (level, level, level * 1.03, 1.0)
scale = nodes.new("ShaderNodeMapRange")
scale.inputs["From Min"].default_value = -1.0
links.new(coordinates.outputs["Generated"], split.inputs[0])
links.new(split.outputs["Z"], scale.inputs["Value"])
links.new(scale.outputs["Result"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
nodes["Background"].inputs["Strength"].default_value = 0.55

CENTER = Vector((0.042, 0.0, 0.004))
area(CENTER, (-0.32, -0.24, 0.42), 0.32, 3.2)
area(CENTER, (0.36, -0.26, 0.3), 0.22, 2.4)
area(CENTER, (0.04, 0.4, 0.32), 0.38, 2.2)

scene = bpy.context.scene
scene.world = world
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU" if use_gpu else "CPU"
scene.cycles.samples, scene.cycles.use_denoising = SAMPLES, True
scene.cycles.transmission_bounces, scene.cycles.max_bounces = 12, 16
scene.render.film_transparent = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
lens = bpy.data.cameras.new("camera")
lens.clip_start, lens.clip_end = 0.001, 10
camera = link(bpy.data.objects.new("camera", lens))
scene.camera = camera

depsgraph = bpy.context.evaluated_depsgraph_get()
cloud = sample_points(parts, depsgraph)
for view in sys.argv[2:] or VIEWS:
    azimuth, elevation, width, height, fill_w, fill_h = VIEWS[view]
    scene.render.resolution_x, scene.render.resolution_y = width, height
    a, e = math.radians(azimuth), math.radians(elevation)
    direction = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    camera.location = CENTER + direction * 0.6
    lens.lens, lens.shift_x, lens.shift_y = 60, 0.0, 0.0
    for _ in range(4):
        bpy.context.view_layer.update()
        projected = [world_to_camera_view(scene, camera, p) for p in cloud]
        (left, right), (low, high) = ((min(axis), max(axis)) for axis in zip(*((q.x, q.y) for q in projected)))
        lens.shift_x += (left + right) / 2 - 0.5
        lens.shift_y += ((low + high) / 2 - 0.5) * height / width
        lens.lens *= min(fill_w / (right - left), fill_h / (high - low))
    scene.render.filepath = str(OUT / f"{view}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", view)
