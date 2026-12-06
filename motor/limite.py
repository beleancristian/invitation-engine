"""Cate caractere incap in campurile libere ale unui model (varianta A): texte tot mai lungi, pana pica verificarea.
Folosire: python limite.py <folder model> [camp ...]   (implicit: campurile din "limite" din model.json)"""
import sys, json, pathlib
import randeaza as R

TEXT = "Vă așteptăm cu mare drag la petrecerea noastră de la locul de joacă din oraș, cu tort, baloane și multe surprize pentru toți copiii"


def taie(n): return TEXT[:n].rsplit(" ", 1)[0] if len(TEXT) > n else TEXT


def limite(folder, campuri=None):
    folder = pathlib.Path(folder).resolve()
    cfg = json.load(open(folder / "model.json", encoding="utf-8"))
    campuri = campuri or cfg.get("limite", [])
    baza = dict(R.CAZURI)["c1_ca_originalul"]
    rez = {}
    # limita = cel mai lung text pentru care TOATE textele mai scurte (cuvant cu cuvant) incap;
    # nu caut binar: unele lungimi pica si cand o lungime mai mare trece (ruperea pe randuri difera)
    praguri = sorted({len(taie(n)) for n in range(6, len(TEXT) + 1)})
    for camp in campuri:
        bun_pana = 0
        for n in praguri:
            c = dict(baza)
            if camp in ("loc", "loc_tot"):
                c.pop("loc1", None); c.pop("loc2", None); c["loc"] = taie(n)
            elif camp in ("adresa_oras", "adresa"):
                c["adresa"] = taie(n); c["oras"] = ""
            else:
                c[camp] = taie(n)
            if R.randeaza(folder, [("_limita", c)])[0][2]:
                break
            bun_pana = n
        rez[camp] = len(taie(bun_pana)) if bun_pana else 0
        print(f"{camp}: {rez[camp]} caractere -> {taie(bun_pana)!r}")
    (folder / "teste" / "_limita.png").unlink(missing_ok=True)
    cfg["limite_caractere"] = {**cfg.get("limite_caractere", {}), **rez}
    json.dump(cfg, open(folder / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rez


if __name__ == "__main__":
    limite(sys.argv[1], sys.argv[2:] or None)
