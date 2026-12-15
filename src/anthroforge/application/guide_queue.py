"""Compile the skeletal schedule and exact, currently bound displacement passes."""
from anthroforge.avbd_runtime.build_tree import GuideBuildTree
from anthroforge.core.guide_construction import (
    CheckpointInstanceId, Construction, GuideAction, GuideConstructionPlan, GuidePass,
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


def compile_plan(recipe, insertions):
    actions = []
    tree = GuideBuildTree.read(recipe)
    for node in tree.nodes:
        actions.append(enclosure(node, recipe["bones"]))
        actions.extend(insertions.get(node.key, ()))
    if insertions.keys() - {n.key for n in tree.nodes}:
        raise ValueError("A displacement lost its skeletal predecessor.")
    return GuideConstructionPlan(tuple(actions))
