"""Build the destination without the moving tissue and evaluate its reviewed placement."""

from dataclasses import dataclass, replace
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.object_outputs import output
from anthroforge.core.results import Port
from anthroforge.core.tissues import TissueVCP

from . import (
    candidate_dependencies,
    candidate_guides,
    guide_correspondence,
    guide_landmarks,
    guide_layer_edits,
    guide_layers,
    guide_retirement,
    object_revisions,
    skin_builder_configuration,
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
    if isinstance(source, TissueVCP):
        keys = [f"thickness/{i}" for i in range(len(hits))]
    elif hasattr(source, "loops"):
        keys = source.keys()
    return {key: guide_correspondence.resolve(doc.guiding_surface.layer(h.layer).stage, resources, h, cancel).position
            for key, h in zip(keys, hits, strict=True)}


def prepare(engine: Any, preferences: Any, profiler: Any, target: str, dest: str, capture: Any, cancel: Any) -> Candidate:
    doc, resources = capture
    sources = guide_layer_edits.sources(doc, target)
    stored = {s.id: positions(doc, resources, s, cancel.handle) for s in sources}
    working = replace(doc, _excluded_tissues=frozenset((target,)))
    context = EvaluationContext(engine, working, resources, preferences, cancel, profiler, doc)
    guide = doc.guiding_surface
    source = guide_support.support(doc, doc.object(target))
    if guide.index(source) < guide.index(dest):
        retained = guide_retirement.without_empty(working, resources)
        context.document = replace(working, guiding_surface=retained)
        settle(context)
        dest = reviewed_destination(context.document.guiding_surface, guide.layer(dest))
    return Candidate(context, target, dest, stored)


def reviewed_destination(guide, requested):
    """Only propose the new output for explicit review. Never mutate the live assignment."""
    for row in guide.layers:
        if row.id == requested.id or (requested.action and row.action == requested.action):
            return row.id
    raise ValueError(guide_layer_edits.LOST_DESTINATION)


def settle(context, destination=None):
    from .skin_pipeline import blocked_restart

    progress = -1
    while step := guide_layers.next_step(context.document, context.resources):
        index = context.document.guiding_surface.index(step.id)
        if index <= progress:
            raise ValueError("Could not complete the checkpoint sequence for this placement.")
        progress = index
        context.check_cancelled()
        if destination and step.enclosure and index > context.document.guiding_surface.index(destination):
            return
        if step.enclosure and blocked_restart(context.document):
            raise ValueError("Pose retained. Rebuild to restart the later steps.")
        build_step(context, step)


def build_step(context, step):
    config = skin_builder_configuration.for_guide(context.document.guiding_surface)
    doc = skin_builder_configuration.projected(context.document, config)
    name = "scp_guide" if step.enclosure else step.output
    candidate_guides.build(context, doc, name, config)


def place(value: Candidate, corrections: Any, cancel: Any) -> Candidate:
    before = value.context
    context = EvaluationContext(before.engine, before.document, before.resources.snapshot(), before.preferences,
                                cancel, before.profiler, before.baseline)
    candidate = replace(value, context=context)
    updates = {key: placed_source(candidate, key, points, corrections.get(key, {}))
               for key, points in value.positions.items()}
    apply_sources(candidate, updates)
    settle(context, value.destination)
    guide_layers.require_assignable(context.document, context.resources, value.destination)
    return candidate


def apply_sources(candidate, updates):
    context = candidate.context
    doc = context.document
    guide = doc.guiding_surface.with_successor(candidate.destination)
    working = replace(doc, guiding_surface=guide, _excluded_tissues=frozenset(),
                      objects=tuple(updates.get(o.id, o) for o in doc.objects))
    guide = guide_retirement.without_empty(working, context.resources)
    context.document = replace(working, guiding_surface=guide)
    seeds = {Port(key, output(item)) for key, item in updates.items() if key != candidate.target}
    candidate_dependencies.evaluate(context, seeds, restrict={*updates, candidate.target})
    if context.failed:
        raise ValueError(context.findings[0].message)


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
