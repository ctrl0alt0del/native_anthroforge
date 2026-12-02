"""Partition by authored connectivity. Import scope and physical side remain distinct."""

from itertools import groupby

from anthroforge.core.skin_tree import preorder


def components(document):
    groups, membership, policies = {}, {}, {}
    for owner, policy in preorder(document):
        parent = document.entity(owner).parent
        key = (policy.mode, policy.limb_owner, policy.mode_owner if policy.mode == "FILL" else "")
        root = membership[parent] if parent in membership and policies[parent] == key else owner
        groups.setdefault(root, []).append(owner)
        membership[owner], policies[owner] = root, key
    return groups


def fill_subtree(document, root, surfaces):
    from anthroforge.core.skin_avbd_settings import decode

    settings = decode(document.guiding_surface.draft_settings.configuration("AVBD"))
    boundaries = {c.owner for c in settings.contributors if c.build_mode != "INHERIT" or c.limb}
    document.entity(root)
    return trace_edges(document, root, surfaces, boundaries)


def trace_edges(document, root, surfaces, boundaries):
    children = document.index.structure.children
    members, edges, queue = [], [], [(root, None)]
    while queue:
        owner, nearest = queue.pop()
        if owner in surfaces:
            if nearest is not None:
                edges.append((nearest, len(members)))
            nearest = len(members)
            members.append(owner)
        descendants = (c for c in reversed(children.get(owner, ())) if c not in boundaries)
        queue.extend((child, nearest) for child in descendants)
    return require_connected(members, edges)


def require_connected(members, edges):
    if not members or len(edges) != len(members) - 1:
        raise ValueError("Choose one connected Fill subtree with an unambiguous physical root.")
    return members, edges


def ancestor_set(document, key):
    result = set()
    current = document.entity(key)
    while current.parent:
        result.add(current.parent)
        current = document.entity(current.parent)
    return result


def compatible(document, members, owner, roots):
    if any(roots[other] != roots[owner] for other in members):
        return False
    ancestors = ancestor_set(document, owner)
    return all(
        other not in ancestors and owner not in ancestor_set(document, other) for other in members
    )


def plan_units(document, units, width):
    roots = {key: root for root, group in components(document).items() for key in group}
    result, indices, members = [], [], []
    for owner, unit in units:
        fits = len(indices) + len(unit) <= width and compatible(document, members, owner, roots)
        if indices and (not fits or indices[0] == 0):
            result.append(indices)
            indices, members = [], []
        indices.extend(unit)
        members.append(owner)
    return result + ([indices] if indices else [])


def schedule(document, steps, width):
    if width == 1:
        return [[i] for i in range(len(steps))]
    grouped = groupby(enumerate(steps), lambda indexed: indexed[1]["source"]["owner"])
    units = [(owner, [i for i, _ in members]) for owner, members in grouped]
    return plan_units(document, units, width) if width else [unit for _, unit in units]
