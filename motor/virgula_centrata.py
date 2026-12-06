"""Muta virgulita (si o urca, daca sta desprinsa departe sub litera) lui ș/ț (si Ș/Ț) sub mijlocul literei, cand fontul RO construit o are pusa intr-o parte
(GROBOLD RO, Fortnite 12, 12 oct 2026: „Mureș” se citea „Mures,”). Virgula = conturul de sub linie (yMax < 0);
mijlocul: la s/S mijlocul literei, la t/T mijlocul partii de jos (piciorul), masurat pe felia y 0..15% din inaltime.
Optional --scala K --spatiu F: virgula micsorata de K ori si lipita la F din inaltimea literei sub ea
(Mickey RO, 12 oct 2026: virgula mare si departe sub S se citea ca accent pe litera de pe randul de jos).
Folosire: python virgula_centrata.py font.ttf [--scala 0.7 --spatiu 0.03]   (rescrie fontul; verifica cu o proba)"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
import pathops

arg = sys.argv[1:]; p = arg[0]
SC = float(arg[arg.index('--scala') + 1]) if '--scala' in arg else None
SP = float(arg[arg.index('--spatiu') + 1]) if '--spatiu' in arg else 0.05
t = TTFont(p); gs = t.getGlyphSet(); cm = t.getBestCmap()


def contururi(g):
    r = RecordingPen(); gs[g].draw(r); cs, cur = [], []
    for op, a in r.value:
        cur.append((op, a))
        if op in ("closePath", "endPath"): cs.append(cur); cur = []
    return cs


def bb(c):
    b = BoundsPen(None)
    for op, a in c: getattr(b, op)(*a)
    return b.bounds


for baza, cu in (("s", "ș"), ("S", "Ș"), ("t", "ț"), ("T", "Ț")):
    g = cm.get(ord(cu)); gb = cm.get(ord(baza))
    if not g or not gb: continue
    cs = contururi(g); virg = [c for c in cs if bb(c)[3] < 0]; rest = [c for c in cs if bb(c)[3] >= 0]
    if not virg: continue
    bx0, by0, bx1, by1 = BoundsPen(gs).bounds if False else (lambda b: (gs[gb].draw(b), b.bounds)[1])(BoundsPen(gs))
    # mijlocul piciorului: intersectez litera cu o felie jos
    p0 = pathops.Path(); gs[gb].draw(p0.getPen()); h = by1 - by0
    fel = pathops.Path(); q = fel.getPen(); q.moveTo((bx0 - 10, by0)); q.lineTo((bx1 + 10, by0)); q.lineTo((bx1 + 10, by0 + 0.15 * h)); q.lineTo((bx0 - 10, by0 + 0.15 * h)); q.closePath()
    jos = pathops.op(p0, fel, pathops.PathOp.INTERSECTION); b = BoundsPen(None); jos.draw(b)
    cx = (b.bounds[0] + b.bounds[2]) / 2 if (baza in "tT" and b.bounds) else (bx0 + bx1) / 2
    vx0, vy0, vx1, vy1 = bb([x for c in virg for x in c]); dx = cx - (vx0 + vx1) / 2
    dy = (by0 - 0.05 * h) - vy1 if vy1 < by0 - 0.07 * h else 0      # virgula prea jos (desprinsa): o urc la ~5% din inaltime sub litera
    tp = TTGlyphPen(None)
    for c in rest:
        for op, a in c: getattr(tp, op)(*a)
    if SC:                                   # micsorata in jurul mijlocului de sus, apoi lipita sub litera
        mx = (vx0 + vx1) / 2; dx = cx - mx * SC; dy = (by0 - SP * h) - vy1 * SC
        tr = TransformPen(tp, (SC, 0, 0, SC, dx, dy))
    else:
        tr = TransformPen(tp, (1, 0, 0, 1, dx, dy))
    for c in virg:
        for op, a in c: getattr(tr, op)(*a)
    ng = tp.glyph(); ng.recalcBounds(t["glyf"]); t["glyf"][g] = ng; t["hmtx"][g] = (t["hmtx"][g][0], ng.xMin)
    print(cu, "virgula mutata cu", round(dx), round(dy))
t.save(p)
