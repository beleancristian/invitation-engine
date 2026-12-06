"""Pachetul unui model pentru site (einvitatii.ro): tot ce trebuie ca sa se faca invitatia pe server si previzualizarea in browser.
Scrie in Atelier invitatii/export/<model>/:
  sablon.html, sablon_<varianta>.html   pagina modelului; site-ul inlocuieste /*DATE*/ cu datele din formular (JSON, asa cum le scrie
                                        parintele: nume, varsta, data AAAA-LL-ZZ, ora, loc, adresa, oras, tel, titlu, gemeni, pentru)
                                        plus, la nevoie: "filigran": true (previzualizare) si "scara": 0.5 (jumatate de rezolutie)
  fundal*.png, texturi, fonturi/        fisierele citite de sablon (pe Gotenberg se trimit toate in acelasi folder, fara „fonturi/”)
  mini_<varianta>.jpg                   poza mica pentru alegerea imaginii
  formular.json                         campurile formularului, limitele de caractere, variantele, marimea paginii
Folosire: python exporta.py <model> [<model> ...] | --toate"""
import sys, json, re, shutil, pathlib, datetime
from PIL import Image
import randeaza as R

MOD = pathlib.Path(__file__).parent.parent / "modele"
EXP = pathlib.Path(__file__).parent.parent / "export"
NUME = {"ariel-69": "Ariel", "barbie-1": "Barbie", "brawl-stars-1": "Brawl Stars 1", "brawl-stars-2": "Brawl Stars 2", "brawl-stars-3": "Brawl Stars 3", "brawl-stars-4": "Brawl Stars 4", "cars-66": "Cars",
        "fortnite-1": "Fortnite 1", "fortnite-2": "Fortnite 2", "fortnite-5": "Fortnite 5", "fortnite-12": "Fortnite 12", "frozen-1": "Frozen 1", "frozen-3": "Frozen 3", "frozen-5": "Frozen 5",
        "hot-wheels-65": "Hot Wheels", "lego-1": "Lego", "lego-2": "Lego 2", "lego-3": "Lego 3", "lego-ninjago-1": "Lego Ninjago 1", "lego-ninjago-3": "Lego Ninjago 3", "lego-ninjago-2": "Lego Ninjago", "mickey-1": "Mickey", "minecraft-1": "Minecraft",
        "minnie-1": "Minnie", "unicorn-54": "Unicorn 54", "aniversare-11": "Clasic cu tort 11", "stitch-2": "Stitch 2", "pokemon-3": "Pokemon 3", "minnie-2": "Minnie 2", "minnie-3": "Minnie 3", "mickey-3": "Mickey 3", "barbie-2": "Barbie 2", "frozen-2": "Frozen 2", "frozen-6": "Frozen 6", "fortnite-3": "Fortnite 3", "fortnite-6": "Fortnite 6", "fortnite-7": "Fortnite 7", "fortnite-11": "Fortnite 11", "fortnite-13": "Fortnite 13", "printesa-5": "Prințesa 5", "printesa-6": "Prințesa 6", "printesa-7": "Prințesa 7", "printesa-8": "Prințesa 8", "printesa-9": "Prințesa 9", "printesa-10": "Prințesa 10", "printesa-11": "Prințesa 11", "printesa-12": "Prințesa 12", "printesa-13": "Prințesa 13", "printesa-14": "Prințesa 14", "frozen-4": "Frozen 4", "minions-3": "Minioni 3", "minions-6": "Minioni 6", "lol-1": "LOL Surprise 1", "lol-3": "LOL Surprise 3", "mickey-2": "Mickey 2", "unicorn-4": "Unicorn 4", "aniversare-15": "Clasic cu leu 15", "aniversare-9": "Clasic cu prințesă 9", "hot-wheels-2": "Hot Wheels 2", "ariel-2": "Ariel 2", "cars-2": "Cars 2", "printesa-1": "Prințesa", "printese-3": "Prințese", "spiderman-1": "Spiderman 1", "spiderman-2": "Spiderman 2", "bluey-2": "Bluey 2", "cocomelon-2": "Cocomelon 2", "demon-hunters-2": "KPop Demon Hunters 2", "fotbal-2": "Fotbal 2", "dinozauri-2": "Dinozauri 2", "roblox-2": "Roblox 2", "venom-2": "Venom"}
# ce cheie din sablon cere ce camp din formular
CERE = {"nume": "nume", "verb": "gemeni", "varsta": "varsta", "ani": "varsta", "varsta_ani": "varsta",
        "zi": "data", "data_nr": "data", "luna": "data", "luna3": "data", "zi3": "data", "an": "data",
        "ora": "ora", "ora_s": "ora", "loc": "loc", "loc1": "loc", "loc2": "loc", "loc_tot": "loc",
        "titlu": "titlu", "extra": "extra", "adresa": "adresa", "oras": "oras", "tel": "tel", "pentru": "pentru", "fara_pentru": "pentru", "fata": "fata", "printul": "fata", "nostru": "fata"}
ORDINE = ["nume", "gemeni", "fata", "varsta", "data", "ora", "loc", "adresa", "oras", "tel", "titlu", "extra", "pentru"]


def campuri_folosite(cfg):
    s = json.dumps(cfg["campuri"], ensure_ascii=False)
    chei = set(re.findall(r"\{(\w+)(?:\|\w+)?\}", s))
    chei |= {c["doar_daca"] for c in cfg["campuri"] if c.get("doar_daca")}
    chei |= {d["doar_daca"] for d in cfg.get("desen", []) if d.get("doar_daca")}
    return {CERE[k] for k in chei if k in CERE} | {"gemeni"}


def titlu_implicit(cfg):
    for c in cfg["campuri"]:
        t = c.get("text")
        if c["id"] == "titlu" and isinstance(t, list):
            fix = [x for x in t if "{" not in x]
            if fix:
                return fix[0].replace("\n", " ")
    return None


def formular(model, cfg, W, H, variante):
    L = cfg.get("limite_caractere", {})
    f = campuri_folosite(cfg)
    reg = {
        "nume": {"obligatoriu": True, "max": 24},
        "gemeni": {"tip": "bifa", "nota": "„Ana și Ioana”; verbul devine „împlinesc”"},
        "fata": {"tip": "bifa", "implicit": False, "nota": "invitatie pentru fata: „Prințesa noastră” in loc de „Prințul nostru” (la gemeni: „Prințesele noastre” / „Prinții noștri”)"},
        "varsta": {"obligatoriu": True, "min": 1, "max": 18},
        "data": {"obligatoriu": True, "format": "AAAA-LL-ZZ", "nota": "de azi pana la cel mult 12 luni"},
        "ora": {"obligatoriu": True, "format": "HH:MM", "pas_minute": 15, "intre": ["08:00", "22:00"]},
        "loc": {"obligatoriu": True, "max": L.get("loc") or L.get("loc_tot")},
        "adresa": {"obligatoriu": False, "max": L.get("adresa_oras") or L.get("adresa"),
                   "max_impreuna_cu_orasul": "adresa_oras" in L},
        "oras": {"obligatoriu": False},
        "tel": {"obligatoriu": False, "nota": "10 cifre, incepe cu 07; poate avea un nume in fata"},
        "titlu": {"obligatoriu": False, "max": L.get("titlu"), "implicit": titlu_implicit(cfg)},
        "extra": {"obligatoriu": False, "max": L.get("extra")},
        "pentru": {"tip": "bifa", "implicit": False, "nota": "rand „Pentru: ____” pentru invitatia tiparita"},
    }
    return {
        "model": model, "nume": NUME.get(model) or cfg.get("nume_site") or model, "latime": W, "inaltime": H, "orientare": "peisaj" if W > H else "portret",
        "campuri": [{"cheie": k, **{a: b for a, b in reg[k].items() if b is not None}} for k in ORDINE if k in f],
        "variante": variante,
        "date_de_proba": dict(R.CAZURI)["c1_ca_originalul"],
        "generat": datetime.date.today().isoformat(),
    }


def exporta(model):
    src = MOD / model; out = EXP / model
    (out / "fonturi").mkdir(parents=True, exist_ok=True)  # nu se sterge folderul: Google Drive il tine blocat (desktop.ini)
    cfg0 = json.load(open(src / "model.json", encoding="utf-8"))
    for g in cfg0["fonturi"].values():
        shutil.copy2(src / "fonturi" / g["fisier"], out / "fonturi" / g["fisier"])
    for c in cfg0["campuri"]:
        if c.get("textura"):
            shutil.copy2(src / c["textura"]["fisier"], out / c["textura"]["fisier"])
    # variantele: originalul + variante/fundal_<v>.png (cu variante/model_<v>.json, daca varianta are setari proprii)
    lista = [("original", src / "fundal.png", src / "model.json")]
    vd = src / "variante"
    if vd.exists():
        for p in sorted(vd.glob("fundal_*.png")):
            v = p.stem[len("fundal_"):]
            mj = vd / f"model_{v}.json"
            lista.append((v, p, mj if mj.exists() else src / "model.json"))
    variante = []
    for v, fundal, mj in lista:
        cfg = json.load(open(mj, encoding="utf-8"))
        nf = "fundal.png" if v == "original" else f"fundal_{v}.png"
        shutil.copy2(fundal, out / nf)
        # sablonul se construieste din folderul modelului (marimea din fundal.png), apoi primeste fundalul variantei
        tmp = pathlib.Path("C:/Tools/vectorcraft/lucru/_export_tmp"); tmp.mkdir(parents=True, exist_ok=True)  # in afara Drive-ului
        shutil.copy2(fundal, tmp / "fundal.png"); shutil.copy2(mj, tmp / "model.json")
        html, W, H, _ = R.construieste(tmp, "/*DATE*/")
        for x in tmp.iterdir():
            x.unlink()
        html = html.replace('url("fundal.png")', f'url("{nf}")')
        ns = "sablon.html" if v == "original" else f"sablon_{v}.html"
        (out / ns).write_text(html, encoding="utf-8")
        im = Image.open(fundal).convert("RGB"); im.thumbnail((360, 360)); im.save(out / f"mini_{v}.jpg", quality=82)
        variante.append({"id": v, "sablon": ns, "fundal": nf, "miniatura": f"mini_{v}.jpg"})
    # ce a ramas de la un export mai vechi (variante scoase) iese
    pastrez = {x for v in variante for x in (v["sablon"], v["fundal"], v["miniatura"])}
    for p in list(out.glob("sablon*.html")) + list(out.glob("fundal*.png")) + list(out.glob("mini_*.jpg")):
        if p.name not in pastrez:
            p.unlink()
    W, H = Image.open(src / "fundal.png").size
    # limitele: cea mai mica dintre original si variantele cu setari proprii (formularul e unul singur)
    cfgf = json.loads(json.dumps(cfg0))
    for v, fundal, mj in lista:
        lv = json.load(open(mj, encoding="utf-8")).get("limite_caractere", {})
        for k, n in lv.items():
            if k in cfgf.get("limite_caractere", {}):
                cfgf["limite_caractere"][k] = min(cfgf["limite_caractere"][k], n)
    json.dump(formular(model, cfgf, W, H, variante), open(out / "formular.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out, variante


if __name__ == "__main__":
    modele = sorted(p.parent.name for p in MOD.glob("*/model.json")) if "--toate" in sys.argv else [a for a in sys.argv[1:] if not a.startswith("--")]
    for m in modele:
        out, v = exporta(m)
        f = json.load(open(out / "formular.json", encoding="utf-8"))
        print(f"{m}: {len(v)} variante | campuri: {', '.join(c['cheie'] + ('/' + str(c['max']) if c.get('max') and c['cheie'] not in ('nume', 'varsta') else '') for c in f['campuri'])}")
