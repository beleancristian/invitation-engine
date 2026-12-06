"""Varianta ingustata a unui font (ca „scalare orizontala” din Illustrator), ca fisier separat cu nume nou.
Asa masuratorile din motor raman exacte (nu mai trebuie transformari in pagina).
Folosire: python font_ingust.py intrare.ttf iesire.ttf 0.68 "Familie noua" """
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

src, dst, sx, fam = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
f = TTFont(src)
gs = f.getGlyphSet()
glyf = f["glyf"]
new = {}
for name in f.getGlyphOrder():
    rp = DecomposingRecordingPen(gs); gs[name].draw(rp)
    p = TTGlyphPen(None); rp.replay(TransformPen(p, (sx, 0, 0, 1, 0, 0)))
    new[name] = p.glyph()
for name, g in new.items():
    glyf[name] = g
    adv, lsb = f["hmtx"][name]
    g.recalcBounds(glyf)
    f["hmtx"][name] = (round(adv * sx), getattr(g, "xMin", 0))
for t in ("kern", "GPOS"):  # kerningul ar trebui si el scalat; il scot ca sa nu strice spatierea
    if t in f:
        del f[t]
for rec in f["name"].names:
    if rec.nameID in (1, 16):
        rec.string = fam
    elif rec.nameID in (4, 3):
        rec.string = fam + " Regular"
    elif rec.nameID == 6:
        rec.string = fam.replace(" ", "") + "-Regular"
f.save(dst)
print("salvat", dst, fam)
