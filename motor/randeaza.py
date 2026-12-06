"""Motorul comun: construieste pagina unui model si o randeaza pe cazurile de test standard, cu verificare pe pixeli.
Folosire:
  python randeaza.py <folder model>                -> toate cazurile
  python randeaza.py <folder model> c1_ca_originalul l1_titlu_la_limita
  python randeaza.py <folder model> --cutii        -> desenul cu cutiile, pentru reglaj
Rezultate: <model>/teste/<caz>.png si raportul in consola."""
import json, urllib.parse, pathlib, datetime, re, sys, time, os
from playwright.sync_api import sync_playwright

MOTOR = pathlib.Path(__file__).parent
ZILE = ["Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"]
LUNI = ["Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie", "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie"]
LOCALITATI = {"targu mures": "Târgu Mureș", "tirgu mures": "Târgu Mureș", "timisoara": "Timișoara", "brasov": "Brașov", "iasi": "Iași",
              "bistrita": "Bistrița", "sighisoara": "Sighișoara", "reghin": "Reghin", "cluj": "Cluj", "braila": "Brăila", "constanta": "Constanța"}


def curat(t):
    import unicodedata
    t = (t or "").replace("ş", "ș").replace("Ş", "Ș").replace("ţ", "ț").replace("Ţ", "Ț")
    t = "".join(c for c in t if unicodedata.category(c)[0] in "LNPZ" or c in "-:,.!?/'()&+")
    t = re.sub(r"\s+", " ", t).strip(); t = re.sub(r"([!?.])\1+", r"\1", t)
    for k, v in LOCALITATI.items():
        t = re.sub(r"\b" + k + r"\b", v, t, flags=re.I)
    return t


def nr_lipit(t):
    """copia lui nrLipit() din sablon: „nr. 120” nu se rupe pe doua randuri"""
    return re.sub(r"\b(nr|bl|sc|ap|et)(\.?) +(?=[\dA-Z])", lambda m: m.group(1) + m.group(2) + " ", t, flags=re.I)


def tel(t):
    t = re.sub(r"(?<!\d)(07\d{2})(\d{3})(\d{3})(?!\d)", lambda m: m.group(1) + " " + m.group(2) + " " + m.group(3), t)
    # numarul de telefon nu se rupe pe doua randuri: spatiile din el devin spatii nedespartibile
    return re.sub(r"(07[\dx]{2})[ -]([\dx]{3})[ -]?([\dx]{3})", lambda m: " ".join(m.groups()) if " " in m.group(0) else m.group(0), t)


def nume(t):
    """prima litera mare la fiecare nume; „și” ramane mic („Ana și Ioana”); la cratima, si partea a doua („Ana-Maria”)"""
    def cuv(w):
        if w.lower() in ("și", "si"):
            return "și"
        return "-".join(p[:1].upper() + p[1:] for p in w.split("-"))
    return " ".join(cuv(w) for w in curat(t).split(" "))
def mare(t): t = curat(t); return t[:1].upper() + t[1:]
def ani(n): n = int(n); return "an" if n == 1 else ("de ani" if (n % 100 == 0 or n % 100 >= 20) else "ani")


def date(c):
    d = datetime.date.fromisoformat(c["data"])
    a = ani(c["varsta"])
    r = {"nume": nume(c["nume"]), "verb": "împlinesc" if c.get("gemeni") else "împlinește", "varsta": str(c["varsta"]),
         "ani": a, "varsta_ani": f'{c["varsta"]} {a}', "zi": ZILE[d.weekday()], "ora": c["ora"], "ora_s": c["ora"][:-3] if c["ora"].endswith(":00") else c["ora"], "data_nr": str(d.day),
         "luna": LUNI[d.month - 1], "luna3": LUNI[d.month - 1][:3].upper(), "luna3p": LUNI[d.month - 1][:3].upper() + "." if len(LUNI[d.month - 1]) > 3 else LUNI[d.month - 1].upper(), "zi3": ZILE[d.weekday()][:3].upper(), "an": str(d.year),
         "loc1": mare(c.get("loc1", "")) if c.get("loc1") else "", "loc2": curat(c.get("loc2", "")),
         "loc": mare(c["loc"]) if c.get("loc") else "", "titlu": mare(c["titlu"]) if c.get("titlu") else "",
         "extra": mare(c["extra"]) if c.get("extra") else "", "adresa": nr_lipit(mare(c["adresa"])) if c.get("adresa") else "",
         "oras": curat(c.get("oras", "")), "tel": tel(curat(c["tel"])), "cutii": c.get("cutii", False),
         "pentru": c.get("pentru", True), "fara_pentru": not c.get("pentru", True)}
    f, g = bool(c.get("fata")), bool(c.get("gemeni"))                  # fata/baiat, ca in sablon
    r["fata"] = f
    r["printul"] = ("Prințesele" if f else "Prinții") if g else ("Prințesa" if f else "Prințul")
    r["nostru"] = ("noastre" if f else "noștri") if g else ("noastră" if f else "nostru")
    r["loc_tot"] = r["loc"] or (r["loc1"] + (" " + r["loc2"] if r["loc2"] else ""))
    return r


CAZURI = [
    ("c1_ca_originalul", {"nume": "Mălina", "fata": True, "varsta": 6, "data": "2027-02-13", "ora": "12:00", "loc1": "Acasă", "loc2": "la Mălina", "adresa": "Str. Teilor 12", "oras": "Târgu Mureș", "tel": "0744-111222"}),
    ("c2_gemene", {"nume": "Ana și Ioana", "fata": True, "gemeni": True, "varsta": 6, "data": "2027-02-14", "ora": "11:30", "loc1": "La bunici,", "loc2": "în grădină", "adresa": "Str. Mihai Viteazul 7", "oras": "Reghin", "tel": "Mama 07xx xxx xxx"}),
    ("c3_nume_lung", {"nume": "Alexandra-Ștefania", "fata": True, "varsta": 10, "data": "2027-09-18", "ora": "16:30", "loc1": "Restaurantul", "loc2": "Pădurea Verde", "adresa": "Calea Sighișoarei nr. 120", "oras": "Târgu Mureș", "tel": "Tata Ștefan 07xx xxx xxx"}),
    ("c4_diacritice", {"nume": "Țuțu Ăștia", "varsta": 7, "data": "2027-05-01", "ora": "10:00", "loc1": "Acasă", "loc2": "la Țuțu", "adresa": "Str. Ștefan cel Mare 3", "oras": "Brăila", "tel": "0744-111222"}),
    ("c5_scris_neglijent", {"nume": "  maria   💕 ", "varsta": 1, "data": "2027-12-05", "ora": "17:30", "loc1": "la noi acasa", "loc2": "veniti!!!", "adresa": "str. florilor nr 3", "oras": "targu mures", "tel": "0744111222"}),
    ("l1_titlu_la_limita", {"nume": "Elsa", "fata": True, "varsta": 5, "data": "2027-01-23", "ora": "11:00", "loc1": "Acasă", "loc2": "la Elsa", "adresa": "Str. Teilor 12", "oras": "Târgu Mureș", "tel": "0744 111 222",
                            "titlu": "Vă așteptăm cu mare drag la petrecerea de ziua Elsei noastre!"}),
    ("l2_adresa_la_limita", {"nume": "Sofia", "fata": True, "varsta": 8, "data": "2027-03-06", "ora": "15:00", "loc1": "Restaurantul", "loc2": "Pădurea Verde", "adresa": "Calea Sighișoarei nr. 120", "oras": "Târgu Mureș", "tel": "0744 111 222"}),
    ("l3_titlu_mediu", {"nume": "Ilinca", "fata": True, "varsta": 6, "data": "2027-02-20", "ora": "12:00", "loc1": "Acasă", "loc2": "la Ilinca", "adresa": "Bd. 1 Decembrie 1918 nr. 7", "oras": "Reghin", "tel": "0744 111 222",
                        "titlu": "Hai la petrecerea Ilincăi!"}),
]


def construieste(folder, date_js=None):
    """pagina modelului = sablonul comun + setarile lui (fonturi, marime, campuri). date_js=None -> datele vin din adresa (#)."""
    cfg = json.load(open(folder / "model.json", encoding="utf-8"))
    from PIL import Image
    W, H = Image.open(folder / "fundal.png").size
    fonturi = "\n".join(f'@font-face{{font-family:"{g["css"]}";src:url("fonturi/{g["fisier"]}");'
                        f'{"font-weight:%s;" % g["greutate"] if g.get("greutate") else ""}{"font-style:%s;" % g["stil"] if g.get("stil") else ""}}}'
                        for g in cfg["fonturi"].values())
    s = (MOTOR / "sablon_baza.html").read_text(encoding="utf-8")
    s = s.replace("/*FONTURI*/", fonturi).replace("/*W*/", str(W)).replace("/*H*/", str(H))
    s = s.replace("/*MODEL*/", json.dumps(cfg, ensure_ascii=False))
    s = s.replace("/*DATE*/", date_js if date_js else "JSON.parse(decodeURIComponent(location.hash.slice(1)))")
    return s, W, H, cfg


def verificare_pixeli(folder, png, cfg):
    """orice pixel de text nou aflat la sub 6 px de ceva ce nu e fond permis = text peste desen.
    Fondurile permise: lista din model ("fonduri"), fiecare cu zona ei (implicit toata planșa) si culorile ei."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import binary_dilation, label
    a = np.array(Image.open(png).convert("RGB")).astype(int)
    f = np.array(Image.open(folder / "fundal.png").convert("RGB")).astype(int)
    nou = np.abs(a - f).sum(axis=2) > 90
    permis = np.zeros(f.shape[:2], bool)
    for fd in cfg.get("fonduri", [{"culori": ["#ffffff"], "tol": 50}]):
        z = fd.get("zona")
        m = np.zeros_like(permis)
        if fd.get("albastru") is not None:  # fond albastru cu nuante si margini (raze): albastrul domina rosul cu cel putin atat
            m |= (f[..., 2] - f[..., 0]) >= fd["albastru"]
        if fd.get("orice"):  # zona pe ilustratie (ex. titlul pe cer): orice fond e permis aici
            m[:] = True
        if fd.get("lum_min") is not None:  # fond deschis, dar neuniform (ex. panou alb transparent peste poza)
            m |= f.min(axis=2) >= fd["lum_min"]
        if fd.get("lum_max") is not None:  # fond inchis, dar neuniform (ex. tabla neagra cu textura)
            m |= f.max(axis=2) <= fd["lum_max"]
        for c in fd.get("culori", []):
            rgb = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)])
            m |= np.abs(f - rgb).max(axis=2) <= fd.get("tol", 40)
        if z:
            zm = np.zeros_like(permis); zm[z["y"]:z["y"] + z["h"], z["x"]:z["x"] + z["w"]] = True; m &= zm
        permis |= m
    if cfg.get("ignora_pete"):  # textura fondului (praf de creta, puncte): petele mici nu sunt desen
        lp, nl = label(~permis)
        if nl:
            sz = np.bincount(lp.ravel()); mici = sz < cfg["ignora_pete"]; mici[0] = False
            permis |= mici[lp]
    peste = nou & binary_dilation(~permis, iterations=cfg.get("distanta", 6))
    # zone cu alta distanta minima (ex. numele pe panglica: literele au voie pana aproape de marginea benzii)
    for fd in cfg.get("fonduri", []):
        if fd.get("zona") and fd.get("distanta") is not None:
            z = fd["zona"]; sl = (slice(z["y"], z["y"] + z["h"]), slice(z["x"], z["x"] + z["w"]))
            d = fd["distanta"]
            peste[sl] = nou[sl] & (binary_dilation(~permis, iterations=d)[sl] if d > 0 else ~permis[sl])
    lab, n = label(binary_dilation(peste, iterations=3))
    zone = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) > 12:
            zone.append(f"text peste desen la x{xs.min()}-{xs.max()}, y{ys.min()}-{ys.max()} ({len(ys)} px)")
    return zone


BRUT = "--brut" in sys.argv


def randeaza(folder, cazuri, cutii=False):
    folder = pathlib.Path(folder).resolve()
    html, W, H, cfg = construieste(folder)
    (folder / "sablon.html").write_text(html, encoding="utf-8")
    T = folder / "teste"; T.mkdir(exist_ok=True)
    rez = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel="msedge", headless=True)
        for nume_f, c in cazuri:
            d = date(c) if not BRUT else dict(c); d["cutii"] = cutii  # BRUT: datele din formular le pregateste sablonul (pregateste() in JS)
            pg = br.new_page(viewport={"width": W, "height": H}); t0 = time.time()
            pg.goto((folder / "sablon.html").as_uri() + "#" + urllib.parse.quote(json.dumps(d, ensure_ascii=False)))
            pg.wait_for_function("window.gata===true", timeout=30000); pg.wait_for_timeout(150)
            out = T / f"{nume_f}{'_cutii' if cutii else ''}.png"
            pg.screenshot(path=str(out))
            qa = pg.evaluate("window.qa") + ([] if cutii else verificare_pixeli(folder, out, cfg))
            rez.append((nume_f, round(time.time() - t0, 1), qa, pg.evaluate("window.marimi")))
            pg.close()
        br.close()
    return rez


if __name__ == "__main__":
    folder = sys.argv[1]
    arg = [a for a in sys.argv[2:] if not a.startswith("--")]
    cutii = "--cutii" in sys.argv
    sel = [c for c in CAZURI if not arg or c[0] in arg]
    for nume_f, t, qa, m in randeaza(folder, sel, cutii):
        print(f"{nume_f} ({t} s): {'OK' if not qa else ''}")
        for q in qa:
            print("   -", q)
