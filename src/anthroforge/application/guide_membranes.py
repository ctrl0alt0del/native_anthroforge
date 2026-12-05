"""Author one named Membrane from shared guide Fibers, optionally with a VCP."""

from dataclasses import replace
from functools import partial
from uuid import uuid4

from anthroforge.core.fibers import Fiber
from anthroforge.core.membranes import Membrane
from anthroforge.native.mesh import NativeCancellation

from . import (
    authored_jobs,
    construction_policy,
    path_tasks,
    surface_jobs,
    surface_operations,
    surface_results,
    tissue_operations,
    tissue_tasks,
)
from .evaluation_results import accepted_result


def definition(session, fibers, name):
    if not fibers or len(set(fibers)) != len(fibers):
        raise ValueError("Choose distinct Fibers for the Membrane.")
    if any(not isinstance(session.document.object(key), Fiber) for key in fibers):
        raise ValueError("Membrane rails and boundaries must be Fibers.")
    item = surface_operations.definition(session, fibers, "AUTO", name, "", "", {})
    if not isinstance(item, Membrane):
        raise ValueError("The selected Fibers do not define a Membrane.")
    return item


def create(session, fibers, name="Membrane"):
    item = definition(session, fibers, name)
    job = authored_jobs.begin(session, partial(surface_jobs.enqueue, session, item, False))
    return dict(object_id=item.id, job_id=job)


def tissue(session, fibers, name, preset, layer):
    item = definition(session, fibers, name + " Membrane")
    if layer and layer != item.support_layer:
        raise ValueError("The selected Fibers belong to a different layer.")
    value = tissue_operations.definition(item, name, preset)
    job = authored_jobs.begin(session, partial(enqueue, session, item, value))
    return dict(object_id=value.id, membrane=item.id, job_id=job)


def enqueue(session, item, value, origin):
    ports = frozenset(surface_jobs.inputs(session.document, item, False))
    path_tasks.require_inputs(session, ports)
    job = surface_jobs.make_job(session, item, False, origin)
    job.outputs = frozenset({item.id, value.id})
    job.cancel = NativeCancellation(session.engine)
    job.publish = partial(publish, session, item, value, origin)
    job.retry = partial(enqueue, session, item, value, origin)
    job.restart_on_input_change = True
    job.observes = job.prerequisites = ports
    job.reads = frozenset(p.owner for p in ports)
    from anthroforge.core.results import Port
    job.provides = frozenset({Port(item.id, "geometry")})
    return session.scheduler.submit(job)


def publish(session, item, value, origin, payload):
    doc, placed, geometry = payload
    ports = surface_jobs.inputs(doc, item, False)
    reads = construction_policy.revisions(doc, ports)
    if reads != construction_policy.revisions(session.document, ports):
        raise ValueError("Membrane inputs changed before publication.")
    key = str(uuid4())
    placed = surface_results.register(session.assets, placed, geometry, key, "generated")
    ready = surface_results.accepted(placed, accepted_result(doc, placed, ports, key))
    merge = partial(install, ready=ready, value=value)
    proof = authored_jobs.Capture(reads, partial(enqueue, session, item, value, origin))
    authored_jobs.publish(session, origin, merge, proof)
    tissue_tasks.schedule(session, {value.id}, explicit=True)


def install(doc, ready, value):
    if any(use.curve not in doc.registry.authored for use in ready.inputs):
        return doc
    guide = doc.guiding_surface.with_successor(ready.support_layer)
    return replace(doc, objects=(*doc.objects, ready, value), guiding_surface=guide)
