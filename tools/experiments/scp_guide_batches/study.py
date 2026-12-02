"""Replay Follow pairs or compare two explicit Fill geometries without editing the project."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from anthroforge.application import guiding_surface, skin_avbd_capture, storage
from anthroforge.core.skin_avbd_settings import decode
from anthroforge.native.mesh import GeometryEngine


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path, help="New directory for accepted meshes and receipts")
    parser.add_argument("--dist", required=True, type=Path, help="Packaged AnthroForge.dist")
    parser.add_argument("--fill", help="Authored SCP ID at the root of an isolated Fill comparison")
    parser.add_argument("--serial", action="store_true", help="Run the sequential Follow control")
    parser.add_argument(
        "--width",
        type=int,
        help="Also batch independent authored SCPs, up to this many physical inputs",
    )
    parser.add_argument("--limit", type=int, help="Run a prefix of the Follow recipe")
    return parser.parse_args()


def capture_project(args):
    runtime = args.dist.resolve() / "anthroforge/_runtime"
    engine = GeometryEngine(runtime / "bin/af_native.dll")
    doc, resources = storage.read_package(args.project, engine)
    capture = guiding_surface.capture(engine, doc, resources, 0)
    request = SimpleNamespace(
        engine=engine, document=doc, resources=resources, capture=capture, cancel=0, skeletal=True
    )
    return runtime / "avbd", request


def indexed_mesh(row):
    _, vertices, faces, first = row
    used, mapping = np.unique(faces - first, return_inverse=True)
    return vertices[used], mapping.reshape(faces.shape).astype("<i4"), 0


def fill_inputs(args, request, folder):
    from tools.experiments.scp_guide_batches.tree import fill_subtree

    table = skin_avbd_capture.indexed_surfaces(request.capture)
    members, edges = fill_subtree(request.document, args.fill, table)
    geometry = [indexed_mesh(table[key]) for key in members]
    skin_avbd_capture.write_meshes(folder / "bones.bin", geometry)
    config = decode(request.document.guiding_surface.draft_settings.configuration("AVBD"))
    write_project_frame(request, folder, table, config)
    settings = skin_avbd_capture.recipe_settings(request)
    return dict(
        settings, members=members, edges=edges, material_length_ratio=config.material_length_ratio
    )


def write_project_frame(request, folder, table, config):
    plan = json.loads(config.plan)
    plan.pop("muscles", None)
    ordered, _ = skin_avbd_capture.stage_lists(request.document, table, plan)
    skin_avbd_capture.write_frame(folder, table[ordered[0]["id"]][1], plan.get("normalization"))


def follow_inputs(args, request, folder):
    skin_avbd_capture.stage(folder, request)
    path = folder / "recipe.json"
    recipe = json.loads(path.read_text())
    if args.limit is not None:
        if not 1 <= args.limit <= len(recipe["bones"]):
            raise ValueError("Prefix length must be within the captured recipe.")
        recipe["bones"] = recipe["bones"][: args.limit]
    if any(row["route"] != "follow" for row in recipe["bones"]):
        raise ValueError("The paired-extrusion comparison currently supports Follow Geometry.")
    path.write_text(json.dumps(recipe))
    from tools.experiments.scp_guide_batches.tree import schedule

    return {"waves": schedule(request.document, recipe["bones"], 1 if args.serial else args.width)}


def run_worker(runtime, folder, out):
    script = Path(__file__).with_name("execute.py").resolve()
    args = [runtime / "python/python.exe", "-I", "-B", script, runtime, folder, out]
    system = Path(os.environ["SystemRoot"])
    env = dict(
        os.environ,
        PATH=os.pathsep.join(map(str, (runtime / "python", system / "System32", system))),
    )
    subprocess.run(args, cwd=runtime, env=env, check=True)


def validate_options(args):
    if args.fill and (args.serial or args.limit is not None or args.width):
        raise ValueError("Use Follow Geometry scheduling options only with a Follow replay.")
    if args.width is not None and (args.width < 2 or args.serial):
        raise ValueError("Use a batch width of at least two with the joint solver.")


def main():
    args = arguments()
    validate_options(args)
    runtime, request = capture_project(args)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as name:
        folder = Path(name)
        params = (
            fill_inputs(args, request, folder)
            if args.fill
            else follow_inputs(args, request, folder)
        )
        (folder / "study.json").write_text(json.dumps(params))
        run_worker(runtime, folder, out)


if __name__ == "__main__":
    main()
