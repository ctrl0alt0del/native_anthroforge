"""Resolve authored paths to physical slots and world-space cuts for this snapshot."""
import numpy as np

from anthroforge.core import guide_chains
from anthroforge.core.mirroring import MirrorInstance

from . import guide_chain_geometry as geometry


def attach(request, steps, tree, batches):
    nodes = {n["key"]: n for n in tree["operations"]}
    for batch in batches:
        if not batch.chains:
            continue
        guide_chains.verify_tree(request.document, batch.chains)
        node = nodes["batch/" + batch.id]
        segments = stations(request, batch.chains)
        slots = physical_slots(steps, node)
        node["bridges"] = list(bridges(request.document, batch.chains, slots, segments))
    return steps, tree


def stations(context, chains):
    keys = guide_chains.owners(chains)
    parents = {context.document.entity(k).parent for k in keys}
    bones = {k: geometry.evaluated(context, k) for k in set(keys) | parents if k}
    if not all(bones[k] for k in keys):
        raise ValueError("Connect chains needs evaluated geometry on every member.")
    return {k: geometry.segment(context, k, bones) for k in keys}


def physical_slots(steps, node):
    result = {}
    for patch in node["patches"]:
        for slot in patch["slots"]:
            source = steps[slot]["source"]
            result.setdefault(source["owner"], {})[source["instance"]] = slot
    return result


def verify_mirrors(doc, chains):
    rules = {k: {""} for k in guide_chains.owners(chains)}
    for mirror in doc.mirrors.instances.values():
        if mirror.source in rules:
            rules[mirror.source].add(mirror.rule)
    connected_pairs(chains, rules)


def connected_pairs(chains, slots):
    pairs = []
    for left, right in zip(chains, chains[1:], strict=False):
        if not left.connect:
            continue
        keys = left.members + right.members
        rules = set(slots[keys[0]])
        if any(set(slots[k]) != rules for k in keys):
            raise ValueError("Connected chains need matching mirror rules on all their bones.")
        pairs.extend(((left, right), rule) for rule in sorted(rules))
    return pairs


def bridges(doc, chains, slots, segments):
    for pair, rule in connected_pairs(chains, slots):
        yield [cut(doc, c, slots, segments, rule) for c in pair]


def cut(doc, chain, slots, segments, rule):
    path = geometry.axis(segments, chain.members)
    index, point, normal = geometry.plane(path, chain.depth)
    if rule:
        mirror = MirrorInstance(chain.members[0], rule)
        frame = np.asarray(doc.mirrors.plane(mirror).frame).reshape(4, 4)
        point = frame[:3, :3] @ point + frame[:3, 3]
        normal = frame[:3, :3] @ normal
    indices = [slots[k][rule] for k in chain.members[:index + 1]]
    return dict(slots=indices, point=point.tolist(), normal=normal.tolist())
