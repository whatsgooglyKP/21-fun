#!/usr/bin/env python3
"""Generate PWA / Android icons (original artwork: a '21' badge). Needs Pillow (dev only, not a runtime dep).

Usage: python scripts/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "app" / "static" / "icons"
BG, YEL, PINK = (15, 12, 29), (255, 204, 0), (255, 61, 127)
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
         "/Library/Fonts/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]


def font(px):
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, px)
    return ImageFont.load_default(px)


def draw_icon(size: int, maskable: bool) -> Image.Image:
    S = size * 4  # supersample
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)
    # maskable: keep all art inside the central 80% safe zone; "any": bigger art, rounded corners applied below
    scale = 0.60 if maskable else 0.80
    r = S * scale / 2
    c = S / 2
    d.ellipse([c - r, c - r, c + r, c + r], outline=PINK, width=int(S * 0.035))
    r2 = r - S * 0.05
    d.ellipse([c - r2, c - r2, c + r2, c + r2], fill=(27, 22, 51))
    f = font(int(r * 1.15))
    d.text((c, c - r * 0.02), "21", font=f, fill=YEL, anchor="mm")
    f2 = font(int(r * 0.22))
    d.text((c, c + r * 0.62), "SECONDS", font=f2, fill=(244, 241, 255), anchor="mm")
    img = img.resize((size, size), Image.LANCZOS)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for size in (192, 512):
        draw_icon(size, maskable=False).save(OUT / f"icon-{size}.png", optimize=True)
    draw_icon(512, maskable=True).save(OUT / "maskable-512.png", optimize=True)
    draw_icon(192, maskable=True).save(OUT / "maskable-192.png", optimize=True)
    draw_icon(180, maskable=False).save(OUT / "apple-touch-icon.png", optimize=True)
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
