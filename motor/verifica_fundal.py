"""Doua verificari pe fundal, invatate la Minecraft 1 (10 oct 2026):
1. fundal.png (VectorCraft) fata de o randare PyMuPDF a aceluiasi .ai fara texte: prinde texturi/imagini pe care
   VectorCraft nu le-a desenat. Zonele scoase intentionat (scoate_zone) nu se numara.
2. .ai-ul fata de exportul sablonului (<nume>.jpg langa .ai): prinde .ai-uri care sunt comenzi cu alta asezare.
   Compar imaginile micsorate si estompate, ca textele diferite sa conteze putin.
Folosire: python verifica_fundal.py <folder model> [...]   (scrie si o plansa in C:/Tools/vectorcraft/lucru/<model>/verificare.jpg)"""
import sys, io, json, pathlib
import fitz
import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None


def randare(ai, W, H, fara_text=True):
    doc = fitz.open(ai); pg = doc[0]
    if fara_text:
        pg.add_redact_annot(pg.rect)
        pg.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    k = W / pg.rect.width
    pix = pg.get_pixmap(matrix=fitz.Matrix(k, k))
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB").crop((0, 0, W, H))


def mic(im):
    return np.array(im.convert("RGB").resize((60, 85), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.5))).astype(int)


def verifica(folder):
    folder = pathlib.Path(folder).resolve()
    cfg = json.load(open(folder / "model.json", encoding="utf-8"))
    ai = pathlib.Path(cfg["ai"])
    f = Image.open(folder / "fundal.png").convert("RGB"); W, H = f.size
    R = randare(str(ai), W, H)
    d = np.abs(np.array(f).astype(int) - np.array(R).astype(int)).sum(axis=2) > 60
    for x, y, w, h in cfg.get("scoate_zone", []):
        d[y:y + h, x:x + w] = False
    fundal_dif = d.mean() * 100
    # sablonul exportat: .jpg cu acelasi nume (cu sau fara spatii/cratime)
    cand = [p for p in ai.parent.glob("*.jpg") if p.stem.replace(" ", "").replace("-", "").lower() == ai.stem.replace(" ", "").replace("-", "").lower()]
    asez = None
    if cand:
        J = Image.open(cand[0]).convert("RGB")
        if abs(J.width / J.height - W / H) < 0.03:
            A = randare(str(ai), W, H, fara_text=False)
            asez = float(np.abs(mic(A) - mic(J)).mean())
    lucru = pathlib.Path(r"C:/Tools/vectorcraft/lucru") / folder.name; lucru.mkdir(parents=True, exist_ok=True)
    pl = [f, R] + ([J.resize((W, H))] if cand else [])
    c = Image.new("RGB", (W * len(pl), H), "white")
    for i, im in enumerate(pl):
        c.paste(im, (i * W, 0))
    c.resize((c.width // 3, H // 3)).save(lucru / "verificare.jpg", quality=85)
    return fundal_dif, asez, cand[0].name if cand else None


if __name__ == "__main__":
    for m in sys.argv[1:]:
        try:
            fd, a, j = verifica(m)
            print(f"{pathlib.Path(m).name:16} fundal vs PyMuPDF: {fd:5.2f}% pixeli diferiti | .ai vs sablon {j}: {a if a is None else round(a, 1)}")
        except Exception as e:
            print(f"{pathlib.Path(m).name:16} EROARE {e}")
