"""Compile the skeletal schedule and exact, currently bound displacement passes."""
from anthroforge.avbd_runtime.build_tree import GuideBuildTree
from anthroforge.core.guide_construction import (
    CheckpointInstanceId,
    Construction,
    GuideAction,
    GuideConstructionPlan,
    GuideConstructionQueue,
    GuidePass,
)


def enclosure(node, bones):
    members = tuple(bones[i]["id"] for i in node.slots)
    kind = Construction.FOLLOW
    if node.batch:
        kind = Construction.BATCH
    elif len(node.patches) == 1 and len(members) > 1:
        kind = Construction.HULL
    elif bones[node.slots[0]].get("route") == "region":
        kind = Construction.REGION
    return GuideAction(node.key, kind, GuidePass(members))


def displacement(support, members):
    return GuideAction("tissue/" + support, Construction.DISPLACEMENT,
                       GuidePass(tuple(sorted(members))), CheckpointInstanceId(support))


def insertion(support, members, fill=False):
    if not fill:
        return displacement(support, members)
    return GuideAction("fill/" + support, Construction.FILL,
                       GuidePass(tuple(sorted(members))), CheckpointInstanceId(support))


def compile_plan(recipe, insertions):
    actions = []
    tree = GuideBuildTree.read(recipe)
    for node in tree.nodes:
        actions.append(enclosure(node, recipe["bones"]))
        actions.extend(insertions.get(node.key, ()))
    if insertions.keys() - {n.key for n in tree.nodes}:
        raise ValueError("A displacement lost its skeletal predecessor.")
    return GuideConstructionPlan(tuple(actions))


def validate_completion(recipe, bundles, complete):
    groups = {}
    for record in recipe.get("displacements", ()):
        action = insertion(record["support"], record["members"], record.get("fill", False))
        groups.setdefault(record["after"], []).append(action)
    queue = GuideConstructionQueue(compile_plan(recipe, groups))
    for bundle in bundles:
        if bundle.checkpoint.kind != "ENCLOSURE":
            continue
        queue = accept_enclosure(queue, bundle)
        queue = accept_displacements(queue, recipe, bundle.checkpoint.source)
    if complete and queue.next_action:
        raise ValueError("Missing guide construction result.")


def accept_enclosure(queue, bundle):
    import json

    state = json.loads(bundle.asset.metadata)["state"]
    members = tuple(row["entity"] for row in state["rows"][queue.physical:])
    return queue.accepted(bundle.checkpoint.source, members)


def accept_displacements(queue, recipe, action):
    predecessor = ""
    for row in recipe.get("displacements", ()):
        if row["after"] != action:
            continue
        if row["physical"] != queue.physical or (predecessor and predecessor != row["support"]):
            raise ValueError("Mismatched displacement predecessor.")
        action = insertion(row["support"], row["members"], row.get("fill", False))
        queue = queue.accepted(action.key, action.payload.members)
        predecessor = row["instance"]
    return queue
