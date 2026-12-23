#!/usr/bin/env python3
"""Generate Schematic Diagram 2 (ESP32-S3 SuperMini + OV2640 Camera Module)
matching the visual style and baseline connections of `drone circuit.png`,
and render it to `drone circuit 2.png` via headless Microsoft Edge.
"""

import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PNG = ROOT / "drone circuit 2.png"

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

# GitHub Primer Dark / Cybersin schematic palette (matched to drone circuit.png)
BG = "#040507"
PANEL_BG = "#0a0d12"
CARD_BG = "#0d1117"
BOX_BORDER = "#21262d"
CHIP_BORDER = "#383f4a"
GRID_MINOR = "#101318"
GRID_MAJOR = "#171b22"

TEXT_PRI = "#e6edf3"
TEXT_SEC = "#8b949e"
TEXT_DIM = "#6e7681"

C_PWR = "#f85149"   # VBAT+ / 5V
C_3V3 = "#d29922"   # 3.3V Rail
C_PWM = "#58a6ff"   # Motor PWM / Drivers
C_I2C = "#3fb950"   # I2C (MPU-6050)
C_CAM = "#bc8cff"   # Camera DVP / SCCB
C_GND = "#6e7681"   # GND


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def gnd_symbol(cx: float, cy: float, color: str = C_GND, label: str = "GND") -> str:
    return f"""
    <g>
      <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy+10}" stroke="{color}" stroke-width="1.6"/>
      <line x1="{cx-10}" y1="{cy+10}" x2="{cx+10}" y2="{cy+10}" stroke="{color}" stroke-width="1.8"/>
      <line x1="{cx-6}" y1="{cy+15}" x2="{cx+6}" y2="{cy+15}" stroke="{color}" stroke-width="1.6"/>
      <line x1="{cx-2.5}" y1="{cy+20}" x2="{cx+2.5}" y2="{cy+20}" stroke="{color}" stroke-width="1.5"/>
      {f'<text x="{cx}" y="{cy+33}" text-anchor="middle" class="mono-xs" fill="{TEXT_SEC}">{esc(label)}</text>' if label else ''}
    </g>
    """


def gnd_triangle(cx: float, cy: float, color: str = C_GND) -> str:
    return f"""
    <g>
      <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy+7}" stroke="{color}" stroke-width="1.5"/>
      <polygon points="{cx-7.5},{cy+7} {cx+7.5},{cy+7} {cx},{cy+16}" fill="none" stroke="{color}" stroke-width="1.5"/>
    </g>
    """


def resistor_h(cx: float, cy: float, w: float = 44, stroke: str = TEXT_PRI) -> str:
    x0 = cx - w / 2
    step = w / 8
    pts = [
        f"{x0},{cy}",
        f"{x0+step*0.8},{cy}",
        f"{x0+step*1.5},{cy-6}",
        f"{x0+step*2.5},{cy+6}",
        f"{x0+step*3.5},{cy-6}",
        f"{x0+step*4.5},{cy+6}",
        f"{x0+step*5.5},{cy-6}",
        f"{x0+step*6.5},{cy+6}",
        f"{x0+step*7.2},{cy}",
        f"{x0+w},{cy}",
    ]
    return f'<polyline points="{" ".join(pts)}" fill="none" stroke="{stroke}" stroke-width="1.7" stroke-linejoin="round"/>'


def resistor_v(cx: float, cy: float, h: float = 28, stroke: str = TEXT_PRI) -> str:
    y0 = cy - h / 2
    step = h / 8
    pts = [
        f"{cx},{y0}",
        f"{cx},{y0+step*0.8}",
        f"{cx-5},{y0+step*1.5}",
        f"{cx+5},{y0+step*2.5}",
        f"{cx-5},{y0+step*3.5}",
        f"{cx+5},{y0+step*4.5}",
        f"{cx-5},{y0+step*5.5}",
        f"{cx+5},{y0+step*6.5}",
        f"{cx},{y0+step*7.2}",
        f"{cx},{y0+h}",
    ]
    return f'<polyline points="{" ".join(pts)}" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>'


def cap_v_polarized(cx: float, cy: float) -> str:
    return f"""
    <g>
      <line x1="{cx-15}" y1="{cy-5}" x2="{cx+15}" y2="{cy-5}" stroke="{TEXT_PRI}" stroke-width="2.2"/>
      <path d="M {cx-15} {cy+8} Q {cx} {cy+1} {cx+15} {cy+8}" fill="none" stroke="{TEXT_PRI}" stroke-width="2.0"/>
      <text x="{cx-21}" y="{cy-10}" class="mono-xs" fill="{C_PWR}">+</text>
    </g>
    """


def cap_v_nonpol(cx: float, cy: float, label_top: str, label_val: str) -> str:
    return f"""
    <g>
      <line x1="{cx-9}" y1="{cy-3}" x2="{cx+9}" y2="{cy-3}" stroke="{TEXT_PRI}" stroke-width="1.8"/>
      <line x1="{cx-9}" y1="{cy+3}" x2="{cx+9}" y2="{cy+3}" stroke="{TEXT_PRI}" stroke-width="1.8"/>
      <text x="{cx+13}" y="{cy-2}" class="mono-2xs" fill="{TEXT_PRI}">{esc(label_top)}</text>
      <text x="{cx+13}" y="{cy+9}" class="mono-2xs" fill="{TEXT_SEC}">{esc(label_val)}</text>
    </g>
    """


def net_badge(cx: float, cy: float, text: str, color: str, bg: str = "#11161d") -> str:
    w = max(44, len(text) * 7.6 + 18)
    h = 21
    return f"""
    <g>
      <rect x="{cx - w/2:.1f}" y="{cy - h/2:.1f}" width="{w:.1f}" height="{h}" rx="4"
            fill="{bg}" stroke="{color}" stroke-width="1.15" stroke-opacity="0.85"/>
      <text x="{cx}" y="{cy + 4}" text-anchor="middle" class="mono-xs" fill="{color}">{esc(text)}</text>
    </g>
    """


def pin_dot(cx: float, cy: float, color: str, r: float = 3.2) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'


def wire_bridge_v(x: float, y: float, color: str, radius: float = 5.5) -> str:
    return f'<path d="M {x} {y-radius} A {radius} {radius} 0 0 1 {x} {y+radius}" fill="{BG}" stroke="{color}" stroke-width="1.7"/>'


def motor_channel(
    idx: int,
    gpio: int,
    box_y: float,
    vbat_x: float = 1816,
) -> str:
    # Box covers X: 1126..1846, height = 138
    x0, w, h = 1126, 720, 138
    rail_y = box_y + 20
    mot_x = 1592
    mot_y = box_y + 44
    dio_x = 1716
    dio_y = box_y + 44

    # Drain horizontal wire right below Motor (-) and Diode anode
    drain_y = box_y + 66
    fet_x = 1444
    fet_y = box_y + 84
    gate_y = fet_y

    r_gate_x = 1236
    r_pd_x = 1318

    r_gate_name = f"R{idx}"
    r_pd_name = f"R{idx+4}"
    q_name = f"Q{idx}"
    m_name = f"M{idx}"
    d_name = f"D{idx}"

    return f"""
    <g>
      <!-- Channel Box -->
      <rect x="{x0}" y="{box_y}" width="{w}" height="{h}" rx="7"
            fill="#090c11" stroke="{BOX_BORDER}" stroke-width="1.2"/>
      <text x="{x0+14}" y="{box_y+21}" class="mono-sm" fill="{C_PWM}">CH {m_name} · GPIO {gpio}</text>

      <!-- VBAT+ Red Rail Drop & Branch into M+ and D cathode -->
      <circle cx="{vbat_x}" cy="{rail_y}" r="3.3" fill="{C_PWR}"/>
      <polyline points="{vbat_x},{rail_y} {mot_x},{rail_y} {mot_x},{mot_y-16}"
                fill="none" stroke="{C_PWR}" stroke-width="1.75"/>
      <line x1="{dio_x}" y1="{rail_y}" x2="{dio_x}" y2="{dio_y-9}" stroke="{C_PWR}" stroke-width="1.75"/>
      <circle cx="{dio_x}" cy="{rail_y}" r="3.0" fill="{C_PWR}"/>

      <!-- Gate Input Wire from MCU (left edge X=1024 into R_gate) -->
      <line x1="1024" y1="{gate_y}" x2="{r_gate_x-22}" y2="{gate_y}" stroke="{C_PWM}" stroke-width="1.8"/>
      {resistor_h(r_gate_x, gate_y, 44, TEXT_PRI)}
      <text x="{r_gate_x}" y="{gate_y-12}" text-anchor="middle" class="mono-xs" fill="{TEXT_SEC}">{r_gate_name} 100Ω</text>

      <!-- Gate Wire to Pull-Down Node & MOSFET Gate -->
      <line x1="{r_gate_x+22}" y1="{gate_y}" x2="{fet_x-10}" y2="{gate_y}" stroke="{C_PWM}" stroke-width="1.8"/>
      <circle cx="{r_pd_x}" cy="{gate_y}" r="2.8" fill="{C_PWM}"/>
      <line x1="{r_pd_x}" y1="{gate_y}" x2="{r_pd_x}" y2="{gate_y+6}" stroke="{C_GND}" stroke-width="1.5"/>
      {resistor_v(r_pd_x, gate_y+19, 24, TEXT_PRI)}
      <text x="{r_pd_x-11}" y="{gate_y+23}" text-anchor="end" class="mono-2xs" fill="{TEXT_SEC}">{r_pd_name} 10kΩ</text>
      {gnd_triangle(r_pd_x, gate_y+31)}

      <!-- MOSFET Symbol (N-Channel Enhancement) -->
      <circle cx="{fet_x}" cy="{fet_y}" r="19.5" fill="#0d1117" stroke="#3c4450" stroke-width="1.35"/>
      <line x1="{fet_x-8}" y1="{fet_y-9}" x2="{fet_x-8}" y2="{fet_y+9}" stroke="{TEXT_PRI}" stroke-width="1.8"/>
      <line x1="{fet_x-12}" y1="{fet_y}" x2="{fet_x-8}" y2="{fet_y}" stroke="{C_PWM}" stroke-width="1.8"/>
      <line x1="{fet_x-2}" y1="{fet_y-10}" x2="{fet_x-2}" y2="{fet_y-4}" stroke="{TEXT_PRI}" stroke-width="1.8"/>
      <line x1="{fet_x-2}" y1="{fet_y-2.5}" x2="{fet_x-2}" y2="{fet_y+2.5}" stroke="{TEXT_PRI}" stroke-width="1.8"/>
      <line x1="{fet_x-2}" y1="{fet_y+4}" x2="{fet_x-2}" y2="{fet_y+10}" stroke="{TEXT_PRI}" stroke-width="1.8"/>

      <!-- Drain up cleanly to drain_y -->
      <polyline points="{fet_x-2},{fet_y-7} {fet_x+9},{fet_y-7} {fet_x+9},{drain_y}"
                fill="none" stroke="{C_PWM}" stroke-width="1.75"/>
      <!-- Body + arrow -->
      <polyline points="{fet_x-2},{fet_y} {fet_x+9},{fet_y} {fet_x+9},{fet_y+7}"
                fill="none" stroke="{TEXT_PRI}" stroke-width="1.4"/>
      <polygon points="{fet_x},{fet_y} {fet_x+4.5},{fet_y-2.6} {fet_x+4.5},{fet_y+2.6}" fill="{TEXT_PRI}"/>
      <!-- Source down to GND -->
      <polyline points="{fet_x-2},{fet_y+7} {fet_x+9},{fet_y+7} {fet_x+9},{fet_y+21}"
                fill="none" stroke="{C_GND}" stroke-width="1.6"/>
      {gnd_triangle(fet_x+9, fet_y+21)}

      <!-- MOSFET Labels (no overlap with wires) -->
      <text x="{fet_x-15}" y="{fet_y-6}" text-anchor="end" class="mono-2xs" fill="{TEXT_SEC}">G</text>
      <text x="{fet_x+16}" y="{fet_y-8}" class="mono-2xs" fill="{TEXT_SEC}">D</text>
      <text x="{fet_x+16}" y="{fet_y+17}" class="mono-2xs" fill="{TEXT_SEC}">S</text>
      <text x="{fet_x}" y="{fet_y-28}" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">AO3400A / SI2302</text>
      <text x="{fet_x+26}" y="{fet_y+5}" class="mono-xs" fill="{TEXT_PRI}">{q_name}</text>

      <!-- Clean Straight Drain Bus from Q_n Drain right to Motor (-) & Diode Anode -->
      <line x1="{fet_x+9}" y1="{drain_y}" x2="{dio_x}" y2="{drain_y}" stroke="{C_PWM}" stroke-width="1.75"/>
      <line x1="{mot_x}" y1="{mot_y+16}" x2="{mot_x}" y2="{drain_y}" stroke="{C_PWM}" stroke-width="1.75"/>
      <circle cx="{mot_x}" cy="{drain_y}" r="3.0" fill="{C_PWM}"/>
      <line x1="{dio_x}" y1="{dio_y+9}" x2="{dio_x}" y2="{drain_y}" stroke="{C_PWM}" stroke-width="1.75"/>

      <!-- Motor Circle -->
      <circle cx="{mot_x}" cy="{mot_y}" r="16" fill="#0d1117" stroke="{TEXT_PRI}" stroke-width="1.8"/>
      <text x="{mot_x}" y="{mot_y+5}" text-anchor="middle" class="sans-md" fill="{TEXT_PRI}">M</text>
      <text x="{mot_x-14}" y="{mot_y-17}" class="mono-2xs" fill="{C_PWR}">+</text>
      <text x="{mot_x-14}" y="{mot_y+24}" class="mono-2xs" fill="{C_PWM}">-</text>
      <text x="{mot_x+22}" y="{mot_y-1}" class="mono-xs" fill="{TEXT_PRI}">{m_name}</text>
      <text x="{mot_x+22}" y="{mot_y+12}" class="mono-2xs" fill="{TEXT_SEC}">0816</text>

      <!-- Flyback Schottky Diode (pointing UP) -->
      <polygon points="{dio_x-8.5},{dio_y+9} {dio_x+8.5},{dio_y+9} {dio_x},{dio_y-7}"
               fill="none" stroke="{TEXT_PRI}" stroke-width="1.7" stroke-linejoin="round"/>
      <polyline points="{dio_x-9.5},{dio_y-4} {dio_x-9.5},{dio_y-8} {dio_x+9.5},{dio_y-8} {dio_x+9.5},{dio_y-12}"
                fill="none" stroke="{TEXT_PRI}" stroke-width="1.7"/>
      <text x="{dio_x+15}" y="{dio_y-1}" class="mono-xs" fill="{TEXT_PRI}">{d_name}</text>
      <text x="{dio_x+15}" y="{dio_y+12}" class="mono-2xs" fill="{TEXT_SEC}">1N5819</text>
    </g>
    """


def build_svg() -> str:
    W, H = 1920, 1280

    grid_lines = []
    for x in range(0, W + 1, 24):
        col = GRID_MAJOR if x % 120 == 0 else GRID_MINOR
        grid_lines.append(f'<line x1="{x}" y1="64" x2="{x}" y2="{H}" stroke="{col}" stroke-width="1"/>')
    for y in range(64, H + 1, 24):
        col = GRID_MAJOR if (y - 64) % 120 == 0 else GRID_MINOR
        grid_lines.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{col}" stroke-width="1"/>')

    # MCU coordinates (slightly wider so right-side pins & left camera pins have generous room)
    mcu_x0, mcu_x1 = 696, 1024
    mcu_y0, mcu_y1 = 204, 1152
    mcu_cx = (mcu_x0 + mcu_x1) / 2  # 860

    # Camera pin definitions: (y, cam_pin_label, mcu_pin_label, group_tag)
    cam_pins = [
        (724, "SIOD (SDA)",   "GPIO 40 (SIOD)",  "SCCB"),
        (752, "SIOC (SCL)",   "GPIO 39 (SIOC)",  "SCCB"),
        (784, "XCLK (20MHz)", "GPIO 5 (XCLK)",   "CLK"),
        (812, "PCLK",         "GPIO 13 (PCLK)",  "CLK"),
        (840, "VSYNC",        "GPIO 21 (VSYNC)", "SYNC"),
        (868, "HREF",         "GPIO 18 (HREF)",  "SYNC"),
        (912, "D0 (Y2)",      "GPIO 8 (D0)",     "DVP"),
        (938, "D1 (Y3)",      "GPIO 9 (D1)",     "DVP"),
        (964, "D2 (Y4)",      "GPIO 11 (D2)",    "DVP"),
        (990, "D3 (Y5)",      "GPIO 12 (D3)",    "DVP"),
        (1016, "D4 (Y6)",     "GPIO 14 (D4)",    "DVP"),
        (1042, "D5 (Y7)",     "GPIO 15 (D5)",    "DVP"),
        (1068, "D6 (Y8)",     "GPIO 16 (D6)",    "DVP"),
        (1094, "D7 (Y9)",     "GPIO 17 (D7)",    "DVP"),
    ]

    cam_wires_svg = []
    for y, cam_lbl, mcu_lbl, tag in cam_pins:
        cam_wires_svg.append(
            f'<line x1="516" y1="{y}" x2="{mcu_x0}" y2="{y}" stroke="{C_CAM}" stroke-width="1.6" stroke-opacity="0.92"/>'
        )
        cam_wires_svg.append(pin_dot(516, y, C_CAM, 3.0))
        cam_wires_svg.append(pin_dot(mcu_x0, y, C_CAM, 3.0))
        cam_wires_svg.append(
            f'<text x="506" y="{y+4}" text-anchor="end" class="mono-xs" fill="{C_CAM}">{esc(cam_lbl)}</text>'
        )
        cam_wires_svg.append(
            f'<text x="{mcu_x0+10}" y="{y+4}" text-anchor="start" class="mono-xs" fill="{C_CAM}">{esc(mcu_lbl)}</text>'
        )
        badge_x = 606
        if tag in ("SCCB", "CLK", "SYNC"):
            sig = cam_lbl.split(" ")[0]
            cam_wires_svg.append(
                f'<rect x="{badge_x-28}" y="{y-8}" width="56" height="16" rx="3" fill="#0d1117" stroke="{C_CAM}" stroke-width="0.9" stroke-opacity="0.65"/>'
            )
            cam_wires_svg.append(
                f'<text x="{badge_x}" y="{y+3.5}" text-anchor="middle" class="mono-2xs" fill="{C_CAM}">{esc(sig)}</text>'
            )
        else:
            sig = cam_lbl.split(" ")[0]
            cam_wires_svg.append(
                f'<rect x="{badge_x-20}" y="{y-7.5}" width="40" height="15" rx="3" fill="#0d1117" stroke="{C_CAM}" stroke-width="0.8" stroke-opacity="0.5"/>'
            )
            cam_wires_svg.append(
                f'<text x="{badge_x}" y="{y+3.2}" text-anchor="middle" class="mono-2xs" fill="{C_CAM}">{esc(sig)}</text>'
            )

    # Clean header label right above D0 wire (no wire overlap!)
    dvp_header = f"""
    <g>
      <text x="606" y="896" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">8-BIT DVP BUS (Y2–Y9)</text>
    </g>
    """

    # Motor channels: spaced 150px apart starting at Y=244 -> gate_y at 328, 478, 628, 778
    m_boxes = [244, 394, 544, 694]
    m_gpios = [10, 6, 7, 4]
    motors_svg = "\n".join(motor_channel(i + 1, g, y) for i, (g, y) in enumerate(zip(m_gpios, m_boxes)))

    vbat_y = 136
    vbat_drop_x = 1816
    ch4_rail_y = m_boxes[-1] + 20

    imu_x0, imu_x1 = 158, 516
    imu_y0, imu_y1 = 428, 564

    cam_x0, cam_x1 = 78, 516
    cam_y0, cam_y1 = 642, 1144

    rail_3v3_x = 662

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <style>
    .sans-lg {{ font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; font-size: 18px; font-weight: 600; }}
    .sans-md {{ font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; font-size: 15px; font-weight: 600; }}
    .sans-sm {{ font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; font-size: 13px; font-weight: 600; }}
    .mono-brand {{ font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 14px; font-weight: 700; letter-spacing: 2px; }}
    .mono-sec {{ font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 11px; font-weight: 600; letter-spacing: 0.9px; }}
    .mono-sm {{ font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 12px; font-weight: 600; }}
    .mono-xs {{ font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 11px; font-weight: 500; }}
    .mono-2xs {{ font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 9.8px; font-weight: 500; }}
  </style>

  <!-- Background + Subtle Schematic Grid -->
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <g>{"".join(grid_lines)}</g>

  <!-- Top Header Bar -->
  <rect x="0" y="0" width="{W}" height="64" fill="#0b0d11"/>
  <line x1="0" y1="64" x2="{W}" y2="64" stroke="#1e242c" stroke-width="1"/>
  <text x="28" y="29" class="mono-brand" fill="{TEXT_PRI}">CYBERSIN</text>
  <text x="28" y="47" class="mono-2xs" fill="{TEXT_SEC}">SCH · Defence R&amp;D</text>
  <line x1="168" y1="16" x2="168" y2="48" stroke="#242a33" stroke-width="1"/>

  <text x="188" y="29" class="sans-lg" fill="{TEXT_PRI}">ESP32-S3 Micro Quadcopter + Camera</text>
  <text x="188" y="48" class="mono-xs" fill="{TEXT_SEC}">REV 2.0 · 1S 3.7V · 4x 0816 CORELESS · MPU-6050 · OV2640 DVP · CIRCUIT DIAGRAM 2</text>

  <!-- Header Filter Pills -->
  <g transform="translate(1062, 16)">
    <rect x="0" y="0" width="84" height="30" rx="6" fill="#e6edf3"/>
    <text x="42" y="19" text-anchor="middle" class="sans-sm" fill="#0b0d11">All Nets</text>

    <rect x="92" y="0" width="114" height="30" rx="6" fill="#13171e" stroke="#262c36"/>
    <rect x="104" y="10" width="10" height="10" rx="2" fill="{C_PWR}"/>
    <text x="122" y="19" class="mono-xs" fill="{TEXT_PRI}">Power Rail</text>

    <rect x="214" y="0" width="96" height="30" rx="6" fill="#13171e" stroke="#262c36"/>
    <rect x="226" y="10" width="10" height="10" rx="2" fill="{C_I2C}"/>
    <text x="244" y="19" class="mono-xs" fill="{TEXT_PRI}">I2C Bus</text>

    <rect x="318" y="0" width="132" height="30" rx="6" fill="#13171e" stroke="#262c36"/>
    <rect x="330" y="10" width="10" height="10" rx="2" fill="{C_PWM}"/>
    <text x="348" y="19" class="mono-xs" fill="{TEXT_PRI}">Motor Drivers</text>

    <rect x="458" y="0" width="122" height="30" rx="6" fill="#13171e" stroke="#262c36"/>
    <rect x="470" y="10" width="10" height="10" rx="2" fill="{C_CAM}"/>
    <text x="488" y="19" class="mono-xs" fill="{TEXT_PRI}">Camera DVP</text>

    <rect x="596" y="0" width="110" height="30" rx="6" fill="#0e1217" stroke="#222730"/>
    <text x="614" y="19" text-anchor="middle" class="mono-sm" fill="{TEXT_SEC}">-</text>
    <text x="651" y="19" text-anchor="middle" class="mono-xs" fill="{TEXT_PRI}">100%</text>
    <text x="688" y="19" text-anchor="middle" class="mono-sm" fill="{TEXT_SEC}">+</text>
  </g>

  <!-- ==================== SECTION FRAMES ==================== -->
  <rect x="48" y="88" width="492" height="292" rx="8" fill="{PANEL_BG}" fill-opacity="0.55" stroke="{BOX_BORDER}" stroke-width="1.2"/>
  <text x="64" y="110" class="mono-sec" fill="{TEXT_SEC}">1. POWER INPUT &amp; BULK DECOUPLING</text>

  <rect x="676" y="88" width="368" height="1078" rx="8" fill="{PANEL_BG}" fill-opacity="0.45" stroke="{BOX_BORDER}" stroke-width="1.2"/>
  <text x="692" y="110" class="mono-sec" fill="{TEXT_SEC}">2. FLIGHT CONTROLLER</text>

  <rect x="1102" y="88" width="768" height="760" rx="8" fill="{PANEL_BG}" fill-opacity="0.45" stroke="{BOX_BORDER}" stroke-width="1.2"/>
  <text x="1118" y="110" class="mono-sec" fill="{TEXT_SEC}">3. 4-CHANNEL LOW-SIDE MOSFET MOTOR DRIVERS (M1–M4)</text>

  <rect x="48" y="394" width="492" height="202" rx="8" fill="{PANEL_BG}" fill-opacity="0.55" stroke="{BOX_BORDER}" stroke-width="1.2"/>
  <text x="64" y="414" class="mono-sec" fill="{TEXT_SEC}">4. 6-AXIS IMU SENSOR</text>

  <rect x="48" y="610" width="492" height="556" rx="8" fill="{PANEL_BG}" fill-opacity="0.55" stroke="{BOX_BORDER}" stroke-width="1.2"/>
  <text x="64" y="629" class="mono-sec" fill="{TEXT_SEC}">5. ONBOARD CAMERA MODULE (ADDED · OV2640 DVP)</text>

  <rect x="1102" y="862" width="768" height="304" rx="8" fill="{PANEL_BG}" fill-opacity="0.55" stroke="{BOX_BORDER}" stroke-width="1.2"/>
  <text x="1118" y="884" class="mono-sec" fill="{TEXT_SEC}">6. ESP32-S3 UPGRADE &amp; PIN ALLOCATION NOTES</text>

  <!-- ==================== 1. POWER INPUT & DECOUPLING ==================== -->
  <!-- BT1 · 1S LiPo (labels offset cleanly left of vertical lead, zero wire overlap) -->
  <line x1="236" y1="136" x2="236" y2="214" stroke="{C_PWR}" stroke-width="1.9"/>
  <text x="220" y="208" class="mono-xs" fill="{C_PWR}">+</text>
  <line x1="218" y1="214" x2="254" y2="214" stroke="{TEXT_PRI}" stroke-width="2.2"/>
  <line x1="226" y1="223" x2="246" y2="223" stroke="{TEXT_PRI}" stroke-width="1.8"/>
  <line x1="218" y1="232" x2="254" y2="232" stroke="{TEXT_PRI}" stroke-width="2.2"/>
  <line x1="226" y1="241" x2="246" y2="241" stroke="{TEXT_PRI}" stroke-width="1.8"/>
  <text x="220" y="254" class="mono-xs" fill="{TEXT_SEC}">-</text>
  <line x1="236" y1="241" x2="236" y2="322" stroke="{C_GND}" stroke-width="1.8"/>
  <text x="202" y="220" text-anchor="end" class="mono-sm" fill="{TEXT_PRI}">BT1 · 1S LiPo</text>
  <text x="202" y="237" text-anchor="end" class="mono-xs" fill="{TEXT_SEC}">3.7V 350-600mAh</text>
  <text x="202" y="252" text-anchor="end" class="mono-2xs" fill="{TEXT_DIM}">30C Discharge</text>

  <!-- C1 · 220uF (labels offset cleanly right of vertical lead, zero wire overlap) -->
  <line x1="364" y1="136" x2="364" y2="222" stroke="{C_PWR}" stroke-width="1.9"/>
  {cap_v_polarized(364, 227)}
  <line x1="364" y1="232" x2="364" y2="322" stroke="{C_GND}" stroke-width="1.8"/>
  <text x="394" y="220" text-anchor="start" class="mono-sm" fill="{TEXT_PRI}">C1 · 220µF</text>
  <text x="394" y="237" text-anchor="start" class="mono-xs" fill="{TEXT_SEC}">16V Electrolytic</text>
  <text x="394" y="252" text-anchor="start" class="mono-2xs" fill="{TEXT_DIM}">Bulk Decoupling</text>

  <!-- Power GND bus -->
  <line x1="236" y1="322" x2="364" y2="322" stroke="{C_GND}" stroke-width="1.8"/>
  <circle cx="300" cy="322" r="3.2" fill="{C_GND}"/>
  {gnd_symbol(300, 322)}

  <!-- ==================== GLOBAL VBAT+ (3.7V 1S) RED BUS ==================== -->
  <polyline points="236,{vbat_y} {vbat_drop_x},{vbat_y} {vbat_drop_x},{ch4_rail_y}"
            fill="none" stroke="{C_PWR}" stroke-width="2.1"/>
  <circle cx="364" cy="{vbat_y}" r="3.5" fill="{C_PWR}"/>
  {net_badge(546, vbat_y, "VBAT+ (3.7V 1S)", C_PWR)}

  <!-- Branch to Flight Controller 5V (TPS61023 Boost) -->
  <circle cx="{mcu_cx}" cy="{vbat_y}" r="3.5" fill="{C_PWR}"/>
  <line x1="{mcu_cx}" y1="{vbat_y}" x2="{mcu_cx}" y2="{mcu_y0}" stroke="{C_PWR}" stroke-width="2.0"/>
  {net_badge(mcu_cx, 170, "5V (TPS61023)", C_PWR)}
  {pin_dot(mcu_cx, mcu_y0, C_PWR, 3.6)}

  <!-- ==================== 2. FLIGHT CONTROLLER CARD ==================== -->
  <rect x="{mcu_x0}" y="{mcu_y0}" width="{mcu_x1-mcu_x0}" height="{mcu_y1-mcu_y0}" rx="10"
        fill="{CARD_BG}" stroke="{CHIP_BORDER}" stroke-width="1.6"/>
  <text x="{mcu_cx}" y="{mcu_y0+26}" text-anchor="middle" class="sans-md" fill="{TEXT_PRI}">ESP32-S3 SuperMini</text>
  <text x="{mcu_cx}" y="{mcu_y0+43}" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">ESP32-S3FH4R2 · Dual-Core 240MHz · 2MB PSRAM</text>

  <!-- Onboard 3.3V LDO internal box (sits completely above M1 Y=328!) -->
  <rect x="{mcu_x0+44}" y="{mcu_y0+56}" width="240" height="44" rx="5"
        fill="#11161e" stroke="#29303b" stroke-width="1.1"/>
  <text x="{mcu_cx}" y="{mcu_y0+74}" text-anchor="middle" class="mono-xs" fill="{C_3V3}">Onboard 3.3V LDO</text>
  <text x="{mcu_cx}" y="{mcu_y0+90}" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">Boost 5V → 3.3V Rail</text>

  <!-- Motor output pins on MCU right edge (Y = 328, 478, 628, 778) -->
  <text x="{mcu_x1-12}" y="{m_boxes[0]+84+4}" text-anchor="end" class="mono-xs" fill="{C_PWM}">M1 · GPIO 10</text>
  {pin_dot(mcu_x1, m_boxes[0]+84, C_PWM, 3.4)}
  <text x="{mcu_x1-12}" y="{m_boxes[1]+84+4}" text-anchor="end" class="mono-xs" fill="{C_PWM}">M2 · GPIO 6</text>
  {pin_dot(mcu_x1, m_boxes[1]+84, C_PWM, 3.4)}
  <text x="{mcu_x1-12}" y="{m_boxes[2]+84+4}" text-anchor="end" class="mono-xs" fill="{C_PWM}">M3 · GPIO 7</text>
  {pin_dot(mcu_x1, m_boxes[2]+84, C_PWM, 3.4)}
  <text x="{mcu_x1-12}" y="{m_boxes[3]+84+4}" text-anchor="end" class="mono-xs" fill="{C_PWM}">M4 · GPIO 4</text>
  {pin_dot(mcu_x1, m_boxes[3]+84, C_PWM, 3.4)}

  <!-- Clean internal divider between IMU & Camera pin banks (strictly on left/middle below M3) -->
  <line x1="{mcu_x0+14}" y1="654" x2="{mcu_x1-14}" y2="654" stroke="#1d222b" stroke-dasharray="4 4" stroke-width="1"/>
  <text x="{mcu_x0+16}" y="672" text-anchor="start" class="mono-2xs" fill="{TEXT_DIM}">CAMERA PORT (LCD_CAM 8-BIT DVP + SCCB)</text>

  <!-- Free / Unused S3 pins note inside right-lower MCU card (well below M4 Y=778) -->
  <rect x="{mcu_x0+196}" y="846" width="118" height="248" rx="5" fill="#090c11" stroke="#1d222b" stroke-width="1"/>
  <text x="{mcu_x0+255}" y="868" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">KEPT FREE</text>
  <text x="{mcu_x0+255}" y="892" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 0 (BOOT)</text>
  <text x="{mcu_x0+255}" y="914" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 3, 45, 46</text>
  <text x="{mcu_x0+255}" y="936" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 19, 20 USB</text>
  <text x="{mcu_x0+255}" y="958" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 43, 44 TX/RX</text>
  <text x="{mcu_x0+255}" y="980" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 48 RGB LED</text>
  <text x="{mcu_x0+255}" y="1006" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 26–32</text>
  <text x="{mcu_x0+255}" y="1021" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">(Flash / PSRAM)</text>
  <text x="{mcu_x0+255}" y="1048" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 33–38</text>
  <text x="{mcu_x0+255}" y="1070" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">GPIO 41, 42, 47</text>

  <!-- MCU GND at bottom -->
  <text x="{mcu_cx}" y="{mcu_y1-14}" text-anchor="middle" class="mono-xs" fill="{TEXT_SEC}">GND</text>
  {pin_dot(mcu_cx, mcu_y1, C_GND, 3.4)}
  {gnd_symbol(mcu_cx, mcu_y1, C_GND, "")}

  <!-- ==================== 3. MOTOR DRIVERS ==================== -->
  {motors_svg}

  <!-- ==================== 4. 6-AXIS IMU SENSOR ==================== -->
  <rect x="{imu_x0}" y="{imu_y0}" width="{imu_x1-imu_x0}" height="{imu_y1-imu_y0}" rx="8"
        fill="{CARD_BG}" stroke="{CHIP_BORDER}" stroke-width="1.4"/>
  <text x="{(imu_x0+imu_x1)/2}" y="{imu_y0+32}" text-anchor="middle" class="sans-md" fill="{TEXT_PRI}">MPU-6050 IMU</text>
  <text x="{(imu_x0+imu_x1)/2}" y="{imu_y1-28}" text-anchor="middle" class="mono-2xs" fill="{TEXT_DIM}">6-Axis Gyro + Accel (0x68)</text>

  <!-- IMU Pins & Wires -->
  <line x1="516" y1="454" x2="{mcu_x0}" y2="454" stroke="{C_3V3}" stroke-width="1.85"/>
  {pin_dot(516, 454, C_3V3, 3.3)}
  {pin_dot(mcu_x0, 454, C_3V3, 3.3)}
  <text x="506" y="458" text-anchor="end" class="mono-xs" fill="{C_3V3}">VCC</text>
  <text x="{mcu_x0+10}" y="458" text-anchor="start" class="mono-xs" fill="{C_3V3}">3V3</text>
  {net_badge(592, 454, "3.3V LDO", C_3V3)}

  <line x1="516" y1="490" x2="{mcu_x0}" y2="490" stroke="{C_I2C}" stroke-width="1.85"/>
  {pin_dot(516, 490, C_I2C, 3.3)}
  {pin_dot(mcu_x0, 490, C_I2C, 3.3)}
  <text x="506" y="494" text-anchor="end" class="mono-xs" fill="{C_I2C}">SDA</text>
  <text x="{mcu_x0+10}" y="494" text-anchor="start" class="mono-xs" fill="{C_I2C}">GPIO 1 (SDA)</text>
  {net_badge(592, 490, "SDA", C_I2C)}

  <line x1="516" y1="526" x2="{mcu_x0}" y2="526" stroke="{C_I2C}" stroke-width="1.85"/>
  {pin_dot(516, 526, C_I2C, 3.3)}
  {pin_dot(mcu_x0, 526, C_I2C, 3.3)}
  <text x="506" y="530" text-anchor="end" class="mono-xs" fill="{C_I2C}">SCL</text>
  <text x="{mcu_x0+10}" y="530" text-anchor="start" class="mono-xs" fill="{C_I2C}">GPIO 2 (SCL)</text>
  {net_badge(592, 526, "SCL", C_I2C)}

  <!-- IMU GND cleanly inside bottom edge -->
  <text x="{(imu_x0+imu_x1)/2}" y="{imu_y1-8}" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">GND</text>
  {pin_dot((imu_x0+imu_x1)/2, imu_y1, C_GND, 3.0)}
  {gnd_triangle((imu_x0+imu_x1)/2, imu_y1)}

  <!-- ==================== 3.3V RAIL BRANCH TO CAMERA ==================== -->
  <circle cx="{rail_3v3_x}" cy="454" r="3.4" fill="{C_3V3}"/>
  <line x1="{rail_3v3_x}" y1="454" x2="{rail_3v3_x}" y2="{490-5.5}" stroke="{C_3V3}" stroke-width="1.85"/>
  {wire_bridge_v(rail_3v3_x, 490, C_3V3, 5.5)}
  <line x1="{rail_3v3_x}" y1="{490+5.5}" x2="{rail_3v3_x}" y2="{526-5.5}" stroke="{C_3V3}" stroke-width="1.85"/>
  {wire_bridge_v(rail_3v3_x, 526, C_3V3, 5.5)}
  <polyline points="{rail_3v3_x},{526+5.5} {rail_3v3_x},694 516,694" fill="none" stroke="{C_3V3}" stroke-width="1.85"/>
  {pin_dot(516, 694, C_3V3, 3.3)}
  {net_badge(606, 694, "3.3V CAM", C_3V3)}

  <!-- ==================== 5. ONBOARD CAMERA MODULE (OV2640 DVP) ==================== -->
  <rect x="{cam_x0}" y="{cam_y0}" width="{cam_x1-cam_x0}" height="{cam_y1-cam_y0}" rx="8"
        fill="{CARD_BG}" stroke="{CHIP_BORDER}" stroke-width="1.4"/>
  <text x="{(cam_x0+cam_x1)/2}" y="{cam_y0+26}" text-anchor="middle" class="sans-md" fill="{TEXT_PRI}">OV2640 Camera Module</text>
  <text x="{(cam_x0+cam_x1)/2}" y="{cam_y0+43}" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">2MP CMOS · 8-Bit DVP + SCCB · Micro Module</text>

  <!-- Camera 3V3 pin label -->
  <text x="506" y="698" text-anchor="end" class="mono-xs" fill="{C_3V3}">3V3 (DOVDD)</text>

  <!-- Camera Lens Graphic -->
  <g transform="translate(180, 750)">
    <circle cx="0" cy="0" r="36" fill="#090c11" stroke="{C_CAM}" stroke-width="1.4" stroke-opacity="0.7"/>
    <circle cx="0" cy="0" r="24" fill="#0b1220" stroke="#303846" stroke-width="1.2"/>
    <circle cx="0" cy="0" r="12" fill="#091529" stroke="#58a6ff" stroke-width="1.0" stroke-opacity="0.65"/>
    <circle cx="-4" cy="-4" r="3.5" fill="#79c0ff" fill-opacity="0.4"/>
    <text x="0" y="52" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">OV2640 2MP Lens</text>
  </g>

  <!-- Internal LDOs box -->
  <rect x="96" y="822" width="168" height="58" rx="5" fill="#10151d" stroke="#252c38" stroke-width="1.0"/>
  <text x="180" y="840" text-anchor="middle" class="mono-2xs" fill="{C_3V3}">Onboard Core LDOs</text>
  <text x="180" y="855" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">3.3V → 2.8V AVDD</text>
  <text x="180" y="869" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">3.3V → 1.2V DVDD</text>

  <!-- Local Power Decoupling C2 & C3 on Camera 3V3 -->
  <rect x="96" y="892" width="168" height="92" rx="5" fill="#090c11" stroke="#21262d" stroke-width="1.0"/>
  <text x="180" y="909" text-anchor="middle" class="mono-2xs" fill="{C_3V3}">3.3V Local Decoupling</text>
  <line x1="126" y1="918" x2="210" y2="918" stroke="{C_3V3}" stroke-width="1.4"/>
  <line x1="138" y1="918" x2="138" y2="934" stroke="{C_3V3}" stroke-width="1.4"/>
  {cap_v_nonpol(138, 937, "C2", "10µF")}
  <line x1="138" y1="940" x2="138" y2="960" stroke="{C_GND}" stroke-width="1.4"/>
  <line x1="196" y1="918" x2="196" y2="934" stroke="{C_3V3}" stroke-width="1.4"/>
  {cap_v_nonpol(196, 937, "C3", "100nF")}
  <line x1="196" y1="940" x2="196" y2="960" stroke="{C_GND}" stroke-width="1.4"/>
  <line x1="138" y1="960" x2="196" y2="960" stroke="{C_GND}" stroke-width="1.4"/>
  {gnd_triangle(167, 960)}

  <!-- SCCB Pull-ups + Control Straps Box -->
  <rect x="96" y="996" width="168" height="122" rx="5" fill="#090c11" stroke="#21262d" stroke-width="1.0"/>
  <text x="180" y="1014" text-anchor="middle" class="mono-2xs" fill="{C_CAM}">SCCB &amp; Control Pins</text>
  <text x="108" y="1034" class="mono-2xs" fill="{TEXT_SEC}">R9  4.7kΩ : SIOD → 3V3</text>
  <text x="108" y="1050" class="mono-2xs" fill="{TEXT_SEC}">R10 4.7kΩ : SIOC → 3V3</text>
  <line x1="108" y1="1060" x2="252" y2="1060" stroke="#1e242c" stroke-width="1"/>
  <text x="108" y="1076" class="mono-2xs" fill="{TEXT_SEC}">PWDN → GND (Active)</text>
  <text x="108" y="1092" class="mono-2xs" fill="{TEXT_SEC}">RST  → 3V3 (R11 10kΩ)</text>
  <text x="108" y="1107" class="mono-2xs" fill="{TEXT_DIM}">       + C4 100nF → GND</text>

  <!-- Camera GND -->
  <text x="{(cam_x0+cam_x1)/2}" y="{cam_y1-8}" text-anchor="middle" class="mono-2xs" fill="{TEXT_SEC}">GND</text>
  {pin_dot((cam_x0+cam_x1)/2, cam_y1, C_GND, 3.2)}
  {gnd_symbol((cam_x0+cam_x1)/2, cam_y1, C_GND, "")}

  <!-- Camera Signal Wires -->
  <g>{"".join(cam_wires_svg)}</g>
  {dvp_header}

  <!-- ==================== 6. S3 UPGRADE & PIN ALLOCATION NOTES ==================== -->
  <rect x="1124" y="900" width="356" height="248" rx="6" fill="#090c11" stroke="{BOX_BORDER}" stroke-width="1.1"/>
  <text x="1140" y="924" class="mono-sm" fill="{C_PWM}">RETAINED BASELINE (UNCHANGED)</text>
  <text x="1140" y="950" class="mono-xs" fill="{TEXT_PRI}">• Power Input:</text>
  <text x="1152" y="967" class="mono-2xs" fill="{TEXT_SEC}">BT1 1S LiPo (3.7V 30C) + C1 220µF</text>
  <text x="1152" y="983" class="mono-2xs" fill="{TEXT_SEC}">VBAT+ rail + 5V TPS61023 boost to MCU</text>

  <text x="1140" y="1008" class="mono-xs" fill="{TEXT_PRI}">• Motor Drivers (CH M1–M4):</text>
  <text x="1152" y="1025" class="mono-2xs" fill="{C_PWM}">M1: GPIO 10 · M2: GPIO 6 · M3: GPIO 7 · M4: GPIO 4</text>
  <text x="1152" y="1041" class="mono-2xs" fill="{TEXT_SEC}">Q1–Q4 AO3400A/SI2302, D1–D4 1N5819, R1–R8</text>

  <text x="1140" y="1066" class="mono-xs" fill="{TEXT_PRI}">• 6-Axis IMU (MPU-6050 @ 0x68):</text>
  <text x="1152" y="1083" class="mono-2xs" fill="{C_I2C}">VCC ← 3.3V LDO · SCL: GPIO 2 (kept)</text>
  <text x="1152" y="1099" class="mono-2xs" fill="{C_I2C}">SDA: GPIO 1 (moved 0→1; GPIO 0 = S3 BOOT)</text>

  <text x="1140" y="1123" class="mono-2xs" fill="{TEXT_DIM}">All 4 motor PWM &amp; SCL GPIOs sit on S3 edge headers</text>
  <text x="1140" y="1137" class="mono-2xs" fill="{TEXT_DIM}">with zero conflict against the camera DVP bus.</text>

  <rect x="1496" y="900" width="352" height="248" rx="6" fill="#090c11" stroke="{BOX_BORDER}" stroke-width="1.1"/>
  <text x="1512" y="924" class="mono-sm" fill="{C_CAM}">NEW: ESP32-S3 + OV2640 CAMERA</text>
  <text x="1512" y="950" class="mono-xs" fill="{TEXT_PRI}">• Why ESP32-S3 SuperMini:</text>
  <text x="1524" y="967" class="mono-2xs" fill="{TEXT_SEC}">Dual-core 240MHz + 2MB PSRAM (frame buf)</text>
  <text x="1524" y="983" class="mono-2xs" fill="{TEXT_SEC}">Native LCD_CAM 8-bit DVP hardware DMA</text>

  <text x="1512" y="1008" class="mono-xs" fill="{TEXT_PRI}">• Camera Pin Map (14 GPIOs, Conflict-Free):</text>
  <text x="1524" y="1025" class="mono-2xs" fill="{C_CAM}">Edge Header: XCLK=5, PCLK=13, D0–D3=8,9,11,12</text>
  <text x="1524" y="1041" class="mono-2xs" fill="{C_CAM}">Back Pads  : D4–D7=14,15,16,17 · HREF=18 · VSYNC=21</text>
  <text x="1524" y="1057" class="mono-2xs" fill="{C_CAM}">SCCB (I2C1): SIOD=40, SIOC=39 (+4.7kΩ pull-ups)</text>

  <text x="1512" y="1082" class="mono-xs" fill="{TEXT_PRI}">• Power &amp; Signal Isolation:</text>
  <text x="1524" y="1099" class="mono-2xs" fill="{TEXT_SEC}">3.3V fed with C2 10µF + C3 100nF local bypass</text>
  <text x="1524" y="1115" class="mono-2xs" fill="{TEXT_SEC}">Dedicated SCCB I2C1 avoids MPU-6050 I2C0 stall</text>
  <text x="1524" y="1131" class="mono-2xs" fill="{TEXT_DIM}">UART0 (43/44), USB (19/20) &amp; RGB LED (48) untouched</text>

  <!-- ==================== BOTTOM LEGEND & STATUS BAR ==================== -->
  <g transform="translate(64, 1204)">
    <circle cx="0" cy="0" r="4.5" fill="{C_PWR}"/>
    <text x="12" y="4" class="mono-xs" fill="{TEXT_SEC}">VBAT+ (3.7V 1S / 5V Boost)</text>

    <circle cx="222" cy="0" r="4.5" fill="{C_3V3}"/>
    <text x="234" y="4" class="mono-xs" fill="{TEXT_SEC}">3.3V Rail (LDO)</text>

    <circle cx="384" cy="0" r="4.5" fill="{C_PWM}"/>
    <text x="396" y="4" class="mono-xs" fill="{TEXT_SEC}">PWM / Motor Drivers</text>

    <circle cx="570" cy="0" r="4.5" fill="{C_I2C}"/>
    <text x="582" y="4" class="mono-xs" fill="{TEXT_SEC}">I2C0 (MPU-6050)</text>

    <circle cx="728" cy="0" r="4.5" fill="{C_CAM}"/>
    <text x="740" y="4" class="mono-xs" fill="{TEXT_SEC}">Camera (OV2640 DVP + SCCB)</text>

    <circle cx="966" cy="0" r="4.5" fill="{C_GND}"/>
    <text x="978" y="4" class="mono-xs" fill="{TEXT_SEC}">GND</text>
  </g>

  <rect x="0" y="1236" width="{W}" height="44" fill="#080a0e"/>
  <line x1="0" y1="1236" x2="{W}" y2="1236" stroke="#1b2028" stroke-width="1"/>
  <rect x="24" y="1246" width="560" height="24" rx="4" fill="#0d1117" stroke="#21262d"/>
  <text x="36" y="1262" class="mono-xs" fill="{TEXT_SEC}">ESP32-S3FH4R2 (23.5×18mm) · Drop-in upgrade from ESP32-C3 + OV2640 DVP Camera</text>
  <text x="1892" y="1262" text-anchor="end" class="mono-xs" fill="{TEXT_DIM}">20 / 35 GPIOs used · 0 strapping/flash conflicts</text>
</svg>"""
    return svg


def find_edge() -> str:
    for p in EDGE_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Microsoft Edge executable not found")


def main() -> None:
    svg = build_svg()
    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{
    margin: 0;
    padding: 0;
    background: {BG};
    overflow: hidden;
    width: 1920px;
    height: 1280px;
  }}
  svg {{ display: block; }}
</style>
</head>
<body>
{svg}
</body>
</html>"""

    edge = find_edge()
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "circuit2.html"
        html_path.write_text(html, encoding="utf-8")
        cmd = [
            edge,
            "--headless=new",
            "--disable-gpu",
            "--force-device-scale-factor=1",
            "--window-size=1920,1280",
            f"--screenshot={OUT_PNG}",
            html_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"Rendered: {OUT_PNG} ({OUT_PNG.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
