"""Plansa de variante: python plansa.py <model> <iesire.jpg> "Titlu|cale_png" ...  (prima e de obicei teste/c1_ca_originalul.png)"""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFont
model, out = sys.argv[1], sys.argv[2]
v = [a.split("|", 1) for a in sys.argv[3:]]
ims = [Image.open(p).convert("RGB") for _, p in v]
W, H = ims[0].size
lat = W > H
w, h = (842, 596) if lat else (596, 842)
cols = 2 if lat else 3
rows = (len(v) + cols - 1) // cols
c = Image.new("RGB", (cols * (w + 16), rows * (h + 50)), "white")
d = ImageDraw.Draw(c); f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24)
for i, ((t, _), im) in enumerate(zip(v, ims)):
    x, y = (i % cols) * (w + 16), (i // cols) * (h + 50)
    c.paste(im.resize((w, h), Image.LANCZOS), (x, y + 40)); d.text((x + 4, y + 8), f"{i + 1}. {t}", fill="black", font=f)
c.save(out, quality=86)
print(out)
