"""Render final preview images from the saved drone_model.blend.
Run: blender --background --python scripts/render_previews.py
"""
import bpy
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDER_DIR = os.path.join(ROOT, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "drone_model.blend"))
scene = bpy.context.scene
dim = bpy.data.collections["05_DIMENSION_INSPECTION"]
floor = bpy.data.objects["STUDIO_Backdrop"]
cams = {o.name: o for o in scene.objects if o.type == "CAMERA"}


def render_view(cam_name, filename, show_dim=False, show_floor=True, rx=1400, ry=1100, samples=40):
    scene.camera = cams[cam_name]
    dim.hide_render = not show_dim
    floor.hide_render = not show_floor
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.filepath = os.path.join(RENDER_DIR, filename)
    bpy.ops.render.render(write_still=True)
    print(f"FINAL_RENDER {filename} {rx}x{ry} samples={samples}")


render_view("CAM_Main_Presentation", "presentation_assembled.png", samples=30, rx=1400, ry=1100)
render_view("CAM_Exploded_Presentation", "presentation_exploded.png", samples=20, rx=1300, ry=1020)
render_view("CAM_Dimensioned_Top", "dimensioned_top.png", show_dim=True, samples=16, rx=1200, ry=940)
for cam, fname in (("CAM_ORTHO_Front", "ortho_front.png"), ("CAM_ORTHO_Rear", "ortho_rear.png"),
                   ("CAM_ORTHO_Left", "ortho_left.png"), ("CAM_ORTHO_Right", "ortho_right.png"),
                   ("CAM_ORTHO_Top", "ortho_top.png")):
    render_view(cam, fname, samples=12, rx=1000, ry=786)
render_view("CAM_ORTHO_Bottom", "ortho_bottom.png", show_floor=False, samples=12, rx=1000, ry=786)

# Close-up of the added onboard camera (temporary render camera, not saved in the blend).
from mathutils import Vector
cd = bpy.data.cameras.new("TEMP_Detail_Camera_Data")
cd.lens = 78.0
cd.sensor_width = 36.0
cd.clip_start = 1.0
cd.clip_end = 4000.0
detail_cam = bpy.data.objects.new("TEMP_Detail_Camera", cd)
scene.collection.objects.link(detail_cam)
detail_cam.location = Vector((58.0, 92.0, 58.0))
detail_cam.rotation_euler = (Vector((11.5, 16.5, 22.5)) - detail_cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = detail_cam
dim.hide_render = True
floor.hide_render = False
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.cycles.samples = 28
scene.render.filepath = os.path.join(RENDER_DIR, "onboard_camera_detail.png")
bpy.ops.render.render(write_still=True)
print("FINAL_RENDER onboard_camera_detail.png 1200x900 samples=28")
print("RENDER_SET_DONE")
