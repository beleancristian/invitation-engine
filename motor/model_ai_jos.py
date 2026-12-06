"""Model nou pe ilustratii ChatGPT cu scena sus si zona de text goala jos (setul 3, 11 oct 2026: Spiderman 3, Balerina, Ninja).
Aceeasi asezare pe toate imaginile; fiecare imagine are culorile ei de text (deschis pe fond inchis, inchis pe fond deschis).
Folosire: python model_ai_jos.py <reteta.json>
reteta: {"model", "nota", "sursa": "C:/.../set3-ai", "imagini": [[nume_imagine, varianta|"baza", "inchis"|"deschis"], ...],
         "fonturi": {...}, "font_nume", "font_text", "titlu", "culori": {"deschis": {text, accent, nume, contur}, "inchis": {...}},
         "sus": y de unde incepe textul (implicit 880), "taiat": cat se taie de sus din 1786 (implicit 51)}"""
import sys, json, copy, shutil, pathlib
from PIL import Image

MOTOR = pathlib.Path(__file__).parent; MOD = MOTOR.parent / "modele"
r = json.load(open(sys.argv[1], encoding="utf-8"))
D = MOD / r["model"]; (D / "variante").mkdir(parents=True, exist_ok=True)
SUS = r.get("sus", 880); T = r.get("taiat", 51)


def campuri(cul):
    t, a, n, c = cul["text"], cul["accent"], cul["nume"], cul["contur"]
    umbra = cul.get("umbra", "drop-shadow(0 2px 3px rgba(0,0,0,.6))")
    st = {"stroke": c, "stroke-width": 10, "paint-order": "stroke", "stroke-linejoin": "round"}
    y = SUS
    def cut(h, x=120, w=951):
        nonlocal y; b = {"x": x, "y": y, "w": w, "h": h}; y += h; return b
    L = [
        {"id": "titlu", "tip": "bloc", "text": ["{titlu}", r["titlu"]], "font": "Tx", "culoare": t, "filtru": umbra, "cutie": cut(80), "max": 60, "mins": [46, 34], "linii": 2, "max2": 38},
        {"id": "nume", "tip": "bloc", "text": r.get("text_nume", "{nume}"), "font": "Nm", "culoare": n, "atribute": st, "filtru": umbra, "cutie": cut(200), "max": r.get("max_nume", 170), "mins": [110, 76], "linii": 2, "max2": 92},
    ]
    b = cut(110)
    L.append({"id": "varsta", "tip": "linie", "font": "Tx", "culoare": t, "filtru": umbra, "parti": [{"t": "{verb} "}, {"t": "{varsta}", "culoare": a, "k": 1.6, "font": "Nm"}, {"t": " {ani}"}], "y": b["y"] + 86, "cutie": b, "max": 58, "min": 42})
    L += [
        {"id": "data", "tip": "bloc", "text": "{zi}, {data_nr} {luna}", "font": "Tx", "culoare": t, "filtru": umbra, "cutie": cut(66), "max": 52, "mins": [40], "linii": 1},
        {"id": "ora", "tip": "bloc", "text": "de la ora {ora}", "font": "Tx", "culoare": a, "filtru": umbra, "cutie": cut(66), "max": 52, "mins": [40], "linii": 1},
        {"id": "loc", "tip": "bloc", "text": "{loc_tot}", "font": "Tx", "culoare": t, "filtru": umbra, "cutie": cut(66), "max": 48, "mins": [38, 32], "linii": 2, "max2": 34},
        {"id": "adresa", "tip": "bloc", "text": ["{adresa}, {oras}", "{adresa}"], "font": "Tx", "culoare": t, "filtru": umbra, "cutie": cut(66), "max": 48, "mins": [36, 30], "linii": 2, "max2": 32},
        {"id": "conf", "tip": "bloc", "text": "Confirmați la {tel}", "font": "Tx", "culoare": a, "filtru": umbra, "doar_daca": "tel", "cutie": cut(62), "max": 44, "mins": [32], "linii": 1},
    ]
    return L


baza = None
for nume_img, v, ton in r["imagini"]:
    im = Image.open(pathlib.Path(r["sursa"]) / f"{nume_img}.png").convert("RGB").resize((1191, 1786), Image.LANCZOS).crop((0, T, 1191, T + 1684))
    m = {"ai": None, "nota": r["nota"] + f" Imaginea: {nume_img} (ChatGPT).", "fonturi": r["fonturi"],
         "fonduri": [{"zona": {"x": 0, "y": 0, "w": 1191, "h": 1684}, "orice": True}], "distanta": 6,
         "limite": ["titlu", "loc", "adresa_oras"],
         "lipite": [["titlu", "nume"], ["nume", "varsta"], ["varsta", "data"], ["data", "ora"], ["ora", "loc"], ["loc", "adresa"], ["adresa", "conf"]],
         "lipite_px": -6, "campuri": campuri(r["culori"][ton])}
    if v == "baza":
        im.save(D / "fundal.png"); json.dump(m, open(D / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        im.save(D / "variante" / f"fundal_{v}.png"); json.dump(m, open(D / "variante" / f"model_{v}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(v, nume_img, ton)
