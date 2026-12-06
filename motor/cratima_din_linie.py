"""Cratima goala (declarata, fara desen) se face din liniuta de pauza a fontului (–), scurtata la o latime de cratima
si centrata in latimea cratimei; inaltimea si grosimea raman ale fontului (regula 62 din ghid; Frozen 5 / Ice Kingdom, 11 oct 2026).
Folosire: python cratima_din_linie.py font.ttf iesire.ttf [latime=0.55 din liniuta]"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

def main(src, dst, k=0.55):
    f = TTFont(src); gs = f.getGlyphSet(); cm = f.getBestCmap()
    h, ln = cm[ord('-')], cm.get(0x2013) or cm.get(0x2014)
    bp = BoundsPen(gs); gs[h].draw(bp)
    if bp.bounds: print('cratima are deja desen', bp.bounds); return
    bl = BoundsPen(gs); gs[ln].draw(bl); x0, y0, x1, y1 = bl.bounds
    adv = f['hmtx'][h][0]; w = (x1 - x0) * k; tx = (adv - w) / 2
    # x' = k*(x - x0) + tx
    tp = TTGlyphPen(gs); gs[ln].draw(TransformPen(Cu2QuPen(tp, 1.0), (k, 0, 0, 1, tx - k * x0, 0)))
    f['glyf'][h] = tp.glyph(); f['hmtx'][h] = (adv, int(tx))
    if 'hdmx' in f: del f['hdmx']
    f.save(dst); print('cratima facuta:', round(tx), round(tx + w), 'din', adv, 'y', y0, y1)

if __name__ == '__main__':
    a = sys.argv; main(a[1], a[2], *(float(x) for x in a[3:4]))
