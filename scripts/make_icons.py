#!/usr/bin/env python3
"""Generate PWA / Android icons (original artwork: a '..2-1 fun' countdown badge).

Needs Pillow (dev only, not a runtime dep).

Usage: python scripts/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app" / "static" / "icons"
ANDROID_RES = ROOT / "android" / "app" / "src" / "main" / "res"
STORE_ICON = ROOT / "android" / "store_icon.png"

BG = (15, 12, 29)          # #0f0c1d
INNER = (27, 22, 51)       # #1b1633
RED = (242, 47, 70)        # #F22F46
YEL = (255, 204, 0)        # #ffcc00 accent
WHITE = (255, 255, 255)

FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def font(px):
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, px)
    return ImageFont.load_default(px)


def draw_icon(size: int, maskable: bool) -> Image.Image:
    S = size * 4  # supersample
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)
    # maskable: keep all art inside the central ~80% safe zone
    scale = 0.60 if maskable else 0.80
    r = S * scale / 2
    c = S / 2
    d.ellipse([c - r, c - r, c + r, c + r], outline=RED, width=max(2, int(S * 0.035)))
    r2 = r - S * 0.05
    d.ellipse([c - r2, c - r2, c + r2, c + r2], fill=INNER)

    # Two yellow countdown pips standing in for the leading ".."
    pip = max(4, int(r * 0.10))
    gap = int(r * 0.28)
    pip_y = c - r * 0.42
    for dx in (-gap / 2, gap / 2):
        x = c + dx
        d.ellipse([x - pip, pip_y - pip, x + pip, pip_y + pip], fill=YEL)

    f = font(int(r * 0.95))
    d.text((c, c + r * 0.02), "2-1", font=f, fill=WHITE, anchor="mm")
    f2 = font(int(r * 0.22))
    d.text((c, c + r * 0.58), "FUN", font=f2, fill=YEL, anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


def write_pwa():
    OUT.mkdir(parents=True, exist_ok=True)
    for size in (192, 512):
        draw_icon(size, maskable=False).save(OUT / f"icon-{size}.png", optimize=True)
    draw_icon(512, maskable=True).save(OUT / "maskable-512.png", optimize=True)
    draw_icon(192, maskable=True).save(OUT / "maskable-192.png", optimize=True)
    draw_icon(180, maskable=False).save(OUT / "apple-touch-icon.png", optimize=True)
    print("wrote PWA icons", sorted(p.name for p in OUT.iterdir()))


def write_android():
    if not ANDROID_RES.exists():
        return
    launcher = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    maskable = {"mdpi": 82, "hdpi": 123, "xhdpi": 164, "xxhdpi": 246, "xxxhdpi": 328}
    splash = {"mdpi": 300, "hdpi": 450, "xhdpi": 600, "xxhdpi": 900, "xxxhdpi": 1200}
    for dens, size in launcher.items():
        dest = ANDROID_RES / f"mipmap-{dens}"
        dest.mkdir(parents=True, exist_ok=True)
        draw_icon(size, maskable=False).convert("RGBA").save(dest / "ic_launcher.png", optimize=True)
    for dens, size in maskable.items():
        dest = ANDROID_RES / f"mipmap-{dens}"
        dest.mkdir(parents=True, exist_ok=True)
        draw_icon(size, maskable=True).convert("RGBA").save(dest / "ic_maskable.png", optimize=True)
    badge = draw_icon(512, maskable=False).convert("RGBA")
    for dens, size in splash.items():
        dest = ANDROID_RES / f"drawable-{dens}"
        dest.mkdir(parents=True, exist_ok=True)
        canvas = Image.new("RGBA", (size, size), BG + (255,))
        # Center a ~56% badge, similar proportion to the previous splash.
        side = max(1, int(size * 0.56))
        icon = badge.resize((side, side), Image.LANCZOS)
        xy = ((size - side) // 2, (size - side) // 2)
        canvas.paste(icon, xy, icon)
        canvas.save(dest / "splash.png", optimize=True)
    STORE_ICON.parent.mkdir(parents=True, exist_ok=True)
    draw_icon(512, maskable=False).convert("RGBA").save(STORE_ICON, optimize=True)
    print("wrote Android launcher, maskable, splash, and store icons")


def main():
    write_pwa()
    write_android()


if __name__ == "__main__":
    main()
