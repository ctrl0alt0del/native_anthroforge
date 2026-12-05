"""Wait for the selected geodesic and publish its copy in the initiating undo edit."""

from dataclasses import replace
from functools import partial
from uuid import uuid4

from anthroforge.core.jobs import Job
from anthroforge.core.results import Port
from anthroforge.native.mesh import NativeCancellation

from . import authored_jobs, dependencies, guide_fibers, path_tasks
from .construction_policy import revisions
from .evaluation_results import accepted_result


def create(session, source, item):
    key = authored_jobs.begin(session, partial(enqueue, session, source, item))
    return dict(object_id=item.id, job_id=key)


def enqueue(session, source, item, origin):
    port = Port(source.id, "path")
    reads = frozenset(dependencies.ports(session.document, port) | {port})
    path_tasks.require_inputs(session, reads, explicit=True)
    job = Job("Capture " + item.name, frozenset({item.id}),
              lambda doc: (doc, session.resources.snapshot()), partial(compute, session.engine, source, item),
              partial(publish, session, source, item, origin), key="capture:" + item.id, kind="curve_geodesic")
    job.cancel = NativeCancellation(session.engine)
    job.provides = frozenset({Port(item.id, "path")})
    job.observes = job.prerequisites = reads
    job.reads = frozenset(p.owner for p in reads)
    job.retry = partial(enqueue, session, source, item, origin)
    job.restart_on_input_change = True
    return session.scheduler.submit(job)


def compute(engine, selected, item, payload, cancel):
    doc, resources = payload
    source = doc.object(selected.id)
    if guide_fibers.authored_shape(selected) != guide_fibers.authored_shape(source):
        raise ValueError("The chosen Curve was edited before its Fiber could be captured.")
    asset = guide_fibers.captured(engine, doc, resources, source, item, cancel.handle)
    port = Port(source.id, "path")
    return asset, revisions(doc, dependencies.ports(doc, port) | {port})


def publish(session, source, item, origin, payload):
    asset, reads = payload
    proof = authored_jobs.Capture(reads, partial(enqueue, session, source, item, origin))
    if not proof.matches(session.document):
        raise ValueError("The selected Curve changed before publication.")
    key = str(uuid4())
    authored_jobs.publish(session, origin, partial(merge, item=item, key=key), proof)
    session.resources.paths[key] = asset


def merge(doc, item, key):
    extended = authored_jobs.append_object(doc, item)
    ports = dependencies.ports(extended, Port(item.id, "path"))
    ready = replace(item, result=accepted_result(extended, item, ports, key))
    return replace(extended, objects=tuple(ready if obj.id == item.id else obj for obj in extended.objects))
