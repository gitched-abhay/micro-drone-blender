"""Render the drone MP4 tour (EEVEE, 1280x720, 24 fps) from drone_model.blend.

Shots (in order):
  1. orbit      - 360 degree turntable of the assembled drone (studio lights turn with camera)
  2. exploded   - gentle sweep around the exploded assembly
  3. dimensioned- top inspection view with dimension callouts (slow zoom)
  4. ortho      - front, right, rear, left, top, bottom orthographic cut views
  5. detail     - push-in close-up of the added onboard camera
Frames go to renders/video_frames/all/frame_00001.png ... and the blend is NOT modified on disk.
Run: blender --background --python scripts/render_video.py
"""
import bpy
import math
import os
import shutil
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_DIR = os.path.join(ROOT, "renders", "video_frames")
ALL_DIR = os.path.join(FRAMES_DIR, "all")
if os.path.isdir(FRAMES_DIR):
    shutil.rmtree(FRAMES_DIR)
os.makedirs(ALL_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "drone_model.blend"))
scene = bpy.context.scene
dim = bpy.data.collections["05_DIMENSION_INSPECTION"]
floor = bpy.data.objects["STUDIO_Backdrop"]
cams = {o.name: o for o in scene.objects if o.type == "CAMERA"}

FPS = 24
RX, RY = 1280, 720
SAMPLES = 32

scene.render.engine = "BLENDER_EEVEE"
try:
    scene.eevee.taa_render_samples = SAMPLES
except Exception as e:
    print("EEVEE samples skip:", e)
scene.render.resolution_x = RX
scene.render.resolution_y = RY
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.render.fps_base = 1.0
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 15
scene.render.use_file_extension = True


def track_euler(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def new_empty(name, loc):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.location = Vector(loc)
    return e


def new_camera(name, loc, target, lens):
    cd = bpy.data.cameras.new(name + "_Data")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 1.0
    cd.clip_end = 4000.0
    ob = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = track_euler(loc, target)
    return ob


def render_shot(name, frame_end):
    scene.frame_start = 1
    scene.frame_end = frame_end
    shot_dir = os.path.join(FRAMES_DIR, name)
    os.makedirs(shot_dir, exist_ok=True)
    scene.render.filepath = os.path.join(shot_dir, name + "_")
    scene.frame_set(1)
    print(f"SHOT_START {name} frames={frame_end}", flush=True)
    bpy.ops.render.render(animation=True)
    print(f"SHOT_DONE {name} frames={frame_end}", flush=True)


def collect_shot(name):
    shot_dir = os.path.join(FRAMES_DIR, name)
    files = sorted(f for f in os.listdir(shot_dir) if f.endswith(".png"))
    return [os.path.join(shot_dir, f) for f in files]


shots = []  # (name, frame_count)

# ---------------------------------------------------------------------------
# Shot 1: 360 degree orbit of the assembled drone. Studio lights turn with the camera.
# ---------------------------------------------------------------------------
TARGET = Vector((0.0, 0.0, 12.0))
main_cam = cams["CAM_Main_Presentation"]
cam_offset = Vector(main_cam.location) - TARGET
orbit_pivot = new_empty("TMP_Orbit_Pivot", TARGET)
orbit_cam = new_camera("TMP_Orbit_Camera", main_cam.location, TARGET, 61.0)
orbit_cam.parent = orbit_pivot
orbit_cam.location = cam_offset
orbit_cam.rotation_euler = track_euler(cam_offset, (0, 0, 0))

light_pivot = new_empty("TMP_Light_Pivot", (0.0, 0.0, 14.0))
light_objs = [o for o in scene.objects if o.type == "LIGHT" and o.name.startswith("LIGHT_") and "Exploded" not in o.name]
light_mats = {o.name: o.matrix_world.copy() for o in light_objs}
for o in light_objs:
    o.parent = light_pivot
    o.matrix_parent_inverse = light_pivot.matrix_world.inverted()

N_ORBIT = 240
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
orbit_pivot.rotation_euler = (0.0, 0.0, 0.0)
orbit_pivot.keyframe_insert("rotation_euler", index=2, frame=1)
orbit_pivot.rotation_euler = (0.0, 0.0, math.radians(359.0))
orbit_pivot.keyframe_insert("rotation_euler", index=2, frame=N_ORBIT)
light_pivot.rotation_euler = (0.0, 0.0, 0.0)
light_pivot.keyframe_insert("rotation_euler", index=2, frame=1)
light_pivot.rotation_euler = (0.0, 0.0, math.radians(359.0))
light_pivot.keyframe_insert("rotation_euler", index=2, frame=N_ORBIT)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"

scene.camera = orbit_cam
dim.hide_render = True
floor.hide_render = False
render_shot("orbit", N_ORBIT)
shots.append(("orbit", N_ORBIT))

# Restore studio lights and remove the orbit rig.
for o in light_objs:
    mw = light_mats[o.name]
    o.parent = None
    o.matrix_world = mw
bpy.data.objects.remove(light_pivot, do_unlink=True)
bpy.data.objects.remove(orbit_cam, do_unlink=True)
bpy.data.objects.remove(orbit_pivot, do_unlink=True)

# ---------------------------------------------------------------------------
# Shot 2: gentle sweep around the exploded assembly.
# ---------------------------------------------------------------------------
EXP_TARGET = Vector((345.75, 300.25, 78.0))  # centre of exploded bounds, raised for 16:9 framing
exp_cam_src = cams["CAM_Exploded_Presentation"]
exp_offset = Vector(exp_cam_src.location) - EXP_TARGET
exp_pivot = new_empty("TMP_Exp_Pivot", EXP_TARGET)
exp_cam = new_camera("TMP_Exp_Camera", exp_cam_src.location, EXP_TARGET, 44.0)
exp_cam.parent = exp_pivot
exp_cam.location = exp_offset
exp_cam.rotation_euler = track_euler(exp_offset, (0, 0, 0))
N_EXP = 156
exp_pivot.rotation_euler = (0.0, 0.0, math.radians(-24.0))
exp_pivot.keyframe_insert("rotation_euler", index=2, frame=1)
exp_pivot.rotation_euler = (0.0, 0.0, math.radians(24.0))
exp_pivot.keyframe_insert("rotation_euler", index=2, frame=N_EXP)
scene.camera = exp_cam
dim.hide_render = True
floor.hide_render = False
render_shot("exploded", N_EXP)
shots.append(("exploded", N_EXP))
bpy.data.objects.remove(exp_cam, do_unlink=True)
bpy.data.objects.remove(exp_pivot, do_unlink=True)

# ---------------------------------------------------------------------------
# Shot 3: dimensioned top inspection view with slow zoom.
# ---------------------------------------------------------------------------
dim_cam = cams["CAM_Dimensioned_Top"]
dim_cam.location = Vector((-3.75, -11.4, 450.0))  # centre the whole callout + ruler layout in 16:9
dim_cam.data.ortho_scale = 366.0
dim_cam.data.keyframe_insert("ortho_scale", frame=1)
dim_cam.data.ortho_scale = 356.0
dim_cam.data.keyframe_insert("ortho_scale", frame=84)
scene.camera = dim_cam
dim.hide_render = False
floor.hide_render = False
render_shot("dimensioned", 84)
shots.append(("dimensioned", 84))
dim.hide_render = True

# ---------------------------------------------------------------------------
# Shots 4..9: orthographic views (front, right, rear, left, top, bottom).
# ---------------------------------------------------------------------------
N_ORTHO = 36
for cam_name, fname, ortho_scale, show_floor in (
    ("CAM_ORTHO_Front", "ortho_front", 185.0, True),
    ("CAM_ORTHO_Right", "ortho_right", 185.0, True),
    ("CAM_ORTHO_Rear", "ortho_rear", 185.0, True),
    ("CAM_ORTHO_Left", "ortho_left", 185.0, True),
    ("CAM_ORTHO_Top", "ortho_top", 228.0, True),
    ("CAM_ORTHO_Bottom", "ortho_bottom", 228.0, False),
):
    cam = cams[cam_name]
    cam.data.ortho_scale = ortho_scale
    scene.camera = cam
    dim.hide_render = True
    floor.hide_render = not show_floor
    render_shot(fname, N_ORTHO)
    shots.append((fname, N_ORTHO))
floor.hide_render = False

# ---------------------------------------------------------------------------
# Shot 10: push-in detail of the added onboard camera.
# ---------------------------------------------------------------------------
DETAIL_TARGET = Vector((11.5, 16.5, 22.5))
detail_cam = new_camera("TMP_Detail_Camera", (68.0, 108.0, 66.0), DETAIL_TARGET, 78.0)
detail_cam.location = Vector((68.0, 108.0, 66.0))
detail_cam.rotation_euler = track_euler(detail_cam.location, DETAIL_TARGET)
detail_cam.keyframe_insert("location", frame=1)
detail_cam.keyframe_insert("rotation_euler", frame=1)
end_loc = Vector((51.0, 86.0, 53.0))
detail_cam.location = end_loc
detail_cam.rotation_euler = track_euler(end_loc, DETAIL_TARGET)
detail_cam.keyframe_insert("location", frame=72)
detail_cam.keyframe_insert("rotation_euler", frame=72)
scene.camera = detail_cam
dim.hide_render = True
floor.hide_render = False
render_shot("detail", 72)
shots.append(("detail", 72))

# ---------------------------------------------------------------------------
# Renumber all frames into one continuous sequence.
# ---------------------------------------------------------------------------
total = 0
for name, count in shots:
    files = collect_shot(name)
    print(f"COLLECT {name} rendered={len(files)} expected={count}", flush=True)
    for src in files[:count]:
        total += 1
        os.replace(src, os.path.join(ALL_DIR, f"frame_{total:05d}.png"))
print(f"VIDEO_FRAMES_DONE total={total} shots={len(shots)}", flush=True)
