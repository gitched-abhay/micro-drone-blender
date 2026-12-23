# Drone Build - Component and Equipment List

Version: ESP32-S3 SuperMini + OV2640 camera (matches `drone circuit 2.png`).
The motor drivers, power input, IMU and wiring are the same as the first diagram.
Sizes of the frame parts come from `drone_model_notes.md` and are estimates.

## 1. Electronics - Bill of Materials

| Ref | Part | Spec | Qty | Notes |
|---|---|---|---|---|
| U1 | ESP32-S3 SuperMini | ESP32-S3FH4R2, dual-core 240 MHz, 4 MB flash, 2 MB PSRAM, 23.5 x 18 mm | 1 | Has an 8-bit DVP camera port. Replaces the ESP32-C3. |
| U2 | MPU-6050 module | GY-521 board, I2C address 0x68, 20.8 x 15.5 mm | 1 | SDA to GPIO 1, SCL to GPIO 2. |
| U3 | OV2640 camera module | 2 MP, 8-bit DVP + SCCB, 3.3 V | 1 | New part. Needs a 2.8 V and 1.2 V supply on the module. |
| BT1 | 1S LiPo battery | 3.7 V, 30C, 350-600 mAh, JST or solder tabs | 1 | Capacity is not given in the video. Measure the pouch before you print the frame. |
| C1 | Electrolytic capacitor | 220 uF, 16 V, radial | 1 | Bulk decoupling on the battery input. |
| C2 | Ceramic capacitor | 10 uF, 10 V, 0603 or 0805 | 1 | Local decoupling at the camera 3V3 pin. |
| C3 | Ceramic capacitor | 100 nF, 50 V, 0603 | 1 | Local decoupling at the camera 3V3 pin. |
| C4 | Ceramic capacitor | 100 nF, 50 V, 0603 | 1 | Camera reset filter. |
| Q1-Q4 | N-channel MOSFET | AO3400A or SI2302, SOT-23 | 4 | One low-side driver for each motor. |
| D1-D4 | Schottky diode | 1N5819, DO-41 or SMA | 4 | Flyback diode across each motor. |
| R1-R4 | Resistor | 100 ohm, 1/4 W | 4 | Motor gate series resistor. |
| R5-R8 | Resistor | 10 kohm, 1/4 W | 4 | Motor gate pull-down. |
| R9, R10 | Resistor | 4.7 kohm, 1/4 W | 2 | SCCB pull-ups to 3V3 (camera I2C). |
| R11 | Resistor | 10 kohm, 1/4 W | 1 | Camera reset pull-up to 3V3. |
| M1-M4 | Coreless motor | 0816, 8 x 16 mm, 2 CW + 2 CCW | 4 | Buy them as a set with the props. |
| P1-P4 | Propeller | 40 mm, 2-blade, 2 CW + 2 CCW | 4 | Must match the motor rotation. |
| PCB1 | Carrier PCB | 42 x 34 x 1.6 mm, double sided | 1 | Holds the S3, the IMU, the MOSFETs and the connectors. |
| J1 | Battery connector | JST-PH 2 pin, or 2 solder pads | 1 | Match your battery. |
| J2 | Camera connector | 24 pin FPC (0.5 mm) or 2.54 mm header | 1 | Depends on the camera module you buy. |
| - | Pin header | 2.54 mm, 1 x 9 (two rows) + sockets | 2 sets | For the S3 SuperMini edge pins. |
| - | Wire | 26-30 AWG silicone, red / black / signal colours | 1 m each | Motor, power and camera runs. |
| - | Heat shrink tube | 1.5 mm and 3 mm | 1 pack | Insulate the solder joints. |

## 2. Frame and Mechanical Parts

| Part | Spec | Qty | Notes |
|---|---|---|---|
| X-frame | 3D printed, 128 x 117.5 mm overall, arm 3.2 mm thick | 1 | Grey plastic. Print in PETG or nylon for strength. |
| Motor mount ring | OD 12.6 mm, ID 8.7 mm, height 5.1 mm | 4 | Part of the frame print, or separate rings. |
| M2 standoff | 6 mm long, brass | 4 | Holds the carrier PCB above the frame hub. |
| M2 screw | 6 mm long, steel | 8 | Four for the standoffs, four for the camera bracket. |
| Battery strap | 10 mm wide, hook and loop, with buckle | 2 | Holds the battery to the hub. |
| Foam pad | 21 x 31 x 1 mm, double sided tape | 1 | Between the battery and the PCB. |
| Camera bracket | Nylon L-bracket, 9.2 mm wide | 1 | Holds the camera board at the front right. |
| Kapton tape | 10 mm wide | 1 roll | Battery wrap, as in the reference. |

## 3. Tools and Equipment

| Item | Why you need it |
|---|---|
| Soldering iron, fine tip, 300-350 C | Solder the SOT-23 MOSFETs and the wires. |
| Solder, 0.6 mm, lead-free or 63/37 | Small joints on the PCB. |
| Flux pen or gel | Clean joints on the pads. |
| Tweezers, fine point | Hold the SOT-23 parts and the 0603 capacitors. |
| Side cutters and wire strippers | Cut and strip 26-30 AWG wire. |
| Digital multimeter | Check continuity, polarity and the 3.3 V rail before you power up. |
| Bench power supply, 0-5 V, 1 A, with current limit | First power-up without the battery. Set the limit to 200 mA. |
| LiPo charger, 1S, 0.5-1 A | Charge and balance the battery. |
| USB-C cable and a PC with Arduino IDE or ESP-IDF | Flash the firmware and read the serial log. |
| 3D printer, 0.4 mm nozzle | Print the frame, the rings and the camera bracket. |
| Small scale, 0.1 g | Check the all-up weight. Target is under 100 g. |
| Propeller tool or small pliers | Fit and remove the props. |

## 4. Changes From the First Diagram

- The flight controller is now an ESP32-S3 SuperMini. It is 1 mm longer than the C3 board, so widen the PCB footprint by 1 mm.
- The IMU SDA pin moves from GPIO 0 to GPIO 1. GPIO 0 is the BOOT pin on the S3.
- The camera is new. It uses 14 GPIO pins, all listed in `drone circuit 2.png`.
- Everything else is the same: 4 motor channels, 1S battery, boost to 5 V, MPU-6050 on 3V3.

## 5. Not Included

- No prices or shop links. Check your local supplier.
- No firmware. The pin map is in the diagram; the code is a separate job.
- The battery capacity and the frame sizes are estimates, not measured values.
