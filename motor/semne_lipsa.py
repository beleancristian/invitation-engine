"""Semnele de punctuatie din fonturile „free/demo” care au in loc un desen-reclama („available in the full version”), ca Nexa Rust
(Daniel Tigrul 2, setul 3, 11 oct 2026). Le refac din bucati ale fontului, ca sa pastreze textura:
  :  doua puncte (.) unul peste altul        -  bara cu grosimea barei lui H
  !  partea de sus a lui I + punctul          /  I inclinat si ingustat
Un glif e „reclama” daca are aceeasi cutie ca ':' (acelasi desen pus la toate). Fontul CFF se trece intai in TrueType.
Folosire: python semne_lipsa.py intrare.otf iesire.ttf"""
import sys, pathops
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen


def in_truetype(f):
    if "glyf" in f: return f
    gs = f.getGlyphSet(); order = f.getGlyphOrder(); glyf = {}
    for g in order:
        tp = TTGlyphPen(gs); gs[g].draw(Cu2QuPen(tp, 1.0, reverse_direction=True)); glyf[g] = tp.glyph()
    del f["CFF "]
    f["loca"] = newTable("loca"); t = f["glyf"] = newTable("glyf"); t.glyphOrder = order; t.glyphs = glyf
    f["maxp"].tableVersion = 0x00010000
    for a in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements",
              "maxSizeOfInstructions", "maxComponentElements", "maxPoints", "maxContours", "maxCompositePoints",
              "maxCompositeContours", "maxComponentDepth"):
        setattr(f["maxp"], a, 0)
    f["maxp"].maxZones = 1
    f["head"].glyphDataFormat = 0; f["post"].formatType = 2.0; f["post"].extraNames = []; f["post"].mapping = {}
    f.sfntVersion = "\x00\x01\x00\x00"
    return f


def cale(gs, g, m=(1, 0, 0, 1, 0, 0)):
    p = pathops.Path(); gs[g].draw(TransformPen(p.getPen(), m)); return pathops.simplify(p, fix_winding=True)


def bbox(gs, g):
    b = BoundsPen(gs); gs[g].draw(b); return b.bounds


def drept(x0, y0, x1, y1):
    p = pathops.Path(); q = p.getPen(); q.moveTo((x0, y0)); q.lineTo((x1, y0)); q.lineTo((x1, y1)); q.lineTo((x0, y1)); q.closePath(); return p


def main(src, dst):
    f = in_truetype(TTFont(src)); gs = f.getGlyphSet(); cm = f.getBestCmap()
    reclama = bbox(gs, cm[ord(":")])
    lipsa = {ch for ch in ":-!/" if bbox(gs, cm[ord(ch)]) == reclama}
    P, H, I = cm[ord(".")], cm[ord("H")], cm[ord("I")]
    px0, py0, px1, py1 = bbox(gs, P); hx0, hy0, hx1, hy1 = bbox(gs, H); ix0, iy0, ix1, iy1 = bbox(gs, I)
    cap = hy1; sp = 40
    noi = {}
    if ":" in lipsa:
        u = pathops.op(cale(gs, P, (1, 0, 0, 1, sp - px0, 0)), cale(gs, P, (1, 0, 0, 1, sp - px0, cap * 0.5)), pathops.PathOp.UNION)
        noi[":"] = (u, px1 - px0 + 2 * sp)
    if "-" in lipsa:
        # bara cratimei: grosimea barei lui H (masurata: ~12% din inaltime), latimea 40% din H; dreptunghi simplu
        gros = cap * 0.12; w = (hx1 - hx0) * 0.42
        noi["-"] = (drept(sp, cap * 0.42 - gros / 2, sp + w, cap * 0.42 + gros / 2), w + 2 * sp)
    if "!" in lipsa:
        sus = pathops.op(cale(gs, I), drept(ix0 - 5, py1 + 70, ix1 + 5, cap + 5), pathops.PathOp.INTERSECTION)
        cx = (ix0 + ix1) / 2
        u = pathops.op(cale(gs, I, (1, 0, 0, 1, sp - ix0, 0)) if False else pathops.Path(), pathops.Path(), pathops.PathOp.UNION)
        u = pathops.Path(); sus.draw(TransformPen(u.getPen(), (1, 0, 0, 1, sp - ix0, 0)))
        u = pathops.op(u, cale(gs, P, (1, 0, 0, 1, sp + cx - ix0 - (px0 + px1) / 2, 0)), pathops.PathOp.UNION)
        noi["!"] = (u, ix1 - ix0 + 2 * sp)
    if "/" in lipsa:
        u = pathops.Path(); gs[I].draw(TransformPen(u.getPen(), (0.8, 0, 0.32, 1, sp - ix0 * 0.8, 0)))
        noi["/"] = (u, (ix1 - ix0) * 0.8 + cap * 0.32 + 2 * sp)
    for ch, (u, w) in noi.items():
        g = cm[ord(ch)]; tp = TTGlyphPen(None); u.draw(tp); f["glyf"][g] = tp.glyph(); f["hmtx"][g] = (int(w), sp)
    f.save(dst); print("refacute:", "".join(sorted(noi)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
