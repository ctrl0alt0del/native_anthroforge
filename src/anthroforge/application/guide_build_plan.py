"""Compile authored policies and physical records into source-neutral operations."""

import json
from collections import Counter
from dataclasses import asdict

from anthroforge.avbd_runtime import mirror_pairs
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


def compile_plan(document, rows, plan):
    passes = document.guiding_surface.combined_passes
    members = guide_passes.membership(passes)
    if members and "bones" in plan:
        raise ValueError("Remove the explicit bone plan before using combined Qhull passes.")
    ordered, nodes, completed = [], [], {}
    parents = {e.id: e.parent for e in document.entities}
    for batch, item in batches(rows, members):
        node = operation(batch, item, completed, parents, len(ordered))
        nodes.append(node)
        ordered.extend(batch)
        completed.update((r["source"]["owner"], node.key) for r in batch)
    tree = GuideBuildTree(tuple(nodes)).validate(len(ordered))
    return ordered, dict(protocol=PROTOCOL, operations=[asdict(n) for n in tree.nodes])


def batches(rows, members):
    grouped = collect(rows, members)
    for group in mirror_pairs.groups(rows):
        first = rows[group[0]]
        item = members.get(first["source"]["owner"])
        if not item:
            yield [rows[i] for i in group], None
        elif item.id in grouped:
            yield grouped.pop(item.id), item


def collect(rows, members):
    grouped, present = {}, set()
    for row in rows:
        owner = row["source"]["owner"]
        if owner in members:
            item = members[owner]
            if row["route"] != "follow":
                raise ValueError(f"{item.label}: only Follow geometry supports a combined hull.")
            grouped.setdefault(item.id, []).append(row)
            present.add(owner)
    if members.keys() - present:
        raise ValueError("Missing physical input for a combined Qhull pass.")
    return grouped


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


def operation(batch, item, completed, parents, start):
    slots = tuple(range(start, start + len(batch)))
    for slot, row in zip(slots, batch, strict=True):
        row.update(mesh_index=slot, name=f"bone-{slot}")
    owner = batch[0]["source"]["owner"]
    if item:
        configure_patch(item, batch, start)
        parent = predecessor(item.parent_id, completed, parents)
        return BuildNode("pass/" + item.id, parent, (Patch(slots),), False)
    parent = predecessor(owner, completed, parents)
    return BuildNode(batch[-1]["id"], parent, tuple(Patch((slot,)) for slot in slots))
