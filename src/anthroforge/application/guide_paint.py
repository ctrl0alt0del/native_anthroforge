"""Evaluate explicitly connected paint strokes against one immutable skeletal guide."""

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Any
from uuid import uuid4

import numpy as np

from anthroforge.core.membranes import BoundaryPoint, DirectMembrane
from anthroforge.native import topology

from . import (
    guide_correspondence,
    guide_landmarks,
    membrane_geometry,
    membrane_input,
    surface_jobs,
    surface_results,
)
from .assets import Asset
from .evaluation_results import accepted_result


@dataclass(frozen=True)
class Preview:
    guide: str
    surface: DirectMembrane
    mesh: Any


def loops(segments: Any) -> list[list[Any]]:
    endpoints: dict[Any, list[int]] = defaultdict(list)
    strokes = [clean(row) for row in segments]
    if not strokes:
        raise ValueError("Paint a closed boundary first.")
    for i, row in enumerate(strokes):
        endpoints[row[0]].append(i)
        endpoints[row[-1]].append(i)
    if any(len(group) != 2 for group in endpoints.values()):
        raise ValueError("Paint the missing connection between boundary endpoints.")
    unused = set(range(len(strokes)))
    result = []
    while unused:
        result.append(loop(strokes, endpoints, unused))
    return result


def clean(points: Any) -> Any:
    values = np.asarray(points, dtype=float)
    if values.ndim != 2 or values.shape[1] != 3 or len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("Each painted segment needs at least two finite guide hits.")
    return [tuple(row.tolist()) for i, row in enumerate(values) if not i or np.any(row != values[i-1])]


def loop(strokes: Any, endpoints: Any, unused: set[int]) -> list[Any]:
    index = min(unused)
    chain = list(strokes[index])
    unused.remove(index)
    while chain[-1] != chain[0]:
        index = next(i for i in endpoints[chain[-1]] if i in unused)
        unused.remove(index)
        row = strokes[index]
        oriented = row if row[0] == chain[-1] else row[::-1]
        chain.extend(oriented[1:])
    if len(set(chain[:-1])) < 3:
        raise ValueError("A painted region needs three distinct landmarks.")
    return chain[:-1]


def evaluate(doc, resources, segments, interior, cancel, layer="", manual=()):
    outlines = loops(segments)
    protected = {tuple(p) for p in manual}
    protected.update(tuple(p) for row in segments for p in (row[0], row[-1]))
    layer = layer or doc.guiding_surface.active
    rows = [faithful(doc, resources, row, protected, layer, cancel) for row in outlines]
    return prepare(doc, resources, rows, interior, cancel, layer, protected)


def faithful(doc, resources, row, protected, layer, cancel, closed=True):
    from .membrane_boundary import simplify

    _, guide = guide_landmarks.mesh(doc, resources, layer)
    hits = guide_landmarks.snap(doc, resources, row, cancel, layer)
    bound = {p: h.position for p, h in zip(row, hits, strict=True)}
    retained = set(protected)
    while True:
        chosen = simplify([*row, row[0]], retained, .00025)[:-1] if closed else simplify(row, retained, .00025)
        if closed and len(chosen) < 3:
            return row
        extra = set(conflicts(guide, row, bound, chosen, cancel, closed))
        if not extra:
            return chosen
        retained.update(extra)


def conflicts(guide, row, bound, chosen, cancel, closed):
    if len(set(row)) != len(row):
        raise ValueError("A boundary cannot revisit a point.")
    keep = set(chosen)
    stops = [i for i, p in enumerate(row) if p in keep] + ([len(row)] if closed else [])
    for start, end in zip(stops[:-1], stops[1:], strict=True):
        if end-start < 2:
            continue
        points = np.asarray([bound[row[i % len(row)]] for i in range(start, end+1)])
        path, _ = membrane_geometry.geodesic(guide, points[[0,-1]], False, cancel)
        delta = route_error(points, path.array()[:, :3])
        if delta.max() > .00025:
            yield row[start+1+int(delta.argmax())]


def route_error(stroke, path):
    arc = np.r_[0., np.linalg.norm(np.diff(stroke, axis=0), axis=1).cumsum()]
    traced = np.r_[0., np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    samples = np.column_stack([np.interp(arc[1:-1]/arc[-1], traced/traced[-1], axis) for axis in path.T])
    return np.linalg.norm(stroke[1:-1]-samples, axis=1)


def prepare(doc, resources, rows, interior, cancel, layer="", protected=None, clearance=0):
    layer = layer or doc.guiding_surface.active
    values = membrane_input.normalize(layer, rows, interior, protected, clearance)
    return build(doc, resources, values, cancel)


def build(doc, resources, values, cancel):
    layer, clearance = values.checkpoint, values.clearance
    key, guide = guide_landmarks.mesh(doc, resources, layer)
    hit, = guide_landmarks.snap(doc, resources, [values.interior], cancel, layer)
    boundary = tuple(points(doc, resources, row, layer, cancel, values.protected)
                     for row in values.rows)
    item = DirectMembrane(name="Membrane", support_layer=layer, guide_interior=hit,
                          loops=boundary, clearance_mm=clearance)
    generation = guide_correspondence.generation(doc.guiding_surface.layer(layer).stage)
    item = membrane_geometry.routed(guide, item, generation, cancel)
    patch = membrane_geometry.clip(guide, item, cancel)
    membrane_input.validate(patch, guide)
    mesh = membrane_geometry.offset(patch, clearance, cancel)
    return Preview(key, item, topology.finalize(mesh, None, cancel))


def points(doc, resources, row, layer, cancel, protected=None):
    hits = guide_landmarks.snap(doc, resources, row, cancel, layer)
    return tuple(BoundaryPoint(h, protected is None or tuple(p) in protected)
                 for p, h in zip(row, hits, strict=True))


def accepted_surface(doc: Any, item: Any, key: str) -> Any:
    ports = surface_jobs.inputs(doc, item, False)
    return surface_results.accepted(item, accepted_result(doc, item, ports, key))


def install(session, preview, name, preset, membrane_only=False):
    from . import tissue_operations
    from .operations import require_name

    doc, key = session.document, str(uuid4())
    label = require_name(name) if membrane_only else name + " Membrane"
    surface = accepted_surface(doc, replace(preview.surface, name=label), key)
    session.assets[key] = Asset(preview.mesh, "generated", "", 1.0, False)
    session.replace_document(objects=(*doc.objects, surface))
    if membrane_only:
        return surface.id
    return tissue_operations.create_from_source(session, surface.id, name, preset, surface.support_layer)
