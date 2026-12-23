# Reference Drone Model - Notes and Dimension Log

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
- Assembled model bounds measured in the saved scene: 128.00 x 117.50 x 30.70 mm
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
