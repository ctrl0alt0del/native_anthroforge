"""Replay physical chest meshes from a T-pose project without modifying its anatomy."""

import argparse
import io
import json
import re
import subprocess
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from anthroforge.application import guide_build_plan, skeletal_volumes, skin_avbd_capture
from anthroforge.application.session import Session
from anthroforge.core.guide_passes import CombinedPass


def read_source(path):
    with zipfile.ZipFile(path) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        document = manifest["document"]
        key = document["guiding_surface"]["layers"][0]["stage"]["data"]
        info = manifest["skin_assets"][key]["metadata"]
        arrays = [np.load(io.BytesIO(archive.read(f"skin/{key}/source_{n}.npy")))
                  for n in ("vertices", "triangles")]
    names = {r["id"]: r["name"] for r in document["entities"]}
    return names, info, *arrays


def volumes(request, records, vertices, faces):
    v = f = 0
    table = {}
    for data in records:
        source = SimpleNamespace(**data)
        points = vertices[v:v + source.vertices]
        indices = faces[f:f + source.triangles]
        key = skin_avbd_capture.identity(source)
        table[key] = skeletal_volumes.source_volume(request, (source, points, indices, v))[1:]
        v, f = v + source.vertices, f + source.triangles
    return table


def selected(names, info):
    rows = info["construction"]["enclosures"]
    spine, chest, children = [], [], []
    for row in rows:
        name = names[row["source"]["owner"]]
        if "thoracic vertebra" in name:
            spine.append(row)
        elif re.search(r"rib$|sternum|manubrium|xiphoid", name, re.I):
            chest.append(row)
        elif "clavicle" in name:
            children.append(row)
    if len(chest) != 27 or not spine or not children:
        raise ValueError("Expected twelve mirrored ribs, three sternal pieces and a clavicle.")
    return spine, chest, children


def fixture(spine, chest, children, separate):
    root = spine[-1]["source"]["owner"]
    members = tuple(dict.fromkeys(row["source"]["owner"] for row in chest))
    item = CombinedPass("chest", root, "Chest", members)
    parents = {r["source"]["owner"]: root for r in chest}
    parents.update({r["source"]["owner"]: members[0] for r in children})
    entities = [SimpleNamespace(id=k, parent=p) for k, p in parents.items()]
    guide = SimpleNamespace(combined_passes=() if separate else (item,))
    return SimpleNamespace(entities=entities, guiding_surface=guide)


def capture(args, session):
    names, info, points, triangles = read_source(args.project)
    request = SimpleNamespace(engine=session.engine, cancel=0, minimum_thickness=info["scp_minimum_thickness"])
    table = volumes(request, info["sources"], points, triangles)
    groups = selected(names, info)
    doc = fixture(*groups, args.separate)
    records = [r for group in groups for r in group]
    rows = [dict(id=r["entity"], route="follow", settings={}, source=r["source"]) for r in records]
    steps, plan = guide_build_plan.compile_plan(doc, rows, {})
    skin_avbd_capture.write_frame(args.folder, table[steps[0]["id"]][0], None)
    skin_avbd_capture.write_meshes(args.folder / "bones.bin", [table[r["id"]] for r in steps])
    recipe = dict(frame="frame.bin", meshes="bones.bin", bones=steps, muscles=[], **plan)
    (args.folder / "recipe.json").write_text(json.dumps(recipe))
    (args.folder / "resume.json").write_text("{}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("project", "runtime", "folder"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--separate", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(parents=True)
    session = Session()
    try:
        capture(args, session)
    finally:
        session.close()
    execute(args)


def execute(args):
    bootstrap = Path(__file__).resolve().parents[1] / "src/anthroforge/avbd_runtime/bootstrap.py"
    root = args.runtime.resolve()
    start = time.perf_counter()
    command = [root / "python/python.exe", "-I", "-B", bootstrap, root, args.folder.resolve()]
    result = subprocess.run(command, cwd=root)
    print("Elapsed seconds", time.perf_counter() - start)
    print((args.folder / "output/result.json").read_text())
    result.check_returncode()


if __name__ == "__main__":
    main()
