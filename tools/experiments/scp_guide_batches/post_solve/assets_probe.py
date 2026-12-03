"""Round-trip five real enclosure checkpoints through the authoring resource store."""

import json
import os
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from anthroforge.application import skin_avbd_checkpoints as checkpoints
from anthroforge.application import skin_avbd_identity as identity
from anthroforge.application import storage
from anthroforge.native.mesh import GeometryEngine


def inputs(capture, out):
    out.mkdir()
    for name in ("bones.bin", "frame.bin", "recipe.json"):
        os.link(capture / name, out / name)


def make_bundles(runtime, capture, job):
    recipe = json.loads((capture / "recipe.json").read_text())
    prefixes = identity.prefixes(capture, identity.runtime(runtime))
    receipts = json.loads((job / "checkpoints.json").read_text())
    return [checkpoints.bundle(job, r, prefixes, recipe) for r in receipts]


def reopen(runtime, project, out, rows):
    engine = GeometryEngine(runtime.parent / "bin/af_native.dll")
    doc, resources = storage.read_package(project, engine)
    guide = replace(doc.guiding_surface, checkpoints=tuple(r.checkpoint for r in rows))
    resources.skin.update({r.checkpoint.resource: r.asset for r in rows})
    path = out / "qualification.anthroforgex"
    storage.atomic_save(path, replace(doc, guiding_surface=guide), resources)
    doc, resources = storage.read_package(path, engine)
    return SimpleNamespace(document=doc, resources=resources)


def restore(runtime, capture, job, out, project):
    inputs(capture, out)
    rows = make_bundles(runtime, capture, job)
    request = reopen(runtime, project, out, rows)
    _, kept = checkpoints.prepare(out, request, runtime)
    if len(kept) != 5 or kept[-1].asset.digest != rows[-1].asset.digest:
        raise ValueError("Application failed to select the copied counterpart prefix")
    files = json.loads(kept[-1].asset.metadata)["files"]
    record = dict(
        prefixes=len(kept), files=len(files), digest=kept[-1].asset.digest, archive=".anthroforgex"
    )
    (out / "bundles.json").write_text(json.dumps(record))


if __name__ == "__main__":
    restore(*map(Path, sys.argv[1:]))
