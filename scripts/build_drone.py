"""Build the 1:1 reference drone in Blender.

Run:
  blender --background --python scripts/build_drone.py

All source dimensions below are in millimetres.  The scene uses
Metric units with scale_length = 0.001, so one Blender unit is one mm.
No ruler or numeric overall size appears in the reference video.  Sizes are
therefore estimates derived from the CAD top view shown at the start of the
video and from standard 0816 motor / ESP32-C3 SuperMini / GY-521 dimensions.
"""
import bpy
import bmesh
import math
import os
import sys
from math import radians, sin, cos, pi, sqrt
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND_PATH = os.path.join(ROOT, "drone_model.blend")
RENDER_DIR = os.path.join(ROOT, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Scene, units and collections
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Drone_Reference_1to1"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001          # 1 BU = 1 mm
scene.unit_settings.length_unit = "MILLIMETERS"
scene.unit_settings.system_rotation = "DEGREES"
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 1400
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False

GROUP_ORDER = [
    "FRAME", "MOTORS", "PROPS", "PCB", "FC", "IMU", "FET",
    "PASSIVES", "BOOST", "BATTERY", "WIRING", "HARDWARE", "CAMERA",
]
GROUP_LABELS = {
    "FRAME": "01_Frame_and_Arms",
    "MOTORS": "02_Motors_0816",
    "PROPS": "03_Propellers_40mm",
    "PCB": "04_Main_Carrier_PCB",
    "FC": "05_ESP32-C3_SuperMini",
    "IMU": "06_MPU-6050_IMU",
    "FET": "07_MOSFET_Drivers",
    "PASSIVES": "08_Resistors_and_Diodes",
    "BOOST": "09_DC-DC_Boost_Converter",
    "BATTERY": "10_Battery_1S_LiPo",
    "WIRING": "11_Wiring_and_Connectors",
    "HARDWARE": "12_Mounting_Hardware_and_Straps",
    "CAMERA": "13_Onboard_Camera_Added",
}


def new_collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


ROOT_COLLS = {}
ROOT_COLLS["assembled"] = new_collection("01_ASSEMBLED_DRONE", scene.collection)
ROOT_COLLS["exploded"] = new_collection("02_EXPLODED_DRONE", scene.collection)
ROOT_COLLS["studio"] = new_collection("03_STUDIO_LIGHTS_AND_BACKDROP", scene.collection)
ROOT_COLLS["cameras"] = new_collection("04_CAMERAS", scene.collection)
ROOT_COLLS["dim"] = new_collection("05_DIMENSION_INSPECTION", scene.collection)

COLLS = {"assembled": {}, "exploded": {}}
for key in ("assembled", "exploded"):
    for g in GROUP_ORDER:
        cname = GROUP_LABELS[g] if key == "assembled" else "EXP_" + GROUP_LABELS[g]
        COLLS[key][g] = new_collection(cname, ROOT_COLLS[key])

ALL_PARTS = []
ALL_EXP = []

# ---------------------------------------------------------------------------
# 2. Reference dimensions (mm) -- all are estimates unless noted
# ---------------------------------------------------------------------------
MOTORS = {
    "L": (-44.0, 2.5),
    "R": (44.0, -2.5),
    "F": (6.0, 39.0),
    "B": (-4.0, -38.5),
}
MOTOR_ROTATION = {"L": "CCW", "R": "CCW", "F": "CW", "B": "CW"}
PROP_PHASE = {"L": 0.0, "R": 0.0, "F": 90.0, "B": 90.0}

PROP_RADIUS = 20.0                 # 40 mm diameter (est., 0816 kit)
PROP_Z = 29.2                      # blade / hub mid-plane
HUB_TOP_Z = 30.7
MOTOR_CAN_R = 4.2
MOTOR_CAN_BOT = 9.2
MOTOR_CAN_TOP = 25.2
MOTOR_FLANGE_Z = 25.5
SHAFT_TOP_Z = 30.3

FRAME_BOT = 10.6
FRAME_TOP = 13.8
HUB_BOT = 10.55
HUB_TOP = 14.15
RING_BOT = 8.8
RING_TOP = 13.9
RING_RO = 6.3
RING_RI = 4.35

BAT_BOT = 0.55
BAT_TOP = 10.05
BAT_W, BAT_L, BAT_H = 21.0, 31.0, 9.5
FOAM_TOP = 10.65

PCB_BOT = 18.3
PCB_TOP = 19.9
PCB_W, PCB_L = 42.0, 34.0
PCB_CY = 0.5

# ---------------------------------------------------------------------------
# 3. Materials
# ---------------------------------------------------------------------------
MATS = {}


def make_mat(name, color, metallic=0.0, rough=0.5, coat=0.0, emission=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*color, alpha)
    MATS[name] = m
    return m


make_mat("Frame_Nylon_Grey", (0.34, 0.36, 0.39), rough=0.46, coat=0.08)
make_mat("Prop_Black_Nylon", (0.018, 0.020, 0.023), rough=0.30, coat=0.18)
make_mat("Motor_Dark_Nickel", (0.20, 0.21, 0.23), metallic=0.95, rough=0.28)
make_mat("Motor_Rim_Steel", (0.42, 0.43, 0.45), metallic=1.0, rough=0.22)
make_mat("Motor_Endbell_Plastic", (0.020, 0.020, 0.022), rough=0.42)
make_mat("Steel_Shaft", (0.68, 0.69, 0.71), metallic=1.0, rough=0.16)
make_mat("Brass", (0.72, 0.50, 0.16), metallic=1.0, rough=0.24)
make_mat("Tin_Solder", (0.70, 0.71, 0.73), metallic=1.0, rough=0.22)
make_mat("Gold_Pad", (0.85, 0.60, 0.20), metallic=1.0, rough=0.22)
make_mat("Copper_Trace", (0.55, 0.30, 0.10), metallic=0.9, rough=0.32)
make_mat("PCB_Green", (0.012, 0.20, 0.075), rough=0.28, coat=0.35)
make_mat("PCB_Green_Dark", (0.008, 0.12, 0.050), rough=0.28, coat=0.35)
make_mat("PCB_Blue", (0.020, 0.12, 0.38), rough=0.28, coat=0.35)
make_mat("PCB_Purple", (0.14, 0.045, 0.34), rough=0.28, coat=0.35)
make_mat("Chip_Epoxy", (0.014, 0.014, 0.016), rough=0.38)
make_mat("Crystal_Metal", (0.62, 0.63, 0.65), metallic=0.9, rough=0.20)
make_mat("Antenna_Ceramic", (0.45, 0.28, 0.10), rough=0.55)
make_mat("Connector_Cream", (0.78, 0.76, 0.65), rough=0.38)
make_mat("Connector_Dark", (0.03, 0.03, 0.032), rough=0.45)
make_mat("Resistor_Beige", (0.62, 0.47, 0.25), rough=0.48)
make_mat("Band_Brown", (0.085, 0.028, 0.012), rough=0.45)
make_mat("Band_Black", (0.012, 0.012, 0.012), rough=0.45)
make_mat("Band_Orange", (0.90, 0.23, 0.015), rough=0.45)
make_mat("Band_Gold", (0.72, 0.52, 0.16), metallic=0.7, rough=0.32)
make_mat("Diode_Black", (0.018, 0.018, 0.020), rough=0.36)
make_mat("Diode_Silver_Band", (0.60, 0.62, 0.64), metallic=0.6, rough=0.28)
make_mat("Cap_Tantalum", (0.80, 0.58, 0.16), rough=0.40)
make_mat("Inductor_Dark", (0.085, 0.088, 0.09), rough=0.48)
make_mat("Pot_Blue", (0.03, 0.16, 0.62), rough=0.40)
make_mat("Battery_Wrap_Grey", (0.72, 0.75, 0.74), rough=0.42, coat=0.15)
make_mat("Battery_Green_Band", (0.025, 0.36, 0.13), rough=0.42, coat=0.15)
make_mat("Battery_Label_White", (0.86, 0.86, 0.82), rough=0.55)
make_mat("Kapton_Amber", (0.62, 0.30, 0.025), rough=0.32, coat=0.25)
make_mat("Wire_Red", (0.62, 0.016, 0.016), rough=0.42)
make_mat("Wire_Black", (0.013, 0.013, 0.014), rough=0.45)
make_mat("Wire_Blue", (0.018, 0.17, 0.60), rough=0.42)
make_mat("Wire_White", (0.80, 0.79, 0.72), rough=0.45)
make_mat("Rubber_Black", (0.013, 0.013, 0.014), rough=0.82)
make_mat("Foam_White", (0.82, 0.82, 0.79), rough=0.92)
make_mat("Nylon_Black", (0.025, 0.025, 0.027), rough=0.55)
make_mat("Steel_Screw", (0.28, 0.29, 0.31), metallic=1.0, rough=0.30)
make_mat("Silkscreen_White", (0.85, 0.85, 0.80), rough=0.60)
make_mat("Silkscreen_Dark", (0.015, 0.015, 0.015), rough=0.60)
make_mat("SMD_Marking", (0.52, 0.52, 0.50), rough=0.55)
make_mat("Dim_Accent", (0.85, 0.19, 0.025), rough=0.5, emission=0.25)
make_mat("Dim_Dark", (0.035, 0.04, 0.045), rough=0.6, emission=0.10)
make_mat("Studio_Backdrop", (0.50, 0.51, 0.53), rough=0.82)
make_mat("CAM_Lens_Glass", (0.012, 0.022, 0.050), metallic=0.35, rough=0.04, coat=1.0)

# ---------------------------------------------------------------------------
# 4. Geometry helpers
# ---------------------------------------------------------------------------

def link_obj(obj, group):
    """Register an assembled part, an exploded part or a dimension object."""
    # Objects are first created in the scene master collection.  Move them into
    # exactly one assembly collection so collection visibility toggles work.
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    if group == "DIM":
        ROOT_COLLS["dim"].objects.link(obj)
        return obj
    coll = COLLS["assembled"][group]
    coll.objects.link(obj)
    obj["assembly"] = "ASSEMBLED"
    obj["group"] = GROUP_LABELS[group]
    obj["group_key"] = group
    ALL_PARTS.append(obj)
    return obj


def finish(obj, mat, group, smooth=False, bevel=0.0, seg=2, angle=35.0, weighted=False):
    if mat is not None:
        obj.data.materials.append(mat)
    if smooth or weighted:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = seg
        mod.limit_method = "ANGLE"
        mod.angle_limit = radians(angle)
        if hasattr(mod, "harden_normals"):
            mod.harden_normals = True
    if weighted:
        wn = obj.modifiers.new("Weighted_Normals", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
    link_obj(obj, group)
    return obj


def add_box(name, size, loc, mat, group, rot=(0, 0, 0), bevel=0.0, seg=2,
            smooth=False, weighted=False, angle=35.0):
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    verts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
             (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    return finish(obj, mat, group, smooth=smooth, bevel=bevel, seg=seg,
                  angle=angle, weighted=weighted)


def add_cyl(name, radius, depth, loc, mat, group, axis="Z", verts=32,
            bevel=0.0, seg=2, smooth=True, weighted=True, radius2=None, rot=None):
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=radius, radius2=r2, depth=depth)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    if rot is not None:
        obj.rotation_euler = rot
    elif axis == "X":
        obj.rotation_euler = (0, radians(90), 0)
    elif axis == "Y":
        obj.rotation_euler = (radians(90), 0, 0)
    return finish(obj, mat, group, smooth=smooth, bevel=bevel, seg=seg, weighted=weighted)


def add_tube(name, ro, ri, height, loc, mat, group, seg=40, bevel=0.0,
             bseg=2, rot=(0, 0, 0)):
    verts, faces = [], []
    for i in range(seg):
        a = 2 * pi * i / seg
        c, s = cos(a), sin(a)
        verts += [(ro * c, ro * s, -height / 2), (ro * c, ro * s, height / 2),
                  (ri * c, ri * s, -height / 2), (ri * c, ri * s, height / 2)]
    for i in range(seg):
        j = (i + 1) % seg
        a, b, c, d = 4 * i, 4 * j, 4 * i + 1, 4 * j + 1
        faces.append((a, b, d, c))                    # outer wall
        faces.append((4 * i + 2, 4 * i + 3, 4 * j + 3, 4 * j + 2))  # inner wall
        faces.append((c, d, 4 * j + 3, 4 * i + 3))    # top ring
        faces.append((a, 4 * i + 2, 4 * j + 2, b))    # bottom ring
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    return finish(obj, mat, group, smooth=True, bevel=bevel, seg=bseg, weighted=True)


def add_sphere(name, radii, loc, mat, group, rot=(0, 0, 0), u=24, v=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(radii), verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    return finish(obj, mat, group, smooth=True, weighted=False)


def add_prism(name, outline, z0, z1, mat, group, bevel=0.0, seg=2, weighted=True,
              loc=(0, 0, 0)):
    n = len(outline)
    verts = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    return finish(obj, mat, group, smooth=True, bevel=bevel, seg=seg, weighted=weighted)


def add_tapered_beam(name, p0, p1, w0, w1, z0, z1, mat, group, bevel=0.8, seg=3):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = sqrt(dx * dx + dy * dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    pts = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
           (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
    return add_prism(name, pts, z0, z1, mat, group, bevel=bevel, seg=seg, weighted=True)


def add_text(name, body, size, loc, mat, group, rot=(0, 0, 0), align="CENTER",
             extrude=0.025, convert=True):
    cu = bpy.data.curves.new(name + "_FontCurve", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.resolution_u = 2
    obj = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = rot
    if convert:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
        obj = bpy.context.view_layer.objects.active
        obj.name = name
        obj.data.name = name + "_Mesh"
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = False
    return finish(obj, mat, group)


def add_wire(name, points, radius, mat, group, bevel_res=2, res=12, cyclic=False):
    cu = bpy.data.curves.new(name + "_Curve", "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = res
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = Vector(p)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    sp.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name + "_Crv", cu)
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name + "_Mesh"
    for p in obj.data.polygons:
        p.use_smooth = True
    return finish(obj, mat, group)


def add_cyl_between(name, p0, p1, radius, mat, group, verts=16, bevel=0.0):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    obj = add_cyl(name, radius, L, (p0 + p1) / 2, mat, group, verts=verts,
                  bevel=bevel, seg=2, rot=q.to_euler())
    return obj


def add_cone_tip(name, base, tip, radius, mat, group, verts=16):
    base, tip = Vector(base), Vector(tip)
    d = tip - base
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return add_cyl(name, radius, d.length, (base + tip) / 2, mat, group,
                   verts=verts, radius2=0.02, rot=q.to_euler(), bevel=0.0)


def recalc_mesh(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

# ---------------------------------------------------------------------------
# 5. Frame, motor mounts, motors and propellers
# ---------------------------------------------------------------------------
M = MATS
hub_outline = [(9.2 * cos(2 * pi * i / 20), 9.2 * sin(2 * pi * i / 20)) for i in range(20)]
add_prism("FRM_Centre_Hub", hub_outline, HUB_BOT, HUB_TOP, M["Frame_Nylon_Grey"], "FRAME",
          bevel=0.9, seg=3, weighted=True)

ARM_LABELS = {"L": "Left", "R": "Right", "F": "Front", "B": "Rear"}
for k in ("L", "R", "F", "B"):
    label = ARM_LABELS[k]
    mx, my = MOTORS[k]
    add_tapered_beam(f"FRM_Arm_{label}", (0.0, 0.0), (mx, my), 7.2, 4.4,
                     FRAME_BOT, FRAME_TOP, M["Frame_Nylon_Grey"], "FRAME",
                     bevel=0.9, seg=3)
    add_tube(f"FRM_Motor_Mount_Ring_{label}", RING_RO, RING_RI, RING_TOP - RING_BOT,
             (mx, my, (RING_TOP + RING_BOT) / 2), M["Frame_Nylon_Grey"], "FRAME",
             seg=40, bevel=0.55, bseg=3)

# Motors: 0816 coreless, 8 mm nominal can diameter x 16 mm can length.
for k in ("L", "R", "F", "B"):
    label = ARM_LABELS[k]
    mx, my = MOTORS[k]
    rot_txt = MOTOR_ROTATION[k]
    base = f"MTR_{k}_{label}"
    obj = add_cyl(f"{base}_Can", MOTOR_CAN_R, MOTOR_CAN_TOP - MOTOR_CAN_BOT,
                  (mx, my, (MOTOR_CAN_TOP + MOTOR_CAN_BOT) / 2), M["Motor_Dark_Nickel"],
                  "MOTORS", verts=36, bevel=0.22, seg=2)
    obj["rotation"] = rot_txt
    obj["nominal_size_mm"] = "8 x 16 (measured component specification)"
    add_cyl(f"{base}_Top_Flange", 4.62, 0.6, (mx, my, MOTOR_FLANGE_Z), M["Motor_Rim_Steel"],
            "MOTORS", verts=36, bevel=0.16, seg=2)
    add_cyl(f"{base}_Bottom_Rim", 4.32, 0.65, (mx, my, 9.52), M["Motor_Rim_Steel"],
            "MOTORS", verts=36, bevel=0.15, seg=2)
    add_cyl(f"{base}_Brass_Bearing", 1.25, 0.42, (mx, my, 26.0), M["Brass"],
            "MOTORS", verts=24, bevel=0.08, seg=2)
    add_cyl(f"{base}_Shaft", 0.5, SHAFT_TOP_Z - 25.8, (mx, my, (SHAFT_TOP_Z + 25.8) / 2),
            M["Steel_Shaft"], "MOTORS", verts=20, bevel=0.04, seg=2)
    add_cyl(f"{base}_Rear_Endbell", 3.7, 1.35, (mx, my, 8.55), M["Motor_Endbell_Plastic"],
            "MOTORS", verts=32, bevel=0.25, seg=2)
    # Two rear terminals (wire solder lugs) on the plastic endbell.
    for s, side in ((-1, "A"), (1, "B")):
        add_box(f"{base}_Terminal_{side}", (1.25, 0.72, 1.05),
                (mx + s * 1.45, my, 7.72), M["Tin_Solder"], "MOTORS",
                bevel=0.12, seg=2, smooth=False)

# Propellers: two-blade, 40 mm diameter, 2 CW + 2 CCW.
BLADE_PROFILE = [(-0.50, 0.00), (-0.36, 0.42), (-0.10, 0.50), (0.18, 0.42),
                 (0.48, 0.08), (0.50, -0.04), (0.24, -0.28), (-0.08, -0.38),
                 (-0.36, -0.24)]
BLADE_STATIONS = [
    (2.30, 3.00, 1.30, 34.0), (3.40, 4.40, 1.15, 32.0), (5.60, 5.55, 0.95, 29.0),
    (8.50, 6.05, 0.80, 25.0), (11.50, 6.10, 0.70, 21.0), (14.50, 5.70, 0.62, 17.5),
    (17.00, 5.00, 0.55, 15.0), (18.80, 3.90, 0.46, 13.5), (19.60, 2.30, 0.38, 12.5),
    (20.00, 0.70, 0.28, 12.0),
]


def build_prop_blades(name, center, z_mid, handedness, phase_deg, mat, group):
    cx, cy = center
    verts, faces = [], []
    P = len(BLADE_PROFILE)
    for blade in range(2):
        base = len(verts)
        theta = radians(phase_deg + blade * 180.0)
        for r, chord, thick, pitch_deg in BLADE_STATIONS:
            pitch = radians(pitch_deg) * handedness
            for u, v in BLADE_PROFILE:
                q = u * chord
                w = v * thick
                y_local = q * cos(pitch) - w * sin(pitch)
                z_local = q * sin(pitch) + w * cos(pitch)
                xr = r * cos(theta) - y_local * sin(theta)
                yr = r * sin(theta) + y_local * cos(theta)
                verts.append((xr, yr, z_local))
        for i in range(len(BLADE_STATIONS) - 1):
            for j in range(P):
                a = base + i * P + j
                b = base + i * P + (j + 1) % P
                c = base + (i + 1) * P + (j + 1) % P
                d = base + (i + 1) * P + j
                faces.append((a, b, c, d))
        faces.append(tuple(base + j for j in reversed(range(P))))
        tip = base + (len(BLADE_STATIONS) - 1) * P
        faces.append(tuple(tip + j for j in range(P)))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    recalc_mesh(mesh)
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector((cx, cy, z_mid))
    return finish(obj, mat, group)


for k in ("L", "R", "F", "B"):
    label = ARM_LABELS[k]
    mx, my = MOTORS[k]
    hand = (1.0 if MOTOR_ROTATION[k] == "CCW" else -1.0)
    hub = add_tube(f"PROP_{k}_{label}_Hub", 2.80, 0.55, 3.0, (mx, my, PROP_Z),
                   M["Prop_Black_Nylon"], "PROPS", seg=32, bevel=0.28, bseg=2)
    hub["rotation"] = MOTOR_ROTATION[k]
    hub["diameter_mm_est"] = 40.0
    blades = build_prop_blades(f"PROP_{k}_{label}_Blades", (mx, my), PROP_Z, hand,
                               PROP_PHASE[k], M["Prop_Black_Nylon"], "PROPS")
    blades["rotation"] = MOTOR_ROTATION[k]
    blades["diameter_mm_est"] = 40.0

# ---------------------------------------------------------------------------
# 6. Carrier PCB, ESP32-C3 SuperMini and MPU-6050 breakout
# ---------------------------------------------------------------------------
PCB_ZC = (PCB_BOT + PCB_TOP) / 2
add_box("PCB_Main_Carrier_Board", (PCB_W, PCB_L, PCB_TOP - PCB_BOT),
        (0.0, PCB_CY, PCB_ZC), M["PCB_Green"], "PCB", bevel=0.85, seg=3,
        smooth=True, weighted=True)

# Top copper traces and test pads in the open front-right strip.
for i, (x, lab) in enumerate(((4.5, "L"), (8.5, "R"), (12.5, "F"), (16.5, "B"))):
    add_cyl(f"PCB_Test_Pad_{lab}", 0.95, 0.08, (x, 12.0, PCB_TOP + 0.035), M["Gold_Pad"],
            "PCB", verts=20, bevel=0.03, seg=1)
    add_text(f"PCB_Label_Pad_{lab}", lab, 1.0, (x, 14.0, PCB_TOP + 0.035),
             M["Silkscreen_White"], "PCB", extrude=0.012)
    add_box(f"PCB_Trace_Pad_{lab}", (0.35, 7.5, 0.06), (x, 7.4, PCB_TOP + 0.02),
            M["PCB_Green_Dark"], "PCB", bevel=0.0)
add_text("PCB_Silk_Main", "DRONE FC  v1.0", 1.25, (-6.0, 16.15, PCB_TOP + 0.035),
         M["Silkscreen_White"], "PCB", extrude=0.012)
add_text("PCB_Silk_Power", "1S  3.7V  -  MAX 1A", 1.05, (10.0, 16.15, PCB_TOP + 0.035),
         M["Silkscreen_White"], "PCB", extrude=0.012)
add_text("PCB_Silk_Bat", "BAT", 0.95, (-12.0, -13.8, PCB_TOP + 0.035),
         M["Silkscreen_White"], "PCB", extrude=0.012)
# Four corner mounting-hole rings around the two module areas.
for i, (x, y) in enumerate(((-18.0, -12.0), (18.0, -12.0), (18.0, 12.5), (-18.0, 12.5))):
    if i in (2, 3):
        continue
    add_tube(f"PCB_Mount_Hole_{i+1}", 1.25, 0.75, 0.09, (x, y, PCB_TOP + 0.035),
             M["Tin_Solder"], "PCB", seg=24)

# --- ESP32-C3 SuperMini (green 18 x 23 mm board) -------------------------
FC_X, FC_Y = 10.0, -3.2
FC_W, FC_L = 18.0, 23.0
FC_BOT, FC_TOP = 22.0, 23.0
add_box("FC_ESP32_C3_SuperMini_PCB", (FC_W, FC_L, FC_TOP - FC_BOT),
        (FC_X, FC_Y, (FC_BOT + FC_TOP) / 2), M["PCB_Green_Dark"], "FC",
        bevel=0.75, seg=3, smooth=True, weighted=True)
# Pin header sockets between carrier and daughterboard.
PIN_Y = [-8.6, -6.6, -4.6, -2.6, -0.6, 1.4, 3.4, 5.4]
for row, x in (("L", 2.3), ("R", 17.7)):
    add_box(f"FC_Header_Base_{row}", (2.25, 15.9, 2.0), (x, -1.6, 20.95),
            M["Connector_Dark"], "FC", bevel=0.18, seg=2)
    for i, y in enumerate(PIN_Y):
        add_cyl(f"FC_Pin_{row}{i+1}", 0.32, 2.55, (x, y, 21.25), M["Gold_Pad"], "FC",
                verts=14)
        add_cyl(f"FC_Pad_{row}{i+1}", 0.64, 0.075, (x, y, FC_TOP + 0.035), M["Gold_Pad"],
                "FC", verts=20, bevel=0.02, seg=1)
        add_cyl(f"FC_Pad_Hole_{row}{i+1}", 0.25, 0.035, (x, y, FC_TOP + 0.075),
                M["Silkscreen_Dark"], "FC", verts=12)
# USB-C receptacle on the rear edge.
add_box("FC_USB_C_Shield", (9.0, 6.8, 3.3), (FC_X, -15.2, 23.65), M["Crystal_Metal"], "FC",
        bevel=1.15, seg=4, smooth=True, weighted=True)
add_box("FC_USB_C_Opening", (8.1, 0.22, 2.05), (FC_X, -18.65, 23.65), M["Connector_Dark"],
        "FC", bevel=0.55, seg=2)
add_box("FC_USB_C_Tongue", (6.7, 1.4, 0.62), (FC_X, -18.3, 23.65), M["Resistor_Beige"], "FC",
        bevel=0.2, seg=2)
for sx, tag in ((5.35, "L"), (14.65, "R")):
    add_box(f"FC_USB_C_Tab_{tag}", (0.35, 2.4, 0.45), (sx, -14.2, 23.3),
            M["Tin_Solder"], "FC", bevel=0.08, seg=1)
# ESP32-C3FH4 QFN chip, crystal, chip antenna, buttons, LED and passives.
add_box("FC_ESP32_C3_Chip", (4.2, 4.2, 0.95), (10.2, -1.0, 23.49), M["Chip_Epoxy"], "FC",
        bevel=0.16, seg=2)
add_text("FC_Chip_Marking", "ESP32-C3", 0.72, (10.2, -1.0, 23.985), M["SMD_Marking"], "FC",
         extrude=0.012)
add_cyl("FC_Chip_Pin1_Dot", 0.24, 0.03, (8.65, 0.45, 23.98), M["SMD_Marking"], "FC", verts=12)
add_box("FC_Crystal", (2.6, 2.0, 0.55), (13.6, 3.0, 23.28), M["Crystal_Metal"], "FC",
        bevel=0.18, seg=2, smooth=True, weighted=True)
add_box("FC_Ceramic_Antenna", (3.4, 1.7, 0.6), (FC_X, 6.9, 23.32), M["Antenna_Ceramic"], "FC",
        bevel=0.14, seg=2)
for tag, x, lab in (("RST", 5.6, "RST"), ("BOOT", 14.4, "BOOT")):
    add_box(f"FC_Button_{tag}_Base", (3.1, 2.8, 1.1), (x, 5.2, 23.55), M["Connector_Dark"], "FC",
            bevel=0.18, seg=2)
    add_cyl(f"FC_Button_{tag}_Cap", 1.08, 0.32, (x, 5.2, 24.17), M["Crystal_Metal"], "FC",
            verts=24, bevel=0.10, seg=2)
    add_text(f"FC_Button_{tag}_Label", lab, 0.62, (x, 7.15, FC_TOP + 0.035),
             M["Silkscreen_White"], "FC", extrude=0.012)
add_box("FC_Status_LED", (1.6, 0.85, 0.45), (15.7, -7.5, 23.24), M["Battery_Label_White"], "FC",
        bevel=0.12, seg=1)
for i, (x, y, sx, sy) in enumerate(((7.0, -5.0, 1.6, 0.8), (7.0, -6.4, 1.6, 0.8),
                                     (13.2, -5.0, 1.6, 0.8), (12.0, 0.9, 1.6, 0.8),
                                     (15.0, 0.0, 1.2, 0.8))):
    add_box(f"FC_SMD_Passive_{i+1}", (sx, sy, 0.42), (x, y, 23.23), M["Resistor_Beige"], "FC",
            bevel=0.08, seg=1)
add_text("FC_Silk_Antenna", "ANT", 0.62, (7.2, 7.08, FC_TOP + 0.035), M["Silkscreen_White"],
         "FC", extrude=0.012)

# --- MPU-6050 / GY-521 breakout (blue 20.8 x 15.5 mm board) -------------
MC_X, MC_Y = -10.0, 8.5
MC_W, MC_L = 20.8, 15.5
MC_BOT, MC_TOP = 20.95, 21.75
add_box("IMU_MPU6050_Breakout_PCB", (MC_W, MC_L, MC_TOP - MC_BOT),
        (MC_X, MC_Y, (MC_BOT + MC_TOP) / 2), M["PCB_Blue"], "IMU",
        bevel=0.75, seg=3, smooth=True, weighted=True)
IMU_PIN_X = [-18.0, -15.8, -13.6, -11.4, -9.2, -7.0, -4.8, -2.6]
add_box("IMU_Header_Base", (16.0, 2.25, 1.05), (-10.3, 2.1, 20.4), M["Connector_Dark"], "IMU",
        bevel=0.16, seg=2)
for i, x in enumerate(IMU_PIN_X):
    add_cyl(f"IMU_Pin_{i+1}", 0.30, 2.2, (x, 2.1, 21.0), M["Gold_Pad"], "IMU", verts=14)
    add_cyl(f"IMU_Pad_{i+1}", 0.62, 0.075, (x, 2.1, MC_TOP + 0.035), M["Gold_Pad"], "IMU",
            verts=20, bevel=0.02, seg=1)
    add_cyl(f"IMU_Pad_Hole_{i+1}", 0.24, 0.035, (x, 2.1, MC_TOP + 0.075), M["Silkscreen_Dark"],
            "IMU", verts=12)
for i, (x, y) in enumerate(((-18.7, 5.1), (-1.3, 5.1), (-18.7, 14.1), (-1.3, 14.1))):
    add_tube(f"IMU_Mount_Hole_{i+1}", 1.1, 0.55, 0.09, (x, y, MC_TOP + 0.035),
             M["Gold_Pad"], "IMU", seg=24)
add_box("IMU_MPU6050_Chip", (4.2, 4.2, 0.95), (-10.8, 10.5, 22.25), M["Chip_Epoxy"], "IMU",
        bevel=0.16, seg=2)
add_text("IMU_Chip_Marking", "MPU-6050", 0.64, (-10.8, 10.5, 22.745), M["SMD_Marking"], "IMU",
         extrude=0.012)
add_cyl("IMU_Chip_Pin1_Dot", 0.24, 0.03, (-12.35, 12.1, 22.74), M["SMD_Marking"], "IMU", verts=12)
add_text("IMU_Silk_Name", "GY-521  MPU6050", 0.86, (-10.2, 6.3, MC_TOP + 0.035),
         M["Silkscreen_White"], "IMU", extrude=0.012)
add_text("IMU_Silk_Label", "VCC GND SCL SDA XDA XCL AD0 INT", 0.48, (-10.3, 3.55, MC_TOP + 0.035),
         M["Silkscreen_White"], "IMU", extrude=0.010)
add_box("IMU_Voltage_Regulator", (2.9, 1.4, 0.9), (-13.6, 7.9, 22.2), M["Chip_Epoxy"], "IMU",
        bevel=0.12, seg=2)
for i, (x, y) in enumerate(((-8.2, 8.0), (-4.9, 9.0))):
    add_box(f"IMU_Cap_Tantalum_{i+1}", (2.5, 1.6, 0.95), (x, y, 22.22), M["Cap_Tantalum"], "IMU",
            bevel=0.15, seg=2)
for i, (x, y) in enumerate(((-5.2, 12.2), (-3.2, 11.0), (-15.0, 12.0), (-16.2, 9.0))):
    add_box(f"IMU_SMD_Passive_{i+1}", (1.6, 0.8, 0.42), (x, y, 21.96), M["Resistor_Beige"], "IMU",
            bevel=0.08, seg=1)

# ---------------------------------------------------------------------------
# 7. MOSFET drivers, gate resistors, Schottky diodes, boost module, battery
# ---------------------------------------------------------------------------
FET_POS = [(-15.5, -11.0), (-10.5, -11.0), (-5.5, -11.0), (-1.0, -11.0)]
for i, (fx, fy) in enumerate(FET_POS):
    n = i + 1
    add_box(f"FET_Q{n}_A2SHB_SOT23", (2.9, 1.3, 1.0), (fx, fy, 17.76), M["Chip_Epoxy"], "FET",
            bevel=0.14, seg=2)
    add_text(f"FET_Q{n}_Marking", "A2SHB", 0.62, (fx, fy, 17.248),
             M["SMD_Marking"], "FET", rot=(pi, 0, 0), extrude=0.010)
    # Two source/gate leads on one side, one drain lead on the other.
    for j, lx in enumerate((-0.9, 0.9)):
        add_box(f"FET_Q{n}_Lead_S{j+1}", (0.45, 1.15, 0.18), (fx + lx, fy + 1.08, 18.19),
                M["Tin_Solder"], "FET", bevel=0.04, seg=1)
    add_box(f"FET_Q{n}_Lead_D", (0.45, 1.15, 0.18), (fx, fy - 1.08, 18.19),
            M["Tin_Solder"], "FET", bevel=0.04, seg=1)

# Four axial 10 kOhm gate pull-down resistors (brown-black-orange-gold).
RES_POS = [(-16.0, 4.2), (-9.6, 4.2), (-16.0, 10.3), (-9.6, 10.3)]
for i, (rx, ry) in enumerate(RES_POS):
    n = i + 1
    add_cyl(f"RES_R{n}_10k_Body", 1.13, 5.6, (rx, ry, 17.10), M["Resistor_Beige"], "PASSIVES",
            axis="Y", verts=24, bevel=0.26, seg=2)
    for tag, dy, mat in (("Brown", -1.9, "Band_Brown"), ("Black", -0.65, "Band_Black"),
                         ("Orange", 0.65, "Band_Orange"), ("Gold", 1.9, "Band_Gold")):
        add_cyl(f"RES_R{n}_Band_{tag}", 1.165, 0.42, (rx, ry + dy, 17.10), M[mat], "PASSIVES",
                axis="Y", verts=24)
    for s, tag in ((-1, "A"), (1, "B")):
        add_cyl(f"RES_R{n}_Lead_{tag}", 0.28, 2.9, (rx, ry + s * 4.25, 17.10), M["Tin_Solder"],
                "PASSIVES", axis="Y", verts=12)

# Four axial Schottky flyback diodes (DO-41 style, silver cathode band).
DIODE_POS_Y = [(-2.8, 3.4), (-2.8, 8.6), (-2.8, 13.8)]
for i, (dx, dy) in enumerate(DIODE_POS_Y):
    n = i + 1
    add_cyl(f"DIO_D{n}_Schottky_Body", 1.20, 4.2, (dx, dy, 17.02), M["Diode_Black"], "PASSIVES",
            axis="Y", verts=24, bevel=0.30, seg=2)
    add_cyl(f"DIO_D{n}_Cathode_Band", 1.225, 0.58, (dx, dy - 1.45, 17.02), M["Diode_Silver_Band"],
            "PASSIVES", axis="Y", verts=24)
    for s, tag in ((-1, "A"), (1, "B")):
        add_cyl(f"DIO_D{n}_Lead_{tag}", 0.30, 5.6, (dx, dy + s * 4.9, 17.02), M["Tin_Solder"],
                "PASSIVES", axis="Y", verts=12)
# Fourth diode, horizontal along X, below the boost module.
dx, dy = 2.2, -5.8
add_cyl("DIO_D4_Schottky_Body", 1.20, 4.2, (dx, dy, 17.02), M["Diode_Black"], "PASSIVES",
        axis="X", verts=24, bevel=0.30, seg=2)
add_cyl("DIO_D4_Cathode_Band", 1.225, 0.58, (dx - 1.45, dy, 17.02), M["Diode_Silver_Band"],
        "PASSIVES", axis="X", verts=24)
for s, tag in ((-1, "A"), (1, "B")):
    add_cyl(f"DIO_D4_Lead_{tag}", 0.30, 5.6, (dx + s * 4.9, dy, 17.02), M["Tin_Solder"],
            "PASSIVES", axis="X", verts=12)

# --- DC-DC boost converter module (under the carrier PCB, front-right) -----
BX, BY = 12.0, 9.4
add_box("BOOST_Purple_PCB", (21.0, 12.0, 1.2), (BX, BY, 17.65), M["PCB_Purple"], "BOOST",
        bevel=0.55, seg=2, smooth=True, weighted=True)
# 4-pin header on the side nearest the hub, pins reaching the carrier PCB.
add_box("BOOST_Header_Base", (2.2, 8.6, 1.0), (4.4, BY, 16.45), M["Connector_Dark"], "BOOST",
        bevel=0.16, seg=2)
for i, y in enumerate((6.0, 8.0, 10.0, 12.0)):
    add_cyl(f"BOOST_Header_Pin_{i+1}", 0.30, 2.7, (4.4, y, 16.95), M["Gold_Pad"], "BOOST", verts=14)
    add_cyl(f"BOOST_Header_Pad_{i+1}", 0.95, 0.08, (4.4, y, 17.015), M["Gold_Pad"], "BOOST", verts=20)
# Shielded 4R7 power inductor.
add_box("BOOST_Inductor_4R7", (5.8, 5.8, 4.2), (19.2, 7.0, 14.93), M["Inductor_Dark"], "BOOST",
        bevel=0.65, seg=3, smooth=True, weighted=True)
for sx, tag in ((16.32, "A"), (22.08, "B")):
    add_box(f"BOOST_Inductor_Terminal_{tag}", (0.30, 3.8, 1.25), (sx, 7.0, 13.0),
            M["Crystal_Metal"], "BOOST", bevel=0.08, seg=1)
add_text("BOOST_Inductor_Marking", "4R7", 1.55, (19.2, 7.0, 12.80), M["SMD_Marking"], "BOOST",
         rot=(pi, 0, pi), extrude=0.025)
# 6-pin switching IC.
add_box("BOOST_Controller_IC", (2.9, 2.8, 1.1), (13.0, 6.8, 16.48), M["Chip_Epoxy"], "BOOST",
        bevel=0.14, seg=2)
for side, lx in ((-1, 11.25), (1, 14.75)):
    for j, ly in enumerate((6.0, 6.8, 7.6)):
        add_box(f"BOOST_IC_Lead_{side}_{j+1}", (0.65, 0.38, 0.18), (lx, ly, 16.52),
                M["Tin_Solder"], "BOOST", bevel=0.04, seg=1)
# SS34 catch diode and capacitors.
add_box("BOOST_Catch_Diode_SS34", (4.6, 2.7, 2.1), (13.4, 12.7, 15.98), M["Chip_Epoxy"], "BOOST",
        bevel=0.22, seg=2)
add_box("BOOST_Catch_Diode_Band", (0.55, 2.74, 2.14), (14.75, 12.7, 15.98), M["Crystal_Metal"],
        "BOOST", bevel=0.08, seg=1)
for tag, x, y in (("Input", 9.6, 5.7), ("Output", 16.4, 12.7)):
    add_box(f"BOOST_Cap_SMD_{tag}", (3.1, 1.7, 1.55), (x, y, 16.25), M["Cap_Tantalum"], "BOOST",
            bevel=0.22, seg=2)
add_cyl("BOOST_Cap_Electrolytic", 2.0, 3.25, (9.6, 12.0, 15.38), M["Crystal_Metal"], "BOOST",
        verts=28, bevel=0.22, seg=2)
add_box("BOOST_Cap_Polarity_Stripe", (0.75, 0.10, 2.8), (9.2, 10.04, 15.38), M["Connector_Dark"],
        "BOOST", bevel=0.0)
add_box("BOOST_Potentiometer_Blue", (3.8, 3.8, 2.0), (19.6, 12.6, 16.03), M["Pot_Blue"], "BOOST",
        bevel=0.22, seg=2)
add_cyl("BOOST_Potentiometer_Screw", 0.88, 0.38, (19.6, 12.6, 14.85), M["Brass"], "BOOST",
        verts=24, bevel=0.06, seg=1)
add_box("BOOST_Potentiometer_Slot", (1.35, 0.23, 0.06), (19.6, 12.6, 14.64), M["Connector_Dark"],
        "BOOST", bevel=0.0)
add_text("BOOST_Silk_Name", "5V BOOST", 0.95, (18.4, 10.6, 17.035), M["Silkscreen_White"], "BOOST",
         rot=(pi, 0, pi), extrude=0.012)
add_text("BOOST_Silk_InOut", "IN-  IN+  OUT+  OUT-", 0.55, (10.4, 15.22, 17.035),
         M["Silkscreen_White"], "BOOST", rot=(pi, 0, pi), extrude=0.010)

# --- 1S 3.7 V 30 C LiPo pouch battery ------------------------------------
BAT_ZC = (BAT_BOT + BAT_TOP) / 2
add_box("BAT_1S_LiPo_Pouch", (BAT_W, BAT_L, BAT_H), (0.0, 0.0, BAT_ZC),
        M["Battery_Wrap_Grey"], "BATTERY", bevel=2.05, seg=5, smooth=True, weighted=True)
add_box("BAT_Green_End_Band", (BAT_W + 0.22, 4.2, BAT_H + 0.22), (0.0, 13.35, BAT_ZC),
        M["Battery_Green_Band"], "BATTERY", bevel=2.02, seg=5, smooth=True, weighted=True)
add_box("BAT_Underside_Label", (15.8, 9.6, 0.06), (0.0, 0.8, BAT_BOT - 0.015),
        M["Battery_Label_White"], "BATTERY", bevel=0.0)
add_text("BAT_Label_Line1", "LiPo  1S  3.7V  30C", 1.65, (0.0, 1.9, BAT_BOT - 0.065),
         M["Silkscreen_Dark"], "BATTERY", rot=(pi, 0, pi), extrude=0.012)
add_text("BAT_Label_Line2", "POUCH CELL  -  CAPACITY NOT SHOWN (EST.)", 0.86,
         (0.0, -0.2, BAT_BOT - 0.065), M["Silkscreen_Dark"], "BATTERY", rot=(pi, 0, pi),
         extrude=0.010)
add_box("BAT_Kapton_Top_Strip", (17.6, 2.2, 0.10), (0.0, 12.0, BAT_TOP + 0.02),
        M["Kapton_Amber"], "BATTERY", bevel=0.03, seg=1)
add_box("BAT_Kapton_Front_Wrap", (17.6, 0.09, 3.8), (0.0, 15.72, BAT_TOP - 1.85),
        M["Kapton_Amber"], "BATTERY", bevel=0.02, seg=1)
add_box("BAT_Kapton_Terminal_Tape", (8.0, 2.0, 0.10), (-4.0, -14.2, BAT_TOP + 0.02),
        M["Kapton_Amber"], "BATTERY", bevel=0.03, seg=1)
for x, tag in ((-5.2, "Red"), (-2.8, "Black")):
    add_box(f"BAT_Terminal_Tab_{tag}", (2.2, 2.8, 0.18), (x, -16.3, 7.55), M["Tin_Solder"],
            "BATTERY", bevel=0.05, seg=1)

# ---------------------------------------------------------------------------
# 7b. Onboard camera (USER-REQUESTED ADDITION - NOT present in the reference video)
#     Estimated micro FPV camera module on the front-right top of the carrier PCB.
#     It faces +Y (front).  Every coordinate here is an estimate.
# ---------------------------------------------------------------------------
CAM_X = 13.0                 # board centre X (right-front free strip of the PCB top)
CAM_Z = 23.2                 # optical axis height
CAM_W, CAM_H, CAM_T = 10.0, 7.2, 1.2
CAM_Y = 18.15                # board centre Y (front edge of the carrier PCB is at 17.5)
CAM_BOT = CAM_Z - 3.6        # 19.6
CAM_TOP = CAM_Z + 3.6        # 26.8

# Camera carrier board, standing vertical and facing forward (+Y).
add_box("CAM_Board_PCB", (CAM_W, CAM_T, CAM_H), (CAM_X, CAM_Y, CAM_Z),
        M["PCB_Blue"], "CAMERA", bevel=0.35, seg=2, smooth=True, weighted=True)
# Small L-bracket: base screwed to the PCB top, upright holds the camera board.
add_box("CAM_Mount_Bracket_Base", (8.4, 2.8, 0.6), (CAM_X, 15.9, PCB_TOP + 0.3),
        M["Nylon_Black"], "CAMERA", bevel=0.16, seg=2, smooth=True, weighted=True)
add_box("CAM_Mount_Bracket_Upright", (9.2, 0.55, 7.6), (CAM_X, 17.275, (PCB_TOP + 27.5) / 2),
        M["Nylon_Black"], "CAMERA", bevel=0.14, seg=2, smooth=True, weighted=True)
for tag, sx in (("L", CAM_X - 2.8), ("R", CAM_X + 2.8)):
    add_cyl(f"CAM_Mount_Screw_{tag}", 1.0, 0.5, (sx, 15.2, PCB_TOP + 0.85), M["Steel_Screw"],
            "CAMERA", verts=20, bevel=0.14, seg=2)
    add_box(f"CAM_Mount_Screw_{tag}_Slot", (1.35, 0.20, 0.08), (sx, 15.2, PCB_TOP + 1.13),
            M["Silkscreen_Dark"], "CAMERA", rot=(0, 0, radians(35 if tag == "L" else -35)), bevel=0.0)
# Lens holder and lens barrel on the front face of the camera board.
add_box("CAM_Lens_Holder", (6.6, 2.4, 6.6), (CAM_X, 19.95, CAM_Z), M["Connector_Dark"],
        "CAMERA", bevel=0.5, seg=3, smooth=True, weighted=True)
add_cyl("CAM_Lens_Barrel", 2.45, 2.6, (CAM_X, 22.3, CAM_Z), M["Motor_Endbell_Plastic"],
        "CAMERA", axis="Y", verts=36, bevel=0.16, seg=2)
add_cyl("CAM_Lens_Front_Ring", 2.62, 0.42, (CAM_X, 23.52, CAM_Z), M["Motor_Rim_Steel"],
        "CAMERA", axis="Y", verts=36, bevel=0.10, seg=2)
add_cyl("CAM_Lens_Glass", 1.86, 0.22, (CAM_X, 23.78, CAM_Z), M["CAM_Lens_Glass"],
        "CAMERA", axis="Y", verts=32, bevel=0.06, seg=2)
add_cyl("CAM_Lens_Iris", 0.92, 0.06, (CAM_X, 23.90, CAM_Z), M["Connector_Dark"],
        "CAMERA", axis="Y", verts=24, bevel=0.02, seg=1)
# Two small board screws and two SMD passives in the board side margins.
for tag, sx in (("L", CAM_X - 4.12), ("R", CAM_X + 4.12)):
    add_cyl(f"CAM_Board_Screw_{tag}", 0.56, 0.34, (sx, 18.92, 20.5), M["Steel_Screw"],
            "CAMERA", axis="Y", verts=16, bevel=0.08, seg=1)
for tag, sx in (("L", CAM_X - 4.12), ("R", CAM_X + 4.12)):
    add_box(f"CAM_Board_Passive_{tag}", (0.9, 0.42, 1.3), (sx, 18.96, 24.4),
            M["Resistor_Beige"], "CAMERA", bevel=0.08, seg=1)
# Three-wire camera pigtail to new solder pads on the carrier PCB top.
CAM_WIRE_PTS = {
    "Red": [(8.02, 18.0, 20.85), (7.6, 17.75, 20.55), (7.3, 16.5, 20.32),
            (5.6, 14.4, 20.32), (2.3, 13.4, 20.22), (1.4, 12.9, 20.05)],
    "Black": [(8.02, 18.0, 20.5), (7.45, 17.65, 20.35), (7.1, 16.4, 20.25),
              (5.2, 14.1, 20.30), (3.0, 13.2, 20.20), (2.3, 12.9, 20.05)],
    "White": [(8.02, 18.0, 20.15), (7.3, 17.55, 20.15), (6.9, 16.3, 20.22),
              (4.8, 13.9, 20.27), (3.6, 13.0, 20.17), (3.2, 12.9, 20.05)],
}
for color, pts in CAM_WIRE_PTS.items():
    add_wire(f"CAM_Wire_{color}", pts, 0.22, M[f"Wire_{color}"], "CAMERA")
    add_cyl(f"CAM_PCB_Pad_{color}", 0.6, 0.07, (pts[-1][0], pts[-1][1], PCB_TOP + 0.035),
            M["Gold_Pad"], "CAMERA", verts=20, bevel=0.02, seg=1)

# ---------------------------------------------------------------------------
# 8. Wiring, connectors and mounting hardware
# ---------------------------------------------------------------------------
MOTOR_WIRE_R = 0.48
WIRE_PLANS = {
    "L": {"red_pad": (-14.8, 1.3), "blue_pad": (-14.8, 3.7), "axis": "X", "sign": -1.0},
    "R": {"red_pad": (14.8, -3.7), "blue_pad": (14.8, -1.3), "axis": "X", "sign": 1.0},
    "F": {"red_pad": (7.05, 15.9), "blue_pad": (4.95, 15.9), "axis": "Y", "sign": 1.0},
    "B": {"red_pad": (-2.95, -15.9), "blue_pad": (-5.05, -15.9), "axis": "Y", "sign": -1.0},
}


def motor_wire_points(k, lateral, pad):
    mx, my = MOTORS[k]
    if k == "L":
        return [(mx + 1.45, my, 7.55), (mx - 1.0, my + lateral * 1.15, 5.85),
                (-35.0, my + lateral, 6.9), (-24.0, my + lateral, 7.3),
                (-16.0, my + lateral, 8.1), (-14.55, my + lateral, 12.5),
                (-14.9, my + lateral, 16.8), (pad[0], pad[1], 18.20)]
    if k == "R":
        return [(mx - 1.45, my, 7.55), (mx + 1.0, my + lateral * 1.15, 5.85),
                (35.0, my + lateral, 6.9), (24.0, my + lateral, 7.3),
                (16.0, my + lateral, 8.1), (14.55, my + lateral, 12.5),
                (14.9, my + lateral, 16.8), (pad[0], pad[1], 18.20)]
    if k == "F":
        return [(mx + lateral * 1.45, my, 7.55), (mx + lateral * 1.15, my - 1.0, 5.85),
                (mx + lateral, 29.0, 6.9), (mx + lateral, 21.0, 7.3),
                (mx + lateral, 17.75, 8.1), (mx + lateral, 17.15, 12.5),
                (mx + lateral, 17.2, 16.8), (pad[0], pad[1], 18.20)]
    return [(mx - lateral * 1.45, my, 7.55), (mx - lateral * 1.15, my + 1.0, 5.85),
            (mx - lateral, -31.0, 6.9), (mx - lateral, -22.5, 7.3),
            (mx - lateral, -18.3, 8.1), (mx - lateral, -17.5, 12.5),
            (mx - lateral, -17.25, 16.8), (pad[0], pad[1], 18.20)]


for k in ("L", "R", "F", "B"):
    label = ARM_LABELS[k]
    plan = WIRE_PLANS[k]
    for color, lat, pad_key in (("Red", 1.0, "red_pad"), ("Blue", -1.0, "blue_pad")):
        pad = plan[pad_key]
        sgn = 1.0 if (k in ("L", "F")) else -1.0
        # The lateral offset swaps side with the arm direction so pairs do not cross.
        points = motor_wire_points(k, lat * sgn, pad)
        add_wire(f"WIR_Motor_{k}_{color}", points, MOTOR_WIRE_R, M[f"Wire_{color}"], "WIRING")
        add_cyl(f"PCB_Motor_Solder_Pad_{k}_{color}", 1.05, 0.085, (pad[0], pad[1], 18.255),
                M["Gold_Pad"], "PCB", verts=22, bevel=0.03, seg=1)

# Battery pigtail: red and black silicone wires with a service loop to a JST plug.
add_wire("WIR_Battery_Red_Lead", [(-5.2, -17.45, 7.55), (-6.2, -24.4, 8.4),
                                   (-10.4, -26.2, 14.4), (-14.0, -24.7, 20.4),
                                   (-13.5, -22.65, 20.7)], 0.62, M["Wire_Red"], "WIRING")
add_wire("WIR_Battery_Black_Lead", [(-2.8, -17.45, 7.55), (-3.0, -27.0, 8.0),
                                     (-8.0, -28.5, 14.0), (-12.4, -26.4, 20.6),
                                     (-12.5, -22.65, 20.7)], 0.62, M["Wire_Black"], "WIRING")
add_box("WIR_CON_JST_PH_Plug", (7.4, 5.8, 4.4), (-12.0, -19.5, 20.7), M["Connector_Cream"],
        "WIRING", bevel=0.32, seg=2, smooth=True, weighted=True)
add_box("WIR_CON_JST_PH_Latch", (2.6, 1.1, 0.55), (-12.0, -19.6, 23.1), M["Connector_Cream"],
        "WIRING", bevel=0.18, seg=2)
add_box("WIR_CON_JST_PH_PCB_Header", (8.0, 3.8, 3.1), (-12.0, -15.0, 20.25), M["Connector_Cream"],
        "WIRING", bevel=0.25, seg=2, smooth=True, weighted=True)
for x, tag in ((-13.0, "Red"), (-11.0, "Black")):
    add_cyl(f"WIR_CON_JST_PH_Pin_{tag}", 0.35, 6.5, (x, -18.6, 20.7), M["Gold_Pad"], "WIRING",
            axis="Y", verts=14)

# Short power/sense wires between the carrier underside and the boost module.
BOOST_WIRES = [
    ("Red", (0.2, -1.7), (4.4, 6.0), [(-1.2, -3.2, 18.0), (1.0, 1.0, 17.65)]),
    ("Black", (-2.0, -4.2), (4.4, 8.0), [(-3.3, -4.5, 17.8), (-0.5, 1.7, 17.65)]),
    ("White", (5.8, -2.0), (4.4, 10.0), [(2.8, -1.2, 17.85), (3.2, 3.0, 17.55)]),
    ("Blue", (7.8, -2.0), (4.4, 12.0), [(5.1, 0.0, 17.8), (3.6, 5.5, 17.55)]),
]
for color, start, end, mids in BOOST_WIRES:
    pts = [(start[0], start[1], 18.18)] + mids + [(end[0], end[1], 17.03)]
    add_wire(f"WIR_Boost_{color}", pts, 0.38, M[f"Wire_{color}"], "WIRING")
    add_cyl(f"PCB_Boost_Solder_Pad_{color}", 0.95, 0.085, (start[0], start[1], 18.255),
            M["Gold_Pad"], "PCB", verts=20, bevel=0.03, seg=1)

# --- Mounting hardware, foam pad and rubber battery straps -----------------
add_box("HW_Battery_Foam_Pad", (25.0, 18.0, FOAM_TOP - BAT_TOP), (0.0, 0.0, (FOAM_TOP + BAT_TOP) / 2),
        M["Foam_White"], "HARDWARE", bevel=0.28, seg=2, smooth=True, weighted=True)


def rounded_rect_loop(hw, hh, r, n=7):
    pts = []
    corners = [(hw - r, -hh + r, -90.0, 0.0), (hw - r, hh - r, 0.0, 90.0),
               (-hw + r, hh - r, 90.0, 180.0), (-hw + r, -hh + r, 180.0, 270.0)]
    for cx, cz, a0, a1 in corners:
        for i in range(n + 1):
            a = radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + r * cos(a), cz + r * sin(a)))
    return pts


def add_strap_band(name, y_center, half_x, z_bot, z_top, width_y, thick, corner_r, mat):
    zc = (z_bot + z_top) / 2.0
    hh = (z_top - z_bot) / 2.0
    inner = rounded_rect_loop(half_x, hh, corner_r)
    outer = rounded_rect_loop(half_x + thick, hh + thick, corner_r + thick)
    n = len(inner)
    verts = []
    for i in range(n):
        ix, iz = inner[i]
        ox, oz = outer[i]
        verts += [(ix, y_center - width_y / 2, iz + zc), (ix, y_center + width_y / 2, iz + zc),
                  (ox, y_center + width_y / 2, oz + zc), (ox, y_center - width_y / 2, oz + zc)]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = 4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3
        A, B, C, D = 4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3
        faces += [(d, c, C, D), (a, b, B, A), (b, c, C, B), (a, d, D, A)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    recalc_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return finish(obj, mat, "HARDWARE", smooth=True, bevel=0.16, seg=2, weighted=True)


for yc, tag in ((7.0, "Front"), (-7.0, "Rear")):
    add_strap_band(f"HW_Battery_Strap_{tag}", yc, 12.0, 0.50, 14.20, 3.2, 0.50, 2.7,
                   M["Rubber_Black"])
    add_box(f"HW_Strap_Buckle_{tag}", (5.4, 4.2, 1.35), (0.0, yc, 14.92), M["Rubber_Black"], "HARDWARE",
            bevel=0.35, seg=3, smooth=True, weighted=True)
    add_cyl(f"HW_Strap_Buckle_Pin_{tag}", 0.34, 5.8, (0.0, yc, 14.92), M["Steel_Screw"], "HARDWARE",
            axis="X", verts=16, bevel=0.05, seg=1)

STANDOFF_XY = [(-6.4, -5.2), (6.4, -5.2), (6.4, 5.2), (-6.4, 5.2)]
for i, (sx, sy) in enumerate(STANDOFF_XY):
    n = i + 1
    add_cyl(f"HW_Standoff_{n}", 2.55, PCB_BOT - HUB_TOP, (sx, sy, (HUB_TOP + PCB_BOT) / 2),
            M["Nylon_Black"], "HARDWARE", verts=6, bevel=0.22, seg=1, smooth=False, weighted=False)
    add_cyl(f"HW_Screw_{n}_Pan_Head", 1.55, 0.68, (sx, sy, PCB_TOP + 0.34), M["Steel_Screw"],
            "HARDWARE", verts=24, bevel=0.22, seg=2)
    add_box(f"HW_Screw_{n}_Slot", (2.25, 0.27, 0.08), (sx, sy, PCB_TOP + 0.69), M["Silkscreen_Dark"],
            "HARDWARE", rot=(0, 0, radians(22.5 + 90 * (i % 2))), bevel=0.0)

# ---------------------------------------------------------------------------
# 9. Exploded assembly (fully independent copies, offset to the right)
# ---------------------------------------------------------------------------
EXPLODE_X = 320.0
EXPLODE_Y = 300.0  # also off-axis in Y so left/right orthographic views see only the assembled drone
exp_root = bpy.data.objects.new("EXP_ROOT", None)
exp_root.empty_display_type = "PLAIN_AXES"
exp_root.empty_display_size = 20.0
exp_root.location = Vector((EXPLODE_X, EXPLODE_Y, 0.0))
ROOT_COLLS["exploded"].objects.link(exp_root)
exp_root["note"] = "Exploded assembly root. Move this empty to move the complete exploded set."


def explosion_offset(obj, g):
    n = obj.name
    if g == "BATTERY":
        return Vector((0.0, 0.0, 8.0))
    if g == "HARDWARE":
        if "Foam" in n:
            return Vector((0.0, 0.0, 24.0))
        if "Strap" in n or "Buckle" in n:
            return Vector((0.0, 0.0, 36.0))
        if "Standoff" in n:
            return Vector((0.0, 0.0, 70.0))
        if "Screw" in n:
            return Vector((0.0, 0.0, 87.0))
    if g == "FRAME":
        return Vector((0.0, 0.0, 58.0))
    if g == "MOTORS":
        return Vector((0.0, 0.0, 84.0))
    if g == "PROPS":
        return Vector((0.0, 0.0, 104.0))
    if g == "PCB":
        return Vector((0.0, 0.0, 86.0))
    if g in ("FET", "PASSIVES", "BOOST"):
        return Vector((0.0, 0.0, 75.0))
    if g == "IMU":
        return Vector((0.0, 0.0, 95.0))
    if g == "FC":
        return Vector((0.0, 0.0, 104.0))
    if g == "CAMERA":
        return Vector((0.0, 0.0, 100.0))
    if g == "WIRING":
        return Vector((70.0, 0.0, 70.0))
    return Vector((0.0, 0.0, 0.0))


for orig in list(ALL_PARTS):
    g = orig["group_key"]
    off = explosion_offset(orig, g)
    dup = orig.copy()
    dup.data = orig.data.copy()
    dup.name = "EXP_" + orig.name
    dup.data.name = "EXP_" + orig.data.name
    COLLS["exploded"][g].objects.link(dup)
    dup.parent = exp_root
    dup.matrix_parent_inverse = Matrix.Identity(4)
    dup.location = orig.location + off
    dup["assembly"] = "EXPLODED"
    dup["exploded_from"] = orig.name
    dup["exploded_x_mm"] = off.x
    dup["exploded_y_mm"] = off.y
    dup["exploded_z_mm"] = off.z
    ALL_EXP.append(dup)

# ---------------------------------------------------------------------------
# 10. Studio, world, cameras and presentation setup
# ---------------------------------------------------------------------------
studio_coll = ROOT_COLLS["studio"]

# Large neutral floor/backdrop.  Hide it for the bottom camera so the underside is visible.
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=5000.0)
mesh = bpy.data.meshes.new("STUDIO_Backdrop_Mesh")
bm.to_mesh(mesh)
bm.free()
floor = bpy.data.objects.new("STUDIO_Backdrop", mesh)
floor.location = Vector((150.0, 300.0, -0.06))
floor.data.materials.append(M["Studio_Backdrop"])
studio_coll.objects.link(floor)
floor["note"] = "Neutral studio floor. Set hide_render=True when rendering CAM_ORTHO_Bottom."

world = bpy.data.worlds.new("STUDIO_World")
world.use_nodes = True
scene.world = world
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.34, 0.36, 0.40, 1.0)
bg.inputs["Strength"].default_value = 0.75


def add_area(name, loc, target, energy, size, color=(1.0, 1.0, 1.0), size_y=None):
    ld = bpy.data.lights.new(name + "_Data", "AREA")
    ld.energy = energy
    ld.color = color
    if size_y is not None:
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size_y
    else:
        ld.shape = "DISK"
        ld.size = size
    obj = bpy.data.objects.new(name, ld)
    studio_coll.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return obj


add_area("LIGHT_Key_Softbox", (180.0, -180.0, 270.0), (0.0, 0.0, 14.0), 150.0, 270.0,
         (1.0, 0.955, 0.91))
add_area("LIGHT_Fill_Softbox", (-235.0, -120.0, 155.0), (0.0, 0.0, 12.0), 70.0, 300.0,
         (0.86, 0.92, 1.0))
add_area("LIGHT_Rim_Softbox", (-50.0, 240.0, 220.0), (0.0, 0.0, 16.0), 120.0, 230.0,
         (1.0, 1.0, 1.0))
add_area("LIGHT_Top_Softbox", (15.0, -10.0, 340.0), (0.0, 0.0, 8.0), 60.0, 270.0,
         (1.0, 1.0, 1.0))
add_area("LIGHT_Exploded_Key", (500.0, 20.0, 420.0), (350.0, 300.0, 70.0), 230.0, 360.0,
         (1.0, 0.96, 0.92))
add_area("LIGHT_Exploded_Rim", (190.0, 540.0, 290.0), (350.0, 300.0, 76.0), 110.0, 290.0)

cam_coll = ROOT_COLLS["cameras"]
CAMERAS = {}


def add_camera(name, loc, target, kind="PERSP", ortho_scale=185.0, lens=58.0,
               clip_start=1.0, clip_end=4000.0, up_axis="Y"):
    cd = bpy.data.cameras.new(name + "_Data")
    cd.type = kind
    if kind == "ORTHO":
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
        cd.sensor_width = 36.0
    cd.clip_start = clip_start
    cd.clip_end = clip_end
    obj = bpy.data.objects.new(name, cd)
    cam_coll.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", up_axis).to_euler()
    obj["view_type"] = kind
    CAMERAS[name] = obj
    return obj


CZ = 15.35
add_camera("CAM_ORTHO_Front", (0.0, 450.0, CZ), (0.0, 0.0, CZ), "ORTHO", 185.0)
add_camera("CAM_ORTHO_Rear", (0.0, -450.0, CZ), (0.0, 0.0, CZ), "ORTHO", 185.0)
add_camera("CAM_ORTHO_Left", (-450.0, 0.0, CZ), (0.0, 0.0, CZ), "ORTHO", 185.0)
add_camera("CAM_ORTHO_Right", (450.0, 0.0, CZ), (0.0, 0.0, CZ), "ORTHO", 185.0)
add_camera("CAM_ORTHO_Top", (0.0, 0.0, 450.0), (0.0, 0.0, CZ), "ORTHO", 180.0)
add_camera("CAM_ORTHO_Bottom", (0.0, 0.0, -450.0), (0.0, 0.0, CZ), "ORTHO", 180.0)
add_camera("CAM_Main_Presentation", (158.0, -188.0, 133.0), (0.0, 0.0, 12.0), "PERSP", lens=61.0)
add_camera("CAM_Exploded_Presentation", (475.0, -30.0, 225.0), (342.0, 300.0, 68.0), "PERSP", lens=55.0)
add_camera("CAM_Dimensioned_Top", (0.0, 0.0, 450.0), (0.0, 0.0, 0.0), "ORTHO", 280.0)
scene.camera = CAMERAS["CAM_Main_Presentation"]

# ---------------------------------------------------------------------------
# 11. Dimensioned inspection layer (estimated values, millimetres)
# ---------------------------------------------------------------------------
DIM = "DIM"


def dline(name, p0, p1, radius=0.28):
    return add_cyl_between(name, p0, p1, radius, M["Dim_Dark"], DIM, verts=10)


def darrow(name, tip, direction, length=4.2, radius=1.25):
    tip = Vector(tip)
    d = Vector(direction).normalized()
    return add_cone_tip(name, tip - d * length, tip, radius, M["Dim_Accent"], DIM)


def dtext(name, body, size, loc, rot=(0, 0, 0), align="CENTER"):
    return add_text(name, body, size, loc, M["Dim_Dark"], DIM, rot=rot, align=align, extrude=0.015)


# Title.
dtext("DIM_Title", "DIMENSIONED INSPECTION  -  MILLIMETRES  -  ESTIMATED FROM VIDEO", 4.2,
      (0.0, 84.0, 0.48))

# Overall width (X): -64.0 to +64.0.
dline("DIM_Width_Line", (-60.2, -71.0, 0.42), (60.2, -71.0, 0.42))
darrow("DIM_Width_Arrow_L", (-64.0, -71.0, 0.42), (-1, 0, 0))
darrow("DIM_Width_Arrow_R", (64.0, -71.0, 0.42), (1, 0, 0))
for s, tag in ((-1, "L"), (1, "R")):
    dline(f"DIM_Width_Ext_{tag}", (s * 64.0, -62.5, 0.42), (s * 64.0, -74.0, 0.42), 0.18)
dtext("DIM_Width_Label", "OVERALL WIDTH  128.0 mm  (est.)", 4.2, (0.0, -79.0, 0.48))

# Overall depth (Y): -58.5 to +59.0.
dline("DIM_Depth_Line", (73.0, -54.3, 0.42), (73.0, 54.8, 0.42))
darrow("DIM_Depth_Arrow_Rear", (73.0, -58.5, 0.42), (0, -1, 0))
darrow("DIM_Depth_Arrow_Front", (73.0, 59.0, 0.42), (0, 1, 0))
for y, tag in ((-58.5, "Rear"), (59.0, "Front")):
    dline(f"DIM_Depth_Ext_{tag}", (66.0, y, 0.42), (76.0, y, 0.42), 0.18)
dtext("DIM_Depth_Label", "OVERALL DEPTH  117.5 mm  (est.)", 4.2, (81.0, 0.0, 0.48),
      rot=(0, 0, radians(90)))

# Propeller diameter across the front propeller (tips at y = 19.0 and 59.0).
dline("DIM_Prop_Line", (6.0, 23.2, 31.3), (6.0, 55.0, 31.3), 0.22)
darrow("DIM_Prop_Arrow_Rear", (6.0, 19.0, 31.3), (0, -1, 0), length=4.2, radius=1.05)
darrow("DIM_Prop_Arrow_Front", (6.0, 59.0, 31.3), (0, 1, 0), length=4.2, radius=1.05)
dline("DIM_Prop_Ext_R", (6.0, 39.0, 31.3), (21.0, 39.0, 31.3), 0.16)
dtext("DIM_Prop_Label", "PROP Ø 40.0 mm x4  (est.)", 3.0, (21.8, 39.0, 31.34), align="LEFT")

# Height (Z): 0.0 to 30.7, shown on the right side for front-view inspection.
dline("DIM_Height_Line", (74.0, 0.0, 4.0, ), (74.0, 0.0, 26.8), 0.28)
darrow("DIM_Height_Arrow_Bottom", (74.0, 0.0, 0.1), (0, 0, -1), length=4.2, radius=1.25)
darrow("DIM_Height_Arrow_Top", (74.0, 0.0, 30.7), (0, 0, 1), length=4.2, radius=1.25)
for z, tag in ((0.1, "Bottom"), (30.7, "Top")):
    dline(f"DIM_Height_Ext_{tag}", (66.0, 0.0, z), (77.0, 0.0, z), 0.18)
dtext("DIM_Height_Label", "HEIGHT  30.7 mm  (est.)", 3.0, (80.5, 0.0, 15.35),
      rot=(radians(-90), 0, 0))
dtext("DIM_Height_Label_TopView", "HEIGHT 30.7 mm (est.)", 3.0, (94.0, 34.0, 0.48),
      rot=(0, 0, radians(90)))

# Notes block in the empty lower-left area.
notes = [
    (-38.0, "MOTOR CENTRES:  L-R 88.0 mm   F-B 77.5 mm  (est.)"),
    (-46.0, "PROPS:  40.0 mm DIA x4, 2 CW + 2 CCW  (est. dia)"),
    (-54.0, "FRAME:  PA12 NYLON (est.), 3.2 mm ARMS, 5.1 mm RINGS"),
    (-62.0, "PCB:  42 x 34 x 1.6 mm (est.), 4 LAYERS ASSUMED"),
    (-90.0, "BATTERY:  1S 3.7V 30C LiPo, ~31 x 21 x 9.5 mm (est.)"),
    (-98.0, "0816 MOTOR = 8 mm DIA x 16 mm LENGTH (NOMINAL SPEC)"),
]
notes += [(-70.0, "ONBOARD CAMERA: ADDED ON REQUEST, NOT IN THE REFERENCE VIDEO (EST.)"),
          (-78.0, "CAMERA: 10.0 x 7.2 mm BOARD + LENS, FRONT-RIGHT PCB TOP, FACES +Y (EST.)")]
for i, (yy, body) in enumerate(notes):
    dtext(f"DIM_Note_{i+1}", body, 2.8, (-132.0, yy, 0.48), align="LEFT")

# 120 mm ruler with 10 mm ticks and 20 mm labels.
dline("DIM_Ruler_Line", (-60.0, -104.0, 0.42), (60.0, -104.0, 0.42), 0.24)
for i in range(13):
    x = -60.0 + i * 10.0
    major = (i % 2 == 0)
    dline(f"DIM_Ruler_Tick_{i:02d}", (x, -104.0, 0.42), (x, -101.8 if major else -102.8, 0.42), 0.18)
    if major:
        dtext(f"DIM_Ruler_Label_{i:02d}", str(i * 10), 2.3, (x, -107.7, 0.48))
dtext("DIM_Ruler_Label_mm", "RULER: 10 mm TICKS, mm LABELS  (EST. MODEL SPACE)", 2.4, (66.0, -104.0, 0.48),
      align="LEFT")

ROOT_COLLS["dim"].hide_render = True
ROOT_COLLS["dim"]["note"] = "Enable render visibility to render CAM_Dimensioned_Top. All callouts are estimates."

# ---------------------------------------------------------------------------
# 12. Metadata, notes, save and export
# ---------------------------------------------------------------------------


def world_bounds(objects):
    deps = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in objects:
        if ob.type != "MESH":
            continue
        eo = ob.evaluated_get(deps)
        for c in eo.bound_box:
            p = eo.matrix_world @ Vector(c)
            lo.x, lo.y, lo.z = min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)
            hi.x, hi.y, hi.z = max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)
    return lo, hi


bpy.context.view_layer.update()
lo, hi = world_bounds(ALL_PARTS)
elo, ehi = world_bounds(ALL_EXP)
size = hi - lo

expected = {
    "overall_width_mm": 128.0,
    "overall_depth_mm": 117.5,
    "overall_height_mm": 30.7,
    "motor_centres_mm": {k: list(v) for k, v in MOTORS.items()},
    "prop_diameter_mm_est": 40.0,
    "battery_mm_est": [BAT_W, BAT_L, BAT_H],
    "carrier_pcb_mm_est": [PCB_W, PCB_L, round(PCB_TOP - PCB_BOT, 2)],
}

# Scene metadata visible in Blender's custom properties panel.
scene["source_video"] = "drone build.mp4 (54.3 s, 720x1280)"
scene["scale_policy"] = "1 Blender unit = 1 mm; Metric; scale_length = 0.001"
scene["dimension_basis"] = "No numeric overall size in video; estimates from CAD top view + component data"
scene["known_specs"] = ("0816 coreless motors (2 CW + 2 CCW); 1S 3.7V 30C LiPo; ESP32-C3; "
                         "4x 10k resistors; 4x Schottky diodes; MPU-6050; DC-DC boost module")
scene["overall_width_mm_est"] = 128.0
scene["overall_depth_mm_est"] = 117.5
scene["overall_height_mm_est"] = 30.7
scene["export_stl_units"] = "millimetres (raw STL coordinates)"
scene["export_obj_units"] = "metres"
scene["export_glb_units"] = "metres (glTF standard)"
scene["onboard_camera_note"] = ("ADDED on user request; NOT present in the reference video. "
                                 "Estimated micro camera at front-right PCB top, lens faces +Y (front).")
floor["render_tip"] = "Set hide_render=True for CAM_ORTHO_Bottom."

notes_md = f"""# Reference Drone Model - Notes and Dimension Log

## Source
- Primary reference: `drone build.mp4` (720 x 1280, 30 fps, 54.3 s).
- Drone is shown held in the hand from 0-25 s. A CAD top view of the X-frame appears on the monitor at 0-1 s.
- From 25 s to the end, a notebook explains the four low-side MOSFET motor drivers and flyback diodes.
- Spoken specifications: 0816 coreless motors (2 CW, 2 CCW) with propellers; 1S 3.7 V 30 C LiPo; ESP32-C3;
  four 10 kOhm resistors; four Schottky diodes; MPU-6050; DC-DC boost converter to prevent brownout at full load.

## Scale and units
- Blender scene is Metric with `scale_length = 0.001`. One Blender unit is one millimetre.
- No ruler, caliper reading or numeric overall dimension appears in the video. Overall sizes below are ESTIMATES.
- Estimated basis: proportions in the on-screen CAD top view, nominal 0816 motor size, and standard
  ESP32-C3 SuperMini (18 x 23 mm) and GY-521 MPU-6050 (20.8 x 15.5 mm) breakout sizes.
- Assembled model bounds measured in the saved scene: {size.x:.2f} x {size.y:.2f} x {size.z:.2f} mm
  (X width, Y depth, Z height).

## Known specifications (from the reference)
| Item | Value | Status |
|---|---|---|
| Motors | 0816 coreless, 2 CW + 2 CCW | Known model name; 8 x 16 mm nominal size |
| Battery | 1S LiPo, 3.7 V, 30 C | Voltage and C-rating known; capacity NOT shown |
| Flight controller | ESP32-C3 | Known; SuperMini board form assumed |
| IMU | MPU-6050 | Known; GY-521 breakout assumed |
| Gate resistors | 4 x 10 kOhm | Known; axial package assumed |
| Diodes | 4 x Schottky flyback | Known; axial DO-41 style assumed |
| Boost | DC-DC boost converter | Known function; module size/layout estimated |
| Driver | 4 x low-side N-MOSFET | Topology known from notebook; SOT-23 A2SHB assumed |

## Estimated dimensions (mm)
| Feature | Estimate | Basis |
|---|---|---|
| Overall width (X) | 128.0 | Motor centres +/-44 mm + 40 mm props, CAD proportions |
| Overall depth (Y) | 117.5 | Motor centres at +39.0 / -38.5 mm + 40 mm props |
| Overall height (Z) | 30.7 | Battery bottom to prop top from stack-up |
| Motor centres L / R | (-44.0, 2.5) / (44.0, -2.5) | CAD view; slight splay |
| Motor centres F / B | (6.0, 39.0) / (-4.0, -38.5) | CAD view; slight splay |
| Motor can | 8.4 mm OD x 16.0 mm long | Fits nominal 0816 with clearance |
| Motor mount rings | OD 12.6, ID 8.7, height 5.1 | CAD view + motor fit |
| Frame arm thickness | 3.2 mm, width 7.2 tapering to 4.4 | CAD view |
| Propeller diameter | 40.0 mm | Estimated from 0816 kit; not stated in video |
| Prop blade chord | 6.1 mm maximum | Low-res video + typical micro prop |
| Battery pouch | 21.0 x 31.0 x 9.5 | Hand-held scale + standard small 1S pouch |
| Carrier PCB | 42 x 34 x 1.6 | Fits SuperMini + GY-521 side by side |
| ESP32-C3 board | 18 x 23 x 1.0 | Standard SuperMini class board |
| MPU-6050 board | 20.8 x 15.5 x 0.8 | Standard GY-521 board |
| Boost module | 21 x 12 x ~6.2 with parts | Estimated from close-up held in hand at 20-23 s |
| Onboard camera (ADDED on request, NOT in video) | Board 10.0 x 7.2 x 1.2, lens barrel OD 4.9, bracket 9.2 wide, mount at X 13.0 / Y 18.15 / Z 23.2 | Chosen to fit the empty front-right strip of the PCB top; all estimated |

## What is measured vs estimated
- MEASURED / GIVEN: component identity, 0816 motor class, battery voltage and C-rating, 4x 10k resistors,
  4x Schottky diodes, MPU-6050, ESP32-C3, 2 CW + 2 CCW motors/props, DC-DC boost function.
- ESTIMATED: every overall dimension, placement coordinate, arm splay, PCB outline, component package,
  wire route, strap width, material choice, and all geometry not visible clearly at 720p hand-held scale.
- NOT INVENTED AS FACT: battery capacity, electrical pin mapping, firmware, exact colours of every wire,
  exact dimensions of hidden underside parts.
- ADDED ON REQUEST: the small forward-facing onboard camera is NOT in the reference video. The user asked
  for it after delivery. Its board size, lens, bracket, position, colour and wire route are estimates.
  It sits in the free front-right strip of the carrier PCB top (X 8.0..18.0, Y 17.55..18.75), and the
  lens points to +Y (front). It stays inside the existing overall bounds (128.0 x 117.5 x 30.7 mm).

## Scene organisation
- `01_ASSEMBLED_DRONE`: complete drone at the origin, with 13 sub-collections by assembly.
  Sub-collection `13_Onboard_Camera_Added` holds the requested camera addition (not in the video).
- `02_EXPLODED_DRONE`: 13 `EXP_*` sub-collections with independent mesh copies, stacked in Z and rooted at `EXP_ROOT` (X = +320 mm, Y = +300 mm).
  The Y offset keeps the exploded set out of the left/right orthographic camera views.
  Wiring harness is shown separately to the right of the exploded stack.
- `03_STUDIO_LIGHTS_AND_BACKDROP`: neutral floor, six area lights and world background.
- `04_CAMERAS`: six orthographic views, main presentation camera, exploded camera, dimensioned top camera.
- `05_DIMENSION_INSPECTION`: dimension lines, arrows, ruler and text labels. Hidden from render by default.

## Rendering and exports
- Main camera: `CAM_Main_Presentation`. Exploded: `CAM_Exploded_Presentation`.
- For `CAM_ORTHO_Bottom`, hide `STUDIO_Backdrop` (or set its render visibility off) because the camera sits below the floor.
- For `CAM_Dimensioned_Top`, enable render visibility of `05_DIMENSION_INSPECTION`.
- `drone_model.stl`: binary STL, coordinates in millimetres.
- `drone_model.obj` (+ `.mtl`): coordinates in metres (0.001 scene scale applied), Y-up.
- `drone_model.glb`: glTF 2.0 binary, coordinates in metres (glTF standard).
- Exports contain only the complete assembled drone (no studio, cameras, labels or exploded copies).

## Assembly order (top to bottom)
1. Propellers (4x, 2-blade, CW/CCW pairs) on 0816 motor shafts.
2. 0816 motors pressed into the four frame rings.
3. ESP32-C3 SuperMini + MPU-6050 on the green 42 x 34 mm carrier PCB, 4x standoffs and screws.
4. Carrier underside: 4x SOT-23 MOSFETs, 4x 10k axial resistors, 4x axial Schottky diodes, DC-DC boost module, motor/battery pads.
5. Printed grey X-frame: centre hub, four tapered arms, four motor rings.
6. Two black rubber straps around hub and battery, with buckles and pins.
7. White foam pad, then the 1S LiPo pouch with green end band, label, Kapton tape and terminal tabs.
8. Onboard camera (ADDED on request, not in the video): blue 10.0 x 7.2 mm camera board on a small black
   L-bracket at the front-right PCB top, with lens barrel, front ring, glass and a 3-wire pigtail.
"""
with open(os.path.join(ROOT, "drone_model_notes.md"), "w", encoding="utf-8") as f:
    f.write(notes_md)
txt = bpy.data.texts.new("README_Drone_Model")
txt.write(notes_md)
csv = bpy.data.texts.new("DIMENSION_LOG_CSV")
csv.write("feature,value_mm_x,value_mm_y,value_mm_z,status,basis\n")
csv.write("overall,128.0,117.5,30.7,estimated,overall assembled bounds target\n")
csv.write("carrier_pcb,42.0,34.0,1.6,estimated,module fit\n")
csv.write("battery,21.0,31.0,9.5,estimated,hand-held scale\n")
csv.write("onboard_camera_board,10.0,1.2,7.2,added estimate (not in video),user-requested addition\n")
for k, (x, y) in MOTORS.items():
    csv.write(f"motor_{k},{x},{y},,estimated,CAD top view proportions\n")

# Select only the assembled drone for exports.
bpy.ops.object.select_all(action="DESELECT")
for ob in ALL_PARTS:
    ob.hide_set(False)
    ob.select_set(True)
bpy.context.view_layer.objects.active = ALL_PARTS[0]

stl_path = os.path.join(ROOT, "drone_model.stl")
obj_path = os.path.join(ROOT, "drone_model.obj")
glb_path = os.path.join(ROOT, "drone_model.glb")
bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1.0,
                      use_scene_unit=False, apply_modifiers=True, ascii_format=False)
bpy.ops.wm.obj_export(filepath=obj_path, export_selected_objects=True, global_scale=0.001,
                      apply_modifiers=True, export_materials=True, export_normals=True,
                      export_triangulated_mesh=False, forward_axis="NEGATIVE_Z", up_axis="Y")
# The glTF exporter does not apply scene.unit_settings.scale_length.  A temporary
# 0.001 root below gives a real-world metre GLB without touching the saved blend.
orig_xforms = {ob.name: (ob.location.copy(), ob.rotation_euler.copy(), ob.scale.copy())
               for ob in ALL_PARTS}
gltf_root = bpy.data.objects.new("GLTF_METER_EXPORT_ROOT", None)
scene.collection.objects.link(gltf_root)
gltf_root.scale = (0.001, 0.001, 0.001)
for ob in ALL_PARTS:
    ob.parent = gltf_root
bpy.ops.object.select_all(action="DESELECT")
gltf_root.select_set(True)
for ob in ALL_PARTS:
    ob.select_set(True)
bpy.context.view_layer.objects.active = gltf_root
bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=True,
                          export_apply=True, export_yup=True, export_cameras=False,
                          export_lights=False, export_extras=True)
for ob in ALL_PARTS:
    ob.parent = None
    ob.matrix_parent_inverse = Matrix.Identity(4)
    loc, rot, scl = orig_xforms[ob.name]
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scl
bpy.data.objects.remove(gltf_root, do_unlink=True)
bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")

# Restore clean saved state.
scene.camera = CAMERAS["CAM_Main_Presentation"]
ROOT_COLLS["dim"].hide_render = True
floor.hide_render = False
scene.render.resolution_x = 1400
scene.render.resolution_y = 1100
scene.render.filepath = os.path.join(RENDER_DIR, "presentation_assembled.png")
scene["assembled_bounds_measured_mm"] = f"{size.x:.2f} x {size.y:.2f} x {size.z:.2f}"
scene["exploded_bounds_measured_mm"] = f"{ehi.x - elo.x:.2f} x {ehi.y - elo.y:.2f} x {ehi.z - elo.z:.2f}"
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

print("DRONE_BUILD_OK")
print(f"ASSEMBLED_BOUNDS_MIN {lo.x:.2f} {lo.y:.2f} {lo.z:.2f}")
print(f"ASSEMBLED_BOUNDS_MAX {hi.x:.2f} {hi.y:.2f} {hi.z:.2f}")
print(f"ASSEMBLED_BOUNDS_SIZE {size.x:.2f} {size.y:.2f} {size.z:.2f}")
print(f"EXPLODED_BOUNDS_SIZE {ehi.x - elo.x:.2f} {ehi.y - elo.y:.2f} {ehi.z - elo.z:.2f}")
print(f"PART_COUNT assembled={len(ALL_PARTS)} exploded={len(ALL_EXP)}")
for p in (stl_path, obj_path, glb_path, BLEND_PATH):
    print(f"OUTPUT {p} {os.path.getsize(p) if os.path.exists(p) else -1}")

# Optional preview renders: append `-- --render` on the command line.
if "--render" in sys.argv:
    def render_view(cam_name, filename, show_dim=False, show_floor=True, rx=1200, ry=940, samples=32):
        scene.camera = CAMERAS[cam_name]
        ROOT_COLLS["dim"].hide_render = not show_dim
        floor.hide_render = not show_floor
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.cycles.samples = samples
        scene.render.filepath = os.path.join(RENDER_DIR, filename)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {scene.render.filepath}")

    if "--preview-quick" in sys.argv:
        render_view("CAM_Main_Presentation", "presentation_assembled.png", samples=20, rx=1000, ry=786)
        render_view("CAM_Exploded_Presentation", "presentation_exploded.png", samples=20, rx=1100, ry=786)
        render_view("CAM_ORTHO_Top", "ortho_top.png", samples=16, rx=1000, ry=786)
        render_view("CAM_Dimensioned_Top", "dimensioned_top.png", show_dim=True, samples=16, rx=1100, ry=864)
        render_view("CAM_ORTHO_Bottom", "ortho_bottom.png", show_floor=False, samples=16, rx=1000, ry=786)
    else:
        render_view("CAM_Main_Presentation", "presentation_assembled.png", samples=64, rx=1400, ry=1100)
        render_view("CAM_Exploded_Presentation", "presentation_exploded.png", samples=48, rx=1400, ry=1100)
        render_view("CAM_Dimensioned_Top", "dimensioned_top.png", show_dim=True, samples=32, rx=1400, ry=1100)
        for cam, fname in (("CAM_ORTHO_Front", "ortho_front.png"), ("CAM_ORTHO_Rear", "ortho_rear.png"),
                           ("CAM_ORTHO_Left", "ortho_left.png"), ("CAM_ORTHO_Right", "ortho_right.png"),
                           ("CAM_ORTHO_Top", "ortho_top.png")):
            render_view(cam, fname, samples=32, rx=1400, ry=1100)
        render_view("CAM_ORTHO_Bottom", "ortho_bottom.png", show_floor=False, samples=32, rx=1400, ry=1100)

