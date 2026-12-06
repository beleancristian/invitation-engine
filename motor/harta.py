"""Harta spatiului liber al unui model: unde poate sta text (pe culorile de fond permise, la >= distanta px de orice desen).
Folosire:
  python harta.py <folder model>                 -> harta.png (albastru = liber), cu cutiile campurilor in rosu
  python harta.py <folder model> cx y0 y1 [pas]  -> pe fiecare rand, intervalul liber continuu in jurul lui cx"""
import sys, json, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation


def liber(folder, cfg):
    f = np.array(Image.open(folder / "fundal.png").convert("RGB")).astype(int)
    permis = np.zeros(f.shape[:2], bool)
    for fd in cfg.get("fonduri", [{"culori": ["#ffffff"], "tol": 50}]):
        m = np.zeros_like(permis)
        if fd.get("albastru") is not None:  # fond albastru cu nuante si margini (raze): albastrul domina rosul cu cel putin atat
            m |= (f[..., 2] - f[..., 0]) >= fd["albastru"]
        if fd.get("orice"):
            m[:] = True
        for c in fd.get("culori", []):
            rgb = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]); m |= np.abs(f - rgb).max(axis=2) <= fd.get("tol", 40)
        if fd.get("zona"):
            z = fd["zona"]; zm = np.zeros_like(permis); zm[z["y"]:z["y"] + z["h"], z["x"]:z["x"] + z["w"]] = True; m &= zm
        permis |= m
    return ~binary_dilation(~permis, iterations=cfg.get("distanta", 6)), f


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1]).resolve()
    cfg = json.load(open(folder / "model.json", encoding="utf-8"))
    L, f = liber(folder, cfg)
    if len(sys.argv) > 2:
        cx, y0, y1 = map(int, sys.argv[2:5]); pas = int(sys.argv[5]) if len(sys.argv) > 5 else 8
        for y in range(y0, y1, pas):
            row = L[y]
            if not row[cx]:
                print(y, "ocupat"); continue
            l = cx
            while l > 0 and row[l - 1]: l -= 1
            r = cx
            while r < len(row) - 1 and row[r + 1]: r += 1
            print(y, l, r, r - l)
    else:
        ov = f.copy().astype(np.uint8); ov[L] = (ov[L] * 0.5 + np.array([60, 140, 255]) * 0.5).astype(np.uint8)
        im = Image.fromarray(ov); d = ImageDraw.Draw(im)
        for F in cfg.get("campuri", []):
            B = F["cutie"]; d.rectangle([B["x"], B["y"], B["x"] + B["w"], B["y"] + B["h"]], outline=(255, 0, 0), width=3)
            d.text((B["x"] + 4, B["y"] + 2), F["id"], fill=(255, 0, 0))
        im.save(folder / "harta.png"); print("harta.png scrisa")
