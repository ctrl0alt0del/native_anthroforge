"""Evaluate explicitly connected paint strokes against one immutable skeletal guide."""

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Any
from uuid import uuid4

import numpy as np

from anthroforge.core.construction import CurvePoint
from anthroforge.core.curve_engines import GeodesicSettings
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.entities import IDENTITY
from anthroforge.core.fibers import Fiber
from anthroforge.core.membranes import Membrane
from anthroforge.core.results import Port
from anthroforge.core.surfaces import Surface
from anthroforge.native import guided_patches, guided_paths, topology

from . import dependencies, guide_correspondence, guide_landmarks, surface_jobs, surface_results
from .assets import Asset
from .evaluation_results import accepted_result
from .path_assets import PathAsset


@dataclass(frozen=True)
class Preview:
    guide: str
    paths: tuple[PathAsset, ...]
    surface: Surface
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


def boundary(doc: Any, resources: Any, mesh: Any, xyz: Any, index: int, cancel: int, layer: str) -> PathAsset:
    hits = guide_landmarks.snap(doc, resources, xyz, cancel, layer)
    knots = tuple(CurvePoint(position=h.position, guide=h) for h in hits)
    curve = Fiber(name=f"Painted boundary {index+1}", points=knots, closed=True, paint_boundary=True, engine_settings=GeodesicSettings())
    path, faces = guided_paths.evaluate(mesh, IDENTITY, curve, cancel)
    from . import guide_fibers
    key = doc.guiding_surface.layer(layer).stage.asset
    asset = PathAsset(path, curve, guide_asset=key, guide_faces=faces)
    return guide_fibers.capture(doc, mesh, key, curve, asset, IDENTITY, cancel)


def evaluate(doc: Any, resources: Any, segments: Any, interior: Any, cancel: int, layer: str = "") -> Preview:
    layer = layer or doc.guiding_surface.active
    key, guide = guide_landmarks.mesh(doc, resources, layer)
    hit, = guide_landmarks.snap(doc, resources, [interior], cancel, layer)
    paths = tuple(boundary(doc, resources, guide, p, i, cancel, layer) for i, p in enumerate(loops(segments)))
    traces = [(p.path.array()[:, :3], p.guide_faces) for p in paths]
    face = guide_correspondence.face_id(guide, hit.corners)
    mesh = guided_patches.clip(guide, traces, face, hit.position, cancel)
    uses = tuple(CurveUse(p.authored.id) for p in paths)
    patch = Membrane(name="Painted Membrane", support_layer=layer, kind="PATCH", curves=uses, guide_interior=hit)
    return Preview(key, paths, patch, topology.finalize(mesh, None, cancel))


def accepted_paths(session: Any, preview: Preview) -> tuple[Any, ...]:
    curves = tuple(path.authored for path in preview.paths)
    doc = replace(session.document, objects=(*session.document.objects, *curves))
    result = []
    for path in preview.paths:
        curve, key = path.authored, str(uuid4())
        ports = dependencies.ports(doc, Port(curve.id, "path"))
        result.append(replace(curve, result=accepted_result(doc, curve, ports, key)))
    return tuple(result)


def accepted_surface(doc: Any, item: Any, key: str) -> Any:
    ports = surface_jobs.inputs(doc, item, False)
    return surface_results.accepted(item, accepted_result(doc, item, ports, key))


def install(session: Any, preview: Preview, name: str, preset: str) -> str:
    from . import tissue_operations, tissue_tasks

    curves = accepted_paths(session, preview)
    doc = replace(session.document, objects=(*session.document.objects, *curves))
    item, key = preview.surface, str(uuid4())
    surface = accepted_surface(doc, item, key)
    tissue = tissue_operations.definition(surface, name, preset)
    validated = replace(doc, objects=(*doc.objects, surface, tissue))
    session.resources.paths.update({c.result.asset: p for c, p in zip(curves, preview.paths, strict=True)})
    session.assets[key] = Asset(preview.mesh, "generated", "", 1.0, False)
    guide = doc.guiding_surface.with_successor(surface.guide_interior.layer)
    session.replace_document(objects=validated.objects, guiding_surface=guide)
    tissue_tasks.schedule(session, {tissue.id}, explicit=True)
    return tissue.id
