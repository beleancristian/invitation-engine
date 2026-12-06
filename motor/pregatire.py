"""Pregatirea unui model in VectorCraft (sistemul unic al atelierului).
Folosire: python pregatire.py <folder model>   (folderul are model.json cu cheia "ai": calea fisierului lui Cristian)

Scrie in folderul modelului:
  original.png   - desenul cu textele lui, la 2x (1 pt = 2 px)
  fundal.png     - acelasi desen fara texte (RGB)
  inventar.json  - fiecare text: continut, font, stil, marime, culoare, spatiere, rotatie, pozitie si cutie in px
  fonturi/       - fisierele fonturilor folosite, luate din biblioteca (varianta RO daca exista; altfel o construiesc)
Originalul lui Cristian nu se atinge; copia de lucru se sterge la final (poate contine datele unei comenzi)."""
import sys, os, json, shutil, math, subprocess
MOTOR = os.path.dirname(os.path.abspath(__file__))
TV = os.path.join(MOTOR, "..", "..", "einvitatii.ro", "test-vectorcraft")
sys.path.insert(0, TV)
from vc import VC

LIB = r"C:\Tools\vectorcraft\fontenv\Microsoft\Windows\Fonts"
SYS = [r"C:\Windows\Fonts", os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts")]
RO = "ȘșȚțĂăÂâÎî"


def culoare(fill):
    c = (fill or {}).get("color") or {}
    if c.get("model") == "cmyk":
        C, M, Y, K = (c.get(k, 0) for k in "cmyk")
        r, g, b = (round(255 * (1 - x) * (1 - K)) for x in (C, M, Y))
    elif c.get("model") == "rgb":
        r, g, b = (round(255 * c.get(k, 0)) for k in "rgb")
    elif "gray" in c:
        r = g = b = round(255 * (1 - c["gray"]))
    else:
        return None
    return f"#{r:02x}{g:02x}{b:02x}"


def gaseste_font(fam, stil):
    """fisierul fontului: intai varianta RO din biblioteca, apoi originalul (biblioteca, Windows); il completez daca ii lipsesc litere"""
    from fontTools.ttLib import TTFont
    cand = []
    for d in [LIB] + SYS:
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not fn.lower().endswith((".ttf", ".otf")):
                continue
            p = os.path.join(d, fn)
            try:
                n = TTFont(p, lazy=True)["name"]
                f_ = (n.getDebugName(16) or n.getDebugName(1) or "").strip()
                s_ = (n.getDebugName(17) or n.getDebugName(2) or "").strip()
                ps = (n.getDebugName(6) or "").strip()
            except Exception:
                continue
            base = f_.removesuffix(" RO")
            if base.lower() == fam.lower() or ps.lower().startswith(fam.replace(" ", "").lower()):
                exact = base.lower() == fam.lower()
                cand.append((exact, s_.lower() == (stil or "regular").lower(), f_.endswith(" RO"), d == LIB, p, f_))
    if not cand:
        return None
    cand.sort(reverse=True)
    exact, st_ok, ro, inlib, p, f_ = cand[0]
    if not ro:  # completez diacriticele (font_ro2), daca e cazul
        cm = TTFont(p, lazy=True).getBestCmap() or {}
        if any(ord(c) not in cm for c in RO):
            dst = os.path.join(LIB, os.path.splitext(os.path.basename(p))[0] + "-RO.ttf")
            r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(TV, "font_ro2.py"), p, dst], capture_output=True, text=True)
            if r.returncode == 0 and os.path.exists(dst):
                return dst, TTFont(dst, lazy=True)["name"].getDebugName(1)
    return p, f_


def main(folder):
    folder = os.path.abspath(folder)
    cfg = json.load(open(os.path.join(folder, "model.json"), encoding="utf-8"))
    # originalul si lista textelor pot contine datele unei comenzi reale: raman in afara Drive-ului
    privat = os.path.join(r"C:\Tools\vectorcraft\lucru", os.path.basename(folder))
    os.makedirs(privat, exist_ok=True)
    work = os.path.join(r"C:\Tools\vectorcraft\lucru", os.path.basename(folder) + ".ai")
    os.makedirs(os.path.dirname(work), exist_ok=True)
    shutil.copy2(cfg["ai"], work)
    # id-urile din scoate_ids tin de versiunea VectorCraft pe care au fost luate (0.9 numeroteaza altfel ca 0.7)
    v = VC(cfg.get("vectorcraft") or ("0.7.0" if cfg.get("scoate_ids") else None))
    rc = lambda c, p=None: v.tool("run_command", {"command": c, "params": p or {}})
    try:
        r = rc("document.open", {"path": work})
        doc = v.tool("inspect_document", {})
        art = doc["artboards"][0]
        rc("document.export", {"path": os.path.join(privat, "original.png"), "scale": 2})

        def walk(n, out):
            if n.get("kind") == "Type":
                out.append(n)
            for c in n.get("children", []) or []:
                walk(c, out)
            return out
        types = []
        for l in doc["layers"]:
            walk(l, types)
        inv, fonturi = [], {}
        for i, t in enumerate(types):
            node = rc("document.node", {"id": t["id"]})
            k = node["kind"]
            runs = k.get("runs", [])
            st = runs[0]["style"] if runs else {}
            xf = k.get("xf") or [1, 0, 0, 1, 0, 0]
            rot = round(math.degrees(math.atan2(xf[1], xf[0])), 2)
            b = t["bounds"]
            inv.append({"nr": i, "text": "".join(r_["text"] for r_ in runs) if runs else t.get("text"),
                        "font": st.get("font_family"), "stil": st.get("font_style"), "marime_px": round(2 * (st.get("size") or 0), 2),
                        "culoare": culoare(st.get("fill")), "spatiere": st.get("tracking"), "scalare_h": st.get("h_scale"),
                        "rotatie": rot, "origine_px": [round(2 * xf[4], 1), round(2 * xf[5], 1)],
                        "cutie_px": [round(2 * b["x"]), round(2 * b["y"]), round(2 * b["width"]), round(2 * b["height"])],
                        "aliniere": k.get("para", {}).get("justify"),
                        "secvente": [{"text": r_["text"], "font": r_["style"].get("font_family"), "marime_px": round(2 * r_["style"].get("size", 0), 2),
                                      "culoare": culoare(r_["style"].get("fill"))} for r_ in runs] if len(runs) > 1 else None})
            if st.get("font_family"):
                fonturi[(st["font_family"], st.get("font_style"))] = None
            for r_ in runs:
                if r_["style"].get("font_family"):
                    fonturi.setdefault((r_["style"]["font_family"], r_["style"].get("font_style")), None)
        rc("select.set", {"ids": [t["id"] for t in types]})
        if types:
            rc("edit.clear")
        # texte transformate in contururi (capcana 1): sterg obiectele aflate in intregime in zonele date
        from obiecte import obiecte_in_zona
        scoase = []
        for z in cfg.get("scoate_zone", []):
            ids = [o["id"] for o in obiecte_in_zona(v.tool("inspect_document", {}), z)]
            if ids:
                rc("select.set", {"ids": ids}); rc("edit.clear"); scoase += ids
        # obiecte anume (id-uri din obiecte.py), cand o zona ar lua si ce trebuie pastrat
        ids = [i for i in cfg.get("scoate_ids", [])]
        if ids:
            rc("select.set", {"ids": ids}); rc("edit.clear"); scoase += ids
        if scoase:
            print("  scoase din desen (contururi de text):", len(scoase), "obiecte")
        rc("document.export", {"path": os.path.join(folder, "fundal.png"), "scale": 2})
    finally:
        v.close()
        os.remove(work)
    from PIL import Image
    for p in (os.path.join(folder, "fundal.png"), os.path.join(privat, "original.png")):
        Image.open(p).convert("RGB").save(p)
    os.makedirs(os.path.join(folder, "fonturi"), exist_ok=True)
    flist = []
    for (fam, stil) in fonturi:
        g = gaseste_font(fam, stil)
        if g:
            p, famcss = g
            shutil.copy2(p, os.path.join(folder, "fonturi", os.path.basename(p)))
            flist.append({"font": fam, "stil": stil, "fisier": os.path.basename(p), "familie_css": famcss})
        else:
            flist.append({"font": fam, "stil": stil, "fisier": None, "familie_css": None})
    json.dump({"artboard_px": [round(2 * art["width"]), round(2 * art["height"])], "texte": inv, "fonturi": flist},
              open(os.path.join(privat, "inventar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{os.path.basename(folder)}: {len(inv)} texte, planșa {round(2*art['width'])}x{round(2*art['height'])} px, avertismente: {r.get('warnings')}")
    for x in inv:
        print(f"  [{x['nr']}] {x['text']!r:40.40} {x['font']}/{x['stil']} {x['marime_px']}px {x['culoare']} rot {x['rotatie']} cutie {x['cutie_px']}")
    for f in flist:
        print("  font:", f)


if __name__ == "__main__":
    main(sys.argv[1])
