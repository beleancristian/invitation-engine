"""Proba pachetelor din export/ pe serverul de livrare, exact cum le va folosi site-ul.
Pentru fiecare model: (1) invitatia finala pe Gotenberg vs aceeasi pagina pe PC, (2) previzualizarea cu filigran la jumatate de
rezolutie (marimea), (3) cu filigran, textele au exact aceleasi marimi ca fara, (4) PDF A4.
Folosire: python test_export.py <model>[:<varianta>] ...   (rezultatele in C:/Tools/vectorcraft/lucru/test_export/)"""
import sys, json, time, urllib.request, urllib.parse, pathlib, io
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
import gotenberg as G
import randeaza as R

EXP = pathlib.Path(__file__).parent.parent / "export"
OUT = pathlib.Path("C:/Tools/vectorcraft/lucru/test_export"); OUT.mkdir(parents=True, exist_ok=True)
URL_PDF = G.URL.replace("/screenshot/html", "/convert/html")


def pachet(model, varianta, date):
    d = EXP / model; f = json.load(open(d / "formular.json", encoding="utf-8"))
    v = next(x for x in f["variante"] if x["id"] == varianta)
    html = (d / v["sablon"]).read_text(encoding="utf-8").replace("/*DATE*/", json.dumps(date, ensure_ascii=False)).replace("fonturi/", "")
    files = [("index.html", html.encode("utf-8"), "text/html"), (v["fundal"], (d / v["fundal"]).read_bytes(), "image/png")]
    for p in (d / "fonturi").glob("*.*"):
        if p.suffix.lower() in (".ttf", ".otf", ".woff", ".woff2"):
            files.append((p.name, p.read_bytes(), "font/ttf"))
    for p in d.glob("*.png"):  # texturi (ex. sclipici.png)
        if not p.name.startswith("fundal"):
            files.append((p.name, p.read_bytes(), "image/png"))
    return f, files


def server(url, fields, files, A):
    body, b = G.multipart(fields, files)
    req = urllib.request.Request(url, data=body, method="POST", headers={"Authorization": A, "Content-Type": f"multipart/form-data; boundary={b}"})
    t0 = time.time(); r = urllib.request.urlopen(req, timeout=120).read(); return r, round(time.time() - t0, 1)


def pc(model, varianta, date, W, H):
    d = EXP / model; f = json.load(open(d / "formular.json", encoding="utf-8"))
    v = next(x for x in f["variante"] if x["id"] == varianta)
    html = (d / v["sablon"]).read_text(encoding="utf-8").replace("/*DATE*/", json.dumps(date, ensure_ascii=False))
    tmp = d / "_proba.html"; tmp.write_text(html, encoding="utf-8")
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel="msedge", headless=True); pg = br.new_page(viewport={"width": W, "height": H})
        pg.goto(tmp.as_uri()); pg.wait_for_function("window.gata===true", timeout=30000); pg.wait_for_timeout(150)
        png = pg.screenshot(); m = pg.evaluate("window.marimi"); qa = pg.evaluate("window.qa"); br.close()
    tmp.unlink()
    return png, m, qa


if __name__ == "__main__":
    A = G.auth()
    for arg in [a for a in sys.argv[1:] if not a.startswith("--")]:
        model, _, varianta = arg.partition(":"); varianta = varianta or "original"
        f, _ = pachet(model, varianta, {})
        W, H = f["latime"], f["inaltime"]; baza = dict(f["date_de_proba"])
        rap = [f"{model}:{varianta}"]
        # 1. final
        _, files = pachet(model, varianta, baza)
        png, t = server(G.URL, {"width": str(W), "height": str(H), "clip": "true", "format": "png", "waitForExpression": "window.gata === true"}, files, A)
        (OUT / f"{model}_{varianta}_final.png").write_bytes(png)
        ppc, m1, qa = pc(model, varianta, baza, W, H)
        a = np.array(Image.open(io.BytesIO(png)).convert("RGB")).astype(int); b = np.array(Image.open(io.BytesIO(ppc)).convert("RGB")).astype(int)
        rap.append(f"final {t}s, fata de PC {round(float((np.abs(a - b).sum(2) > 60).mean() * 100), 2)}%" + (f", QA {qa}" if qa else ""))
        # 2. previzualizare: filigran + jumatate
        _, files = pachet(model, varianta, {**baza, "filigran": True, "scara": 0.5})
        png, t = server(G.URL, {"width": str(W // 2), "height": str(H // 2), "clip": "true", "format": "jpeg", "quality": "85", "waitForExpression": "window.gata === true"}, files, A)
        (OUT / f"{model}_{varianta}_previzualizare.jpg").write_bytes(png)
        rap.append(f"previzualizare {t}s, {Image.open(io.BytesIO(png)).size}, {len(png) // 1024} KB")
        # 3. filigranul nu schimba nimic din asezare
        _, m2, _ = pc(model, varianta, {**baza, "filigran": True}, W, H)
        rap.append("marimi identice cu filigran" if m1 == m2 else f"MARIMI DIFERITE {m1} / {m2}")
        # 4. PDF A4
        k = round(min((1123, 794)[W <= H] / W, (794, 1123)[W <= H] / H) * 0.998, 4)  # A4 = 794 x 1123 px; putin sub, sa nu treaca pe a doua pagina
        _, files = pachet(model, varianta, baza)  # fara zoom in pagina: micsorarea o face Chrome la tipar (campul "scale")
        pw_, ph_ = ("11.69", "8.27") if W > H else ("8.27", "11.69")
        pdf, t = server(URL_PDF, {"paperWidth": pw_, "paperHeight": ph_, "marginTop": "0", "marginBottom": "0", "marginLeft": "0", "marginRight": "0",
                                  "printBackground": "true", "preferCssPageSize": "false", "scale": str(k), "waitForExpression": "window.gata === true"}, files, A)
        (OUT / f"{model}_{varianta}.pdf").write_bytes(pdf)
        import fitz
        doc = fitz.open(stream=pdf, filetype="pdf"); r = doc[0].rect
        rap.append(f"PDF {t}s, {doc.page_count} pagina, {round(r.width / 72 * 25.4)}x{round(r.height / 72 * 25.4)} mm, {len(pdf) // 1024} KB")
        doc[0].get_pixmap(dpi=60).save(str(OUT / f"{model}_{varianta}_pdf.png"))
        print(" | ".join(rap))
