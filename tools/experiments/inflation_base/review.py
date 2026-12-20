"""Package local-only measurements and indexed geometry as a portable review."""
import base64
import csv
import json
import sys
from pathlib import Path

import numpy as np
from quality import shell
from solve import export_surfaces

HERE = Path(__file__).resolve().parent
THREE = HERE.parents[1] / "vcp_placement_lab/node_modules/three"
LABELS = {"13336": "External oblique", "13358": "Latissimus dorsi", "13375": "Pectoralis minor",
          "13377": "Rectus abdominis", "13398": "Serratus anterior", "32547": "Infraspinatus",
          "34680": "Clavicular deltoid", "34682": "Acromial deltoid", "34684": "Posterior deltoid",
          "37697": "Lateral triceps", "79979": "Sternocostal pectoralis major"}


def encode(arr):
    dtype = "<f4" if arr.dtype.kind == "f" else "<u4"
    return base64.b64encode(arr.astype(dtype).tobytes()).decode("ascii")


def record(r):
    mode, code = r["case"].split("-FMA")
    group = "Docked" if mode == "input" else mode.title()
    label = LABELS.get(code, "FMA" + code) + " · " + group
    error = max(float(r[k]) for k in ("p95_target", "p95_shell"))
    return dict(name=label, vertices=r["vertices"], faces=r["faces"], error=round(error, 2),
                base=round(float(r["p95_base"]), 2), fixed=round(float(r["attached_p95"]), 2),
                hit=round(float(r["hit_percent"])), multiple=r["layered_mm1"],
                crossings=r["shell_crossings"], review=r["state"] == "review")


def geometry(root, row):
    case = row["case"]
    folder, stem = case.split("-")
    item = record(row)
    path = root / "measured" / (case + ".npz")
    with np.load(root/folder/(stem+".npz")) as source, np.load(path) as fit:
        for k in ["p", "g"]:
            item[k] = encode(source[k])
        for k in ["a", "b", "f"]:
            item[k] = encode(fit[k])
        delta = fit["direction"] * fit["thickness"][:, None]
        item.update(axis=fit["axis"].tolist(), delta=encode(delta))
        item["shell"] = encode(shell(fit["b"], fit["b"] + delta, fit["f"])[1])
    return item


def export_cases(root, rows):
    for row in rows:
        key = row["case"]
        folder = root/"meshes"/key
        folder.mkdir(parents=True, exist_ok=True)
        with np.load(root/"measured"/(key+".npz")) as fit:
            top = fit["b"] + fit["direction"] * fit["thickness"][:, None]
            export_surfaces(folder, fit["a"], fit["f"], fit["b"], top)


def main(root):
    table = csv.DictReader((root/"measured/results.csv").read_text().splitlines())
    rows = [r for r in table if r["state"] != "rejected"]
    export_cases(root, rows)
    data = {r["case"]: geometry(root, r) for r in rows}
    html = (HERE/"viewer.html").read_text(encoding="utf8")
    text = html.replace("THREE_CODE", (THREE/"build/three.cjs").read_text(encoding="utf8"))
    text = text.replace("LICENSE_TEXT", (THREE/"LICENSE").read_text(encoding="utf8"))
    scripts = ["slice.js", "viewer.js"]
    logic = "\n".join((HERE/file).read_text(encoding="utf8") for file in scripts)
    text = text.replace("LOGIC", logic)
    (root/"review.html").write_text(text.replace("PAYLOAD", json.dumps(data)), encoding="utf8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
