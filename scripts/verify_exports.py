"""Verify the saved blend structure and exported file scales.
Run: blender --background --python scripts/verify_exports.py
"""
import bpy
import os
import struct
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bbox_all():
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    deps = bpy.context.evaluated_depsgraph_get()
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.hide_render:
            continue
        eo = ob.evaluated_get(deps)
        for c in eo.bound_box:
            p = eo.matrix_world @ Vector(c)
            lo = Vector((min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)))
            hi = Vector((max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)))
    return lo, hi


bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "drone_model.blend"))
sc = bpy.context.scene
print("VERIFY_BLEND file loaded")
print("UNITS", sc.unit_settings.system, sc.unit_settings.scale_length, sc.unit_settings.length_unit)
print("ROOT_COLLECTIONS", [c.name for c in sc.collection.children])
print("MASTER_OBJECT_COUNT", len(sc.collection.objects))
print("CAMERAS", sorted(o.name for o in sc.objects if o.type == "CAMERA"))
print("MESH_COUNT", sum(1 for o in sc.objects if o.type == "MESH"))
asm = bpy.data.collections["01_ASSEMBLED_DRONE"]
exp = bpy.data.collections["02_EXPLODED_DRONE"]
dim = bpy.data.collections["05_DIMENSION_INSPECTION"]
print("ASM_SUBCOLLECTIONS", [(c.name, len(c.all_objects)) for c in asm.children])
print("EXP_SUBCOLLECTIONS", [(c.name, len(c.all_objects)) for c in exp.children])
print("DIM_OBJECTS", len(dim.all_objects), "dim_hide_render", dim.hide_render)
asm_objs = [o for c in asm.children for o in c.objects]
deps = bpy.context.evaluated_depsgraph_get()
lo = Vector((1e9, 1e9, 1e9))
hi = Vector((-1e9, -1e9, -1e9))
for ob in asm_objs:
    eo = ob.evaluated_get(deps)
    for c in eo.bound_box:
        p = eo.matrix_world @ Vector(c)
        lo = Vector((min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)))
        hi = Vector((max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)))
print("ASSEMBLED_BBOX_MM", round(lo.x, 2), round(lo.y, 2), round(lo.z, 2), "to", round(hi.x, 2), round(hi.y, 2), round(hi.z, 2))
print("ASSEMBLED_DIMS_MM", round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2))
mats = sorted(m.name for m in bpy.data.materials)
print("MATERIAL_COUNT", len(mats))
print("MISSING_MATERIAL_OBJECTS", [o.name for o in asm_objs if o.type == "MESH" and len(o.data.materials) == 0])
print("NON_MESH_ASM", [o.name for o in asm_objs if o.type != "MESH"])

# Onboard camera fit check: world-space vertices/BVH, clearance to props and neighbours.
def world_geom(ob):
    eo = ob.evaluated_get(deps)
    me = eo.to_mesh()
    verts = [eo.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    eo.to_mesh_clear()
    return verts, tree

cam_objs = [o for o in asm_objs if o.get("group_key") == "CAMERA"]
print("CAMERA_OBJECTS", len(cam_objs), "tris", sum(len(o.data.polygons) for o in cam_objs))
cam_verts, cam_tree = [], []
for o in cam_objs:
    v, t = world_geom(o)
    cam_verts += v
    cam_tree.append((o.name, t))
clo = Vector((min(v.x for v in cam_verts), min(v.y for v in cam_verts), min(v.z for v in cam_verts)))
chi = Vector((max(v.x for v in cam_verts), max(v.y for v in cam_verts), max(v.z for v in cam_verts)))
print("CAMERA_BBOX_MM", [round(x, 2) for x in clo], "to", [round(x, 2) for x in chi])
prop_objs = [o for o in asm_objs if o.get("group_key") == "PROPS"]
min_prop = 1e9
overlaps = []
for po in prop_objs:
    _, pt = world_geom(po)
    for cn, ct in cam_tree:
        if ct.overlap(pt):
            overlaps.append((cn, po.name))
    for v in cam_verts:
        hit = pt.find_nearest(v)
        if hit[0] is not None:
            min_prop = min(min_prop, hit[3])
print("CAMERA_PROP_OVERLAPS", overlaps)
print("CAMERA_MIN_CLEARANCE_TO_PROPS_MM", round(min_prop, 3))
# Neighbours the camera is mounted on or sits near (contact with the PCB top is expected).
for g in ("PCB", "FC", "IMU", "BOOST"):
    best = 1e9
    hit_names = []
    for no in (o for o in asm_objs if o.get("group_key") == g):
        _, nt = world_geom(no)
        for cn, ct in cam_tree:
            if ct.overlap(nt):
                hit_names.append((cn, no.name))
        for v in cam_verts:
            hit = nt.find_nearest(v)
            if hit[0] is not None:
                best = min(best, hit[3])
    print(f"CAMERA_VS_{g}_MIN_DISTANCE_MM", round(best, 3), "overlaps", hit_names)

# Raw STL bounds (binary, mm expected).
stl = os.path.join(ROOT, "drone_model.stl")
with open(stl, "rb") as f:
    header = f.read(80)
    n = struct.unpack("<I", f.read(4))[0]
    slo = [1e30] * 3
    shi = [-1e30] * 3
    for _ in range(n):
        data = struct.unpack("<12fH", f.read(50))
        for k in range(3):
            p = data[3 + 3 * k:6 + 3 * k]
            for i in range(3):
                slo[i] = min(slo[i], p[i])
                shi[i] = max(shi[i], p[i])
print("STL_TRIS", n, "BBOX_MM", [round(v, 3) for v in slo], "to", [round(v, 3) for v in shi],
      "SIZE_MM", [round(shi[i] - slo[i], 3) for i in range(3)])

# Raw OBJ bounds (metres expected, Y-up export).
olo = [1e30] * 3
ohi = [-1e30] * 3
nv = 0
with open(os.path.join(ROOT, "drone_model.obj"), "r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        if line.startswith("v "):
            nv += 1
            p = [float(x) for x in line.split()[1:4]]
            for i in range(3):
                olo[i] = min(olo[i], p[i])
                ohi[i] = max(ohi[i], p[i])
print("OBJ_VERTS", nv, "BBOX_M", [round(v, 5) for v in olo], "to", [round(v, 5) for v in ohi],
      "SIZE_M", [round(ohi[i] - olo[i], 5) for i in range(3)])

# Re-import GLB into an empty scene and report Blender world bounds in metres.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "drone_model.glb"))
lo, hi = bbox_all()
print("GLB_REIMPORT_BBOX_M", [round(v, 5) for v in lo], "to", [round(v, 5) for v in hi],
      "SIZE_M", [round(hi[i] - lo[i], 5) for i in range(3)])
print("VERIFY_DONE")
