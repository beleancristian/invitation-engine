"""Listeaza obiectele desenului dintr-o zona (in px, 1 pt = 2 px), ca sa aleg ce e text transformat in contururi.
Folosire: python obiecte.py <folder model> x y w h"""
import sys, os, json, shutil
MOTOR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MOTOR, "..", "..", "einvitatii.ro", "test-vectorcraft"))
from vc import VC


def obiecte_in_zona(doc, zona, intreg=True):
    x0, y0, w, h = [v / 2 for v in zona]
    x1, y1 = x0 + w, y0 + h
    out = []

    def walk(n, cale):
        b = n.get("bounds")
        if b and n.get("kind") != "Layer":
            bx0, by0, bx1, by1 = b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]
            inside = bx0 >= x0 and by0 >= y0 and bx1 <= x1 and by1 <= y1
            atinge = not (bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1)
            if (inside if intreg else atinge):
                out.append({"id": n["id"], "kind": n.get("kind"), "name": n.get("name"), "fill": n.get("fill"),
                            "px": [round(2 * bx0), round(2 * by0), round(2 * b["width"]), round(2 * b["height"])], "cale": cale})
                return  # un grup intreg in zona: nu mai cobor in el
        for c in n.get("children", []) or []:
            walk(c, cale + [n.get("kind")])
    for l in doc["layers"]:
        walk(l, [])
    return out


if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1]); zona = [float(v) for v in sys.argv[2:6]]
    cfg = json.load(open(os.path.join(folder, "model.json"), encoding="utf-8"))
    work = os.path.join(r"C:\Tools\vectorcraft\lucru", "obiecte.ai"); shutil.copy2(cfg["ai"], work)
    v = VC(cfg.get("vectorcraft") or ("0.7.0" if cfg.get("scoate_ids") else None))
    ver = os.path.basename(os.path.dirname(os.path.realpath(v.exe))).split("-")[1]
    print(f"VectorCraft {ver}: daca pui id-uri in scoate_ids, scrie si \"vectorcraft\": \"{ver}\" in model.json")
    try:
        v.tool("run_command", {"command": "document.open", "params": {"path": work}})
        doc = v.tool("inspect_document", {})
        for o in obiecte_in_zona(doc, zona):
            print(o)
    finally:
        v.close(); os.remove(work)
