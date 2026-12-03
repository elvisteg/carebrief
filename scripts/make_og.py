"""Make the link-preview image (1200x630) shown when someone shares sanivius.com."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
BG, INK, MUTED, ACCENT = "#F7F6F2", "#1D2129", "#5B6270", "#C2410C"
serif = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
inter = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 14], fill=ACCENT)
d.rounded_rectangle([80, 98, 122, 140], 8, fill=ACCENT)
d.text((140, 82), "Sanivius", font=ImageFont.truetype(serif, 64), fill=INK)
d.text((80, 200), "Health threats near you,", font=ImageFont.truetype(serif, 66), fill=INK)
d.text((80, 282), "checked against official sources.", font=ImageFont.truetype(serif, 66), fill=INK)
f = ImageFont.truetype(inter.format("Medium"), 30)
d.text((80, 400), "Outbreaks · Recalls · Drug shortages · Hospital closures", font=f, fill=MUTED)
d.text((80, 444), "Weather · Scams · Community safety — by state, county and city", font=f, fill=MUTED)
pf = ImageFont.truetype(inter.format("SemiBold"), 30)
tw = d.textlength("sanivius.com", font=pf)
d.rounded_rectangle([80, 520, 80 + tw + 64, 580], 30, fill=INK)
d.text((112, 532), "sanivius.com", font=pf, fill=BG)
d.text((80 + tw + 100, 535), "Free · No ads · Daily email briefing", font=ImageFont.truetype(inter.format("Regular"), 28), fill=MUTED)
im.save("site/icons/og.png", optimize=True)
print("saved site/icons/og.png")
