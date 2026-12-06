"""Cratima pentru fonturile care nu au deloc nici cratima, nici linie de pauza (Moana / Moanas, setul 3, 11 oct 2026).
O desenez ca o bara usor tesita (capetele taiate oblic, ca trasaturile de pensula ale fontului): grosimea = 0,8 din grosimea
piciorului lui I, latimea = 0,30 em, centrul la 0,42 din inaltimea majusculelor. Daca fontul are deja cratima, nu face nimic.
Folosire: python cratima_noua.py font.ttf [iesire.ttf]   (fara iesire, rescrie fontul)"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.ttGlyphPen import TTGlyphPen


def main(src, dst):
    f = TTFont(src); gs = f.getGlyphSet(); cm = f.getBestCmap(); em = f['head'].unitsPerEm
    if ord('-') in cm:
        bp = BoundsPen(gs); gs[cm[ord('-')]].draw(bp)
        if bp.bounds: print('cratima exista deja'); return
    bp = BoundsPen(gs); gs[cm[ord('I')]].draw(bp); x0, y0, x1, y1 = bp.bounds
    gros = max(40, (x1 - x0) * 0.8); h = y1; w = em * 0.30; cy = h * 0.42; sp = em * 0.06; t = gros * 0.25
    p = TTGlyphPen(None)
    p.moveTo((sp, cy - gros / 2 + t)); p.lineTo((sp + t, cy + gros / 2)); p.lineTo((sp + w, cy + gros / 2 - t))
    p.lineTo((sp + w - t, cy - gros / 2)); p.closePath()
    g = p.glyph(); nume = 'hyphen'
    if 'glyf' not in f: raise SystemExit('doar fonturi TrueType (glyf)')
    f['glyf'][nume] = g; f['hmtx'][nume] = (int(w + 2 * sp), int(sp))
    if nume not in f.getGlyphOrder(): f.setGlyphOrder(f.getGlyphOrder() + [nume])
    for t_ in f['cmap'].tables:
        if t_.isUnicode(): t_.cmap[ord('-')] = nume; t_.cmap[0x2010] = nume
    f['maxp'].numGlyphs = len(f.getGlyphOrder())
    f.save(dst); print('cratima adaugata', dst, int(gros), int(w))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
