"""Build the destination without the moving tissue and evaluate its reviewed placement."""

from dataclasses import dataclass, replace
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.object_outputs import output
from anthroforge.core.results import Port

from . import (
    candidate_dependencies,
    dependencies,
    guide_correspondence,
    guide_landmarks,
    guide_layer_edits,
    object_revisions,
)
from .candidate_evaluation import EvaluationContext


@dataclass
class Candidate:
    context: EvaluationContext
    target: str
    destination: str
    positions: dict[str, dict[str, Any]]


def positions(doc: Any, resources: Any, source: Any, cancel: int) -> dict[str, Any]:
    hits = guide_support.witnesses(source)
    if not hits:
        return {}
    keys = [point.id for point in source.points] if isinstance(source, Curve) else [""]
    return {key: guide_correspondence.resolve(doc.guiding_surface.layer(h.layer).stage, resources, h, cancel).position
            for key, h in zip(keys, hits, strict=True)}


def prepare(engine: Any, preferences: Any, profiler: Any, target: str, dest: str, capture: Any, cancel: Any) -> Candidate:
    doc, resources = capture
    sources = guide_layer_edits.sources(doc, target)
    stored = {s.id: positions(doc, resources, s, cancel.handle) for s in sources}
    working = replace(doc, _excluded_tissues=frozenset((target,)))
    context = EvaluationContext(engine, working, resources, preferences, cancel, profiler, doc)
    guide = working.guiding_surface
    index = guide.index(guide_support.support(doc, doc.object(target)))
    if index < guide.index(dest):
        seed = guide_support.port(working, guide.layers[index + 1].id)
        evaluate(context, {seed}, {guide_support.port(working, dest)})
    return Candidate(context, target, dest, stored)


def evaluate(context: Any, seeds: Any, outputs: Any) -> None:
    graph = dependencies.graph(context.document)
    context.options["limit_outputs"] = dependencies.closure(graph, outputs)
    candidate_dependencies.evaluate(context, seeds)
    if context.failed:
        raise ValueError(context.findings[0].message)


def place(value: Candidate, corrections: Any, cancel: Any) -> Candidate:
    before = value.context
    context = EvaluationContext(before.engine, before.document, before.resources.snapshot(), before.preferences,
                                cancel, before.profiler, before.baseline)
    candidate = replace(value, context=context)
    changed = [placed_source(candidate, key, points, corrections.get(key, {})) for key, points in value.positions.items()]
    updates = {item.id: item for item in changed}
    doc = context.document
    guide = doc.guiding_surface.with_successor(value.destination)
    context.document = replace(doc, guiding_surface=guide, _excluded_tissues=frozenset(),
                               objects=tuple(updates.get(o.id, o) for o in doc.objects))
    seeds = {Port(item.id, output(item)) for item in changed}
    evaluate(context, seeds, {guide_support.port(context.document, guide.layers[-1].id)})
    return candidate


def placed_source(value: Candidate, key: str, points: Any, corrections: Any) -> Any:
    context = value.context
    original = context.document.object(key)
    if set(corrections) - points.keys():
        raise ValueError("Unknown landmark in placement corrections.")
    xyz = [corrections.get(name, point) for name, point in points.items()]
    if not xyz:
        return object_revisions.authored(original, replace(original, support_layer=value.destination))
    hits = guide_landmarks.snap(context.document, context.resources, xyz, context.cancel.handle, value.destination)
    from .assembly_layers import projected_source
    from .object_frames import Frames
    frame = Frames(context.engine, context.document).world(original.id)
    return projected_source(original, hits, frame)
