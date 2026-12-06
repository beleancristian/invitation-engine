"""Face plin un font cu litere goale (doar contur), ex. Legothick (fontul Lego din Lego 1).
In Legothick fiecare litera e desenata ca o banda rotunjita in jurul literei: conturul exterior (adancime 0) e banda,
conturul interior (1) e forma reala a literei, iar golurile (ochiul lui A) sunt la adancimea 2.
Litera plina = contururile de adancime 1 si 2 (forma literei, cu golurile ei). Semnele fara banda raman cum sunt.
Folosire: python font_plin.py <intrare.ttf> <iesire.ttf> "<Nume familie>" """
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.reverseContourPen import ReverseContourPen
import numpy as np


class Path:
    """poligon simplu (punctele de control ale conturului), test punct-in-poligon prin raza"""
    def __init__(self, pts): self.p = pts

    def contains_point(self, q):
        x, y = q; p = self.p; n = len(p); ins = False; j = n - 1
        for i in range(n):
            xi, yi = p[i]; xj, yj = p[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
                ins = not ins
            j = i
        return ins

src, dst, fam = sys.argv[1:4]
f = TTFont(src)
gs = f.getGlyphSet()
glyf = f["glyf"]


def contururi(name):
    rec = DecomposingRecordingPen(gs); gs[name].draw(rec)
    out, cur = [], []
    for op, args in rec.value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            out.append(cur); cur = []
    return [c for c in out if len(c) > 2]


def puncte(c):
    pts = []
    for op, args in c:
        pts.extend(args)
    return np.array([p for p in pts if p is not None], dtype=float)


schimbate = 0
for name in f.getGlyphOrder():
    cs = contururi(name)
    if len(cs) < 2:
        continue
    P = [Path(puncte(c)) for c in cs]
    adanc = []
    for i, c in enumerate(cs):
        p0 = puncte(c)[0]
        adanc.append(sum(1 for j in range(len(cs)) if j != i and P[j].contains_point(p0)))
    pastrez = [c for c, a in zip(cs, adanc) if a in (1, 2)] or cs
    if len(pastrez) == len(cs):
        continue
    pen = TTGlyphPen(None)
    for c, a in [(c, a) for c, a in zip(cs, adanc) if c in pastrez]:
        # golurile (adancime 2) trebuie desenate in sens invers fata de litera, altfel se umplu
        pts = puncte(c); arie = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
        vreau_pozitiv = (a % 2 == 1)
        tinta = ReverseContourPen(pen) if (arie > 0) != vreau_pozitiv else pen
        for op, args in c:
            getattr(tinta, op)(*args)
    glyf[name] = pen.glyph(); glyf[name].recalcBounds(glyf)
    schimbate += 1
for rec in f["name"].names:
    if rec.nameID in (1, 16, 4):
        rec.string = fam
    if rec.nameID == 6:
        rec.string = fam.replace(" ", "")
f.save(dst)
print("litere umplute:", schimbate, "->", dst)
