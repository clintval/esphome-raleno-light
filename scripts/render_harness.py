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
    "harness-knob": (-138, 14, 1800, 1150, 0.9, 0.86),
}
# The close-up shows only the brightness knob's assembly, framed on this box (x, y ranges in mm).
FOCUS = {"harness-knob": ((37.0, 67.0), (2.5, 27.0))}
RESISTOR_SLEEVE = (
    (-6.0, 0.36),
    (-4.9, 0.38),
    (-3.9, 0.78),
    (-3.2, 1.24),
    (3.2, 1.24),
    (3.9, 0.78),
    (4.9, 0.38),
    (6.0, 0.36),
)
DIODE_SLEEVE = (
    (-7.3, 0.9),
    (-6.7, 0.9),
    (-6.1, 0.46),
    (-3.4, 0.43),
    (-2.8, 1.48),
    (2.8, 1.48),
    (3.4, 0.43),
    (6.1, 0.46),
    (6.7, 0.9),
    (7.3, 0.9),
)
SPLICE_SLEEVE = ((-2.6, 0.5), (-1.7, 0.66), (1.7, 0.66), (2.6, 0.5))
MIRROR = -1

PITCH = 2.54
ROW = 7.62
BOARD_T = 1.0
PIN_X = [-8.89 + i * PITCH for i in range(8)]
PAD = {"5V": (PIN_X[0], -ROW), "GND": (PIN_X[1], -ROW), "GPIO1": (PIN_X[6], -ROW), "GPIO0": (PIN_X[7], -ROW)}
PAD |= {"GPIO5": (PIN_X[0], ROW), "GPIO6": (PIN_X[1], ROW)}
KNOB_BOARD_T = 1.6
KNOB_LIFT = 17.85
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
    "satin": material("satin", (0.8, 0.81, 0.82), 1.0, 0.36),
    "contact": material("contact", (1.0, 0.76, 0.33), 1.0, 0.22),
    "band": material("band", (0.62, 0.63, 0.66), 0.2, 0.45),
    "shrink": material("shrink", (0.93, 0.93, 0.9), roughness=0.6),
}


MAT["shrink"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
MAT["shrink"].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25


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
    path = [Vector((p.x, p.y, max(p.z, radius + 0.05))) for p in smooth(control)]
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
    usb_c()
    box("esp32-c3", (5.0, 5.0, 0.85), (1.2, 0.4, BOARD_T + 0.43), MAT["chip"], bevel=0.12)
    box("antenna", (2.1, 6.0, 1.15), (9.6, 0.0, BOARD_T + 0.58), MAT["ceramic"], bevel=0.15)
    box("crystal", (2.0, 1.6, 0.55), (5.3, -3.2, BOARD_T + 0.28), MAT["steel"], bevel=0.12)
    box("ldo", (2.9, 1.6, 1.1), (-2.6, -4.2, BOARD_T + 0.55), MAT["chip"], bevel=0.1)
    for i, (x, y) in enumerate(((-2.9, 4.2), (-0.1, 4.6))):
        box(f"button{i}", (3.0, 2.0, 1.0), (x, y, BOARD_T + 0.5), MAT["steel"], bevel=0.1)
        box(f"button{i}-cap", (1.5, 0.9, 0.5), (x, y, BOARD_T + 1.15), MAT["button"], bevel=0.15)
    for i, (x, y, rot) in enumerate(
        ((5.2, 3.3, 0), (6.0, -0.6, 1.57), (4.0, 5.6, 0), (-3.9, 0.0, 1.57), (2.6, -4.6, 0))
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
    under, back = KNOB_LIFT, KNOB_LIFT + KNOB_BOARD_T
    box(f"{name}-board", (22.0, 16.0, KNOB_BOARD_T), (ox, oy, under + KNOB_BOARD_T / 2), MAT["pcb"], bevel=0.3)
    for x, y in ((6.0, -6.2), (8.54, -6.2), (6.0, 6.2), (8.54, 6.2), (-9.0, 6.4), (-9.0, -6.4), (-9.0, 3.86)):
        plated(ox + x, oy + MIRROR * y, back)
    px = ox - 4.0
    base = under - 3.0
    for key, y in KNOB_PINS.items():
        plated(px, oy + MIRROR * y, back, radius=1.15)
        if key == "wiper":
            box(f"{name}-stub", (0.35, 0.9, 1.3), (px, oy + MIRROR * y, base + 0.65), MAT["tin"])
            blob((px, oy + MIRROR * y, back + 0.1), 0.95)
        else:
            box(
                f"{name}-pin",
                (0.35, 0.9, back + 0.8 - base),
                (px, oy + MIRROR * y, (base + back + 0.8) / 2),
                MAT["tin"],
            )
            blob((px, oy + MIRROR * y, back + 0.1), 1.05)
    box(f"{name}-base", (10.0, 9.8, 1.8), (ox + 0.5, oy, base - 0.9), MAT["black"], bevel=0.2)
    box(f"{name}-can", (9.6, 9.6, 4.2), (ox + 0.5, oy, base - 3.9), MAT["steel"], bevel=0.35)
    for side in (-1, 1):
        tab_low = base - 4.0
        box(
            f"{name}-tab",
            (2.0, 0.3, back + 0.6 - tab_low),
            (ox + 3.5, oy + MIRROR * side * 5.05, (tab_low + back + 0.6) / 2),
            MAT["steel"],
        )
        blob((ox + 3.5, oy + MIRROR * side * 5.05, back + 0.1), 1.1)
    shaft_top = base - 6.0
    cylinder(f"{name}-bushing", 3.7, 0.8, (ox + 0.5, oy, shaft_top - 0.4), MAT["steel"], vertices=48)
    cylinder(f"{name}-shaft", 3.0, 8.0, (ox + 0.5, oy, shaft_top - 4.8), MAT["steel"], vertices=64)
    for i in range(36):
        angle = 2 * math.pi * i / 36
        ridge = box(
            f"{name}-knurl",
            (0.32, 0.32, 5.0),
            (ox + 0.5 + 3.0 * math.cos(angle), oy + MIRROR * 3.0 * math.sin(angle), shaft_top - 6.2),
            MAT["steel"],
        )
        ridge.rotation_euler = (0, 0, angle + math.pi / 4)
    box(f"{name}-slot", (6.1, 0.8, 0.9), (ox + 0.5, oy, shaft_top - 8.35), MAT["hole"])

    wrap = box(f"{name}-kapton", (2.2, 2.2, 1.9), (px - 0.2, oy, base + 1.0), MAT["kapton"], bevel=0.45)
    wrap.rotation_euler = (0, 0, 0.12)

    rx = px - 2.5
    resistor(f"{name}-r100k", (rx, oy + MIRROR * 3.45, back + 1.15), (0, 1, 0), PASSTHROUGH)
    for points in (
        [
            (px, oy + MIRROR * 0.15, back + 0.12),
            (px - 1.3, oy - MIRROR * 0.2, back + 0.7),
            (rx, oy - MIRROR * 0.4, back + 1.15),
            (rx, oy + MIRROR * 0.3, back + 1.15),
        ],
        [
            (rx, oy + MIRROR * 6.6, back + 1.15),
            (rx, oy + MIRROR * 7.0, back + 0.9),
            (rx - 2.1, oy + MIRROR * 7.05, back + 0.75),
        ],
    ):
        tube(f"{name}-r100k-lead", points, 0.3, MAT["tin"])
    shrink(f"{name}-splice", (rx - 1.3, oy + MIRROR * 7.2, back + 0.72), (1, 0, 0), SPLICE_SLEEVE)

    cx, cy = px - 3.3, oy - MIRROR * 3.1
    cap = cylinder(f"{name}-cap", 1.9, 1.6, (cx, cy, back + 1.0), MAT["capblue"])
    mod = cap.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments = 0.6 * MM, 5
    for points in (
        [
            (cx + 1.2, cy + MIRROR * 1.3, back + 0.7),
            (px - 0.8, oy - MIRROR * 0.7, back + 0.45),
            (px, oy - MIRROR * 0.25, back + 0.15),
        ],
        [
            (cx + 1.3, cy - MIRROR * 1.2, back + 0.7),
            (px - 0.9, oy - MIRROR * 4.6, back + 0.65),
            (px - 0.2, oy - MIRROR * 5.0, back + 0.7),
        ],
    ):
        tube(f"{name}-cap-lead", points, 0.25, MAT["tin"])

    edge = ox - 11.0
    drive = [
        (edge - 2.5, oy + MIRROR * 0.3, back - 6.0),
        (edge - 1.4, oy + MIRROR * 0.2, back + 1.6),
        (edge + 0.5, oy + MIRROR * 0.1, back + 2.9),
        (rx, oy, back + 3.3),
        (px - 0.9, oy, back + 1.4),
        (px - 0.15, oy, back + 0.25),
    ]
    read = [
        (edge - 2.5, oy + MIRROR * 7.35, back - 6.0),
        (edge - 1.4, oy + MIRROR * 7.35, back + 0.4),
        (edge - 0.6, oy + MIRROR * 7.35, back + 0.9),
        (edge + 0.8, oy + MIRROR * 7.35, back + 0.75),
        (px - 1.2, oy + MIRROR * 7.35, back + 0.75),
        (px - 0.9, oy + MIRROR * 9.1, back + 0.55),
        (px - 0.9, oy + MIRROR * 9.45, under + 0.8),
        (px - 0.9, oy + MIRROR * 9.2, under - 0.9),
        (px - 0.9, oy + MIRROR * 7.0, under - 1.4),
        (px - 0.9, oy + MIRROR * 1.5, under - 1.6),
        (px - 0.35, oy, base + 1.0),
    ]
    return {"drive": [Vector(p) for p in drive], "read": [Vector(p) for p in read]}


def stadium(width, height, segments=14):
    radius, offset = height / 2, width / 2 - height / 2
    points = []
    for side, start in ((1, -math.pi / 2), (-1, math.pi / 2)):
        for i in range(segments + 1):
            angle = start + math.pi * i / segments
            points.append((side * offset + radius * math.cos(angle), radius * math.sin(angle)))
    return points


def usb_c():
    width, height, depth, wall = 8.94, 3.26, 7.35, 0.25
    front = -11.25 - 1.0
    zc = BOARD_T + height / 2 + 0.02
    outer, inner = stadium(width, height), stadium(width - 2 * wall, height - 2 * wall)
    n = len(outer)
    verts = [(front, y, z) for y, z in outer] + [(front + depth, y, z) for y, z in outer]
    verts += [(front, y, z) for y, z in inner] + [(front + 5.0, y, z) for y, z in inner]
    verts = [(x * MM, y * MM, (z + zc) * MM) for x, y, z in verts]
    faces, dark = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        faces.append((2 * n + j, 2 * n + i, i, j))
        faces.append((2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i))
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    dark.append(len(faces))
    faces.append(tuple(range(3 * n, 4 * n)))
    mesh = bpy.data.meshes.new("usb-c")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(MAT["satin"])
    mesh.materials.append(MAT["hole"])
    for index in dark:
        mesh.polygons[index].material_index = 1
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.validate()
    shell = link(bpy.data.objects.new("usb-c", mesh))
    mod = shell.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.harden_normals = 0.1 * MM, 3, "ANGLE", True
    box("usb-tongue", (4.4, 6.0, 0.7), (front + 0.6 + 2.2, 0, zc), MAT["chip"], bevel=0.12)
    for i in range(12):
        y = -2.475 + i * 0.45
        for side in (-1, 1):
            box("usb-contact", (2.2, 0.22, 0.04), (front + 1.9, y, zc + side * 0.37), MAT["contact"])
    for x in (front + 1.8, front + 5.6):
        for side in (-1, 1):
            y = side * (width / 2 + 0.15)
            box("usb-tab", (1.0, 0.3, 1.9), (x, y, BOARD_T + 0.75), MAT["satin"])
            blob((x, y, BOARD_T + 0.08), 0.75)


def position(points, distance):
    for a, b in itertools.pairwise(points):
        length = (b - a).length
        if distance <= length:
            return a + (b - a) * (distance / length)
        distance -= length
    return points[-1]


def power_with_diode(control, fraction):
    path = [Vector((p.x, p.y, max(p.z, 0.85))) for p in smooth([Vector(p) for p in control])]
    lengths = [0.0]
    for a, b in itertools.pairwise(path):
        lengths.append(lengths[-1] + (b - a).length)
    center_at = lengths[-1] * fraction
    center, direction = along(path, fraction)
    low, high = center_at - 6.5, center_at + 6.5
    before = [p for p, s in zip(path, lengths) if s < low] + [position(path, low)]
    after = [position(path, high)] + [p for p, s in zip(path, lengths) if s > high]
    tube("power-in", before, 0.8, MAT["red"])
    tube("power-out", after, 0.8, MAT["red"])
    end, tail = after[-1], (after[-1] - after[-2]).normalized()
    tube("power-tip", [end, end + tail * 4.5], 0.32, MAT["tin"])
    tube("diode-lead", [before[-1], center - direction * 2.6], 0.32, MAT["tin"])
    tube("diode-lead", [center + direction * 2.6, after[0]], 0.32, MAT["tin"])
    body = cylinder("1n5819", 1.35, 5.2, center, MAT["black"], direction)
    mod = body.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments = 0.5 * MM, 4
    cylinder("1n5819-band", 1.38, 1.0, center - direction * 1.75, MAT["band"], direction)
    shrink("1n5819-shrink", center, direction, DIODE_SLEEVE)


def shrink(name, center, direction, keys, segments=40, samples=60):
    center, axis = Vector(center), Vector(direction).normalized()
    side = axis.orthogonal().normalized()
    up = axis.cross(side)
    low, high = keys[0][0], keys[-1][0]
    verts = []
    for i in range(samples + 1):
        t = low + (high - low) * i / samples
        for (t0, r0), (t1, r1) in itertools.pairwise(keys):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                radius = r0 + (r1 - r0) * u * u * (3 - 2 * u)
                break
        for k in range(segments):
            angle = 2 * math.pi * k / segments
            point = center + axis * t + (side * math.cos(angle) + up * math.sin(angle)) * radius
            verts.append(tuple(point * MM))
    faces = [
        (
            i * segments + k,
            i * segments + (k + 1) % segments,
            (i + 1) * segments + (k + 1) % segments,
            (i + 1) * segments + k,
        )
        for i in range(samples)
        for k in range(segments)
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(MAT["shrink"])
    for poly in mesh.polygons:
        poly.use_smooth = True
    return link(bpy.data.objects.new(name, mesh))


def sleeved(path, fraction, name, bands):
    center, direction = along(path, fraction)
    resistor(name, center, direction, bands)
    shrink(f"{name}-shrink", center, direction, RESISTOR_SLEEVE)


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
    power_with_diode(
        [
            (sx, sy, top),
            (sx - 0.6, sy - 3.8, 2.4),
            (sx - 3, sy - 7.5, 1.6),
            (sx - 9, sy - 9.0, 2.05),
            (sx - 21, sy - 9.2, 2.05),
            (sx - 36, sy - 7.5, 0.82),
        ],
        0.5,
    )
    blob((sx, sy, top - 0.1), 1.05)
    gx, gy = PAD["GND"]
    wire(
        "ground",
        [
            (gx, gy, top),
            (gx + 0.2, gy - 3.5, 2.0),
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
        side = 1 if py > 0 else -1
        route = [(x if x < 10 else 10 + (x - 10) * SQUEEZE, y, z) for x, y, z in route]
        route = [(x, y, max(z, 1.45)) for x, y, z in route if x < 36]
        approach = knobs[target]["drive" if bands is DRIVE else "read"]
        control = [(px, py, BOARD_T + 0.35), (px, py + side * 2.5, 1.3), *route, *approach]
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


def inside(point, box):
    (x0, x1), (y0, y1) = box
    return x0 * MM <= point.x <= x1 * MM and y0 * MM <= point.y <= y1 * MM


for view in sys.argv[2:] or VIEWS:
    azimuth, elevation, width, height, fill_w, fill_h = VIEWS[view]
    scene.render.resolution_x, scene.render.resolution_y = width, height
    focus = FOCUS.get(view)
    points, target = cloud, CENTER
    for obj in parts:
        centre = obj.matrix_world @ (sum((Vector(c) for c in obj.bound_box), Vector()) / 8)
        obj.hide_render = bool(focus) and not (
            obj.name in ("drive-brightness", "read-brightness") or inside(centre, focus)
        )
    if focus:
        points = [p for p in cloud if inside(p, focus)]
        target = sum(points, Vector()) / len(points)
    a, e = math.radians(azimuth), math.radians(elevation)
    direction = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    camera.location = target + direction * 0.6
    lens.lens, lens.shift_x, lens.shift_y = 60, 0.0, 0.0
    for _ in range(4):
        bpy.context.view_layer.update()
        projected = [world_to_camera_view(scene, camera, p) for p in points]
        (left, right), (low, high) = ((min(axis), max(axis)) for axis in zip(*((q.x, q.y) for q in projected)))
        lens.shift_x += (left + right) / 2 - 0.5
        lens.shift_y += ((low + high) / 2 - 0.5) * height / width
        lens.lens *= min(fill_w / (right - left), fill_h / (high - low))
    scene.render.filepath = str(OUT / f"{view}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", view)
