"""One provisional clipped surface per editing context, with revision-checked commit."""

from functools import partial
from typing import Any

from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.core.scheduling import Workload
from anthroforge.native.mesh import NativeCancellation

from . import guide_landmarks, guide_layers, guide_paint


class GuidePaint:
    def __init__(self, session: Any):
        self.session = session
        self.layer = self.job = ""
        self.preview: guide_paint.Preview | None = None

    def clear(self) -> None:
        if self.job:
            self.session.scheduler.cancel_job(self.job, obsolete=True)
        self.job, self.preview = "", None

    def start(self, segments: Any, interior: Any, revision: int, layer: str = "") -> str:
        session = self.session
        layer = layer or session.document.guiding_surface.active
        guide_layers.require_hit(session, layer)
        if session.document.guiding_surface.layer(layer).stage.revision != revision:
            raise ValueError("The painted guide changed. Refresh the stroke.")
        guide_landmarks.mesh(session.document, session.resources, layer)
        segments = tuple(tuple(tuple(point) for point in stroke) for stroke in segments)
        interior = tuple(interior)
        self.clear()
        self.layer = layer
        return self.schedule(segments, interior, revision)

    def schedule(self, segments: Any, interior: Any, revision: int) -> str:
        session = self.session
        task = Job("Preview painted guide patch", frozenset(), self.capture,
                   partial(compute, segments, interior, self.layer, revision),
                   lambda data: self.publish(task.id, revision, data), kind="guide_paint", writes=False)
        task.cancel = NativeCancellation(session.engine)
        task.workload = lambda _: Workload(candidates=sum(map(len, segments)))
        self.job = task.id
        session.scheduler.submit(task)
        return task.id

    def capture(self, document: Any) -> Any:
        return document, self.session.resources.snapshot()

    def publish(self, token, revision, value):
        if token != self.job:
            raise ObsoleteInputs("A later stroke replaced this preview.")
        row = self.session.document.guiding_surface.layer(value.surface.guide_interior.layer)
        if row.stage.asset != value.guide or row.id != self.layer or row.stage.revision != revision:
            raise ObsoleteInputs("The guide changed during paint preview.")
        self.preview = value

    def status(self) -> dict[str, Any]:
        job = self.session.scheduler.registry.by_id.get(self.job)
        rows = self.session.document.guiding_surface.layers
        ready = self.preview is not None and any(r.id == self.layer and r.stage.asset == self.preview.guide for r in rows)
        return dict(token=self.job, ready=ready, state=job.state if job else "idle",
                    faces=self.preview.mesh.counts[3] if ready else 0, error=job.error if job else "")

    def commit(self, token: str, name: str = "Tissue", preset: str = "MUSCLE", membrane_only: bool = False) -> str:
        if self.preview is None or token != self.job or not self.status()["ready"]:
            raise ValueError("Preview a connected boundary on the current guide before committing the Membrane.")
        guide_layers.require_hit(self.session, self.layer)
        guide_landmarks.mesh(self.session.document, self.session.resources, self.layer)
        tissue = guide_paint.install(self.session, self.preview, name, preset, membrane_only)
        self.job, self.preview = "", None
        return tissue


def compute(segments: Any, interior: Any, layer: str, revision: int, captured: Any, cancel: Any) -> guide_paint.Preview:
    if captured[0].guiding_surface.layer(layer).stage.revision != revision:
        raise ObsoleteInputs("The painted guide changed before evaluation.")
    return guide_paint.evaluate(*captured, segments, interior, cancel.handle, layer)
