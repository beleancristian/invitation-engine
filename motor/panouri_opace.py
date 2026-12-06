"""Face mai opace panourile semitransparente de sub text (Cristian, Fortnite 1, 10 oct 2026: „zonele albe transparente din
spatele scrisului sa fie mai mate si mai albe... nu se poate citi textul bine”).
Cum: randez .ai-ul fara texte de doua ori, cu imaginea de fundal (xref) inlocuita o data cu negru si o data cu alb.
Din cele doua aflu, pentru fiecare pixel, cat de opac e stratul de deasupra pozei (alfa) si ce culoare are.
Panourile sunt formele mari, deschise si semitransparente (umplute pana la conturul convex). Peste fundalul deja
curat (cel aprobat sau o varianta cu alta poza) pun inca un strat de aceeasi culoare, pana la opacitatea dorita.
Folosire: python panouri_opace.py <model> <xref> <fundal.png> [<fundal2.png> ...] [--factor 1.8] [--max 0.92] [--pana-la y]
          (fisierele se rescriu; masca se salveaza in C:/Tools/vectorcraft/lucru/<model>/panou_alfa.npz)"""
import sys, io, json, pathlib
import numpy as np
import fitz
from PIL import Image

MOD = pathlib.Path(__file__).parent.parent / "modele"


def arg(n, implicit):
    return float(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else implicit


def randare(ai, W, H, xref, culoare):
    doc = fitz.open(ai); pg = doc[0]
    pg.add_redact_annot(pg.rect)
    pg.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    info = doc.extract_image(xref)
    b = io.BytesIO(); Image.new("RGB", (info["width"], info["height"]), culoare).save(b, "PNG")
    pg.replace_image(xref, stream=b.getvalue())
    k = W / pg.rect.width
    pix = pg.get_pixmap(matrix=fitz.Matrix(k, k))
    return np.array(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))[:H, :W].astype(float)


model, xref = sys.argv[1], int(sys.argv[2])
fisiere = [a for a in sys.argv[3:] if a.endswith(".png")]
factor, amax = arg("--factor", 1.8), arg("--max", 0.92)
cfg = json.load(open(MOD / model / "model.json", encoding="utf-8"))
W, H = Image.open(fisiere[0]).size
A = randare(cfg["ai"], W, H, xref, "black")
B = randare(cfg["ai"], W, H, xref, "white")
alfa = np.clip(1 - (B - A).mean(axis=2) / 255, 0, 1)            # cat acopera stratul de deasupra pozei
culoare = np.where(alfa[..., None] > 0.02, A / np.maximum(alfa[..., None], 1e-3), 0)
from scipy import ndimage as nd
brut = (alfa > 0.05) & (alfa < 0.85) & (culoare.mean(axis=2) > 170)   # straturi semitransparente si deschise
panou = nd.binary_fill_holes(nd.binary_closing(brut, iterations=8))
panou = nd.binary_opening(panou, iterations=12)                       # doar panourile mari, fara umbrele textelor
# panourile sunt forme simple (dreptunghi, banda inclinata): umplu fiecare pana la conturul ei convex
import cv2
lab0, n0 = nd.label(panou); plin = np.zeros_like(panou)
for i in range(1, n0 + 1):
    ys, xs = np.where(lab0 == i)
    h = cv2.convexHull(np.c_[xs, ys].astype(np.int32))
    m = np.zeros(panou.shape, np.uint8); cv2.fillConvexPoly(m, h, 1); plin |= m.astype(bool)
panou = plin & (alfa < 0.97)
# --pana-la y: panoul care se termina deasupra lui y se lungeste in jos pana la y (ex. confirmarea adaugata sub panou)
if "--pana-la" in sys.argv:
    yj = int(sys.argv[sys.argv.index("--pana-la") + 1])
    lab1, n1 = nd.label(panou)
    for i in range(1, n1 + 1):
        ys, xs = np.where(lab1 == i)
        if ys.max() < yj and yj - ys.max() < 120:
            rand = panou[ys.max() - 2]
            panou[ys.max() - 2:yj, :] |= rand[None, :]
# fiecare panou primeste o singura culoare si o singura opacitate (umbrele vechi din el dispar; textul nou are umbra lui)
# peste fundalul deja curat pun inca un strat de aceeasi culoare, cat sa ajunga la opacitatea dorita
lab, n = nd.label(panou)
strat = np.zeros(panou.shape); c_const = np.zeros(culoare.shape)
for i in range(1, n + 1):
    m = lab == i; ok = m & brut
    a = float(np.median(alfa[ok])) if ok.any() else 0.3
    m = m | False
    c_const[m] = np.median(culoare[ok], axis=0) if ok.any() else 255
    tinta = min(a * factor, amax)
    strat[m] = max(0.0, (tinta - a) / (1 - a))
L = pathlib.Path("C:/Tools/vectorcraft/lucru") / model; L.mkdir(parents=True, exist_ok=True)
np.savez_compressed(L / "panou_alfa.npz", alfa=alfa.astype(np.float16))
for fis in fisiere:
    f = np.array(Image.open(fis).convert("RGB")).astype(float)
    out = f * (1 - strat[..., None]) + c_const * strat[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(fis)
    print(fis, "panouri: %.1f%% din pagina" % (panou.mean() * 100))
