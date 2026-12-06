"""Fundalul unui model refacut cu PyMuPDF in loc de VectorCraft (cand VectorCraft pierde o textura sau o transparenta:
Minecraft 1 tabla, Spiderman 1 tabla mai deschisa, Brawl Stars 2 razele). Textele se scot cu redactare; obiectele scoase
din model (scoate_ids din VectorCraft) nu se pot scoate aici, deci: unde randarea PyMuPDF difera mult de fundalul vechi
pe zone mici (contururi de text, umbre), se pastreaza fundalul vechi trecut prin aceeasi corectie de culoare.
Folosire: python fundal_pymupdf.py <model> [--doar-culoare]   (fundalul vechi se pastreaza in C:/Tools/vectorcraft/lucru/<model>/fundal_vechi.png)"""
import sys, json, pathlib, shutil
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import verifica_fundal as V

m = sys.argv[1]
d = pathlib.Path(__file__).parent.parent / "modele" / m
L = pathlib.Path("C:/Tools/vectorcraft/lucru") / m; L.mkdir(parents=True, exist_ok=True)
if not (L / "fundal_vechi.png").exists():
    shutil.copy(d / "fundal.png", L / "fundal_vechi.png")
cfg = json.load(open(d / "model.json", encoding="utf-8"))
f = np.array(Image.open(L / "fundal_vechi.png").convert("RGB")).astype(float)
H, W = f.shape[:2]
R = np.array(V.randare(cfg["ai"], W, H)).astype(float)
# corectia de culoare fundal vechi -> PyMuPDF, potrivita pe pixelii unde cele doua seamana
dif = np.abs(R - f).sum(axis=2)
ok = dif < 90
X = np.c_[f[ok], np.ones(ok.sum())]
M, *_ = np.linalg.lstsq(X, R[ok], rcond=None)
corectat = np.clip(np.c_[f.reshape(-1, 3), np.ones(H * W)] @ M, 0, 255).reshape(f.shape)
rest = nd.binary_dilation(np.abs(R - corectat).sum(axis=2) > 60, iterations=3)
rest = nd.binary_opening(rest, iterations=1) | (nd.binary_dilation(rest, iterations=2) & ~nd.binary_opening(rest, iterations=6))
mare = nd.binary_opening(rest, iterations=6)  # zone mari diferite = continut real (pastrez PyMuPDF)
folosesc_vechi = rest & ~mare
# zonele textelor din model (cutiile campurilor, plus 10 px): acolo .ai-ul poate avea texte transformate in desen;
# se ia fundalul vechi corectat (VectorCraft le scosese prin scoate_ids)
for c in json.load(open(d / "model.json", encoding="utf-8"))["campuri"]:
    b = c["cutie"]; x0, y0 = max(0, b["x"] - 40), max(0, b["y"] - 10)
    zona = folosesc_vechi[y0:b["y"] + b["h"] + 10, x0:b["x"] + b["w"] + 40]
    zona |= np.abs(R[y0:b["y"] + b["h"] + 10, x0:b["x"] + b["w"] + 40] - corectat[y0:b["y"] + b["h"] + 10, x0:b["x"] + b["w"] + 40]).sum(axis=2) > 25
out = np.where(folosesc_vechi[..., None], corectat, R)
if "--doar-culoare" in sys.argv:  # .ai cu multe texte desenate/umbre: pastrez fundalul vechi curat, doar cu culorile corectate
    out = corectat
Image.fromarray(out.astype(np.uint8)).save(d / "fundal.png")
print(m, "fundal din PyMuPDF; pixeli luati din fundalul vechi: %.1f%%" % (folosesc_vechi.mean() * 100))
