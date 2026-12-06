"""Comparatiile pentru Cristian: originalul langa rezultat (intreg si pe zone, marit 2x) si toate cazurile pe o plansa.
Folosire: python comparatii.py <folder model>  -> <model>/comparatii/"""
import sys, json, pathlib
from PIL import Image, ImageDraw, ImageFont
import randeaza as R

F30 = ImageFont.truetype(r"C:/Windows/Fonts/segoeuib.ttf", 30)
F22 = ImageFont.truetype(r"C:/Windows/Fonts/segoeui.ttf", 22)


def comparatii(folder):
    folder = pathlib.Path(folder).resolve()
    cfg = json.load(open(folder / "model.json", encoding="utf-8"))
    C = folder / "comparatii"; C.mkdir(exist_ok=True)
    n = Image.open(folder / "teste" / "c1_ca_originalul.png").convert("RGB")
    # originalul aratat = poza publica a produsului de pe site, nu exportul din .ai (acela poate avea datele unei comenzi reale)
    pub = folder / "public.jpg"
    if not pub.exists():
        raise SystemExit(f"{folder.name}: lipseste public.jpg (poza produsului de pe site)")
    o = Image.open(pub).convert("RGB")
    # poza de pe site e o macheta (cardul pe fond alb, cu umbra): decupez cardul
    import numpy as np
    a = np.array(o).astype(int); ne = np.abs(a - 255).max(axis=2) > 10
    rows = np.nonzero(ne.mean(axis=1) > 0.5)[0]; cols = np.nonzero(ne.mean(axis=0) > 0.3)[0]
    if len(rows) and len(cols):
        x0, x1, y0 = cols.min(), cols.max() + 1, rows.min()
        h = round((x1 - x0) * n.height / n.width)  # inaltimea din proportia cardului (umbra de dedesubt nu conteaza)
        o = o.crop((x0, y0, x1, y0 + h))
    o = o.resize(n.size, Image.LANCZOS)
    vert = o.height >= o.width
    if vert:
        im = Image.new("RGB", (o.width * 2 + 30, o.height + 60), "white"); d = ImageDraw.Draw(im)
        d.text((10, 12), "Originalul tău", fill=(30, 30, 30), font=F30); d.text((o.width + 40, 12), "Sistemul nou", fill=(30, 30, 30), font=F30)
        im.paste(o, (0, 60)); im.paste(n, (o.width + 30, 60))
    else:
        im = Image.new("RGB", (o.width, o.height * 2 + 120), "white"); d = ImageDraw.Draw(im)
        d.text((10, 12), "Originalul tău", fill=(30, 30, 30), font=F30); im.paste(o, (0, 60))
        d.text((10, o.height + 72), "Sistemul nou", fill=(30, 30, 30), font=F30); im.paste(n, (0, o.height + 120))
    im.save(C / "intreg_original_vs_nou.jpg", quality=92)
    # zone marite: fiecare grup de campuri, din cutiile lor
    zone = cfg.get("zone_comparatie") or [[F["id"], F["cutie"]] for F in cfg["campuri"] if not F.get("doar_daca")]
    rows = []
    for lab, B in zone:
        b = (max(0, B["x"] - 30), max(0, B["y"] - 30), min(o.width, B["x"] + B["w"] + 30), min(o.height, B["y"] + B["h"] + 30))
        sc = 2 if (b[2] - b[0]) < 900 else 1
        a = o.crop(b).resize(((b[2] - b[0]) * sc, (b[3] - b[1]) * sc)); c = n.crop(b).resize(a.size); rows.append((lab, a, c))
    W = max(a.width * 2 + 30 for _, a, _ in rows); H = sum(a.height + 50 for _, a, _ in rows)
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); y = 0
    for lab, a, c in rows:
        d.text((10, y + 8), f"{lab}: stânga originalul, dreapta sistemul nou", fill=(30, 30, 30), font=F30)
        im.paste(a, (0, y + 50)); im.paste(c, (a.width + 30, y + 50)); y += a.height + 50
    im.save(C / "zone_marite.jpg", quality=92)
    # toate cazurile
    ks = [k for k, _ in R.CAZURI if (folder / "teste" / f"{k}.png").exists()]
    tw = 596 if vert else 842; th = int(tw * o.height / o.width)
    cols = 4 if vert else 3; rws = (len(ks) + cols - 1) // cols
    im = Image.new("RGB", (cols * (tw + 20), rws * (th + 48)), "white"); d = ImageDraw.Draw(im)
    for i, k in enumerate(ks):
        x = (i % cols) * (tw + 20); y = (i // cols) * (th + 48)
        d.text((x + 6, y + 10), k, fill=(30, 30, 30), font=F22); im.paste(Image.open(folder / "teste" / f"{k}.png").convert("RGB").resize((tw, th)), (x, y + 44))
    im.save(C / "toate_cazurile.jpg", quality=90)
    print("comparatii scrise in", C)


if __name__ == "__main__":
    comparatii(sys.argv[1])
