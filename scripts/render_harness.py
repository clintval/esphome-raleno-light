"""Render the finished harness with Blender's Cycles: an ESP32-C3 SuperMini wired between two knobs and the panel.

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
    "harness": (-110, 34, 2400, 1100, 0.94, 0.86),
    "harness-top": (-90, 89, 1800, 1150, 0.92, 0.88),
}

PITCH = 2.54
ROW = 7.62
BOARD_T = 1.0
PIN_X = [-8.89 + i * PITCH for i in range(8)]
PAD = {"5V": (PIN_X[0], -ROW), "GND": (PIN_X[1], -ROW), "GPIO1": (PIN_X[6], -ROW), "GPIO0": (PIN_X[7], -ROW)}
PAD |= {"GPIO5": (PIN_X[0], ROW), "GPIO6": (PIN_X[1], ROW)}
KNOB_BOARD_T = 1.6
KNOB_X = 54.0
SQUEEZE = 0.78
KNOB_PINS = {"ref": 5.0, "wiper": 0.0, "gnd": -5.0}
PASSTHROUGH = ("brown", "black", "yellow", "gold")
PULLDOWN = ("brown", "black", "yellow", "gold")
DRIVE = ("brown", "black", "red", "gold")
READ = ("red", "black", "orange", "gold")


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
    "kapton": material("kapton", (1.0, 0.62, 0.05), roughness=0.18, transmission=0.35, ior=1.5, coat=0.5),
    "capblue": material("capblue", (0.03, 0.13, 0.5), roughness=0.35, coat=0.4),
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


def arch(name, a, b, height, inward, bands):
    a, b = Vector(a), Vector(b)
    a_up, b_up = a + Vector((0, inward, height)), b + Vector((0, inward, height))
    tube(
        f"{name}-lead",
        [a, a + Vector((0, inward * 0.3, height * 0.6)), a_up, b_up, b + Vector((0, inward * 0.3, height * 0.6)), b],
        0.3,
        MAT["tin"],
    )
    resistor(name, (a_up + b_up) / 2, b_up - a_up, bands)


def pulldowns():
    top = BOARD_T + 0.1
    gnd = Vector((*PAD["GND"], top))
    for name, target, height, inward in (("r-gpio1", "GPIO1", 2.6, 1.1), ("r-gpio0", "GPIO0", 5.0, 2.6)):
        target = Vector((*PAD[target], top))
        arch(name, gnd + Vector((0.3 if inward > 2 else -0.3, 0, 0)), target, height, inward, PULLDOWN)
        blob(target, 1.0)
    blob(gnd, 1.15)


def plated(x, y, z, radius=1.1, hole=0.5):
    cylinder("pad", radius, 0.06, (x, y, z + 0.03), MAT["tin"], vertices=28)
    cylinder("hole", hole, 0.08, (x, y, z + 0.035), MAT["hole"], vertices=20)


def knob(name, origin):
    ox, oy = origin
    top = KNOB_BOARD_T
    box(f"{name}-board", (22.0, 16.0, top), (ox, oy, top / 2), MAT["pcb"], bevel=0.3)
    for x, y in ((6.0, -6.2), (8.54, -6.2), (6.0, 6.2), (8.54, 6.2), (-9.0, 6.4), (-9.0, -6.4), (-9.0, 3.86)):
        plated(ox + x, oy + y, top)
    px = ox - 4.0
    base = top + 3.0
    for key, y in KNOB_PINS.items():
        plated(px, oy + y, top, radius=1.15)
        if key == "wiper":
            box(f"{name}-stub", (0.35, 0.9, 1.3), (px, oy + y, base - 0.65), MAT["tin"])
            blob((px, oy + y, top + 0.1), 0.95)
        else:
            box(f"{name}-pin", (0.35, 0.9, 3.4), (px, oy + y, top + 1.5), MAT["tin"])
            blob((px, oy + y, top + 0.1), 1.05)
    box(f"{name}-base", (10.0, 9.8, 1.8), (ox + 0.5, oy, base + 0.9), MAT["black"], bevel=0.2)
    box(f"{name}-can", (9.6, 9.6, 4.2), (ox + 0.5, oy, base + 3.9), MAT["steel"], bevel=0.35)
    for side in (-1, 1):
        box(f"{name}-tab", (2.0, 0.3, 3.4), (ox + 3.5, oy + side * 5.05, top + 1.6), MAT["steel"])
        blob((ox + 3.5, oy + side * 5.05, top + 0.1), 1.1)
    shaft_z = base + 6.0
    cylinder(f"{name}-bushing", 3.7, 0.8, (ox + 0.5, oy, shaft_z + 0.4), MAT["steel"], vertices=48)
    cylinder(f"{name}-shaft", 3.0, 8.0, (ox + 0.5, oy, shaft_z + 4.8), MAT["steel"], vertices=64)
    for i in range(36):
        angle = 2 * math.pi * i / 36
        ridge = box(
            f"{name}-knurl",
            (0.32, 0.32, 5.0),
            (ox + 0.5 + 3.0 * math.cos(angle), oy + 3.0 * math.sin(angle), shaft_z + 6.2),
            MAT["steel"],
        )
        ridge.rotation_euler = (0, 0, angle + math.pi / 4)
    box(f"{name}-slot", (6.1, 0.8, 0.9), (ox + 0.5, oy, shaft_z + 8.45), MAT["hole"])

    rx, ry = ox - 7.2, oy + 1.9
    resistor(f"{name}-r100k", (rx, ry, top + 4.15), (0, 0, 1), PASSTHROUGH)
    tube(
        f"{name}-r100k-low",
        [(rx, ry, top + 1.0), (rx, ry, top + 0.6), (ox - 5.0, oy + 0.5, top + 0.3), (px, oy, top + 0.12)],
        0.3,
        MAT["tin"],
    )
    tube(
        f"{name}-r100k-high",
        [
            (rx, ry, top + 7.3),
            (rx + 0.2, ry - 0.3, top + 8.0),
            (ox - 5.0, oy + 0.6, top + 3.6),
            (px - 0.3, oy + 0.1, top + 2.3),
        ],
        0.3,
        MAT["tin"],
    )
    cap = cylinder(f"{name}-cap", 1.9, 1.6, (ox - 7.8, oy - 3.4, top + 4.0), MAT["capblue"], (1, 0, 0))
    mod = cap.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments = 0.6 * MM, 5
    for start, mid, end in (
        ((ox - 7.8, oy - 2.6, top + 2.4), (ox - 6.0, oy - 1.2, top + 0.6), (px, oy - 0.3, top + 0.12)),
        ((ox - 7.8, oy - 4.2, top + 2.4), (ox - 6.0, oy - 4.8, top + 0.6), (px, oy + KNOB_PINS["gnd"], top + 0.12)),
    ):
        tube(f"{name}-cap-lead", [start, mid, end], 0.25, MAT["tin"])
    wrap = box(f"{name}-kapton", (2.2, 2.2, 1.9), (px - 0.15, oy + 0.05, top + 2.35), MAT["kapton"], bevel=0.45)
    wrap.rotation_euler = (0, 0, 0.12)
    return {"hole": Vector((px - 0.2, oy, top + 0.3)), "stub": Vector((px - 0.45, oy - 0.2, top + 2.4))}


def sleeved(path, fraction, name, bands):
    center, direction = along(path, fraction)
    center = Vector((center.x, center.y, max(center.z, 1.55)))
    resistor(name, center, direction, bands)
    sleeve = cylinder(f"{name}-shrink", 1.75, 15.0, center, MAT["shrink"], direction)
    mod = sleeve.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments = 0.8 * MM, 4


LINES = (
    (
        "drive-brightness",
        "GPIO5",
        "brightness",
        "hole",
        [(-9.2, 11, 1.2), (-4, 17, 0.5), (12, 22, 0.5), (34, 21, 0.5), (50, 17.2, 0.6), (56, 16.8, 0.8)],
        DRIVE,
    ),
    (
        "drive-color",
        "GPIO6",
        "color",
        "hole",
        [(-6.0, 11, 1.2), (2, 14, 0.5), (18, 12, 0.5), (30, 2, 1.4), (42, -12, 0.6), (52, -17.2, 0.6)],
        DRIVE,
    ),
    (
        "read-brightness",
        "GPIO0",
        "brightness",
        "stub",
        [(9.2, -11, 1.0), (16, -13, 0.5), (26, -6, 0.5), (36, 8, 0.8), (48, 14, 1.6), (54, 15.0, 2.8)],
        READ,
    ),
    (
        "read-color",
        "GPIO1",
        "color",
        "stub",
        [(6.0, -11, 1.0), (12, -17, 0.5), (30, -22, 0.5), (46, -20.5, 0.8), (54, -19.0, 2.8)],
        READ,
    ),
)


def scene_parts():
    c3_supermini()
    pulldowns()
    top = BOARD_T + 0.35
    sx, sy = PAD["5V"]
    wire(
        "power",
        [
            (sx, sy, top),
            (sx - 0.6, sy - 3.5, 1.4),
            (sx - 3, sy - 7, 0.82),
            (sx - 12, sy - 9, 0.82),
            (sx - 30, sy - 7, 0.82),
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
            (gx + 1, gy - 9, 0.82),
            (gx - 10, gy - 13, 0.82),
            (gx - 32, gy - 12, 0.82),
        ],
        0.8,
        MAT["yellow"],
        0.32,
    )

    knobs = {"brightness": knob("brightness", (KNOB_X, 15.0)), "color": knob("color", (KNOB_X, -17.0))}
    for name, pad, target, joint, route, bands in LINES:
        px, py = PAD[pad]
        end = knobs[target][joint]
        side = 1 if py > 0 else -1
        approach = end + Vector((-3.5, -1.0 if joint == "stub" else 0.5, 0.4 if joint == "stub" else 0.9))
        route = [(x if x < 10 else 10 + (x - 10) * SQUEEZE, y, z) for x, y, z in route]
        control = [(px, py, BOARD_T + 0.35), (px, py + side * 2.5, 1.3), *route, approach, end]
        mat = MAT["orange"] if bands is DRIVE else MAT["teal"]
        path = wire(name, control, 0.27, mat, 0.13, tip=False)
        blob((px, py, BOARD_T + 0.25), 0.9)
        sleeved(path, 0.3, f"{name}-r", bands)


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

CENTER = Vector((0.028, 0.0, 0.004))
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
