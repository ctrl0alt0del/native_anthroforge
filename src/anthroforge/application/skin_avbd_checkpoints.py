"""Capture portable checkpoint resources before the worker directory is released."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from anthroforge.avbd_runtime.build_tree import GuideBuildTree, verify_cursor
from anthroforge.core.skin_checkpoints import Checkpoint, matching

from . import skin_avbd_identity as identity
from . import skin_checkpoint_assets as assets

VERSION = 11


def prepare(folder: Path, request: Any, root: Path) -> tuple[Any, ...]:
    prefixes = identity.prefixes(folder, identity.runtime(root))
    records = reusable_records(request)
    recipe = json.loads((folder / "recipe.json").read_text())
    from . import guide_continuation
    prefixes = guide_continuation.prepare(folder, request, recipe, prefixes[0]), prefixes[1]
    nodes = GuideBuildTree.read(recipe).nodes
    skeletal = matching(records, prefixes[0], "AVBD", VERSION)
    for node, row in zip(nodes, skeletal, strict=False):
        if row.kind != "ENCLOSURE" or row.source != node.key:
            raise ValueError("Mismatched guide checkpoint identity.")
    tissue = latest_tissue(records, prefixes[1]) if len(skeletal) == len(nodes) else None
    kept = (*skeletal, *((tissue,) if tissue else ()))
    save_resume(folder, request, skeletal, tissue, recipe)
    return prefixes, restored_bundles(kept, request.resources.skin)


def reusable_records(request):
    guide = request.document.guiding_surface
    target = getattr(request, "target", "")
    if not target:
        return guide.checkpoints
    before = guide.layers[:guide.index(target)]
    prefixes = {row.prefix for row in before if row.enclosure and not row.transported}
    return tuple(record for record in guide.checkpoints if record.prefix in prefixes)


def restored_bundles(records, resources):
    return tuple(assets.Bundle(r, resources[r.resource], reused=True) for r in records)


def save_resume(folder, request, skeletal, tissue, recipe):
    resume = {}
    for row in (*skeletal[-1:], *((tissue,) if tissue else ())):
        path = folder / ("resume-" + row.kind)
        state = assets.restore(request.resources.skin[row.resource], path)
        if row.kind == "ENCLOSURE":
            cursor = verify_cursor(GuideBuildTree.read(recipe), state, recipe["bones"])
            if cursor != len(skeletal):
                raise ValueError("Guide checkpoint cursor does not match the prefix.")
        resume[row.kind] = dict(folder=str(path), state=state)
    (folder / "resume.json").write_text(json.dumps(resume), encoding="utf-8")


def latest_tissue(records: Any, prefixes: tuple[str, ...]) -> Checkpoint | None:
    index = {
        r.prefix: r
        for r in records
        if r.builder == "AVBD" and r.version == VERSION and r.kind == "DISPLACEMENT"
    }
    return next((index[p] for p in reversed(prefixes) if p in index), None)


def collect(folder: Path, prepared: Any, accepted: bool) -> tuple[assets.Bundle, ...]:
    prefixes, kept = prepared
    path = folder / "output/checkpoints.json"
    rows = json.loads(path.read_text()) if path.is_file() else []
    recipe = json.loads((folder / "recipe.json").read_text())
    validate_receipts(rows, kept, recipe, accepted)
    all_bundles = list(kept)
    for row in rows:
        all_bundles.append(bundle(folder / "output", row, prefixes, recipe))
    from .guide_queue import validate_completion
    validate_completion(recipe, all_bundles, accepted)
    bones = {b.checkpoint.source: b for b in all_bundles if b.checkpoint.kind == "ENCLOSURE"}
    tissues = [b for b in all_bundles if b.checkpoint.kind == "DISPLACEMENT"]
    return (*bones.values(), *tissue_retention(tissues, accepted))


def validate_receipts(rows, kept, recipe, accepted):
    tree = GuideBuildTree.read(recipe)
    cursor = sum(b.checkpoint.kind == "ENCLOSURE" for b in kept)
    for receipt in rows:
        if receipt["kind"] == "ENCLOSURE":
            completed = verify_cursor(tree, receipt["state"], recipe["bones"])
            if receipt["index"] != cursor or completed != cursor + 1:
                raise ValueError("Out-of-order guide checkpoint.")
            cursor = completed
        elif cursor != len(tree.nodes):
            raise ValueError("Premature displacement checkpoint.")
    if accepted and cursor != len(tree.nodes):
        raise ValueError("Missing guide checkpoint.")


def tissue_retention(bundles: Any, accepted: bool) -> tuple[assets.Bundle, ...]:
    if not bundles:
        return ()
    last = bundles[-1]
    if accepted:
        return (replace(last, checkpoint=replace(last.checkpoint, durable=True)),)
    durable = next((b for b in reversed(bundles) if b.checkpoint.durable), None)
    return (durable, last) if durable and durable != last else (last,)


def bundle(output: Path, row: Any, prefixes: Any, recipe: Any) -> assets.Bundle:
    kind, index = row["kind"], row["index"]
    if kind not in ("ENCLOSURE", "DISPLACEMENT") or type(index) is not int or index < 0:
        raise ValueError("Invalid AVBD checkpoint receipt.")
    key, offset = ("operations", 0) if kind == "ENCLOSURE" else ("muscles", 1)
    source = recipe[key][index]["key" if offset == 0 else "id"]
    prefix = prefixes[offset][index]
    files = {name: owned_file(output, path).read_bytes() for name, path in row["files"].items()}
    state = construction(row, recipe, kind, index)
    asset = assets.create(files, state)
    record = Checkpoint("AVBD", VERSION, kind, source, prefix, asset.digest, kind == "ENCLOSURE")
    return assets.Bundle(record, asset)


def construction(row, recipe, kind, index):
    state = row["state"]
    if kind == "ENCLOSURE":
        from .guide_queue import enclosure

        action = enclosure(GuideBuildTree.read(recipe).nodes[index], recipe["bones"])
        state = dict(state, construction=action.type.value)
    return state


def owned_file(output: Path, name: str) -> Path:
    path = (output / assets.relative_name(Path(name).as_posix())).resolve()
    if output.resolve() not in path.parents:
        raise ValueError("AVBD checkpoint escaped its owned run directory.")
    return path
