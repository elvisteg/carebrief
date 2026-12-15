"""Draw the app icons: a brand-blue tile with a white Public Sans S and a light-blue status light. Maskable icons keep the mark inside the safe zone."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "site" / "icons"
FONT = str(Path(__file__).resolve().parent / "fonts" / "public-sans-latin-800-normal.woff")
ORANGE, WHITE, TEAL = (31, 95, 204, 255), (255, 255, 255, 255), (142, 197, 255, 255)  # ORANGE kept as the tile name; now brand blue


def icon(size, maskable=False, rounded=True):
    scale = 4
    S = size * scale
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskable or not rounded:
        d.rectangle([0, 0, S, S], fill=ORANGE)
    else:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=ORANGE)
    letter = 0.56 if maskable else 0.72
    font = ImageFont.truetype(FONT, int(S * letter))
    l, t, r, b = d.textbbox((0, 0), "S", font=font)
    d.text(((S - (r - l)) / 2 - l, (S - (b - t)) / 2 - t), "S", font=font, fill=WHITE)
    rr = S * (0.075 if maskable else 0.09); cx = S * (0.70 if maskable else 0.79); cy = S * (0.30 if maskable else 0.21)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=TEAL)
    return img.resize((size, size), Image.LANCZOS)


OUT.mkdir(parents=True, exist_ok=True)
icon(192).save(OUT / "icon-192.png")
icon(512).save(OUT / "icon-512.png")
icon(512, maskable=True).save(OUT / "icon-maskable-512.png")
icon(180, rounded=False).save(OUT / "apple-touch-icon.png")  # iOS rounds the corners itself
icon(32).save(OUT / "favicon-32.png")
print(sorted(p.name for p in OUT.iterdir()))
