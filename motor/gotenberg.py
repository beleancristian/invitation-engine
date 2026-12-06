"""Proba pe serverul de livrare (Gotenberg 8.37): un caz pe model, comparat pe pixeli cu randarea de pe PC.
Parola se citeste din Easypanel (env-ul serviciului apps/gotenberg) si sta doar in memorie (permisiunea lui Cristian, 10 oct 2026).
Folosire: python gotenberg.py <model> [<model> ...] [--caz c1_ca_originalul]"""
import sys, os, json, re, base64, time, io, urllib.request, uuid, pathlib
import numpy as np
from PIL import Image

MOTOR = pathlib.Path(__file__).parent
sys.path.insert(0, str(MOTOR.parent.parent.parent / "Tech & Automatizari" / "Asistent WhatsApp personal" / "ops"))
from easypanel_api import rpc
import randeaza as R

URL = "https://localhost:3000/forms/chromium/screenshot/html"


def auth():
    s = json.dumps(rpc("services.app.inspectService", {"projectName": "apps", "serviceName": "gotenberg"}))
    u = re.search(r"GOTENBERG_API_BASIC_AUTH_USERNAME=([^\\\n\"]+)", s).group(1).strip()
    p = re.search(r"GOTENBERG_API_BASIC_AUTH_PASSWORD=([^\\\n\"]+)", s).group(1).strip()
    return "Basic " + base64.b64encode(f"{u}:{p}".encode()).decode()


def multipart(fields, files):
    b = uuid.uuid4().hex; out = io.BytesIO()
    for k, v in fields.items():
        out.write(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    for name, data, ctype in files:
        out.write(f"--{b}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n".encode())
        out.write(data); out.write(b"\r\n")
    out.write(f"--{b}--\r\n".encode())
    return out.getvalue(), b


def proba(folder, caz, A):
    folder = pathlib.Path(folder).resolve()
    d = R.date(dict(R.CAZURI)[caz])
    html, W, H, cfg = R.construieste(folder, json.dumps(d, ensure_ascii=False))
    html = html.replace("fonturi/", "")  # pe server toate fisierele stau in acelasi folder
    files = [("index.html", html.encode("utf-8"), "text/html"), ("fundal.png", (folder / "fundal.png").read_bytes(), "image/png")]
    for c in cfg["campuri"]:  # texturi folosite de campuri (ex. sclipici.png)
        if c.get("textura"):
            files.append((c["textura"]["fisier"], (folder / c["textura"]["fisier"]).read_bytes(), "image/png"))
    for g in cfg["fonturi"].values():
        files.append((g["fisier"], (folder / "fonturi" / g["fisier"]).read_bytes(), "font/ttf"))
    body, b = multipart({"width": str(W), "height": str(H), "clip": "true", "format": "png", "waitForExpression": "window.gata === true"}, files)
    req = urllib.request.Request(URL, data=body, method="POST", headers={"Authorization": A, "Content-Type": f"multipart/form-data; boundary={b}"})
    t0 = time.time()
    png = urllib.request.urlopen(req, timeout=120).read()
    out = folder / "teste" / "server"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{caz}.png").write_bytes(png)
    a = np.array(Image.open(out / f"{caz}.png").convert("RGB")).astype(int)
    p = np.array(Image.open(folder / "teste" / f"{caz}.png").convert("RGB")).astype(int)
    d_ = np.abs(a - p).sum(axis=2) if a.shape == p.shape else None
    qa = R.verificare_pixeli(folder, out / f"{caz}.png", cfg)
    return round(time.time() - t0, 1), (round(float((d_ > 60).mean()) * 100, 2) if d_ is not None else "marime diferita"), qa


if __name__ == "__main__":
    caz = sys.argv[sys.argv.index("--caz") + 1] if "--caz" in sys.argv else "c1_ca_originalul"
    modele = [m for m in sys.argv[1:] if not m.startswith("--") and m != caz]
    A = auth()
    for m in modele:
        try:
            t, dif, qa = proba(m, caz, A)
            print(f"{pathlib.Path(m).name}: {t} s pe server | pixeli diferiti fata de PC: {dif}% | verificare: {'ok' if not qa else qa[:2]}")
        except Exception as e:
            print(f"{pathlib.Path(m).name}: EROARE {e}")
