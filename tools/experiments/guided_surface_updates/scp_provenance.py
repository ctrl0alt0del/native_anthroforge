"""Recheck immutable inputs and compare physical-source content across captured edits."""
# ruff: noqa: E402 -- isolated runtime selection precedes application imports.

import json
import subprocess
import zipfile
from itertools import pairwise

from environment import INVENTORY, OUTPUT, ROOT, RUNTIME, configure, digest, write_json

configure()
from anthroforge.application.skin_avbd_identity import mesh_digests


def entity_names():
    with zipfile.ZipFile(INVENTORY) as archive:
        document = json.loads(archive.read("manifest.json"))["document"]
    return {entity["id"]: entity["name"] for entity in document["entities"]}


def source_changes(first, second):
    before, after = mesh_digests(first / "bones.bin"), mesh_digests(second / "bones.bin")
    recipe = json.loads((second / "recipe.json").read_text())
    changed = {i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b}
    names = entity_names()
    return [
        dict(
            index=b["mesh_index"],
            name=names[b["source"]["owner"]],
            instance=b["source"]["instance"],
        )
        for b in recipe["bones"]
        if b["mesh_index"] in changed
    ]


def comparisons():
    labels = ("01-sternum-first", "02-sternum-reversal", "03-toe-warm")
    folders = [next((OUTPUT / "scp-end-to-end" / name).glob("afskin-*")) for name in labels]
    return [
        dict(before=a.parent.name, after=b.parent.name, changed=source_changes(a, b))
        for a, b in pairwise(folders)
    ]


def provenance():
    paths = [INVENTORY, OUTPUT / "synthetic-muscles.anthroforge", RUNTIME / "bin/af_native.dll"]
    paths.append(RUNTIME / "avbd/avbd-sources.zip")
    scripts = sorted((ROOT / "tools/experiments/guided_surface_updates").glob("scp_*.py"))
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return dict(
        analysis_revision=revision,
        files={str(p): dict(bytes=p.stat().st_size, sha256=digest(p)) for p in paths},
        experiment_sources={p.name: digest(p) for p in scripts},
        source_changes=comparisons(),
    )


if __name__ == "__main__":
    write_json(OUTPUT / "scp-profile-provenance.json", provenance())
