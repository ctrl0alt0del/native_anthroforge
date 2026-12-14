"""Compile authored policies and physical records into source-neutral operations."""

import json
from collections import Counter
from dataclasses import asdict

from . import guide_batch_plan
from anthroforge.avbd_runtime.build_tree import PROTOCOL, BuildNode, GuideBuildTree, Patch
from anthroforge.core import guide_passes, skin_avbd_settings, skin_source_policy, skin_tree


def conflict(document, sources):
    guide = document.guiding_surface
    members = guide_passes.membership(guide.combined_passes)
    if not members:
        return ""
    config = skin_avbd_settings.decode(guide.draft_settings.configuration("AVBD"))
    if "bones" in json.loads(config.plan):
        return "Remove the explicit bone plan before using combined Qhull passes."
    counts = Counter(r.owner for r in sources)
    policies = dict(skin_tree.preorder(document))
    return member_issue(document, members, counts, policies)


def member_issue(doc, members, counts, policies):
    first = next((k for k in policies if counts[k]), None)
    for key, item in members.items():
        label = f"{item.label} under {doc.entity(item.parent_id).name}"
        if not counts[key]:
            return f"{label} needs geometry from {doc.entity(key).name}."
        if skin_source_policy.route(policies[key]) != "follow":
            return f"{label} requires Follow geometry on {doc.entity(key).name}."
        if key == first and sum(counts[k] for k in item.member_ids) > 1:
            return f"{label} needs a single-surface seed before this extension."
    return ""


def compile_plan(document, rows, plan, batches=()):
    passes = document.guiding_surface.combined_passes
    if (any(b.members for b in batches) or any(p.member_ids for p in passes)) and "bones" in plan:
        raise ValueError("Remove the explicit bone plan before grouping guide inputs.")
    check_members(rows, batches, passes)
    ordered, nodes = [], []
    parents = {e.id: e.parent for e in document.entities}
    for op, edges, terminal in guide_batch_plan.schedule(rows, batches, passes, parents):
        node = compile_operation(op, edges, terminal, len(ordered))
        nodes.append(node)
        ordered.extend(op.rows)
    tree = GuideBuildTree(tuple(nodes)).validate(len(ordered))
    return ordered, dict(protocol=PROTOCOL, operations=[encoded(n) for n in tree.nodes])


def check_members(rows, batches, passes):
    physical = [(r["source"]["owner"], r["source"].get("instance", "")) for r in rows]
    if len(physical) != len(set(physical)):
        raise ValueError("Duplicate physical guide input.")
    present = {owner for owner, _ in physical}
    if guide_passes.membership(passes).keys() - present:
        raise ValueError("Missing physical input for a combined Qhull pass.")
    for batch in batches:
        if absent := set(batch.members) - present:
            raise ValueError(f"{batch.label}: missing physical inputs {sorted(absent)}.")


def encoded(node):
    result = asdict(node)
    if not node.bridges:
        result.pop("bridges")
    if node.batch is None:
        result["patches"] = [dict(slots=p.slots) for p in node.patches]
    return result


def compile_operation(op, edges, terminal, start):
    slots = tuple(range(start, start + len(op.rows)))
    for slot, row in zip(slots, op.rows, strict=True):
        row.update(mesh_index=slot, name=f"bone-{slot}")
    if op.batch:
        return guide_batch_plan.node(op, edges, terminal, start)
    parent = next(iter(edges), "")
    if op.standalone:
        configure_patch(op.standalone, op.rows, start)
        return BuildNode(op.key, parent, (Patch(slots),), False)
    return BuildNode(op.key, parent, tuple(Patch((slot,)) for slot in slots))


def predecessor(key, completed, parents):
    while key and key not in completed:
        key = parents.get(key, "")
    return completed.get(key, "")


def configure_patch(item, batch, start):
    if not start:
        if len(batch) > 1:
            raise ValueError(f"{item.label} needs a single-surface seed before this extension.")
        return
    if any(r.get("settings") != batch[0].get("settings") for r in batch):
        raise ValueError(f"{item.label} has conflicting extension settings.")
    density = max(r.get("patch_remesh_density", 1.0) for r in batch)
    for row in batch:
        row["patch_remesh_density"] = density
