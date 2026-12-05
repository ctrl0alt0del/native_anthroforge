"""Publish guide-driven Fibers from accepted paths and fixed material captures."""

from dataclasses import fields, replace
from uuid import uuid4

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.fibers import Fiber
from anthroforge.core.results import EvaluationResult, Port

from . import consumed_paths, curve_copy, curve_sources, dependencies, fiber_trace, guide_landmarks
from .evaluation_results import accepted_result
from .operations import require_name
from .path_assets import PathAsset


def generation(doc, item):
    stage = doc.guiding_surface.layer(guide_support.identity(item)).stage
    from .guide_correspondence import generation as stage_generation
    return stage_generation(stage)


def authored_shape(item):
    return (item.closed, item.engine_settings, item.matrix, item.parent,
            tuple((p.id, p.position, p.guide, p.junction) for p in item.points))


def current(doc, item, previous):
    return (previous and previous.capture and previous.capture.generation == generation(doc, item)
            and authored_shape(previous.authored) == authored_shape(item))


def evaluate(engine, doc, resources, item, cancel):
    from . import geodesic_evaluation

    key, mesh = guide_landmarks.mesh(doc, resources, guide_support.identity(item))
    frame = curve_sources.world(engine, doc, item.id)
    previous = resources.paths.get(item.result.asset)
    if current(doc, item, previous):
        return publish(mesh, key, item, previous, previous.capture, frame, cancel)
    path = geodesic_evaluation.evaluate(engine, doc, resources, item, cancel)
    return capture(doc, mesh, key, item, path, frame, cancel)


def capture(doc, mesh, key, item, path, frame, cancel):
    trace = fiber_trace.capture(mesh, path.path, path.guide_faces, frame, generation(doc, item), cancel)
    return publish(mesh, key, item, path, trace, frame, cancel)


def publish(mesh, key, item, previous, trace, frame, cancel):
    path, material = fiber_trace.publish(mesh, trace, item, frame, cancel)
    return PathAsset(path, replace(item, result=EvaluationResult()), guide_asset=key,
                     guide_faces=previous.guide_faces, capture=trace, material=material)


def create(session, curve, name="Fiber"):
    doc = session.document
    source = doc.object(curve)
    if type(source) is not Curve or source.engine != "GEODESIC":
        raise ValueError("Select an accepted geodesic Curve to create a Fiber.")
    item = independent(source, require_name(name))
    layer = guide_support.identity(item)
    path = session.resources.paths.get(source.result.asset)
    if not ready(doc, session.resources, source, path, layer):
        from .guide_fiber_jobs import create as queued
        return queued(session, source, item)
    asset = captured(session.engine, doc, session.resources, source, item, 0)
    return install(session, item, asset)


def ready(doc, resources, source, path, layer):
    from . import guide_layers
    return (guide_layers.current(doc, resources, layer) and path
            and path.guide_asset == doc.guiding_surface.layer(layer).stage.asset
            and source.result.status == "ready" and not source.result.pending
            and source.result.authored_revision == source.construction_revision)


def captured(engine, doc, resources, source, item, cancel):
    layer = guide_support.identity(item)
    key, mesh = guide_landmarks.mesh(doc, resources, layer)
    path = consumed_paths.accepted(doc, resources.paths, source.id)
    if not ready(doc, resources, source, path, layer):
        raise ValueError("The selected geodesic Curve has no current accepted path on its layer.")
    return capture(doc, mesh, key, item, path, curve_sources.world(engine, doc, source.id), cancel)


def independent(source, name):
    copied = curve_copy.clone(source, curve_copy.mapping(source))
    state = {f.name: getattr(copied, f.name) for f in fields(Curve)}
    return Fiber(**(state | {"name": name}))


def install(session, item, asset):
    doc = replace(session.document, objects=(*session.document.objects, item))
    ports = dependencies.ports(doc, Port(item.id, "path"))
    key = str(uuid4())
    item = replace(item, result=accepted_result(doc, item, ports, key))
    session.resources.paths[key] = asset
    session.replace_document(objects=(*session.document.objects, item))
    return item.id
