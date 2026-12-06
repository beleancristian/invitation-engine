"""Pentru lucru, nu pentru Cristian: originalul (privat), fundalul si poza publica unul langa altul + lista textelor.
Scrie in C:\\Tools\\vectorcraft\\out\\vezi_<model>.png (in afara Drive-ului: originalul poate avea datele unei comenzi)."""
import sys, json, pathlib
from PIL import Image

folder = pathlib.Path(sys.argv[1]).resolve()
priv = pathlib.Path(r"C:/Tools/vectorcraft/lucru") / folder.name
o = Image.open(priv / "original.png").convert("RGB"); f = Image.open(folder / "fundal.png").convert("RGB")
ims = [o, f]
if (folder / "public.jpg").exists():
    p = Image.open(folder / "public.jpg").convert("RGB"); p.thumbnail((o.width, o.height)); ims.append(p)
W = sum(i.width for i in ims) + 20 * (len(ims) - 1); H = max(i.height for i in ims)
im = Image.new("RGB", (W, H), "white"); x = 0
for i in ims:
    im.paste(i, (x, 0)); x += i.width + 20
im.thumbnail((2400, 1200)); im.save(rf"C:/Tools/vectorcraft/out/vezi_{folder.name}.png")
inv = json.load(open(priv / "inventar.json", encoding="utf-8"))
for t in inv["texte"]:
    print(t["nr"], repr(t["text"])[:50], t["font"], t["stil"], t["marime_px"], t["culoare"], t["cutie_px"], "rot", t["rotatie"], t["aliniere"])
for fo in inv["fonturi"]:
    print("font:", fo)
