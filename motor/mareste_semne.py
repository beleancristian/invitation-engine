"""Mareste semnele diacriticelor construite (ă Ă ș Ș ț Ț) intr-un font deja completat de font_ro2.py,
cand ies prea mici pentru previzualizare (Minnie / Black Jack RO, 11 oct 2026, auditul site-ului).
Semnul de sus (caciula lui ă) creste in sus, de la baza lui; virgula creste in jos, de la varful ei; litera ramane neatinsa.
Folosire: python mareste_semne.py font.ttf iesire.ttf [factor_sus=1.6] [factor_jos=1.3] [ridicare_sus=0]
(ridicare_sus, in unitati de font: la Black Jack bara lunga a lui t acoperea caciula lui ă din fata lui)"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

def contururi(gs, n):
    rec = DecomposingRecordingPen(gs); gs[n].draw(rec); out, cur = [], []
    for op, a in rec.value:
        cur.append((op, a))
        if op in ('closePath', 'endPath'): out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def margini(gs, ops):
    bp = BoundsPen(gs)
    for op, a in ops: getattr(bp, op)(*a)
    return bp.bounds

def main(src, dst, fs=1.6, fj=1.3, dy=0.0):
    f = TTFont(src); gs = f.getGlyphSet(); cm = f.getBestCmap()
    perechi = {'ă': ('a', 'sus'), 'Ă': ('A', 'sus'), 'ș': ('s', 'jos'), 'Ș': ('S', 'jos'), 'ț': ('t', 'jos'), 'Ț': ('T', 'jos')}
    noi = {}
    for ch, (baza, unde) in perechi.items():
        n, nb = cm[ord(ch)], cm[ord(baza)]
        bb = margini(gs, [x for c in contururi(gs, nb) for x in c])
        cs = contururi(gs, n)
        semn = [c for c in cs if (b := margini(gs, c)) and ((unde == 'sus' and b[1] > bb[3] * 0.92) or (unde == 'jos' and b[3] < bb[1] + 10))]
        if not semn: print(ch, 'semn negasit'); continue
        sb = margini(gs, [x for c in semn for x in c]); cx = (sb[0] + sb[2]) / 2
        k = fs if unde == 'sus' else fj; ay = sb[1] if unde == 'sus' else sb[3]
        tp = TTGlyphPen(gs)
        pen = Cu2QuPen(tp, 1.0, reverse_direction=False)
        for c in cs:
            p = TransformPen(pen, (k, 0, 0, k, cx - k * cx, ay - k * ay + (dy if unde == 'sus' else 0))) if c in semn else pen
            for op, a in c: getattr(p, op)(*a)
        noi[n] = tp.glyph(); print(ch, n, 'semn', [round(v) for v in sb], 'x', k)
    for n, g in noi.items():
        f['glyf'][n] = g
    if 'hdmx' in f: del f['hdmx']
    f.save(dst)

if __name__ == '__main__':
    a = sys.argv; main(a[1], a[2], *(float(x) for x in a[3:6]))
