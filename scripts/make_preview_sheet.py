"""Make small JPG previews and a 3x3 contact sheet from the final renders.
Run: python scripts/make_preview_sheet.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERS = os.path.join(ROOT, "renders")
PREVIEW = os.path.join(RENDERS, "preview")
os.makedirs(PREVIEW, exist_ok=True)

NAMES = ["ortho_front", "ortho_rear", "ortho_left", "ortho_right", "ortho_top",
         "ortho_bottom", "dimensioned_top", "presentation_exploded", "presentation_assembled",
         "onboard_camera_detail"]
for n in NAMES:
    im = Image.open(os.path.join(RENDERS, n + ".png")).convert("RGB")
    im.thumbnail((1200, 950), Image.LANCZOS)
    im.save(os.path.join(PREVIEW, n + ".jpg"), quality=88)
    print("PREVIEW", n, im.size)

TILE_W, TILE_H, LABEL_H, COLS, ROWS = 500, 393, 26, 3, 3
sheet = Image.new("RGB", (TILE_W * COLS, (TILE_H + LABEL_H) * ROWS), (24, 26, 30))
draw = ImageDraw.Draw(sheet)
for i, n in enumerate(NAMES[:9]):
    im = Image.open(os.path.join(PREVIEW, n + ".jpg")).convert("RGB")
    im.thumbnail((TILE_W, TILE_H), Image.LANCZOS)
    col, row = i % COLS, i // COLS
    x = col * TILE_W + (TILE_W - im.width) // 2
    y = row * (TILE_H + LABEL_H) + LABEL_H + (TILE_H - im.height) // 2
    sheet.paste(im, (x, y))
    draw.text((col * TILE_W + 10, row * (TILE_H + LABEL_H) + 6), n, fill=(235, 235, 235))
out = os.path.join(PREVIEW, "contact_sheet.jpg")
sheet.save(out, quality=88)
print("CONTACT_SHEET", out, sheet.size)
