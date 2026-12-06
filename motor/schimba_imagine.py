"""Schimba imaginea principala a unui model (cea cu personaje) cu alta poza, pastrand tot ce e peste ea:
rame, fulgi, panouri, umbre. Merge pentru modelele unde imaginea sta SUB celelalte elemente din .ai (ex. Frozen 5).
Cum: randez .ai-ul fara texte de doua ori cu PyMuPDF (o data cu imaginea originala, o data cu poza noua pusa in locul ei)
si iau din a doua randare doar pixelii care difera; restul ramane exact fundal.png-ul aprobat.
Fisierul .ai doar se citeste (se lucreaza pe o copie in memorie).

Folosire: python schimba_imagine.py <folder model> <xref imagine> <poza noua> <iesire.png> [--fx 0.5] [--fy 0.35] [--sus 0] [--jos 480] [--sterge xref,xref]  (--sterge: alte imagini de scos, ex. personaje decupate peste fundal)
  --fx/--fy: punctul din poza noua care trebuie sa ramana la vedere (0..1), de obicei fetele personajelor
  --sus/--jos: zona din pagina (in puncte .ai) in care poza trebuie sa se vada intreaga; sub ea poza continua cat are,
               apoi se oglindeste (acolo e acoperita de panou, se vede doar pe margini)."""
import sys, io, json, pathlib
import fitz
import numpy as np
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = None


def arg(n, implicit):
    return type(implicit)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else implicit


def randare(ai, W, H, xref=None, poza=None, sterge=()):
    doc = fitz.open(ai); pg = doc[0]  # doar in memorie, nu se salveaza niciodata
    for x in sterge:
        pg.delete_image(x)
    pg.add_redact_annot(pg.rect)
    pg.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    if poza is not None:
        b = io.BytesIO(); poza.save(b, "JPEG", quality=93); pg.replace_image(xref, stream=b.getvalue())
    k = W / pg.rect.width
    pix = pg.get_pixmap(matrix=fitz.Matrix(k, k))
    return np.array(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))[:H].astype(int)


def compune(ai, xref, poza, fx, fy, sus, jos):
    """Face o imagine cu marimea celei originale, in care poza noua acopera zona [sus, jos] cu punctul (fx, fy) la vedere."""
    src = fitz.open(ai); pg = src[0]
    bb = [i["bbox"] for i in pg.get_image_info(xrefs=True) if i["xref"] == xref][0]
    info = src.extract_image(xref); cw, ch = info["width"], info["height"]
    s_pt = cw / (bb[2] - bb[0])  # pixeli de imagine pe punct
    zx0, zx1 = max(bb[0], 0) , min(bb[2], pg.rect.width)
    zw, zh = (zx1 - zx0) * s_pt, (jos - sus) * s_pt
    p = Image.open(poza).convert("RGB")
    s = max(zw / p.width, zh / p.height)
    p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
    # pozitia: punctul (fx, fy) cat mai aproape de centrul zonei, fara sa lase gol in zona
    ox = (zx0 - bb[0]) * s_pt + zw / 2 - fx * p.width
    oy = (sus - bb[1]) * s_pt + zh * 0.45 - fy * p.height
    ox = min((zx0 - bb[0]) * s_pt, max(ox, (zx0 - bb[0]) * s_pt + zw - p.width))
    oy = min((sus - bb[1]) * s_pt, max(oy, (sus - bb[1]) * s_pt + zh - p.height))
    # sub poza: oglinda ei, ca marginile de sub panou sa nu ramana goale
    lung = Image.new("RGB", (p.width, p.height * 3))
    lung.paste(ImageOps.flip(p), (0, 0)); lung.paste(p, (0, p.height)); lung.paste(ImageOps.flip(p), (0, 2 * p.height))
    can = Image.new("RGB", (cw, ch))
    can.paste(lung, (round(ox), round(oy - p.height)))
    return can


if __name__ == "__main__":
    folder, xref, poza, iesire = pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
    cfg = json.load(open(folder / "model.json", encoding="utf-8"))
    fundal = np.array(Image.open(folder / "fundal.png").convert("RGB")).astype(int)
    H, W = fundal.shape[:2]
    noua = compune(cfg["ai"], xref, poza, arg("--fx", 0.5), arg("--fy", 0.35), arg("--sus", 0.0), arg("--jos", 480.0))
    A = randare(cfg["ai"], W, H)
    sterge = [int(v) for v in sys.argv[sys.argv.index("--sterge") + 1].split(",")] if "--sterge" in sys.argv else []
    B = randare(cfg["ai"], W, H, xref, noua, sterge)
    masca = np.abs(A - B).sum(axis=2) > 6
    rez = fundal.copy(); rez[masca] = B[masca]
    Image.fromarray(rez.astype(np.uint8)).save(iesire)
    print(iesire, f"pixeli schimbati: {masca.mean() * 100:.1f}%")
