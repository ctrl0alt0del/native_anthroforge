"""Shared authoring operations for manual and generated trees."""

from dataclasses import replace

from anthroforge.core.membranes import Arrow

from . import (
    guide_landmarks,
    guide_layers,
    guide_membranes,
    membrane_directions,
    membrane_geometry,
    object_operations,
)


def edit(session, target, action, arrow="", generation=None, **args):
    item = guide_membranes.current(session, target, generation)
    guide_layers.require_hit(session, item.support_layer)
    _, guide = guide_landmarks.mesh(session.document, session.resources, item.support_layer)
    mesh = membrane_geometry.clip(guide, item, 0)
    positions = args.get("positions", ())
    hits = guide_landmarks.author_snap(session, positions, item.support_layer) if len(positions) else ()
    arrows = modify(item.arrows, action, arrow, hits, args)
    changed = membrane_directions.checked(replace(item, arrows=arrows), guide, mesh)
    object_operations.install(session, changed)


def modify(arrows, action, key, hits, args):
    if action == "draw":
        parents = tuple(args.get("parents", range(-1, len(hits)-1)))
        return (*arrows, Arrow(hits, parents))
    index = [a.id for a in arrows].index(key)
    if action == "delete":
        return arrows[:index] + arrows[index+1:]
    value = changed(arrows[index], action, hits, args)
    return (*arrows[:index], value, *arrows[index+1:])


def changed(arrow, action, hits, args):
    if action == "reverse":
        return replace(arrow, reversed=not arrow.reversed)
    node = args["node"]
    if not 0 <= node < len(arrow.hits):
        raise ValueError("Choose a direction node.")
    if action == "move" and len(hits) == 1:
        return replace(arrow, hits=(*arrow.hits[:node], *hits, *arrow.hits[node+1:]))
    if action == "remove_branch":
        return prune(arrow, node)
    if action == "branch" and hits:
        return branch(arrow, node, hits, args.get("shaft", False))
    raise ValueError("Choose a direction editing action.")


def branch(arrow, node, hits, shaft):
    if shaft:
        if not node or len(hits) < 2:
            raise ValueError("Choose the shaft and draw to a new tip.")
        parents = tuple(p+(p >= node) for p in arrow.parents)
        parents = (*parents[:node+1], node, *parents[node+1:])
        nodes = (*arrow.hits[:node], hits[0], *arrow.hits[node:])
        arrow = replace(arrow, parents=parents, hits=nodes)
        hits = hits[1:]
    start = len(arrow.hits)
    parents = (*arrow.parents, node, *range(start, start+len(hits)-1))
    return replace(arrow, hits=(*arrow.hits, *hits), parents=parents)


def prune(arrow, node):
    keep = {0: 0}
    for i, parent in enumerate(arrow.parents[1:], 1):
        if parent in keep and i != node:
            keep[i] = len(keep)
    nodes = tuple(arrow.hits[i] for i in keep)
    parents = tuple(keep.get(arrow.parents[i], -1) for i in keep)
    broken = tuple(keep[i] for i in arrow.broken if i in keep)
    return replace(arrow, hits=nodes, parents=parents, broken=broken)
