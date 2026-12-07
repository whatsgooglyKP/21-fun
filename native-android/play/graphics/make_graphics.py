"""Regenerate the Play Store icon (512x512) and feature graphic (1024x500) from the web app's assets.
Run with the web app's venv (needs Pillow): venv/bin/python native-android/play/graphics/make_graphics.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLK = "/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf"
REG = "/usr/share/fonts/truetype/sand-box/google/Roboto/Roboto-VariableFont_wdth,wght.ttf"


def roboto(size, weight=400):
    f = ImageFont.truetype(REG, size)
    f.set_variation_by_axes([weight, 100])  # axes: Weight, Width
    return f


Image.open(ROOT / "app/static/icons/icon-512.png").convert("RGBA").save(HERE / "icon-512.png")

W, H = 1024, 500
im = Image.new("RGB", (W, H), (15, 12, 29))
d = ImageDraw.Draw(im)
for r in range(260, 0, -4):
    a = int(40 * (1 - r / 260))
    d.ellipse((W - 330 - r, H // 2 - r, W - 330 + r, H // 2 + r), fill=(15 + a * 2, 12, 29 + a // 3))
f = ImageFont.truetype(BLK, 120)
x, y = 60, 110
for txt, col in (("..", (255, 204, 0)), ("2-1", (242, 47, 70)), (" fun", (255, 255, 255))):
    d.text((x, y), txt, font=f, fill=col)
    x += d.textlength(txt, font=f)
f2 = roboto(40, 700)
d.text((64, 270), "21 seconds. One line.", font=f2, fill=(244, 241, 255))
d.text((64, 320), "Your best impression.", font=f2, fill=(244, 241, 255))
d.text((64, 430), "Parody. Not affiliated with or endorsed by anyone named.", font=roboto(22, 500), fill=(165, 159, 196))
cx, cy = 690, 120
d.rounded_rectangle((cx, cy, cx + 290, cy + 260), 24, fill=(27, 22, 51), outline=(47, 40, 80), width=2)
d.rounded_rectangle((cx + 60, cy + 28, cx + 230, cy + 72), 22, fill=(242, 47, 70))
fp = ImageFont.truetype(BLK, 22)
t = "Your pick"
d.text((cx + 145 - d.textlength(t, font=fp) / 2, cy + 36), t, font=fp, fill=(255, 255, 255))
fq = roboto(24, 600)
for i, (line, col) in enumerate((("\u201CFour score and", (255, 204, 0)), ("seven years ago", (255, 204, 0)),
                                 ("our fathers...\u201D", (200, 196, 220)))):
    d.text((cx + 145 - d.textlength(line, font=fq) / 2, cy + 100 + i * 36), line, font=fq, fill=col)
d.rounded_rectangle((cx + 20, cy + 222, cx + 270, cy + 232), 5, fill=(47, 40, 80))
d.rounded_rectangle((cx + 20, cy + 222, cx + 150, cy + 232), 5, fill=(242, 47, 70))
im.save(HERE / "feature-graphic-1024x500.png")
print("wrote icon-512.png and feature-graphic-1024x500.png")
