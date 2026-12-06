"""Varianta de model in care un personaj decupat (PNG transparent) e inlocuit cu altul (Frozen 3, Spiderman 1, Minnie 1, Printese 3...).
1. Fundalul fara personaj: .ai randat cu PyMuPDF fara imaginea lui (xref sters doar in memorie) si fara texte; din randare
   se ia doar zona personajului vechi, restul ramane fundal.png aprobat.
2. Imaginea noua (PNG transparent sau pe alb) se pune in zona data, lipita jos (picioarele pe aceeasi linie) si aliniata
   la stanga / centru / dreapta, cat de mare incape.
Folosire: python varianta_decupaj.py <model> <iesire.png> --scoate <xref>[,<xref>...] --zona x0,y0,x1,y1 --img <png> [--aliniere st|mij|dr]
          [--zona ... --img ... ] (se pot da mai multe perechi zona/img pentru mai multe personaje)"""
import sys, io, json, pathlib
import numpy as np
import fitz
from PIL import Image
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None
MOD = pathlib.Path(__file__).parent.parent / "modele"


def decupeaza(im):
    if im.mode in ("RGBA", "LA", "P") and np.array(im.convert("RGBA"))[:, :, 3].min() < 250:
        return im.convert("RGBA")
    a = np.array(im.convert("RGB")).astype(int)
    lab, _ = nd.label(a.min(axis=2) > 235)
    marg = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    alfa = (1 - nd.gaussian_filter(np.isin(lab, list(marg)).astype(float), 0.8)) * 255
    return Image.fromarray(np.dstack([a, alfa]).astype(np.uint8), "RGBA")


def fara_personaj(model, xrefs):
    cfg = json.load(open(MOD / model / "model.json", encoding="utf-8"))
    f = np.array(Image.open(MOD / model / "fundal.png").convert("RGB"))
    H, W = f.shape[:2]
    doc = fitz.open(cfg["ai"]); pg = doc[0]
    info = {i["xref"]: i["bbox"] for i in pg.get_image_info(xrefs=True)}
    k = W / pg.rect.width
    zone = []
    for x in xrefs:
        x0, y0, x1, y1 = info[x]
        zone.append([max(0, round(x0 * k) - 6), max(0, round(y0 * k) - 6), min(W, round(x1 * k) + 6), min(H, round(y1 * k) + 6)])
        pg.delete_image(x)
    pg.add_redact_annot(pg.rect)
    pg.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    pix = pg.get_pixmap(matrix=fitz.Matrix(k, k))
    R = np.array(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))[:H, :W]
    # doar unde personajul vechi chiar se vedea (fundal.png difera de randarea fara el); restul zonei ramane neatins,
    # ca sa nu apara texte din .ai care la noi sunt deja scoase
    for x0, y0, x1, y1 in zone:
        a, b = f[y0:y1, x0:x1].astype(int), R[y0:y1, x0:x1].astype(int)
        m = nd.binary_dilation(np.abs(a - b).sum(axis=2) > 40, iterations=2)
        m = nd.binary_opening(m, iterations=6)
        m = nd.binary_dilation(m, iterations=3)
        # nu in cutiile textelor modelului (acolo .ai-ul are texte desenate, scoase la noi)
        for c in cfg["campuri"]:
            b = c["cutie"]
            cx0, cy0, cx1, cy1 = b["x"] - x0 - 10, b["y"] - y0 - 10, b["x"] + b["w"] - x0 + 10, b["y"] + b["h"] - y0 + 10
            m[max(0, cy0):max(0, cy1), max(0, cx0):max(0, cx1)] = False
        f[y0:y1, x0:x1][m] = R[y0:y1, x0:x1][m]
    return Image.fromarray(f)


def pune(f, img, zona, aliniere):
    p = decupeaza(Image.open(img))
    p = p.crop(p.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
    x0, y0, x1, y1 = zona
    k = min((x1 - x0) / p.width, (y1 - y0) / p.height)
    p = p.resize((round(p.width * k), round(p.height * k)), Image.LANCZOS)
    x = x0 if aliniere.startswith("st") else (x1 - p.width if aliniere.startswith("dr") else (x0 + x1 - p.width) // 2)
    y = y0 if aliniere.endswith("sus") else y1 - p.height  # st-sus / dr-sus / mij-sus: lipita sus (personaj mare taiat jos)
    f.paste(p, (x, y), p)


if __name__ == "__main__":
    a = sys.argv
    model, iesire = a[1], a[2]
    xrefs = [int(v) for v in a[a.index("--scoate") + 1].split(",")]
    f = fara_personaj(model, xrefs)
    zone = [i for i, v in enumerate(a) if v == "--zona"]
    for i in zone:
        zona = [int(v) for v in a[i + 1].split(",")]
        img = a[a.index("--img", i) + 1]
        rest = a[i + 2:]
        al = rest[rest.index("--aliniere") + 1] if "--aliniere" in rest and (rest.index("--aliniere") < (rest.index("--zona") if "--zona" in rest else 99)) else "mij"
        pune(f, img, zona, al)
    f.save(iesire)
    print(iesire)
