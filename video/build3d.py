"""Step-by-step build animation of a stylized SPIKE Prime robot (AqSonix colors).

Run:  /home/user/bpyenv/bin/python build3d.py OUT_DIR [START END] [WIDTH HEIGHT SAMPLES]
Renders PNG frames OUT_DIR/b0001.png ... with Cycles on the CPU.
"""
import math
import sys

import bpy
from mathutils import Vector

out_dir = sys.argv[1]
start = int(sys.argv[2]) if len(sys.argv) > 2 else 1
end = int(sys.argv[3]) if len(sys.argv) > 3 else 390
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1080
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1920
SAMPLES = int(sys.argv[6]) if len(sys.argv) > 6 else 24
LOGO = "/home/user/aqsonix/images/logo.jpg"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
scene.frame_start, scene.frame_end = 1, 390


# ---------- materials ----------
def mat(name, color, rough=0.35, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


M = {
    "white": mat("white", srgb("#f4f4f2"), 0.3),
    "yellow": mat("yellow", srgb("#f6c400"), 0.3),
    "dark": mat("dark", srgb("#3a3d42"), 0.45),
    "black": mat("black", srgb("#111111"), 0.6),
    "gray": mat("gray", srgb("#a7abb0"), 0.35),
    "teal": mat("teal", srgb("#29b6c8"), 0.3),
    "azure": mat("azure", srgb("#1e88e5"), 0.3),
    "red": mat("red", srgb("#d7141f"), 0.35),
    "metal": mat("metal", srgb("#cfd3d6"), 0.15, 1.0),
    "lens": mat("lens", srgb("#ffffff"), 0.1, emit=srgb("#9ff3ff"), strength=6),
    "pixel_on": mat("pixel_on", srgb("#ffffff"), 0.2, emit=srgb("#ffffff"), strength=4),
    "pixel_off": mat("pixel_off", srgb("#222222"), 0.4),
    "floor": mat("floor", srgb("#ffffff"), 0.55),
    "wall": mat("wall", srgb("#d7141f"), 0.8),
}


# ---------- helpers ----------
def box(name, size, loc, material, bevel=0.03, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 3
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def cyl(name, r, depth, loc, material, axis="X", bevel=0.02, parent=None, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if axis == "X":
        o.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y":
        o.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 3
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def group(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    scene.collection.objects.link(e)
    return e


def fly_in(obj, frame, offset, dur=18):
    """Part flies in from obj.location+offset and snaps into place with a small overshoot."""
    final = obj.location.copy()
    obj.location = final + Vector(offset)
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert("location", frame=1)
    obj.keyframe_insert("scale", frame=1)
    obj.keyframe_insert("location", frame=frame)
    obj.keyframe_insert("scale", frame=frame)
    obj.scale = (1, 1, 1)
    obj.keyframe_insert("scale", frame=frame + 1)
    obj.location = final
    obj.keyframe_insert("location", frame=frame + dur)
    for fc in obj.animation_data.action.fcurves if hasattr(obj.animation_data.action, "fcurves") else []:
        for kp in fc.keyframe_points:
            kp.interpolation = "BACK"
            kp.easing = "EASE_OUT"


def set_back_easing(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    curves = []
    if hasattr(act, "fcurves"):
        curves = list(act.fcurves)
    else:  # Blender 4.4+/5.x layered actions
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves += list(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            if fc.data_path == "scale":
                kp.interpolation = "CONSTANT"
            else:
                kp.interpolation = "BACK"
                kp.easing = "EASE_OUT"


# ---------- robot (root moves at the end) ----------
robot = group("robot")

# 1. frame: two side beams, two cross beams, blue pegs
frame = group("frame")
frame.parent = robot
for x in (-0.55, 0.55):
    box(f"beam{x}", (0.14, 2.1, 0.14), (x, 0, 0.36), M["dark"], parent=frame)
    for i in range(-6, 7):
        cyl(f"hole{x}{i}", 0.035, 0.16, (x, i * 0.15, 0.36), M["black"], axis="X", bevel=0, parent=frame, verts=16)
for y in (-0.85, 0.85):
    box(f"cross{y}", (1.24, 0.14, 0.14), (0, y, 0.36), M["dark"], parent=frame)
for x in (-0.55, 0.55):
    for y in (-0.85, 0.85):
        cyl(f"peg{x}{y}", 0.045, 0.22, (x, y, 0.47), M["azure"], axis="Z", parent=frame, verts=20)
cyl("caster", 0.13, 0.2, (0, 0.85, 0.2), M["gray"], axis="Z", parent=frame)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(0, 0.85, 0.11))
ball = bpy.context.object
ball.data.materials.append(M["metal"])
bpy.ops.object.shade_smooth()
ball.parent = frame

# 2. motors
motors = []
for s in (-1, 1):
    g = group(f"motor{s}", (s * 0.36, -0.35, 0.36))
    g.parent = robot
    box("body", (0.36, 0.78, 0.46), (0, 0, 0), M["white"], bevel=0.08, parent=g)
    cyl("face", 0.21, 0.06, (s * 0.2, 0, 0), M["teal"], axis="X", parent=g)
    cyl("axle", 0.05, 0.3, (s * 0.3, 0, 0), M["dark"], axis="X", bevel=0, parent=g, verts=16)
    box("cable", (0.08, 0.3, 0.05), (0, 0.45, 0.18), M["black"], bevel=0.02, parent=g)
    motors.append(g)

# 3. wheels
wheels = []
for s in (-1, 1):
    g = group(f"wheel{s}", (s * 0.8, -0.35, 0.36))
    g.parent = robot
    cyl("tire", 0.36, 0.2, (0, 0, 0), M["black"], axis="X", bevel=0.06, parent=g, verts=64)
    for k in range(24):
        a = 2 * math.pi * k / 24
        box(f"tread{k}", (0.2, 0.06, 0.03), (0, 0.365 * math.cos(a), 0.365 * math.sin(a)), M["black"], bevel=0.008, parent=g).rotation_euler = (-a, 0, 0)
    cyl("rim", 0.22, 0.22, (0, 0, 0), M["gray"], axis="X", parent=g)
    cyl("cap", 0.08, 0.24, (0, 0, 0), M["white"], axis="X", parent=g, verts=24)
    wheels.append(g)

# 4. hub
hub = group("hub", (0, 0.1, 0.86))
hub.parent = robot
box("hubbody", (1.0, 1.45, 0.34), (0, 0, 0), M["yellow"], bevel=0.1, parent=hub)
box("hubtop", (0.9, 1.35, 0.06), (0, 0, 0.17), M["white"], bevel=0.04, parent=hub)
box("screen", (0.62, 0.62, 0.02), (0, 0.18, 0.205), M["black"], bevel=0.02, parent=hub)
smile = {(1, 1), (3, 1), (0, 3), (4, 3), (1, 4), (2, 4), (3, 4)}  # 5x5 matrix pattern
for i in range(5):
    for j in range(5):
        on = (i, j) in smile
        box(f"px{i}{j}", (0.085, 0.085, 0.02), (-0.24 + i * 0.12, 0.42 - j * 0.12, 0.215),
            M["pixel_on"] if on else M["pixel_off"], bevel=0.01, parent=hub)
cyl("button", 0.08, 0.04, (0, -0.33, 0.21), M["white"], axis="Z", parent=hub)
cyl("ring", 0.11, 0.02, (0, -0.33, 0.2), M["lens"], axis="Z", bevel=0, parent=hub)
for k, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
    box(f"port{k}", (0.12, 0.04, 0.08), (x, 0.73, 0.0), M["black"], bevel=0.01, parent=hub)

# 5. color sensors
sensors = []
for s in (-1, 1):
    g = group(f"sensor{s}", (s * 0.25, 1.0, 0.24))
    g.parent = robot
    box("housing", (0.26, 0.26, 0.2), (0, 0, 0), M["black"], bevel=0.04, parent=g)
    box("frontface", (0.22, 0.02, 0.16), (0, 0.13, 0), M["white"], bevel=0.01, parent=g)
    cyl("lens", 0.06, 0.03, (0, 0, -0.1), M["lens"], axis="Z", bevel=0, parent=g)
    sensors.append(g)

# 6. red attachment (AqSonix arm with a scoop)
arm = group("arm", (0, 1.15, 0.62))
arm.parent = robot
box("armbeam", (0.12, 0.7, 0.12), (0, 0.2, 0.05), M["red"], parent=arm).rotation_euler = (math.radians(-18), 0, 0)
box("scoop", (0.7, 0.08, 0.3), (0, 0.55, -0.05), M["red"], bevel=0.04, parent=arm)
for x in (-0.33, 0.33):
    box(f"scoopside{x}", (0.06, 0.22, 0.3), (x, 0.47, -0.05), M["red"], bevel=0.02, parent=arm)
cyl("armpin", 0.05, 0.3, (0, 0, 0), M["azure"], axis="X", parent=arm, verts=20)

# ---------- build timeline ----------
steps = [
    (frame, 30, (0, 0, 5)),
    (motors[0], 75, (-3, 0, 1.5)), (motors[1], 80, (3, 0, 1.5)),
    (wheels[0], 120, (-4, 0, 0.5)), (wheels[1], 125, (4, 0, 0.5)),
    (hub, 165, (0, 0, 5)),
    (sensors[0], 210, (0, 3, -0.2)), (sensors[1], 215, (0, 3, -0.2)),
    (arm, 255, (0, 4, 1.5)),
]
for obj, f, off in steps:
    fly_in(obj, f, off)
    set_back_easing(obj)

# finale: wheels spin, robot drives forward a bit (frames 300..390)
for w in wheels:
    w.rotation_euler = (0, 0, 0)
    w.keyframe_insert("rotation_euler", frame=300)
    w.rotation_euler = (math.radians(-540), 0, 0)
    w.keyframe_insert("rotation_euler", frame=390)
robot.location = (0, 0, 0)
robot.keyframe_insert("location", frame=300)
robot.location = (0, 1.6, 0)
robot.keyframe_insert("location", frame=390)

# ---------- set: white floor with logo, red backdrop ----------
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
floor = bpy.context.object
floor.data.materials.append(M["floor"])

img = bpy.data.images.load(LOGO)
logo_mat = bpy.data.materials.new("logo")
logo_mat.use_nodes = True
nt = logo_mat.node_tree
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=2.0, fill_type="NGON", location=(0, -0.2, 0.002))
disc = bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.uv.cube_project(cube_size=4.0)
bpy.ops.object.mode_set(mode="OBJECT")
disc.data.materials.append(logo_mat)

# curved red backdrop
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=9, depth=12, location=(0, 0, 6), end_fill_type="NOTHING")
wall = bpy.context.object
wall.data.materials.append(M["wall"])
bpy.ops.object.shade_smooth()

# ---------- lights ----------
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    l = bpy.context.object
    l.data.energy, l.data.size, l.data.color = energy, size, color
    return l


area((3, -3, 5), (math.radians(45), 0, math.radians(45)), 900, 4)
area((-4, -1, 3), (math.radians(60), 0, math.radians(-70)), 350, 3)
area((0, 4, 4), (math.radians(-50), 0, math.radians(180)), 400, 3)
world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
scene.world = world

# ---------- camera: slow orbit around the robot ----------
target = group("target", (0, 0.15, 0.45))
bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.lens = 32
scene.camera = cam
track = cam.constraints.new("TRACK_TO")
track.target = target
track.track_axis, track.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
rig = group("rig", (0, 0, 0))
cam.parent = rig
cam.location = (0, -4.6, 2.9)
rig.rotation_euler = (0, 0, math.radians(-40))
rig.keyframe_insert("rotation_euler", frame=1)
rig.rotation_euler = (0, 0, math.radians(50))
rig.keyframe_insert("rotation_euler", frame=300)
rig.rotation_euler = (0, 0, math.radians(20))
rig.keyframe_insert("rotation_euler", frame=390)
target.keyframe_insert("location", frame=300)
target.location = (0, 1.6, 0.45)
target.keyframe_insert("location", frame=390)

# ---------- render settings ----------
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
r.filepath = f"{out_dir}/b"
scene.frame_start, scene.frame_end = start, end
bpy.ops.render.render(animation=True)
