# Micro Drone - Blender Model and Build Plan

A 1:1 editable Blender model of a small X-frame drone, built from the reference video `drone build.mp4`,
plus the circuit diagrams and the component list for a real build with an ESP32-S3 SuperMini and an
OV2640 camera.

![Assembled drone](renders/preview/presentation_assembled.jpg)

## What is in this repository

| Path | Description |
|---|---|
| `drone_model.blend` | Blender 5.2 scene, 361 parts, 778 meshes, 47 materials. Metric, 1 unit = 1 mm. |
| `drone_model.stl` / `.obj` / `.glb` | Exports of the assembled drone only, in millimetres (STL) and metres (OBJ, GLB). |
| `drone_model_notes.md` | Dimension log. Known values and estimated values are kept apart. |
| `drone_component_list.md` | Electronics bill of materials, frame parts, tools and change notes. |
| `drone circuit 2.png` | Circuit diagram: ESP32-S3 SuperMini + MPU-6050 + OV2640 + 4 motor drivers. |
| `drone circuit.png` | First circuit diagram, ESP32-C3 version. |
| `renders/` | Stills, orthographic views, dimension sheet and the 32 s video tour. |
| `renders/preview/` | Small JPG previews for quick viewing. |
| `scripts/` | Python scripts that build the model, render the views, make the video and draw the diagrams. |

## Model facts

- Assembled bounds: 128.0 x 117.5 x 30.7 mm (X, Y, Z).
- 13 named collections, one per assembly. The camera sits in `13_Onboard_Camera_Added`.
- The onboard camera was added on request and is **not** in the reference video.
- All overall dimensions are estimates from the video and standard part sizes. No measurement was given.

## The build

| Block | Part |
|---|---|
| Flight controller | ESP32-S3 SuperMini (ESP32-S3FH4R2, 2 MB PSRAM) |
| IMU | MPU-6050 (GY-521), SDA = GPIO 1, SCL = GPIO 2 |
| Camera | OV2640, 2 MP, 8-bit DVP + SCCB |
| Motors | 4 x 0816 coreless, 2 CW + 2 CCW, 40 mm props |
| Drivers | 4 x AO3400A low-side MOSFET, 4 x 1N5819 flyback diode |
| Power | 1S LiPo 3.7 V 30C, boost to 5 V, 3V3 for logic |

The C3 board has no camera port, so the S3 replaces it. The motor channels, power input, IMU and wiring are
the same as the first diagram. See `drone_component_list.md` for quantities.

## Build and render

The scripts use Blender 5.2 in background mode:

```bash
blender --background --python scripts/build_drone.py      # rebuild the model and exports
blender --background --python scripts/verify_exports.py   # check the exports
blender --background --python scripts/render_previews.py  # render the stills
blender --background --python scripts/render_video.py     # render the video tour
python scripts/make_preview_sheet.py                      # make the JPG contact sheet
python scripts/generate_circuit_2.py                      # draw the current circuit PNG
```

`generate_circuit_2.py` needs a local Microsoft Edge install to turn the SVG into a PNG.

## Renders

| View | Image |
|---|---|
| Exploded | ![](renders/preview/presentation_exploded.jpg) |
| Top with dimensions | ![](renders/preview/dimensioned_top.jpg) |
| Camera close-up | ![](renders/preview/onboard_camera_detail.jpg) |

Video tour: `renders/drone_tour.mp4` (1280x720, 24 fps, 32 s, 10 shots).

## Limits

- No firmware. The pin map is in the diagram; the code is a separate job.
- No prices or shop links.
- Battery capacity and frame sizes are estimates. Measure your parts before you print.

## Reference

`drone build.mp4` is the original reference clip and is included in this repository.
