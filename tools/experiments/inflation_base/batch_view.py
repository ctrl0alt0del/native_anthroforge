"""Build a standalone paired section viewer. Geometry stays in the local output."""
import json
import sys
from pathlib import Path

import numpy as np
from batch_report import load, rows
from review import HERE, LABELS, encode

NAMES = {**LABELS, "22354": "Sartorius", "22548": "Extensor digitorum longus",
         "38479": "Flexor digitorum profundus", "38501": "Extensor digitorum"}


def surface(v, f):
    return {"v": encode(v), "f": encode(f)}


def fitted(root, key):
    folder = "control_results" if key.startswith("saved") else "measured"
    with np.load(root/folder/(key+".npz")) as model:
        b = model["b"]
        c = b + model["direction"]*model["thickness"][:, None]
        return dict(b=encode(b), c=encode(c))


def index_row(cases, row):
    code = row["case"].split("FMA")[1]
    cases.setdefault(code, {"name": NAMES[code], "rows": []})["rows"].append(row)
    return code


def assemble(root):
    guides, targets, cases = {}, {}, {}
    for row in rows(root/"checkpoints.csv"):
        code = index_row(cases, row)
        if not row["vertices"]:
            continue
        with load(root, row["case"]) as data:
            if row["guide"] not in guides:
                guides[row["guide"]] = surface(data["v"], data["t"])
            if code not in targets:
                targets[code] = surface(data["p"], data["g"])
            row["a"] = surface(data["a"], data["f"])
        if row["shell_p95"]:
            row.update(fitted(root, row["case"]))
    return dict(guides=guides, targets=targets, cases=cases)


def viewer(root):
    html = (HERE/"batch_view.html").read_text(encoding="utf-8")
    scripts = ["slice.js", "batch_view.js"]
    logic = "\n".join((HERE/name).read_text(encoding="utf-8") for name in scripts)
    data = json.dumps(assemble(root), separators=(",", ":")).replace("</", "<\\/")
    page = html.replace("LOGIC", logic).replace("PAYLOAD", data)
    (root/"compare.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    viewer(Path(sys.argv[1]))
