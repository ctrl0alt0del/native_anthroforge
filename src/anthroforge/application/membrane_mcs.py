"""Extract a provisional mean curvature skeleton from the unoffset footprint."""

from dataclasses import replace
from functools import partial

import numpy as np

from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.core.membranes import Arrow
from anthroforge.core.solidify import SolidifySettings
from anthroforge.native import construction, guided_charts, guided_patches, skeleton
from anthroforge.native.mesh import NativeCancellation

from . import (
    guide_correspondence,
    guide_landmarks,
    guide_membranes,
    membrane_directions,
    membrane_geometry,
    object_operations,
)


def extract(guide, item, cancel):
    loops = [(membrane_geometry.coordinates(guide, r), np.asarray(r.faces, dtype=np.int32)) for r in item.routes]
    seed = item.guide_interior
    face = guide_correspondence.face_id(guide, seed.corners)
    patch = guided_patches.clip(guide, loops, face, seed.position, cancel)
    sheet = guided_charts.refine(patch, 9, cancel)
    width = np.linalg.norm(np.ptp(sheet.array(0), axis=0)) * .025
    faces = sheet.array(3)
    clean = guide.engine.create_mesh(sheet.array(0), faces.ravel(), np.arange(0, faces.size+1, 3))
    volume = construction.solidify(clean, SolidifySettings(thickness=width, offset=0.), cancel)
    settings = skeleton.default_settings(guide.engine)
    settings.max_iterations = 12
    return skeleton.extract(guide.engine, volume.array(0), volume.array(3), settings, cancel)


def adjacency(count, edges):
    graph = {i: set() for i in range(count)}
    for a, b in edges:
        if a == b or a not in graph or b not in graph or b in graph[a]:
            raise ValueError("Invalid MCS edge.")
        graph[a].add(b)
        graph[b].add(a)
    return graph


def walk(graph, tip):
    path = [tip]
    while True:
        others = graph[path[-1]] - set(path)
        if not others:
            break
        path.append(min(others))
        if len(graph[path[-1]]) != 2:
            break
    return path


def prune(graph, points, limit):
    while True:
        paths = [walk(graph, i) for i in graph if len(graph[i]) == 1]
        leaves = [(np.linalg.norm(points[p[-1]] - points[p[0]]), p) for p in paths if len(graph[p[-1]]) > 2]
        if not leaves or min(leaves)[0] >= limit:
            return
        _, path = min(leaves)
        graph[path[-1]].remove(path[-2])
        for i in path[:-1]:
            del graph[i]


def simplify(graph, xyz, tolerance):
    for i in list(graph):
        if len(graph[i]) != 2:
            continue
        a, b = sorted(graph[i])
        if a in graph[b] or np.linalg.norm(xyz[i] - (xyz[a]+xyz[b])/2) > tolerance:
            continue
        graph[a].remove(i)
        graph[b].remove(i)
        graph[a].add(b)
        graph[b].add(a)
        del graph[i]


def oriented(graph, root):
    if root not in graph or len(graph[root]) != 1:
        raise ValueError("Choose a starting terminal. Break any loops first.")
    order, parents = [root], [-1]
    for i, node in enumerate(order):
        for neighbour in sorted(graph[node]):
            if i and neighbour == order[parents[i]]:
                continue
            if neighbour in order:
                raise ValueError("Break the loop explicitly before accepting directions.")
            order.append(neighbour)
            parents.append(i)
    if len(order) != len(graph):
        raise ValueError("Directions need a connected graph.")
    return order, tuple(parents)


class Review:
    target = ""
    token = ""
    result = None
    initial = None
    revision = 0
    source = None


def cancel(session):
    review = session.membrane_review
    if review.token:
        session.scheduler.cancel_job(review.token, obsolete=True)
    review.token, review.result, review.initial = "", None, None


def start(session, target, graph=None, prune_fraction=None):
    item = guide_membranes.current(session, target)
    cancel(session)
    review = session.membrane_review
    source = external(graph) if graph is not None else None
    threshold = (.24 if source is None else 0.) if prune_fraction is None else prune_fraction
    worker = partial(propose, item, source, threshold)
    task = Job("Generate Membrane directions", frozenset(), lambda doc: (doc, session.resources.snapshot()),
               worker, lambda data: publish(session, task.id, data), kind="guide_paint", writes=False)
    task.cancel = NativeCancellation(session.engine)
    review.source = session.document.object(item.id)
    review.target = item.id
    review.token = task.id
    session.scheduler.submit(task)
    return task.id


def external(graph):
    xyz = np.asarray(graph["positions"], dtype=float).copy()
    if xyz.ndim != 2 or xyz.shape[1] != 3 or not np.isfinite(xyz).all() or len(xyz) < 2 or not graph['edges']:
        raise ValueError("Supply finite aligned graph positions.")
    return xyz, tuple(tuple(row) for row in graph["edges"])


def propose(item, source, threshold, capture, cancel):
    doc, resources = capture
    key, guide = guide_landmarks.mesh(doc, resources, item.support_layer)
    if item.guide_interior.asset != key:
        raise ObsoleteInputs("The guide changed before MCS extraction.")
    sheet = membrane_geometry.clip(guide, item, cancel.handle)
    if source is None:
        raw = extract(guide, item, cancel.handle)
        source = raw.nodes, raw.edges
        provider = "MCS"
    else:
        provider = "External MCS"
    points = membrane_directions.projected(sheet, source[0], cancel.handle)[0]
    return item, key, proposal(points, source[1], threshold, provider)


def proposal(points, edges, threshold, provider):
    graph = adjacency(len(points), edges)
    extent = np.linalg.norm(np.ptp(points, axis=0))
    if threshold:
        prune(graph, points, threshold * extent)
    if provider == "MCS":
        simplify(graph, points, .025*extent)
    remap = {k: i for i, k in enumerate(graph)}
    links = [(remap[i], remap[j]) for i in graph for j in sorted(graph[i]) if i < j]
    terminals = [remap[k] for k in graph if len(graph[k]) == 1]
    return dict(positions=points[list(graph)].tolist(), edges=links, terminals=terminals, provider=provider,
                original=dict(positions=points.tolist(), edges=np.asarray(edges).tolist()))


def valid(session, result):
    item, key, _ = result
    doc = session.document
    if doc.registry.authored.get(item.id) != session.membrane_review.source:
        return False
    stage = doc.guiding_surface.layer(item.support_layer).stage
    return stage.asset == key and guide_correspondence.generation(stage) == item.guide_interior.construction_generation


def publish(session, token, data):
    if token != session.membrane_review.token or not valid(session, data):
        raise ObsoleteInputs("The Membrane changed during direction generation.")
    session.membrane_review.result = data
    session.membrane_review.initial = data[2]


def status(session):
    review = session.membrane_review
    task = session.scheduler.registry.by_id.get(review.token)
    ready = bool(review.result and valid(session, review.result))
    error = task.error if task else ""
    if review.result and not ready:
        error = "The source changed. Discard the proposal and regenerate."
    return dict(target=review.target, token=review.token, ready=ready, graph=review.result[2] if ready else None,
                revision=review.revision,
                state=task.state if task else "idle", error=error)


def revise(session, token, action, index=0, root=None):
    review = session.membrane_review
    if not status(session)["ready"] or token != review.token:
        raise ValueError("Regenerate the direction proposal.")
    item, key, data = review.result
    if action == "reset":
        changed = review.initial
    elif action == "restore":
        changed = restore(data)
    elif action == "cut":
        changed = cut(data, index, root)
    else:
        raise ValueError("Choose cut, reset or restore.")
    review.result = item, key, changed
    review.revision += 1


def restore(data):
    original = data["original"]
    return reduced(data | original, original["edges"], range(len(original["positions"])))


def cut(data, index, root):
    points, edges = external(data)
    if not 0 <= index < len(edges):
        raise ValueError("Choose an MCS edge.")
    remaining = edges[:index] + edges[index+1:]
    links = adjacency(len(points), remaining)
    start = root if root is not None else edges[index][0]
    keep = {start}
    pending = [start]
    while pending:
        new = links[pending.pop()] - keep
        keep.update(new)
        pending.extend(new)
    return reduced(data, remaining, keep)


def reduced(data, edges, keep):
    reorder = {k: i for i, k in enumerate(sorted(keep))}
    points = [data["positions"][k] for k in reorder]
    links = [(reorder[i], reorder[j]) for i, j in edges if i in keep and j in keep]
    if not links:
        raise ValueError("Keep a starting terminal on the part of the graph to retain.")
    graph = adjacency(len(points), links)
    tips = [i for i, row in graph.items() if len(row) == 1]
    return dict(data, positions=points, edges=links, terminals=tips)


def accept(session, token, root, graph=None):
    review = session.membrane_review
    if not status(session)["ready"] or token != review.token:
        raise ValueError("Review a current direction proposal first.")
    item, key, data = review.result
    xyz, edges = external(graph or data)
    links = adjacency(len(xyz), edges)
    order, parents = oriented({i: row for i, row in links.items() if row}, root)
    hits = guide_landmarks.author_snap(session, xyz[order], item.support_layer)
    candidate = replace(item, arrows=(Arrow(hits, parents, data["provider"]),))
    guide = session.assets[key].mesh
    mesh = membrane_geometry.clip(guide, item, 0)
    object_operations.install(session, membrane_directions.checked(candidate, guide, mesh))
    review.token, review.result, review.initial = "", None, None
