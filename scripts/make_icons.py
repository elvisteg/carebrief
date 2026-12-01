"""Draw the app icons: an orange tile (#C2410C) with a white serif S. Maskable icons keep the letter inside the safe zone."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "site" / "icons"
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
ORANGE, WHITE = (194, 65, 12, 255), (255, 255, 255, 255)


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
    font = ImageFont.truetype(FONT, int(S * letter), index=0)
    l, t, r, b = d.textbbox((0, 0), "S", font=font)
    d.text(((S - (r - l)) / 2 - l, (S - (b - t)) / 2 - t), "S", font=font, fill=WHITE)
    return img.resize((size, size), Image.LANCZOS)


OUT.mkdir(parents=True, exist_ok=True)
icon(192).save(OUT / "icon-192.png")
icon(512).save(OUT / "icon-512.png")
icon(512, maskable=True).save(OUT / "icon-maskable-512.png")
icon(180, rounded=False).save(OUT / "apple-touch-icon.png")  # iOS rounds the corners itself
icon(32).save(OUT / "favicon-32.png")
print(sorted(p.name for p in OUT.iterdir()))
